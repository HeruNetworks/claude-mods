---
name: "zs-reconciliation"
description: "Use when checking ZS Cabling operatives' days, hours, invoices, self-bills, payment proofs or client (TSSL) billing for Reading ECMWF, LON2 North Acton, Liverpool Street or any ZS site, including older Battersea and Heru recharge periods."
---

# ZS checks and reconciliation

Since 18 Oct 2026 ZS Cabling pays its own operatives. Heru's role is hands-off admin: check each operative's days and paperwork, approve in ShiftLog, make self-bills where the operative is self-billed, prepare ZS's client billing (TSSL) from the client's records, remind ZS to pay, and collect proof of payment. Heru no longer pays or recharges ZS engineers; the recharge steps below apply only to periods before 18 Oct 2026. ZS's work stays out of Heru's own books.

Attendance, operative entitlement, payment, client billing and client payment are separate things. Prove each one; never infer one from another.

## Before any table
1. Read the Brain cards (the Settled ZS cards and the Habit rules; brain_start returns them) and this project's memory files (ZS reconciliation rates, people files).
2. Open ShiftLog for the person: works-for company, site, rate, billing type (self-billed or own invoices), already_paid, past invoices and held days. ShiftLog is the source of truth for pay rates and who is where; check the brain for subs or part-payments before saying anyone is owed.
3. Billing type (self-billed or own invoices): take it from ShiftLog and the second Settled ZS card (self-billing section). If ShiftLog and the Brain disagree, ask Mario.
4. When a new invoice, attendance sheet or bank statement arrives, reconcile it against the existing record before recommending anything.

## Evidence order (per operative, per week)
1. The client's attendance record: innDex at Reading (ECMWF); the North Acton tallies or its own sign-in system for LON2; the LIS sign-in sheets at Liverpool Street; site gate (DataScope) records only as supporting evidence.
2. ShiftLog sign-ins (backup only, never the billing source at Reading).
3. Individual timesheets for missing sign-outs or disputed days.
4. Operative invoice or self-bill.
5. ZS bank proof (Pay_ / Transaction details_ files in 00 Inbox). Bank proofs override ShiftLog's paid status.
6. ZS's client invoice (TSSL nnn) and the ZS Master Reconcilliation Sheet week tab.
7. Final arithmetic re-check in code.

## Settled rules
The settled ZS rules live in the Brain, not here. Read them before any table:
- playbook-zs-week, and the rules it links (Reading pay window and leeway, induction day pay, Mario's weekly ZS invoice). Those rule cards say which older lines they replace.
- The two "Settled, never re-ask: ZS Cabling" cards.
- rule-payday-check-a-zs-operative-is-safe-to-pay-only-when-a-timesheet-matches-ev.

## Working method
- A day not fully on innDex is held from pay until ZS Cabling Ltd approves that day in writing. Held days stay listed until settled. Do not release a hold just because attendance was later supported.
- Every billed day with no innDex record or no sign-out goes on ONE gate-check list for Mario straight away, every person, every week.
- Express approval for one day does not carry to another day.
- A Master Reconcilliation Sheet week-tab edit must also be copied to the Attendance tab.
- Name self-bill suppliers correctly (company where the company issued it); never renumber issued documents; spaces, not underscores, in visible filenames.
- Sheets: read with the full CSV export, check a fixed anchor before giving a cell, name the person and date with every cell, clear cells rather than deleting rows.

## For each invoice
Supplier, invoice number, date, period, net, VAT, total; matching timesheet; expected = days or hours x agreed rate (only a rate Mario gave or that is in a document he supplied). Status: MATCHED, OVER-BILLED, UNDER-BILLED, NO TIMESHEET, NO INVOICE, DUPLICATE or QUERY, with the difference in pounds and the reason. Never mark ready to pay while anything is unresolved. Quote the source (file, page, line) for every figure. Each supplier's VAT and CIS status is VERIFY unless settled on a Brain card.

## Never
- Guess from memory, or assume same-value payments are the same invoice.
- Combine weeks or silently fix historical documents; keep superseded conclusions visible and show conflicts.
- Mark anything paid without a bank proof or Mario's confirmation.
- Treat no attendance record as proof of absence, "approved labour" on an invoice as client approval, a supplier's explanation as site confirmation, or an ECS card as attendance.
- Mix operative rates with client rates, or deduct a correction twice.
- Say something was sent or edited when it was only drafted.

## Pre-18 Oct 2026 periods (Heru paid and recharged)
Only invoices to ZS Cabling count; STK work is separate. Show Mario's own labour (MLN, MLD) separately from recharges. Recharges were 20% VAT, no CIS (testing work only). Flat Rate Scheme: the 12% applies to the VAT-inclusive gross. Where an invoice has no-VAT lines, separate VATable net from the subtotal.

## Wording and output
Use: supported, confirmed, provisional, unresolved, requires evidence. Short summary of what changed; the table (operative, period, days/hours claimed, evidenced, rate, due, paid, difference, status), settled items separate from pending; the gate-check list; then a numbered next-actions list. Payments to make go on the Command Centre ZS pay list with a calendar reminder. Emails about operatives go through subcontractor-email-routing.