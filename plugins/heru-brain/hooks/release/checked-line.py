#!/usr/bin/env python3
"""Stop hook: the Checked-line rule as code (Mario, Habit 1: check at the source before you say it).
If the final reply of this turn states a money or status fact (a pound amount, paid / unpaid, sent / filed status, MISSING)
and carries no 'Checked:' line, no 'UNCHECKED' and no 'Not checked', block once and ask for the line.
Blocks at most once per turn (stop_hook_active). Fails open on any error. Only covers Claude Code chats in this repo:
ChatGPT and Claude app chats do not run it. Written 5 Dec 2026 after slip-up line 5 (Checked line must cover 'done' claims)."""
import json, re, sys
import os as _o, sys as _s
_s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
try:
    from _glog import glog
except Exception:
    def glog(*a, **k): pass

CLAIM = re.compile(
    r"(£\s?\d|\b(?:already paid|has been paid|have been paid|was paid|is paid|are paid|not paid|unpaid|marked paid"
    r"|has been sent|was sent|already sent|not sent|has been filed|was filed|is filed)\b)", re.I)
MISS = re.compile(r"\bMISSING\b")
OK = re.compile(r"\bChecked\s*:|\bUNCHECKED\b|\bNot checked\b", re.I)

try:
    d = json.load(sys.stdin)
    if d.get("stop_hook_active"):
        sys.exit(0)
    path = d.get("transcript_path")
    if not path:
        sys.exit(0)
    texts = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                ev = json.loads(line)
            except Exception:
                continue
            msg = ev.get("message") if isinstance(ev, dict) else None
            if not isinstance(msg, dict):
                continue
            c = msg.get("content")
            if msg.get("role") == "user" and not ev.get("isMeta") and not ev.get("isSidechain"):
                real = isinstance(c, str) or (isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "text" for b in c))
                if real:
                    texts = []
            elif msg.get("role") == "assistant" and isinstance(c, list):
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "text":
                        texts.append(str(b.get("text") or ""))
                    elif isinstance(b, dict) and b.get("type") == "tool_use" and str(b.get("name") or "").endswith(("__post_message", "__post_widget")):
                        inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                        texts.append(str(inp.get("text") or json.dumps(inp, ensure_ascii=False)))  # P2: what Mario sees
    reply = "\n".join(texts)
    if len(reply) < 60 or OK.search(reply):
        sys.exit(0)
    m = MISS.search(reply)
    for x in ([] if m else CLAIM.finditer(reply)):
        # "sent" / "filed" only count next to a business thing, so "the request was sent" in a build note passes
        if re.search(r"sent|filed", x.group(0), re.I) and not re.search(r"\b(e-?mails?|invoices?|messages?|drafts?|reminders?|returns?|VAT|CIS|payments?|timesheets?|statements?|remittances?)\b", reply[max(0, x.start() - 70):x.end() + 40], re.I):
            continue
        m = x
        break
    if not m:
        sys.exit(0)
    glog("checked-line", "BLOCK", m.group(0))
    print(json.dumps({"decision": "block", "reason":
        "Your reply says “" + m.group(0).strip() + "” but has no Checked line. Mario's rule (Habit 1): open the real record "
        "(the invoice, the bank line in Starling, ShiftLog, the sent email, the live app) and end the reply with "
        "'Checked: <source opened today> showed <what>'. If you cannot check it, write UNCHECKED and do not state it as fact."}))
    sys.exit(0)
except Exception as e:
    print("checked-line hook error (" + str(e) + "); allowed", file=sys.stderr)
    sys.exit(0)
