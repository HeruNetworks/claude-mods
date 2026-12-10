# Heru Assistant memory helper

Plain Python, no model, no installs. Gives the local assistant three things:
1. **Memory that survives restarts**: `memory/MEMORY.md` + `facts.jsonl`, written by code only. Each line has a date and source. Mario's corrections show first and are never rolled off. About 4 KB kept; older lines go to `memory/archive/`.
2. **Asks ledger**: `sync_ledger(path)` copies ASKS-LEDGER.md in; `open_asks()` returns open asks and warns if the copy is over 24 h old or missing.
3. **Offline Brain answers**: `ask_brain(question)` searches `brain-offline/*.json` and returns the top 3 card names, or `MISSING`. Never guesses.

`start_bundle()` gives the text to put in front of the local model at the start of each run.

Test: `python3 -I tests/test_assistant.py` (prints ALL OK).

## Put on the Mac (waits for Mario's yes)
1. Copy this folder's `assistant_memory.py` into `~/Documents/Heru Assistant/`.
2. In the front desk's start-up, call `start_bundle()`; after each run call `remember(...)`; when Mario corrects something call `remember(text, "Mario <date>", "correction")`.
3. Daily job: `python3 assistant_memory.py sync <path to ledger copy>`.
Undo: delete the copied file and the `memory/` folder; nothing else changes.
