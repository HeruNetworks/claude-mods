#!/usr/bin/env python3
"""PreToolUse on set_thread_resolved (resolved=true) and any bulk close: blocks unless THIS turn already ran read_thread
(or read_messages_by_id) on that thread. Stops 'closed from list_threads state without reading the last message'.
If the call carries no thread_id (resolves its own thread) it needs no read. Escape: none. Fails open on any error.
Logs every decision to resolve-guard.log."""
import json, sys, os, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def log(s):
    base = next((b for b in ("/mnt/attach/project-files","/mnt/project-files") if os.path.isdir(b)), None)
    try:
        os.makedirs(base + "/slip-ups", exist_ok=True)
        open(base + "/slip-ups/resolve-guard.log","a").write(datetime.datetime.now(datetime.timezone.utc).strftime("%F %T ")+s+"\n")
    except Exception: pass
try:
    import _turn
    d=json.load(sys.stdin); n=str(d.get("tool_name",""))
    ti=d.get("tool_input") or {}
    if not n.endswith("set_thread_resolved") or ti.get("resolved") is False: sys.exit(0)
    tid=str(ti.get("thread_id") or "")
    if not tid: log("self-resolve allowed"); sys.exit(0)
    T=_turn.turn(_turn.load(d["transcript_path"]))
    read=set()
    for name,inp in _turn.calls(T):
        if name.endswith("read_thread") and inp.get("thread_id"): read.add(str(inp["thread_id"]))
        if name.endswith("read_messages_by_id"): read.update(str(x) for x in inp.get("message_ids",[]))
    if tid in read: log("ok "+tid); sys.exit(0)
    log("BLOCK "+tid)
    print(json.dumps({"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":
     "Not resolved (number one rule): read that chat's LAST message with read_thread in this same turn first. list_threads state is not proof it is finished; two chats were closed holding unreported findings. Read it, report anything unreported, then resolve."}}))
except SystemExit: raise
except Exception: pass
sys.exit(0)
