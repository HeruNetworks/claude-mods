#!/usr/bin/env python3
"""PreToolUse on Hatchable write / deploy tools: no build without a posted plan (Fable P4, Mario "yes to all" 15 Dec 2026).
Rule it enforces (project instructions: PLAN FIRST): size (quick / medium / big), what changes, risks, said to Mario in the
chat BEFORE the first write. It looks for ONE earlier post (post_message, post_widget, request_decision, checklist) that
contains 'plan', 'size' with quick|medium|big, and 'risk'. Only chats that talk to Mario through hearthbot are checked.
Proves a plan was posted, not that it is good. Fails open on any error. Refuses at most twice per chat."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from _glog import glog
    import _common as C
except Exception:
    sys.exit(0)
GATED = re.compile(r"^mcp__(?!hearthbot__).*__(write_file|write_files|patch_file|upload_file|import_file_from_url|delete_file|deploy)$")
POSTS = re.compile(r"^mcp__hearthbot__(post_message|post_widget|request_decision|update_progress_checklist)$")

def is_plan(t):
    return bool(re.search(r"\bplan\b", t, re.I) and re.search(r"\bsize\b[^a-z]{0,12}(quick|medium|big|small|large)", t, re.I) and re.search(r"\brisks?\b", t, re.I))

def main():
    d = json.load(sys.stdin)
    tool = str(d.get("tool_name") or "")
    if not GATED.match(tool):
        return
    ti = d.get("tool_input") or {}
    if re.search(r"\brollback\b", " ".join(str(ti.get(k) or "") for k in ("summary", "intent", "description")), re.I):
        glog("brief-gate", "allow", "rollback"); return
    L = C.load(d.get("transcript_path") or "")
    allc = list(C.calls(L))
    if not any(n.startswith("mcp__hearthbot__") for n, _ in allc):
        return  # not a project chat: nothing to show a plan to
    for n, inp in allc:
        if POSTS.match(n) and is_plan(json.dumps(inp, ensure_ascii=False).replace("\\n", " ")):
            glog("brief-gate", "allow", "plan found"); return
    sid = str(d.get("session_id") or "")
    n = C.refusals("brief", sid + "t%d" % C.turn_id(L), add=True)
    if n > 2:
        glog("brief-gate", "allow-after-2", short_tool(tool)); return
    glog("brief-gate", "BLOCK", "no plan posted before " + C.short(tool))
    C.deny("BRIEF GATE: no plan posted in this chat yet. Mario's rule is plan first: post one message with 'Plan', 'Size: quick|medium|big', what changes and 'Risks', then build.")

def short_tool(t):
    return C.short(t)

try:
    main()
except Exception as e:
    print("brief gate error (%s); allowed" % e, file=sys.stderr)
sys.exit(0)
