#!/usr/bin/env python3
"""Stop hook: the number one rule loop. If the final reply admits a mistake ("my mistake", "I was wrong", "I got that wrong", "my error", "my slip-up") and this turn did not append to slip-ups-register.md, block ONCE and say: log it,
find the cause, build or propose the fix that stops it recurring, show Mario. Fails open on any error. Blocks once per turn."""
import json, sys, re
import os as _o, sys as _s
_s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
try:
    from _glog import glog
except Exception:
    def glog(*a, **k): pass
try:
    d = json.load(sys.stdin)
    if d.get("stop_hook_active"): sys.exit(0)
    msg = d.get("last_assistant_message") or ""
    tp = d.get("transcript_path")
    lines = []
    if tp:
        for l in open(tp, encoding="utf-8"):
            try:
                row = json.loads(l)
                if isinstance(row, dict): lines.append(row)
            except Exception: pass
    if not msg:
        for o in reversed(lines):
            if o.get("type") == "assistant":
                c = o.get("message", {}).get("content", [])
                msg = " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"); break
    # one turn boundary for everything: the last real user row (a wake counts; hook notes and tool results do not)
    def synthetic(t):
        t = t.lstrip()
        return t.startswith(("<task-notification", "Stop hook")) or (t.startswith("<system-reminder") and "<wake" not in t)
    start = 0
    for i, o in enumerate(lines):
        if isinstance(o, dict) and o.get("type") == "user" and not o.get("isMeta") and not o.get("isSidechain"):
            c = o.get("message", {}).get("content")
            txt = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text") if isinstance(c, list) else ""
            if txt and not synthetic(txt) and not (isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c)):
                start = i
    turn = [o for o in lines[start:] if isinstance(o, dict) and o.get("type") == "assistant"]
    # P2: what was POSTED to Mario this turn (post_message text only; cards and drafted emails are not admissions)
    posted = []
    for o in turn:
        for b in o.get("message", {}).get("content", []) or []:
            if isinstance(b, dict) and b.get("type") == "tool_use" and str(b.get("name", "")).endswith("__post_message"):
                posted.append(str((b.get("input") or {}).get("text") or ""))
    posted = re.sub(r"```.*?```", "", "\n".join(posted), flags=re.S)
    posted = re.sub(r"(?im)^\s*>.*$", "", posted)
    msg = re.sub(r"```.*?```", "", msg, flags=re.S)
    msg = re.sub(r"(?im)^\s*(>.*|subject:.*|greetings,?\s*$)", "", msg)
    msg = re.split(r"(?im)^\s*(?:subject:|greetings\b)", msg)[0]
    PAT = r"my mistake|i was wrong|i got (it|that) wrong|my error|my slip-?up"
    said = re.search(PAT, msg, re.I) or re.search(PAT, posted, re.I)
    if not said:
        sys.exit(0)
    logged = False  # a real write to the register this turn, or a brain_slip call
    for o in turn:
        for b in o.get("message", {}).get("content", []) or []:
            if not (isinstance(b, dict) and b.get("type") == "tool_use"): continue
            n = str(b.get("name", "")); ti = b.get("input") or {}
            if n.endswith("__brain_slip"): logged = True
            if n in ("Edit", "Write") and "slip-ups-register" in str(ti.get("file_path", "")): logged = True
            cmd = str(ti.get("command", "")) if n == "Bash" else ""
            if re.search(r"(>>\s*\S*slip-ups-register|tee\s+(-a|--append)\s+\S*slip-ups-register)", cmd) or ("slip-ups-register" in cmd and re.search(r"open\([^)]*['\"]a['\"]|sed\s+-i", cmd)): logged = True
    if logged:
        glog("apology-check", "allow", "register written"); sys.exit(0)
    glog("apology-check", "BLOCK", said.group(0))
    print(json.dumps({"decision": "block", "reason": "NUMBER ONE RULE: you admitted a mistake. Before replying: (1) add one line to /mnt/project-files/slip-ups-register.md (what went wrong, cause, fix, status); (2) run python3 -I /mnt/project-files/slip-ups/slip_cluster.py to see if it is a repeat (or log it with brain_slip); (3) build or propose the code fix that stops it recurring (block, not a reminder); (4) tell Mario the mistake, the cause and the fix in the same reply."}))
except Exception:
    sys.exit(0)
