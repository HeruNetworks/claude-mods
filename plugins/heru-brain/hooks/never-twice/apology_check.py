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
            try: lines.append(json.loads(l))
            except Exception: pass
    if not msg:
        for o in reversed(lines):
            if o.get("type") == "assistant":
                c = o.get("message", {}).get("content", [])
                msg = " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"); break
    # P2: also read what was POSTED to Mario this turn (post_message / post_widget), not only typed text
    start0 = 0
    for i, o in enumerate(lines):
        if o.get("type") == "user":
            c = o.get("message", {}).get("content")
            txt = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text") if isinstance(c, list) else ""
            if txt and not (isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c)):
                start0 = i
    posted = []
    for o in lines[start0:]:
        if o.get("type") == "assistant":
            for b in o.get("message", {}).get("content", []) or []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and str(b.get("name", "")).endswith(("__post_message", "__post_widget")):
                    inp = b.get("input") or {}
                    posted.append(str(inp.get("text") or json.dumps(inp, ensure_ascii=False)))
    posted = "\n".join(posted)
    msg = re.sub(r"```.*?```", "", msg, flags=re.S)
    msg = re.sub(r"(?im)^\s*(>.*|subject:.*|greetings,?\s*$)", "", msg)
    msg = re.split(r"(?im)^\s*(?:subject:|greetings\b)", msg)[0]
    PAT = r"my mistake|i was wrong|i got (it|that) wrong|my error|my slip-?up"
    said = re.search(PAT, msg, re.I) or re.search(PAT, posted, re.I)
    if not said:
        sys.exit(0)
    # turn = after last real user message
    start = 0
    for i, o in enumerate(lines):
        if o.get("type") == "user":
            c = o.get("message", {}).get("content")
            txt = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text") if isinstance(c, list) else ""
            if txt and not txt.lstrip().startswith(("<system-reminder", "<task-notification", "Stop hook")) and not (isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c)):
                start = i
    logged = False  # a real write to the register this turn, or a brain_slip call
    for o in lines[start:]:
        if o.get("type") != "assistant": continue
        for b in o.get("message", {}).get("content", []) or []:
            if not (isinstance(b, dict) and b.get("type") == "tool_use"): continue
            n = str(b.get("name", "")); inp = json.dumps(b.get("input") or {})
            if n.endswith("__brain_slip"): logged = True
            if "slip-ups-register" in inp and (n in ("Edit", "Write") or (n == "Bash" and re.search(r">>|tee -a", inp))): logged = True
    if logged:
        glog("apology-check", "allow", "register written"); sys.exit(0)
    glog("apology-check", "BLOCK", said.group(0))
    print(json.dumps({"decision": "block", "reason": "NUMBER ONE RULE: you admitted a mistake. Before replying: (1) add one line to /mnt/project-files/slip-ups-register.md (what went wrong, cause, fix, status); (2) run python3 -I /mnt/project-files/slip-ups/slip_cluster.py to see if it is a repeat (or log it with brain_slip); (3) build or propose the code fix that stops it recurring (block, not a reminder); (4) tell Mario the mistake, the cause and the fix in the same reply."}))
except Exception:
    sys.exit(0)
