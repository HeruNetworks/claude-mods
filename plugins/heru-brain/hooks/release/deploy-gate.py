#!/usr/bin/env python3
"""PreToolUse on Hatchable deploy: refuse a deploy with no description (gate A, 5 Dec 2026).
Rule: every app release carries a one-line description (rule-every-app-release-carries-a-one-line-description).
The deploy tool sends `summary` (what was done) and `intent` (what was asked); list_deployments shows
neither, so the check reads what the call itself sends. Passes if summary or intent has at least MIN
characters. Fails open on any error (a broken hook must never stop a release). Gate B (two a day) is not built."""
import json, sys
import os as _o, sys as _s
_s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
try:
    from _glog import glog
except Exception:
    def glog(*a, **k): pass

MIN = 15

try:
    d = json.load(sys.stdin)
    tool = str(d.get("tool_name") or "")
    if not (tool.startswith("mcp__") and tool.endswith("__deploy")):
        sys.exit(0)
    ti = d.get("tool_input") or {}
    text = " ".join(str(ti.get(k) or "").strip() for k in ("summary", "intent", "description")).strip()
    if len(text) >= MIN:
        glog("deploy-gate", "allow"); sys.exit(0)
    glog("deploy-gate", "BLOCK", "no description")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
          "permissionDecisionReason": "Release not sent: no description. Mario's rule: every deploy carries a "
          "one-line description of what changed (and the board number if there is one), e.g. "
          "'v178 sign-out button fix, board #351'. Pass it in summary, then deploy again."}}))
    sys.exit(0)
except Exception as e:
    print(f"deploy gate error ({e}); allowed", file=sys.stderr)
    sys.exit(0)
