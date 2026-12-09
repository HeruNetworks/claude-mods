---
name: "heru-statement-import"
description: "Use when Mario sends a Capital on Tap or Starling statement to be parsed, checked and loaded into the Heru Accounts dashboard, or asks to update the card or bank data."
---

# Importing Heru statements

Statements arrive as PDFs in Drive under `Bank Statements`, already renamed `YYYY-MM <provider> - <period>.pdf`, as Starling transaction exports (CSV or PDF named `feed_export_*`) uploaded to the chat or saved to Downloads, and Capital on Tap statements saved to Drive `00 Inbox` by the Invoices to 00 Inbox flow. The output is transaction documents in the Heru Accounts dashboard.

**Dashboard:** https://claude.ai/artifact/WuTFfgeHkEtw5JC3xPL4Tg (collection `txns`, balances in `accounts`)

## Check the file before anything else
Read the `accounts` document for that account first: its `balance` and `asOf` are where the loaded data stops. Then read the file's date range and opening balance. If the file ends on or before `asOf`, it is an old export: say so straight away, name the dates it covers and the dates you need, and load nothing. Mario has sent the wrong file more than once; catching it in the first reply saves a round trip. If his Downloads folder is connected, look there for the newest `feed_export_*` and check its dates before asking him.

## Rules that are easy to get wrong

**Capital on Tap sign convention.** A NEGATIVE balance means money Mario has pre-loaded onto the card; POSITIVE means money owed. He tops the card up rather than running a debt. Spending pushes the balance up, repayments push it down. In the dashboard a credit-line account takes a minus balance when in credit, and spending power is limit MINUS balance. Transaction amounts are negative for spending on both accounts.

**Card *4079 is the only card.** Shop receipts print it as "Visa 1976" (the PAN last four). Same card, two ways of writing it. Never treat them as different cards.

**Money leaving the bank is not automatically a cost.** Transfers to savings, card repayments, HMRC payments and anything to the director's loan are not expenses. The dashboard's `NOT_A_COST` list handles this, so keep categories matching the QuickBooks chart of accounts.

**Some card spend is personal** and the accountant sweeps it to the director's loan at year end. Flag those rather than treating them as business costs.

## Parsing a Starling export
CSV columns: Date (DD/MM/YYYY), Counter Party, Reference, Type, Amount (GBP), Balance (GBP), Spending Category. The PDF version (`pdftotext -layout`) lists DATE, TYPE, TRANSACTION (counterparty with the reference in brackets on the next line), CATEGORY, VALUE, BALANCE. Ids continue the sequence `st-YYYYMMDD-NNN`. desc is `Counterparty (Reference)`. Categories: REVENUE = Sales (put the invoice number from the reference in `invoice` and the project of that invoice in `project`); PROFESSIONAL_SERVICES to engineers = SubContractors; DIRECTORS_WAGES = Director's current account; TRANSFERS to Capital on Tap = Credit Card CapitalOnTap; savings pots = Capital On Tap Savings; HMRC = VAT Control or PAYE as named. Tag subcontractor payments to a project only from the reference (see the heru-project-costing skill).

## Parsing a Capital on Tap card statement

`pdftotext -layout`, then this regex per line. Columns: authorised date, cleared date, type, card, description, amount, balance.

```python
import re
t = re.match(
  r'^(\d{2}/\d{2}/\d{4}|-)\s+(\d{2}/\d{2}/\d{4})\s+([A-Za-z][A-Za-z ]{0,14}|-)'
  r'\s+(\*\d{4}|-)\s+(.+?)\s{2,}(-?[\d,]+\.\d{2}|-)\s+(-?[\d,]+\.\d{2})\s*$',
  line.strip())
```

Types seen: `Card`, `Cash` (ATM), `Interest`, `DD`, and `-` for repayments. **Keep the type column permissive** — restricting it to `Card|Interest` silently drops ATM withdrawals and direct debits, which breaks the balance chain.

Skip the `Opening Balance` and `Closing Balance` rows but keep their figures: they are the check.

## Always validate before loading

Two checks. Both are cheap and both have caught real errors.

1. **Row by row** — each row's balance minus the previous balance must equal its amount, to the penny. For Starling the first new row must chain from the `accounts` balance.
2. **Month to month** — each statement's closing balance must equal the next statement's opening balance, unbroken across the run.

If the statement's summary band disagrees with the line detail, trust the lines: refunds (negative `Card` rows, e.g. Screwfix returns) are netted off spending in the summary but are not repayments.

Do not load anything until both checks pass.

## Categorising

Match against the QuickBooks chart of accounts, first match wins:

- TfL, parking, Uber → `Travel and subsistence`
- Petrol stations, DVLA, Halfords, Bumper → `Motor expenses`
- Screwfix, Toolstation, hardware merchants → `Tools and equipment`
- IONOS, Intuit, Google, Apple, Adobe → `Subscriptions`
- Shurgard and other self-storage → `Rent`
- Accounting Wise, Capital Office → `Professional fees`
- HSQE, the JIB, CSCS → `Training`
- Food and supermarkets → `Travel and subsistence`

Mario lives in Canterbury and works on London sites, so London food is subsistence away from home and the accountant has accepted it.

Anything unmatched falls to `Sundry expenses`. Report how much landed there and ask before loading if it is a large share — Amazon and AliExpress are usually materials or tools, not sundry.

## Loading

Write one JSON file per transaction, then `ArtifactData` `batch` with `file_path` entries, 50 per call.

```json
{"account":"capitalontap","date":"YYYY-MM-DD","amount":-12.34,
 "desc":"","category":"","invoice":"","project":null,"note":""}
```

Amount is negative for money out. **Tell Mario the batch count before starting** — a full year is over twenty calls and he watches usage closely. Offer to load only what changes the picture if the rest is small routine spend.

## After loading

- Update the balance and `asOf` on the `accounts` document, with a note naming the export and its dates.
- Check whether any sales invoice now matches a receipt and mark it paid (`paidOn`, `paidNote`), and whether any supplier invoice matches a payment. Accounting Wise comes off the card monthly, so those bills look overdue until the card data is in.
- Tick the matching item on the dashboard's Claude list (collection `tasks`).
- Tell him what reconciled and what did not, with the new closing balance first.