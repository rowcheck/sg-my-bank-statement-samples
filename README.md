# Sample bank statements for Singapore and Malaysia, with answer keys

Ten made-up bank and credit card statement PDFs for testing parsers, importers and OCR. Each one comes with a CSV of the correct transactions, so you can check your results offline, without an account or an API key.

**Everything here is fictional.** The banks, people, account numbers and transactions are invented, amounts are random, and every page is marked as a sample. The layouts copy the *kinds* of formatting found on statements in the region. They are not copies of any real bank's design, and they are no use as proof of anything.

## What's in it

288 transactions across 10 statements.

| # | Statement | What makes it awkward |
|---|---|---|
| 01 | SG savings | No year on dates; PayNow/FAST descriptions run over 2–3 lines |
| 02 | SG current, 4 pages | Balance carried and brought forward at every page break, and no closing line |
| 03 | SG savings, Dec–Jan | No year on dates, and the period crosses 31 December |
| 04 | SG consolidated | Two accounts and two currencies in one PDF |
| 05 | SG credit card | No running balance; credits marked `CR`; foreign amount on a second line |
| 06 | MY savings | One amount column with `+` or `-` *after* the number; bilingual headers |
| 07 | MY current | Overdrawn balances marked `DR`; no year on dates |
| 08 | MY savings | Balance printed only on the last row of each day |
| 09 | MY current | Newest transaction first, so balances run backwards |
| 10 | SG savings, scanned | Slightly tilted image with no text layer |

## Use it

```
statements/   the PDFs
answers/      the correct rows: account, date, description, amount, balance
manifest.json opening and closing balances, currency and features per statement
score.py      compares your CSVs with the answers (Python standard library only)
generate.py   rebuilds everything, if you want to change a layout
```

Save your parser's output as one CSV per statement, using the same file names as `answers/`, with at least `date` (YYYY-MM-DD) and `amount` (money out is negative). Then run:

```
python score.py path/to/your_output/
```

It reports the transactions found, missed and added for each statement. On statement 05 the date is the transaction date, not the posting date.

## Limits

- The layouts are simpler than real statements: no adverts, summary boxes or rewards tables.
- Ten statements will show you which layouts break your parser. They can't tell you its accuracy on real ones.
- Amounts are random, so some are unrealistic (a four-figure interest credit, for example).

For more countries, see the [Bankstatemently Open Benchmark](https://github.com/bankstatemently/bank-statement-parsing-benchmark), which scores results through an API.

## Who made this

I'm Daniel. I built this set to test [RowCheck](https://getrowcheck.com), a converter for Singapore and Malaysia bank statements. It found bugs in my own parser the first time I used it. If there's a layout you'd like added, open an issue, and please don't attach a real statement.

## Licence

PDFs and answer keys: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Scripts: MIT.
