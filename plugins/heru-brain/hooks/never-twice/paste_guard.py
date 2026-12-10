#!/usr/bin/env python3
"""PreToolUse on message_thread / start_thread: stops the 'whole message pasted' repeat (4 slips).
Denies when auto_attach is not explicitly false, or the text carries no quoted Mario words in its first 300 chars.
Escape (nudges, system notes): put [no-quote: reason] in the text. Fails open on any error."""
import json, sys, re, os, datetime
def log(s):
    base = next((b for b in ("/mnt/attach/project-files","/mnt/project-files") if os.path.isdir(b)), None)
    try:
        os.makedirs(base + "/slip-ups", exist_ok=True)
        open(base + "/slip-ups/paste-guard.log","a").write(datetime.datetime.now(datetime.timezone.utc).strftime("%F %T ")+s+"\n")
    except Exception: pass
try:
    d = json.load(sys.stdin)
    t = str(d.get("tool_name") or "")
    if not t.endswith(("__message_thread", "__start_thread")): sys.exit(0)
    ti = d.get("tool_input") or {}
    text = str(ti.get("text") or ti.get("message") or ti.get("prompt") or "")
    probs = []
    if "auto_attach" in ti and ti.get("auto_attach") is not False:
        probs.append("auto_attach must be false (it pastes Mario's whole message)")
    if not re.search(r"\[no-quote:[^\]]{3,}\]", text) and not re.search(r"[\"“”][^\"“”]{8,}[\"“”]", text[:300]):
        probs.append("start with Mario's exact words in quotes (or add [no-quote: reason] for a plain nudge)")
    if not probs: log("ok " + t.split("__")[-1])
    if probs:
        log("REFUSED " + "; ".join(probs))
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
          "permissionDecisionReason": "Not sent (number one rule, repeated slip): " + "; ".join(probs) + ". Only the part that belongs to that thread."}}))
except Exception:
    pass
sys.exit(0)
