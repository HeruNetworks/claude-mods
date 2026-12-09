---
name: "heru-sales-invoices"
description: "Use when Mario asks to raise, check or send a Heru Networks sales invoice (e.g. ZS Cabling day-rate invoices) or to find weeks not yet invoiced."
---

# Raising and sending Heru sales invoices

Mario oversees every step. Nothing is created without his yes, and nothing is emailed until he types the word **send** for that exact invoice.

## Rule zero: check only where Mario says
- "Heru Accounts" means the Heru Accounts dashboard: https://claude.ai/artifact/WuTFfgeHkEtw5JC3xPL4Tg (ArtifactData, collection `invoices`). Not QuickBooks.
- Check only the place he names. If another source would help (QuickBooks, Site Attendance sheet, ShiftLog), ask first.

## 1. Find what needs invoicing
1. Read the `invoices` collection in Heru Accounts (query with out_dir, then read the recent files). Each doc has number, party, project, from, to, issued, due, net, vat, total, own, status, desc.
2. List the weeks covered for that customer/operative and say which weeks are missing.
3. Days Mario works for ZS on the retainer (from his sole-trader upfront payment, often west London, weekends) are NOT invoiced. Do not flag them as missing.

## 2. Draft the invoice (Heru Books connector)
1. Copy the latest invoice to the same customer in QuickBooks (qb_query on Invoice): item, VAT code, terms, message.
2. Number: next INV-YYYY-NNNN after the highest in QuickBooks. Several weeks: number them in date order.
3. Mario's own weekly ZS invoices: the whole week, Monday to Sunday, as one sum. Line: `MLD / Data Engineer - <site> - DD/MM/YYYY to DD/MM/YYYY`. No number of days and no day rate printed. One line per site. (Brain: rule-mario-s-weekly-zs-invoices-whole-week-mon-to-sun-no-days-shown.) Other customers: copy the line style of the last invoice to that customer.
4. ZS Cabling: customer Id 9, item 3 (Labour:Data Engineer), VAT code 6 (20%), Net 30, message "Thanks for your business." LON2 is not CIS. CIS work instead needs the reverse charge: check with Mario.
   Rates: follow playbook-where-rates-live (Brain). Check the last QuickBooks invoice to that customer before using any rate. Last known: ECMWF Reading £230/day; LON2 £275/day.
5. qb_propose_invoice, then show Mario a money table: net (days x rate), VAT, total, dated and due dates. Flag anything unsure as MISSING (customer, rate, days, CIS).
6. Only after his yes: qb_apply_change with his exact words.

## 3. Send the invoice
1. qb_propose_send_invoice with the QuickBooks Invoice Id. The preview shows To (invoice email, else the customer email, which is written onto the invoice), BCC (default mario@herunetworks.co.uk), totals and lines.
2. Show Mario the preview. Wait until he types **send** for that invoice. Choosing options is not approval.
3. qb_apply_change with his words (it refuses without the word send, if the invoice changed since the preview, or if it was already emailed).
4. Check the result: email_status must be EmailSent. If not, say so and check QuickBooks before saying it went.
5. Tell Mario in one line: invoice number, total, sent to whom, time.

## 4. After
1. Add or update the invoice in Heru Accounts (`invoices` collection, doc id = lower-case number, e.g. inv-2026-0062): dir out, party, project, from, to, issued, due, net, vat, total, own (Mario's own days), status unpaid, desc, rc false, cis null. Pin writes with if_version.
   For Mario's weekly ZS invoice, put him down in the Heru Accounts work calendar as working the whole week (all 7 days).
2. Add a Command Centre item if anything is waiting (payment, a missing detail).

## Lessons learned
- 31 Oct 2026: asked to check "Heru accounts"; checked QuickBooks and the attendance sheet instead. Check only the named place.
- 31 Oct 2026: invoices created through Heru Books have no email on them; the send step now fills the customer email in and shows it in the preview.
- 31 Oct 2026: INV-2026-0061 was in QuickBooks but missing from Heru Accounts. After creating any invoice, add it to the dashboard.