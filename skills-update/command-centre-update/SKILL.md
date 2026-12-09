---
name: "command-centre-update"
description: "Use when Mario asks mid-chat to update the board, sync the board or do a board check on the Heru Command Centre. For \"wrap up\", \"wrap\" or \"close this chat\" use the wrap-up skill instead."
---

# Update the board (Heru Command Centre)

Live board: https://heru-command-centre.hatchable.site (Hatchable project proj_HbsEAjioBlJz). It is the only progress and to-do board. Be quick and quiet: one line to Mario at most.

Invoke this skill with NO arguments (arguments replace the $1, $2 placeholders below and break the SQL). Load tools in one call: ToolSearch "select:mcp__Hatchable__execute_sql". One statement per execute_sql call, parameters only, never `$` followed by a digit inside text.

Wrapping or closing a chat: use the wrap-up skill. Not this one.

## Board check (in this order)

**Golden rule: nothing is shown to Mario as open, and nothing is added to the board, until it has been checked at its source and found NOT done.** Mario hates being told about things that are already done, paid or agreed.

1. **Check every open item before listing it (no skipping).** `SELECT id, kind, text FROM items WHERE done = false AND (chat_id = $1 OR project = $2)`. For EACH one, look at its source: ShiftLog, app data, deployments and skill files, Gmail Sent, Drive, the sheet, Calendar, the Brain (Settled cards). Tick what is done: `UPDATE items SET done = true, done_at = now() WHERE id = $1`. A waiting item is ticked when the person has come back. Keep a one-line check note per item ("#824: skill file still has no Drive folder: open"). If a source cannot be reached from this chat, say "couldn't check: <why>"; never present it as plainly open.
2. **Check before adding.** For each new item from this chat: (a) already done at its source? (b) already on the board (`SELECT id, text, done FROM items WHERE text ILIKE $1` with a key word or two)? (c) already settled on a Brain card (brain_search)? If any is yes, don't add it. Only then add, in one statement:
```sql
INSERT INTO items (chat_id, project, kind, text, due_on, source, waiting_on, waiting_since)
SELECT $1, $2, e->>'kind', e->>'text', NULLIF(e->>'due_on','')::date, 'chat',
  COALESCE(e->>'waiting_on',''),
  CASE WHEN e->>'kind' = 'waiting' THEN COALESCE(NULLIF(e->>'waiting_since','')::date, (now() AT TIME ZONE 'Europe/London')::date) END
FROM jsonb_array_elements($3::jsonb) AS e
WHERE NOT EXISTS (SELECT 1 FROM items i WHERE i.chat_id = $1 AND i.text = e->>'text')
```
   $3 = [{"kind":"question|action|deadline|waiting","text":"...","due_on":"YYYY-MM-DD or empty","waiting_on":"who","waiting_since":"YYYY-MM-DD or empty"}]. Use **waiting** when the next move is someone else's, always with a who. Turning a to-do into a wait: `UPDATE items SET kind = 'waiting', waiting_on = $1, waiting_since = (now() AT TIME ZONE 'Europe/London')::date WHERE id = $2`. Text under 200 chars, exact figures and dates as stated, MISSING where unknown, FULL names ("Name (surname MISSING)" if not in the records). Set due_on whenever Mario gives a date.
3. **Pay items (ZS pay list):** set amount_gbp, payee, invoice_ref, pay_on (never bank details). Then `SELECT id, payee, invoice_ref, amount_gbp, paid_on FROM items WHERE paid_on IS NOT NULL AND paid_on > current_date - 14` and delete each paid item's Google Calendar payment reminder (search by payee and invoice ref); tell Mario which were removed. The app never pays and cannot touch Calendar.
4. **Report to Mario:** "Board updated: N ticked (already done), N added." Then up to 5 open items for his project, oldest first, ONLY ones that passed the step 1 check, each with its one-line check note.

## Board features to know
- 07:00 weekday email (api/jobs/nudge) goes out only when something is overdue or due today; its result is in meta key nudge_status. If Mario says it did not arrive, read nudge_status and view_logs for /api/jobs/nudge.
- The "Heru morning brief" scheduled task reads the view brief_top3 (overdue, due today, chases waiting 7+ days, due this week, questions).

## Rules
- Never delete rows. Never store passwords, bank or card details, NI numbers, UTRs, or personal salary or savings figures.
- Hatchable not connected: say "Command Centre not updated: Hatchable not connected here" and carry on.
