#!/usr/bin/env python3
"""Screen check hook (Mario, 5 Dec 2026): a UI change is looked at on a phone, an iPad and a computer before it is released.
pre  (before any Hatchable deploy): refuse unless tools/screen-check.js has passed on all three sizes in the last 90 minutes
     (it writes /tmp/heru-screen-check.json). A deploy with no screen change says "NO UI: <reason>" in its description.
post (after a deploy): delete the stamp, so the next release needs a fresh check.
Fails open on any error. Run as: python3 -I screen-check.py pre|post"""
import json, os, re, sys, time
import os as _o, sys as _s
_s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
try:
    from _glog import glog
except Exception:
    def glog(*a, **k): pass
TOOL = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "screen-check.js")

mode = sys.argv[1] if len(sys.argv) > 1 else "pre"
STAMP = "/tmp/heru-screen-check.json"
try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(0)
name = str(data.get("tool_name") or "")
if not (name.startswith("mcp__") and name.endswith("__deploy")):
    sys.exit(0)
if mode == "post":
    try:
        os.remove(STAMP)
    except Exception:
        pass
    sys.exit(0)
ti = data.get("tool_input") or {}
desc = " | ".join(str(ti.get(k)) for k in ("description", "summary", "intent") if ti.get(k))
if re.search(r"\bNO UI\b", desc, re.I):
    glog("screen-check", "allow", "NO UI stated"); sys.exit(0)
ok = False
try:
    st = json.load(open(STAMP))
    ok = (time.time() * 1000 - float(st.get("at", 0))) < 90 * 60 * 1000 and {"phone", "ipad", "computer"} <= set(st.get("views", []))
except Exception:
    ok = False
glog("screen-check", "allow" if ok else "BLOCK")
if not ok:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason":
        "Mario's rule: check every screen change on a PHONE, an IPAD and a COMPUTER before release. No passing screen check in the last 90 minutes. "
        "Run: node " + TOOL + " --app <name> --url <screen url> --state <login state.json> [--click <nav selector>] [--override /new/file.js=<draft file>] "
        "then open the screenshots it saves and look at them. If this deploy changes no screen, put 'NO UI: <reason>' in the description."}}))
sys.exit(0)
