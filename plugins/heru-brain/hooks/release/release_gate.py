#!/usr/bin/env python3
"""PreToolUse on Hatchable deploy: the release gate (Fable P-release, Mario "yes to all" 15 Dec 2026). Plain code.
Refuses a deploy unless BOTH:
 1. the description names a second reviewer: "Reviewed by: <name>" (not me / self / none / tbc).
    A rollback ("rollback" in capitals or not, in the description) is let through.
 2. if public files were written since the last deploy, public/sw.js was written (or patched) too
    (a changed version is what makes an installed app take the new files: Cable Log v1507-1509 slip, 13 Dec).
    Escape: "SW: unchanged <reason of 10+ characters>" in the description.
It proves a reviewer is NAMED and the service-worker file was TOUCHED, not that the review was good or the number really
differs. Fails open on any error. Refuses at most twice per chat (then allows and logs allow-after-2)."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from _glog import glog
    import _common as C
except Exception:
    sys.exit(0)

WRITE = re.compile(r"__(write_file|write_files|patch_file|upload_file|import_file_from_url)$")
BAD_PREFIX = ("none", "no one", "nobody", "n/a", "tbc", "tba", "same", "this ", "self", "myself", "me", "i", "pending", "the same", "not ")
BAD_NAMES = {"me", "myself", "self", "none", "no one", "nobody", "n/a", "na", "tbc", "tba", "same chat", "this chat", "the same chat", "pending"}
REV = re.compile(r"(?:second\s+reviewer|reviewed\s+by|reviewer)\s*[:\-=]\s*([A-Za-z][A-Za-z0-9 ._'\-]{1,40})", re.I)

def reviewer(desc):
    for m in REV.finditer(desc):
        name = re.split(r"[,;|(]|\s-\s|\.\s|$", m.group(1).strip())[0].strip().lower()
        if len(name) >= 3 and name not in BAD_NAMES and not any(name == b.strip() or name.startswith(b if b.endswith(" ") else b + " ") for b in BAD_PREFIX):
            return name
    return ""

def paths_and_text(inp):
    """Paths in a write call's input (path / file / files[].path) and its raw text."""
    raw = json.dumps(inp)
    return re.findall(r'"(?:path|file|name|filename)"\s*:\s*"([^"]+)"', raw), raw

def main():
    d = json.load(sys.stdin)
    tool = str(d.get("tool_name") or "")
    if not (tool.startswith("mcp__") and tool.endswith("__deploy")):
        return
    ti = d.get("tool_input") or {}
    desc = " | ".join(str(ti.get(k) or "") for k in ("summary", "intent", "description"))
    sid = str(d.get("session_id") or "")
    if re.search(r"\bROLLBACK\b", desc, re.I):
        glog("release-gate", "allow", "rollback"); return
    problems = []
    if not reviewer(desc):
        problems.append("No named second reviewer. Put 'Reviewed by: <name of the other chat or person who checked it>' in the description (not yourself, not 'none').")
    L = C.load(d.get("transcript_path") or "")
    ran = C.ok_calls(L, d.get("tool_use_id"))
    last = max([i for i, n, _ in ran if n == tool] or [-1])
    public_changed, sw_touched = [], False
    for i, n, inp in ran:
        if i <= last or not WRITE.search(n):
            continue
        paths, raw = paths_and_text(inp)
        for p in paths:
            q = p.lstrip("/")
            if re.search(r"(^|/)sw\.js$", q):
                sw_touched = True  # any write or patch of sw.js counts; the number itself cannot be compared here
            elif q.startswith("public/"):
                public_changed.append(q)
    if public_changed and not sw_touched and not re.search(r"SW:\s*unchanged\s+\S.{9,}", desc, re.I):
        problems.append("Public files changed (%s) but public/sw.js was not written since the last deploy, so an installed app keeps the old copy. Bump the version in sw.js and write it, or put 'SW: unchanged <reason>' in the description. (Say 'ROLLBACK' to roll back.)" % ", ".join(sorted(set(public_changed))[:3]))
    if not problems:
        glog("release-gate", "allow", "reviewer %s" % reviewer(desc)); return
    n = C.refusals("release", sid + "t%d" % C.turn_id(L), add=True)
    if n > 2:
        glog("release-gate", "allow-after-2", problems[0]); return
    glog("release-gate", "BLOCK", problems[0])
    C.deny("RELEASE GATE: " + " ".join(problems))

try:
    main()
except Exception as e:
    print("release gate error (%s); allowed" % e, file=sys.stderr)
sys.exit(0)
