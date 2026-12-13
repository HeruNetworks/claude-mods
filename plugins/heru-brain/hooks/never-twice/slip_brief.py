#!/usr/bin/env python3
"""Start-of-chat brief: slips from the last 48h plus the cluster fixes. Plain code. Prints nothing on any error."""
import re, sys, json, os, datetime
import os as _o, sys as _s
_s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
try:
    from _glog import glog
except Exception:
    def glog(*a, **k): pass
try:
    here = os.path.dirname(os.path.abspath(__file__))
    cl = json.load(open(os.path.join(here, "clusters.json")))
    txt = open(next(b for b in ("/mnt/attach/project-files","/mnt/project-files") if os.path.isdir(b)) + "/slip-ups-register.md", encoding="utf-8").read().splitlines()
    now = datetime.date.today(); days = {(now - datetime.timedelta(d)) for d in (0, 1, 2)}
    pats = []
    for d in days:
        pats += [d.isoformat(), d.strftime("%-d %b"), d.strftime("%d %b")]
    rec = [l[:220] for l in txt if any(re.search(r"(?<!\d)" + re.escape(p), l) for p in pats) and len(l) > 40]
    print("NUMBER ONE RULE (Mario 10 Dec): never make the same mistake twice. Slips in the last 48h:")
    for l in rec[-12:]: print(" -", l)
    print("Blocked by code now:", "; ".join(f"{k.split()[1]}: {v['enforce']}" for k, v in cl.items() if v.get("status") == "code-live"))
    glog("slip-brief", "shown", str(len(rec)) + " slips")
    print("If you say 'my mistake' or 'you're right': log it in the register, find the cause, build the fix, show Mario. Same reply.")
except Exception:
    pass
