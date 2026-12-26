#!/usr/bin/env python3
"""Score a parser's output against the answer keys. Standard library only.

    python score.py path/to/your_output/

Your folder needs one CSV per statement, named like the answers (01-....csv),
with at least the columns: date (YYYY-MM-DD), amount (money out is negative).
An optional balance column is scored too. Row order does not matter.
"""
import csv, json, os, sys
from collections import Counter
from decimal import Decimal, InvalidOperation

HERE = os.path.dirname(os.path.abspath(__file__))


def num(s):
    try:
        return Decimal((s or "").replace(",", "").strip()).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [(r["date"].strip(), num(r["amount"]), num(r.get("balance"))) for r in csv.DictReader(f)]


def main(folder):
    statements = json.load(open(os.path.join(HERE, "manifest.json")))["statements"]
    total = found_all = 0
    print(f"{'statement':<30}{'found':>9}{'missed':>8}{'extra':>7}{'balance':>10}")
    for s in statements:
        truth = load(os.path.join(HERE, s["answer"]))
        total += len(truth)
        path = os.path.join(folder, s["id"] + ".csv")
        if not os.path.exists(path):
            print(f"{s['id']:<30}{'no file':>9}")
            continue
        got = load(path)
        t, g = Counter(r[:2] for r in truth), Counter(r[:2] for r in got)
        found = sum((t & g).values())
        found_all += found
        has_bal = any(r[2] is not None for r in got) and any(r[2] is not None for r in truth)
        bal = f"{sum((Counter(truth) & Counter(got)).values())}/{len(truth)}" if has_bal else "-"
        print(f"{s['id']:<30}{f'{found}/{len(truth)}':>9}{len(truth) - found:>8}{len(got) - found:>7}{bal:>10}")
    print(f"\nTransactions found: {found_all}/{total} ({100 * found_all / total:.1f}%)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
