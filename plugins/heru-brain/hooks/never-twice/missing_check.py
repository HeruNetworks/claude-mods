#!/usr/bin/env python3
"""Heru missing-claim check (Claude Code Stop hook).

If the final reply of a turn says something is missing / not received / not found,
this blocks it unless, in the SAME turn, Gmail, ShiftLog, Drive and the Brain were
each searched. It checks that searches RAN, not that they were any good.
Escape hatch (honest disclosure): a reply containing a line "NOT SEARCHED: <sources>" passes.
Fails open: any error in this script lets the reply through.
"""
import json, re, sys

CLAIM = re.compile(
    r"\bMISSING\b"
    r"|\b(?:is|are|was|were|still|currently)\s+missing\b"
    r"|\bnot\s+(?:been\s+)?(?:received|found|in\s+(?:the\s+)?(?:brain|gmail|drive|shiftlog))\b"
    r"|\b(?:haven'?t|hasn'?t|have\s+not|has\s+not|didn'?t|did\s+not)\s+(?:received|found|seen|had)\b"
    r"|\b(?:can'?t|cannot|couldn'?t|could\s+not|unable\s+to)\s+find\b"
    r"|\bno\s+(?:sign|trace|record)\s+of\b"
    r"|\bnothing\s+(?:in|on)\s+(?:the\s+)?(?:brain|gmail|drive|shiftlog)\b"
    r"|\bnever\s+(?:received|arrived)\b|\byet\s+to\s+(?:arrive|be\s+received)\b",
    re.I)
DISCLOSE = re.compile(r"NOT SEARCHED\s*:", re.I)
SKIP_WORDS = re.compile(r"propose|send|create|draft|delete|trash|update|write|apply|label|reply|forward|share|record|wrap|done|add_", re.I)

def sources_run(names):
    got = set()
    for n in names:
        l = n.lower()
        if SKIP_WORDS.search(l):
            continue
        if "gmail" in l and re.search(r"search|get_|list_", l): got.add("Gmail")
        if ("shiftlog" in l or "__sl_" in l) and "sl_" in l: got.add("ShiftLog")
        if "drive" in l and re.search(r"search|list_|read_|download|get_", l): got.add("Drive")
        if "brain_search" in l or "brain_get" in l or "brain_mail_check" in l: got.add("Brain")
    return got

def main():
    try:
        data = json.load(sys.stdin)
        if data.get("stop_hook_active"):
            return 0  # block once only
        path = data.get("transcript_path")
        rows = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
    except Exception:
        return 0  # fail open
    # last real user message = start of this turn
    start = 0
    for i, r in enumerate(rows):
        if r.get("type") == "user":
            c = (r.get("message") or {}).get("content")
            if isinstance(c, str) or (isinstance(c, list) and any(b.get("type") == "text" for b in c if isinstance(b, dict))):
                if not r.get("isMeta") and not r.get("isSidechain"):
                    start = i
    turn = rows[start + 1:]
    names, final = [], ""
    for r in turn:
        if r.get("type") != "assistant":
            continue
        c = (r.get("message") or {}).get("content") or []
        text = "".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
        for b in c:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                names.append(b.get("name", ""))
        if text.strip():
            final = text  # last assistant text = the final reply
    # also allow data["last_assistant_message"] if present
    final = data.get("last_assistant_message") or final
    if not final or not CLAIM.search(final) or DISCLOSE.search(final):
        return 0
    missing = [s for s in ("Gmail", "ShiftLog", "Drive", "Brain") if s not in sources_run(names)]
    if not missing:
        return 0
    reason = ("MISSING-CLAIM CHECK: your reply says something is missing / not received / not found, "
              "but this turn did not search: " + ", ".join(missing) + ". "
              "Search those now (Gmail search_threads, ShiftLog sl_* tools, Drive search_files, brain_search) "
              "and fix the reply. If a source truly cannot be searched, add a line 'NOT SEARCHED: <source> (<why>)' "
              "and say what was and was not checked.")
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0

if __name__ == "__main__":
    sys.exit(main())
