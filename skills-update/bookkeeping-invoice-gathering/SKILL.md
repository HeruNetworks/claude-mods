---
name: "bookkeeping-invoice-gathering"
description: "Use when Mario does bookkeeping for Heru Networks: 00 Inbox, filing and naming documents, receipts, Amazon invoices, QuickBooks bank transactions, attaching and posting, and expense checks."
---

# Heru bookkeeping

Mario is a contractor, not an accountant: plain UK English, answer first, short. End with one simple list of what he must do. Never guess a figure, date, rate or rule; mark gaps MISSING. Say what to verify with Ben Warren (Accounting Wise).

**The rules live in the Brain.** Read before starting: facts-bookkeeping, facts-vat, facts-cis, the Settled bookkeeping decisions card, playbook-quickbooks and playbook-bookkeeping-filing.

**QuickBooks only through Heru Books (the qb_* tools).** Never the Intuit connector, never clicking through QuickBooks pages. Posting or matching is RED: show Mario, act only on his yes. Audits and compliance checks: use the hmrc-audit skill.

## HARD STOPS (these override speed, approvals and everything below)
On 19 Oct 2026 four bank lines were posted with no document, because Mario's "OK" was treated as the whole check. If a stop is hit, stop and tell Mario. Do not work around it.

1. **No document, no post.** Before posting any business line, the document must be on that line. A memo is not a document. Mario's approval is not a document. Can't find it: don't post, ask Mario. (Exceptions: the "no document can exist" list on facts-bookkeeping.)
2. **Prove every post.** After each post, read the transaction back: attachment, amount, payee, account, VAT code, memo. Log it then, one line at a time. A memo says "attached" only once the attachment has been seen.
3. **Batch only lines already carrying their attachment.**
4. **Source of truth before any flag.** Days, hours, site or rate: open ShiftLog. Duplicate or double payment: open the bank statement and the source documents. Miscoded: open the transaction itself. No flag from invoice text alone.
5. **Name it before you delete it.** Before any delete, undo or unmatch, say exactly which item (date, amount, payee, file name). Only with Mario's say-so. Mario clicks QuickBooks Delete himself. Drive files may be binned by Claude when he asks.
6. **Explain any choice Mario hasn't made** (category, VAT code, director's loan or not) before posting.
7. **Done means seen.** Never say "done", "fixed" or "attached" until re-read live.
8. **No heavy agents for moving files.** No subagents or base64 Drive uploads (19 Oct: about 428k tokens and a corrupted file). If the tools struggle after one try, ask Mario to drag the file in.
9. **Right browser first.** Confirm the connected Chrome before acting in it. Never describe a screen Mario can't see.
10. **End-of-session check, every session.** One table of every line posted or changed: date, account, amount, payee, account code, VAT, memo, attachment yes/no, matches bank yes/no. Any "no" goes at the top of the report.
11. **After any context summary**, re-read these hard stops before the next action.
12. **Drive first, before saying a document is missing.** Search the whole Heru Drive by supplier, amount and invoice number, including files filed since the last session. Drive first, Gmail second, ask Mario last. Never search the 08 Personal folder. (Mario, 24 Oct 2026)

## Intake
- **00 Inbox** (10L2E8cwDhbH5OQae9SMeDnAYsOi-dRcK): Mario's phone drops, plus the "Invoices to 00 Inbox" flow saving email PDFs. "Your inbox" means this folder. An empty inbox means the system is working, not that documents are missing.
- **Checking 00 Inbox:** list by newest and read unfamiliar PDFs. Never search by supplier name only: portal downloads have generic names (Capital Office = order_invoice-NNNN.pdf). Flag 0-byte files as failed uploads.
- **99 To check** (1oZ-Uj-vRTBenLfvFavh-roQLTSjpky09): parked items and some phone scans. Clear what can now be decided.
- **Already filed by other chats:** search Drive by supplier, amount and date modified. File descriptions are the hand-over between chats: read them, and always write one.
- **Camera receipts sent into chat:** log in project doc claude/camera-receipts-log.md.
- **Downloads on the Mac:** COPY (never move) into "All Invoices - Gathered YYYY-MM-DD" with _manifest.csv (SHA-256, duplicate flag).
- **Gmail attachments:** save to Drive, then file as below.
- **Deliveroo:** order emails go to the personal Gmail; each shows shop, address, total and order ID. Make a PDF copy of each email (titled as a copy) to attach. Deliveroo Plus has no order email.
- **AliExpress:** Mario downloads the invoices; one charge can cover several orders (merge the PDFs). Use the "Amount (In GBP)" column.
- **IONOS:** Mario downloads from my.ionos.co.uk into 00 Inbox. The bank shows IONOS as "Gloucester Cars".
- **Amazon:** never emailed; download from Amazon orders, keep invoices and credit notes, dedupe by SHA-256. **TfL:** no document exists.

## Naming and filing
Every document touched is renamed, described and filed. Move and rename only; never delete. Not inside ECMWF folders. Never the 08 Personal folder.

- Receipt or bill: `YYYY-MM-DD Supplier GBPtotal - what (ref).pdf`
- Refund or credit note: `YYYY-MM-DD Supplier REFUND GBPtotal - what (ref).pdf`
- Heru sales invoice: `INV-YYYY-NNNN - Customer - YYYY-MM-DD - £total.pdf`
- Subcontractor invoice: `YYYY-MM-DD Name INVno GBPtotal - site, dates.pdf`
- Timesheet: `Timesheet DD-DD Mon YYYY - Name - hours.pdf` (name MISSING if not shown)
- Statement: `YYYY-MM Account statement DD Mon - DD Mon.pdf`
- Extra copies: `DUPLICATE COPY - <name>` (compare content first; leave for Mario to delete)

Description on every file: what it is, source, date filed, status.

| Document | Folder |
|---|---|
| Bill to pay (supplier, subcontractor, STK self-bill) | 02 Money/Bills in/To pay (1dksyiBgJRxw6Sf077g0_2dXaiOvpJfhU); to Paid (1gSS1-DumoBnM7O2Y8IosWQfoVPzIltA2) once paid |
| Receipt, paid supplier invoice | 02 Money/Receipts (1fna9F5Osv16liSYEcbwApZLwRflnN-7M), supplier subfolder (Amazon, Meals and site food 1TAIKgxTBQacqpldaic5JN3A-Ra4dTS-o, IONOS invoices 1FiDEZvmwNYxP_IAEzpLId2u4PrW6f9ie, ...) |
| Heru sales invoice | Sales invoices out, one flat list; Superseded folder for old copies |
| Statements | 02 Money, statements area (Capital on Tap statements 1GANMHiMEXT6iYaecdPvHjYrKML2KSbfx) |
| Company and compliance | 01 Company/Compliance and policies (1Gt-qi309q2Vkub9ati1fX_ntbez9QZrh) |
| ZS Cabling admin | 05 ZS Cabling (1XgNMr9HxPqgszJbDjReIlVEyH612syv6), not Heru's books |
| Timesheets | Job or ZS folder; check against ShiftLog |
| Unclear | 99 To check, with what is unclear in the description |

## Order of work
1. Read the Brain cards above. 2. Intake. 3. File and name. 4. Read pending bank lines with Heru Books. 5. Match each line to its document (three things: invoice number, amount and date; never amount alone). 6. Give Mario one table (bank date, account, amount, payee, category, VAT, document); propose through Heru Books only what he approves. 7. End-of-session check (hard stop 10), then report.
