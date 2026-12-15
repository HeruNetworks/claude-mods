#!/usr/bin/env python3
"""PreToolUse on Write: shared files are create-only (Fable 'create-only writer', Mario "yes to all" 15 Dec 2026).
The Write tool replaces a whole file. Under /mnt/project-files (shared by every chat) that has overwritten other chats'
specs. Refused when the file already exists and this chat did not create it; Edit (small change) or a new file name is the way.
Does not cover shell redirects (> file). Fails open on any error. Refuses at most twice per chat."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from _glog import glog
    import _common as C
except Exception:
    sys.exit(0)
ROOTS = ("/mnt/project-files/", "/mnt/attach/project-files/")
SCRATCH = ("tmp/", "pass-log/", "slip-ups/")

def main():
    d = json.load(sys.stdin)
    if C.short(str(d.get("tool_name") or "")) != "Write" or str(d.get("tool_name")).startswith("mcp__"):
        return
    p = str((d.get("tool_input") or {}).get("file_path") or "")
    root = next((r for r in ROOTS if p.startswith(r)), None)
    if not root or not os.path.isfile(p):
        return
    if p[len(root):].startswith(SCRATCH):
        return
    L = C.load(d.get("transcript_path") or "")
    if any(n == "Write" and str(i.get("file_path") or "") == p for _, n, i in C.ok_calls(L, d.get("tool_use_id"))):
        glog("create-only", "allow", "own file"); return
    n = C.refusals("createonly", str(d.get("session_id") or "") + "t%d" % C.turn_id(L), add=True)
    base, ext = os.path.splitext(p)
    if n > 2:
        glog("create-only", "allow-after-2", p[-50:]); return
    glog("create-only", "BLOCK", p[-60:])
    C.deny("CREATE-ONLY: %s already exists in the shared folder and this chat did not create it, so Write would replace another chat's work. Use Edit for a small change, or write a new file such as %s-v2%s." % (p, base, ext))

try:
    main()
except Exception as e:
    print("create-only error (%s); allowed" % e, file=sys.stderr)
sys.exit(0)
