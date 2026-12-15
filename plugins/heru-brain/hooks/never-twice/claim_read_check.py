#!/usr/bin/env python3
"""Stop hook: a reply that says a chat is finished/done/idle/closed/nothing left (with a chat link) must follow a read_thread
in the same turn; 'blocked/working/waiting' claims need list_threads or read_thread. Blocks once. Fails open."""
import json, sys, re, os
import os as _o, sys as _s
_s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
try:
    from _glog import glog
except Exception:
    def glog(*a, **k): pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import _turn
    d=json.load(sys.stdin)
    if d.get("stop_hook_active"): sys.exit(0)
    T=_turn.turn(_turn.load(d["transcript_path"]))
    names=[n for n,_ in _turn.calls(T)]
    msgs=[]
    for n,i in _turn.calls(T):
        if n.endswith(("post_message","post_widget")): msgs.append(json.dumps(i))
    txt=" ".join(msgs)+" "+str(d.get("last_assistant_message") or "")
    if not re.search(r"\]\(#cmsg_|cmsg_01[A-Za-z0-9]{10,}", txt): sys.exit(0)
    fin=re.search(r"\b(finished|is done|are done|all done|idle|closed|resolved|nothing left|completed)\b",txt,re.I)
    sta=re.search(r"\b(blocked|working|waiting on)\b",txt,re.I)
    r=any(n.endswith(("read_thread","read_messages_by_id")) for n in names)
    l=r or any(n.endswith("list_threads") for n in names)
    if (fin and not r) or (sta and not l):
        glog("claim-read","BLOCK")
        print(json.dumps({"decision":"block","reason":"NUMBER ONE RULE: your reply states the state of a chat ("+("finished/idle/closed" if fin and not r else "blocked/working")+") but this turn never read it. Run read_thread (last message) for each chat you name, or list_threads for blocked/working, then restate. Do not report chat state from memory or notes."}))
    else: glog("claim-read","allow")
except SystemExit: raise
except Exception: pass
sys.exit(0)
