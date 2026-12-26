#!/usr/bin/env python3
"""Generate synthetic Singapore/Malaysia-style bank statement PDFs with full answer keys.

All banks, people, account numbers and transactions are invented. Every page is
marked as a sample. Run: python generate.py  (needs reportlab; pdf2image for #10)
"""
import csv, json, os, random, subprocess, tempfile
from datetime import date, timedelta
from decimal import Decimal as D
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

HERE = os.path.dirname(os.path.abspath(__file__))
PDFS, KEYS = os.path.join(HERE, "statements"), os.path.join(HERE, "answers")
W, H = A4
MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()

SG_OUT = [
    ["PAYNOW TRANSFER", "TO: SAMPLE BAKERY PTE LTD", "REF 8841 INV 2041"],
    ["FAST PAYMENT", "OTHR INVOICE 7730", "EXAMPLE LOGISTICS"],
    ["GIRO COLLECTION", "SAMPLE UTILITIES"],
    ["POINT-OF-SALE", "DEMO MART TAMPINES"],
    ["ATM CASH WITHDRAWAL", "MACHINE 0042"],
    ["SERVICE CHARGE"],
]
SG_IN = [
    ["PAYNOW RECEIVED", "FROM: TEST CUSTOMER A", "OTHR REPAIR JOB"],
    ["INWARD FAST", "EXAMPLE CLIENT PTE LTD"],
    ["CHEQUE DEPOSIT", "CHQ 000123"],
    ["INTEREST CREDIT"],
]
MY_OUT = [
    ["DUITNOW TRANSFER", "CONTOH ENTERPRISE", "BAYARAN INVOIS 118"],
    ["FPX PAYMENT", "SAMPLE TELCO SDN BHD"],
    ["IBG TRANSFER", "DEMO SUPPLIER SDN BHD"],
    ["CAJ PERKHIDMATAN / SERVICE CHARGE"],
    ["ATM WITHDRAWAL", "KIOSK 17"],
]
MY_IN = [
    ["DUITNOW QR RECEIVED", "PELANGGAN UJIAN"],
    ["IBG CREDIT", "EXAMPLE TRADING SDN BHD"],
    ["CASH DEPOSIT / DEPOSIT TUNAI"],
    ["HIBAH / PROFIT CREDIT"],
]


def money(x):
    return f"{x:,.2f}"


def make_rows(seed, n, start, days, opening, outs, ins, p_in=0.35, scale=1):
    r = random.Random(seed)
    dates = sorted(start + timedelta(r.randrange(days)) for _ in range(n))
    bal, rows = D(opening), []
    for d in dates:
        credit = r.random() < p_in
        desc = list(r.choice(ins if credit else outs))
        amt = D(r.randrange(150, 90000 * scale)) / 100
        if credit:
            amt += D(r.randrange(0, 1500 * scale))
        signed = amt if credit else -amt
        bal += signed
        rows.append(dict(date=d, desc=desc, amount=signed, balance=bal))
    return rows


class Doc:
    def __init__(self, name, bank, sub):
        self.path = os.path.join(PDFS, name + ".pdf")
        self.c = canvas.Canvas(self.path, pagesize=A4, invariant=1)
        self.c.setTitle(f"SAMPLE statement - {bank} (fictional)")
        self.bank, self.sub, self.page = bank, sub, 0
        self.new_page(first=True)

    def new_page(self, first=False):
        c = self.c
        if not first:
            c.showPage()
        self.page += 1
        c.setFont("Helvetica-Bold", 15)
        c.drawString(42, H - 48, self.bank)
        c.setFont("Helvetica", 8)
        c.drawString(42, H - 61, self.sub)
        c.drawRightString(W - 42, H - 48, f"Page {self.page}")
        c.setFont("Helvetica", 7)
        c.drawCentredString(W / 2, 24, "SAMPLE - FICTIONAL BANK - NOT A REAL STATEMENT - TEST DATA ONLY")
        self.y = H - 84

    def info(self, lines):
        self.c.setFont("Helvetica", 9)
        for l in lines:
            self.c.drawString(42, self.y, l)
            self.y -= 13
        self.y -= 8

    def cells(self, cells, bold=False, size=8.5):
        self.c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        for x, text, right in cells:
            (self.c.drawRightString if right else self.c.drawString)(x, self.y, text)

    def rule(self):
        self.c.setLineWidth(0.5)
        self.c.line(42, self.y - 4, W - 42, self.y - 4)

    def save(self):
        self.c.save()


def table(doc, rows, header, fmt, brought=None, bottom=70):
    """header: list of header lines (each a list of cells). fmt(row)->cells after description."""
    def head():
        for h in header:
            doc.cells(h, bold=True)
            doc.y -= 11
        doc.y += 7
        doc.rule()
        doc.y -= 18
    head()
    if brought:
        doc.cells(brought("open", None)); doc.y -= 16
    prev = None
    for row in rows:
        need = 11 * len(row["desc"]) + 6
        if doc.y - need < bottom:
            if brought:
                doc.cells(brought("cf", prev));
            doc.new_page(); head()
            if brought:
                doc.cells(brought("bf", prev)); doc.y -= 16
        doc.cells(fmt(row))
        for i, line in enumerate(row["desc"]):
            doc.cells([(row.get("dx", 105), line, False)])
            doc.y -= 11
        doc.y -= 5
        prev = row
    return prev


MANIFEST = []


def record(name, country, currency, kind, features, rows, opening, closing, printed="each row", account=None):
    path = os.path.join(KEYS, name + ".csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["account", "date", "description", "amount", "balance"])
        for r in rows:
            w.writerow([r.get("account", account or "1"), r["date"].isoformat(), " ".join(r["desc"]),
                        f"{r['amount']:.2f}", "" if r.get("balance") is None else f"{r['balance']:.2f}"])
    MANIFEST.append(dict(id=name, pdf=f"statements/{name}.pdf", answer=f"answers/{name}.csv", country=country,
                         currency=currency, type=kind, transactions=len(rows), balance_printed=printed,
                         opening=opening, closing=closing, features=features))


def three_col(cb="Balance"):
    return [[(42, "Date", False), (105, "Description", False), (375, "Withdrawal", True), (460, "Deposit", True), (552, cb, True)]]


def f3(row, dfmt=lambda d: f"{d.day:02d} {MON[d.month-1]}", bal=money):
    a = row["amount"]
    out = [(42, dfmt(row["date"]), False)]
    out.append((375, money(-a), True) if a < 0 else (460, money(a), True))
    if row.get("show_bal", True):
        out.append((552, bal(row["balance"]), True))
    return out


def brought3(opening):
    def b(kind, prev):
        label = {"open": "BALANCE B/F", "bf": "BALANCE B/F", "cf": "BALANCE C/F"}[kind]
        return [(105, label, False), (552, money(D(opening) if prev is None else prev["balance"]), True)]
    return b


def s01():
    n, op = "01-sg-savings-multiline", "8250.40"
    rows = make_rows(1, 16, date(2026, 9, 1), 30, op, SG_OUT, SG_IN)
    d = Doc(n, "Orchid Example Bank", "Everyday Savings - Statement of Account")
    d.info(["Account holder: TEST PERSON ONE", "Account no: 000-00001-0", "Period: 01 Sep 2026 to 30 Sep 2026", "Currency: SGD"])
    last = table(d, rows, three_col(), f3, brought3(op)); d.save()
    record(n, "SG", "SGD", "savings", ["dates without a year", "descriptions over 2-3 lines"], rows, op, str(last["balance"]))


def s02():
    n, op = "02-sg-current-page-breaks", "42110.00"
    rows = make_rows(2, 85, date(2026, 8, 1), 31, op, SG_OUT, SG_IN, scale=2)
    d = Doc(n, "Lion Demo Bank", "Business Current Account")
    d.info(["SAMPLE TRADING PTE LTD", "Account no: 000-00002-0", "Statement period: 01/08/2026 - 31/08/2026", "Currency: SGD"])
    last = table(d, rows, three_col(), lambda r: f3(r, lambda x: x.strftime("%d/%m/%Y")), brought3(op)); d.save()
    record(n, "SG", "SGD", "current", ["several pages", "balance carried and brought forward at every page break"], rows, op, str(last["balance"]))


def s03():
    n, op = "03-sg-december-january", "3120.75"
    rows = make_rows(3, 20, date(2025, 12, 12), 32, op, SG_OUT, SG_IN)
    d = Doc(n, "Orchid Example Bank", "Everyday Savings - Statement of Account")
    d.info(["Account holder: TEST PERSON TWO", "Account no: 000-00003-0", "Period: 12 Dec 2025 to 12 Jan 2026", "Currency: SGD"])
    last = table(d, rows, three_col(), f3, brought3(op)); d.save()
    record(n, "SG", "SGD", "savings", ["dates without a year", "period crosses 31 December"], rows, op, str(last["balance"]))


def s04():
    n = "04-sg-two-accounts"
    a = make_rows(4, 11, date(2026, 7, 1), 31, "5000.00", SG_OUT, SG_IN)
    b = make_rows(44, 8, date(2026, 7, 1), 31, "1200.00", SG_OUT, SG_IN)
    for r in a: r["account"] = "000-00004-1"
    for r in b: r["account"] = "000-00004-2"
    d = Doc(n, "Lion Demo Bank", "Consolidated Statement")
    d.info(["Customer: TEST PERSON THREE", "Statement date: 31 Jul 2026"])
    d.info(["SGD SAVINGS   Account no: 000-00004-1"]); la = table(d, a, three_col(), f3, brought3("5000.00"))
    d.y -= 22
    d.info(["USD CURRENT   Account no: 000-00004-2"]); lb = table(d, b, three_col(), f3, brought3("1200.00")); d.save()
    record(n, "SG", "SGD+USD", "consolidated", ["two accounts in one PDF", "two currencies"], a + b,
           {"000-00004-1": "5000.00", "000-00004-2": "1200.00"},
           {"000-00004-1": str(la["balance"]), "000-00004-2": str(lb["balance"])})


def s05():
    n = "05-sg-credit-card"
    r = random.Random(5); shops = ["DEMO MART SINGAPORE SG", "EXAMPLE AIRWAYS SG", "SAMPLE CAFE SINGAPORE SG", "TEST CLOUD HOSTING US", "MOCK PHARMACY SINGAPORE SG"]
    rows = []
    for d0 in sorted(date(2026, 9, 3) + timedelta(r.randrange(28)) for _ in range(18)):
        s = r.choice(shops); amt = -D(r.randrange(400, 45000)) / 100; desc = [s]
        if s.endswith("US"):
            desc.append(f"USD {money((-amt / D('1.31')).quantize(D('0.01')))}")
        rows.append(dict(date=d0, desc=desc, amount=amt, balance=None, dx=155))
    rows.insert(6, dict(date=rows[5]["date"], desc=["PAYMENT RECEIVED - THANK YOU"], amount=D("900.00"), balance=None, dx=155))
    rows.insert(12, dict(date=rows[11]["date"], desc=["REFUND DEMO MART SINGAPORE SG"], amount=D("48.60"), balance=None, dx=155))
    prev = D("900.00"); close = prev - sum(x["amount"] for x in rows)
    d = Doc(n, "Orchid Example Bank", "Credit Card Statement")
    d.info(["Card member: TEST PERSON FOUR", "Card no: 0000-00XX-XXXX-0005", "Statement date: 01 Oct 2026"])
    head = [[(42, "Post date", False), (98, "Trans date", False), (155, "Description", False), (552, "Amount (SGD)", True)]]
    d.cells([(155, "PREVIOUS BALANCE", False), (552, money(prev), True)]); d.y -= 20
    def fm(x):
        p = x["date"] + timedelta(1)
        return [(42, f"{p.day:02d} {MON[p.month-1]}", False), (98, f"{x['date'].day:02d} {MON[x['date'].month-1]}", False),
                (552, money(abs(x["amount"])) + (" CR" if x["amount"] > 0 else ""), True)]
    table(d, rows, head, fm)
    d.cells([(155, "NEW BALANCE", False), (552, money(close), True)], bold=True); d.save()
    record(n, "SG", "SGD", "credit card", ["no running balance", "credits marked CR", "foreign amount on a second line", "post date and transaction date"],
           rows, str(prev), str(close), printed="none")


def s06():
    n, op = "06-my-trailing-signs", "6400.00"
    rows = make_rows(6, 34, date(2026, 6, 1), 30, op, MY_OUT, MY_IN)
    for x in rows: x["dx"] = 120
    d = Doc(n, "Bank Contoh Semenanjung", "Penyata Akaun / Statement of Account")
    d.info(["PELANGGAN UJIAN SATU", "No. akaun / Account no: 000000-000006", "Tarikh penyata / Statement date: 30/06/26", "Mata wang / Currency: MYR"])
    head = [[(42, "TARIKH", False), (120, "BUTIR URUSNIAGA", False), (440, "JUMLAH", True), (552, "BAKI", True)],
            [(42, "Entry date", False), (120, "Transaction description", False), (440, "Amount", True), (552, "Balance", True)]]
    fm = lambda x: [(42, x["date"].strftime("%d/%m/%y"), False), (440, money(abs(x["amount"])) + ("+" if x["amount"] > 0 else "-"), True), (552, money(x["balance"]), True)]
    d.cells([(120, "BEGINNING BALANCE / BAKI AWAL", False), (552, money(D(op)), True)]); d.y -= 20
    last = table(d, rows, head, fm); d.save()
    record(n, "MY", "MYR", "savings", ["one amount column with + or - after the number", "bilingual Malay/English headers"], rows, op, str(last["balance"]))


def s07():
    n, op = "07-my-overdrawn-dr", "850.00"
    rows = make_rows(77, 24, date(2026, 5, 1), 31, op, MY_OUT, MY_IN, p_in=0.4)
    bal = lambda b: money(abs(b)) + (" DR" if b < 0 else "")
    assert any(x["balance"] < 0 for x in rows) and any(x["balance"] > 0 for x in rows)
    d = Doc(n, "Selat Ujian Bank", "Penyata Akaun Semasa / Current Account Statement")
    d.info(["SAMPLE ENTERPRISE (TEST)", "Account no: 0000000007", "Statement date: 31 May 2026", "Currency: MYR"])
    head = [[(42, "TARIKH", False), (105, "URUS NIAGA", False), (375, "DEBIT", True), (460, "KREDIT", True), (552, "BAKI", True)],
            [(42, "DATE", False), (105, "TRANSACTION", False), (375, "DEBIT", True), (460, "CREDIT", True), (552, "BALANCE", True)]]
    d.cells([(105, "Balance From Last Statement", False), (552, bal(D(op)), True)]); d.y -= 20
    last = table(d, rows, head, lambda x: f3(x, lambda q: q.strftime("%d/%m"), bal)); d.save()
    record(n, "MY", "MYR", "current", ["overdrawn balances marked DR", "dates without a year", "bilingual headers"], rows, op, str(last["balance"]))


def s08():
    n, op = "08-my-daily-balance", "15300.20"
    rows = make_rows(8, 30, date(2026, 4, 1), 14, op, MY_OUT, MY_IN)
    for i, x in enumerate(rows):
        x["show_bal"] = i == len(rows) - 1 or rows[i + 1]["date"] != x["date"]
    d = Doc(n, "Selat Ujian Bank", "Statement of Account")
    d.info(["PELANGGAN UJIAN DUA", "Account no: 0000000008", "Statement period: 01 Apr 2026 - 14 Apr 2026", "Currency: MYR"])
    last = table(d, rows, three_col(), f3, brought3(op)); d.save()
    record(n, "MY", "MYR", "savings", ["balance printed only on the last row of each day"], rows, op, str(last["balance"]), printed="last row of each day")


def s09():
    n, op = "09-my-newest-first", "9870.10"
    rows = make_rows(9, 26, date(2026, 3, 1), 31, op, MY_OUT, MY_IN)
    d = Doc(n, "Bank Contoh Semenanjung", "Account Activity (newest first)")
    d.info(["CONTOH SDN BHD", "Account no: 000000-000009", "01 Mar 2026 to 31 Mar 2026", "Currency: MYR"])
    table(d, rows[::-1], three_col(), lambda r: f3(r, lambda x: x.strftime("%d %b %Y"))); d.save()
    record(n, "MY", "MYR", "current", ["newest transaction first, so balances run backwards"], rows[::-1], op, str(rows[-1]["balance"]))


def s10():
    """Same content type as #01, rendered to a slightly rotated grey image: no text layer."""
    from PIL import Image
    import io
    n, op = "10-sg-scanned", "2045.15"
    rows = make_rows(10, 14, date(2026, 2, 1), 28, op, SG_OUT, SG_IN)
    d = Doc(n, "Orchid Example Bank", "Everyday Savings - Statement of Account")
    d.info(["Account holder: TEST PERSON FIVE", "Account no: 000-00010-0", "Period: 01 Feb 2026 to 28 Feb 2026", "Currency: SGD"])
    last = table(d, rows, three_col(), f3, brought3(op)); d.save()
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-r", "200", "-gray", "-png", d.path, t + "/p"], check=True)
        pages = [Image.open(os.path.join(t, f)).rotate(0.6, fillcolor=245, resample=Image.BICUBIC).convert("L") for f in sorted(os.listdir(t))]
        pages[0].save(d.path, save_all=True, append_images=pages[1:], resolution=200, quality=70)
    record(n, "SG", "SGD", "savings", ["image only, no text layer", "slightly tilted scan"], rows, op, str(last["balance"]))


if __name__ == "__main__":
    os.makedirs(PDFS, exist_ok=True); os.makedirs(KEYS, exist_ok=True)
    for f in (s01, s02, s03, s04, s05, s06, s07, s08, s09, s10):
        f()
    json.dump(dict(name="sg-my-bank-statement-samples", version="1.0.0", amount_sign="money in is positive, money out is negative", statements=MANIFEST),
              open(os.path.join(HERE, "manifest.json"), "w"), indent=2)
    print(sum(m["transactions"] for m in MANIFEST), "transactions in", len(MANIFEST), "statements")
