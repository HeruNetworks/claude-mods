#!/usr/bin/env python3
"""Heru missing-claim check (Claude Code Stop hook).

If the final reply of a turn says something is missing / not received / not found,
this blocks it unless, in the SAME turn, Gmail, ShiftLog, Drive and the Brain were
each searched. It checks that searches RAN, not that they were any good.
Escape hatch (honest disclosure): a reply containing a line "NOT SEARCHED: <sources>" passes.
Fails open: any error in this script lets the reply through.
"""
import json, re, sys
import os as _o, sys as _s
_s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
try:
    from _glog import glog
except Exception:
    def glog(*a, **k): pass
def posted_text(name, inp):
    """Text Mario actually sees: what a post_message / post_widget call sends."""
    if not str(name).endswith(("__post_message", "__post_widget")) or not isinstance(inp, dict):
        return ""
    t = inp.get("text")
    return t if isinstance(t, str) and t else json.dumps(inp, ensure_ascii=False)
CODEISH = re.compile(r"\.(?:js|ts|py|json|html|css|sh|md)\b|\b(?:404|function|import|module|selector|column|table|console|build|test|script|hook|variable|file path|endpoint|route)\b", re.I)
def claim_in(text):
    """A claim counts unless it is plainly about code (a file, a 404, a test). MISSING in capitals always counts."""
    if re.search(r"\bMISSING\b", text or ""):
        return "MISSING"
    for m in CLAIM.finditer(text or ""):
        if not CODEISH.search(text[max(0, m.start() - 80):m.end() + 80]):
            return m.group(0)
    return ""

CLAIM = re.compile(
    r"\b(?:is|are|was|were|still|currently)\s+missing\b"
    r"|\bnot\s+(?:been\s+)?(?:received|found|in\s+(?:the\s+)?(?:brain|gmail|drive|shiftlog))\b"
    r"|\b(?:haven'?t|hasn'?t|have\s+not|has\s+not|didn'?t|did\s+not)\s+(?:received|found|seen|had)\b"
    r"|\b(?:can'?t|cannot|couldn'?t|could\s+not|unable\s+to)\s+find\b"
    r"|\bno\s+(?:sign|trace|record)\s+of\b"
    r"|\bnothing\s+(?:in|on)\s+(?:the\s+)?(?:brain|gmail|drive|shiftlog)\b"
    r"|\bnever\s+(?:received|arrived)\b|\byet\s+to\s+(?:arrive|be\s+received)\b",
    re.I)
DISCLOSE = re.compile(r"NOT SEARCHED\s*:", re.I)
SKIP_WORDS = re.compile(r"propose|send|create|draft|delete|trash|update|write|apply|label|reply|forward|share|record|wrap|done|add_", re.I)

def sources_run(names):
    got = set()
    for n in names:
        l = n.lower()
        if SKIP_WORDS.search(l):
            continue
        if "gmail" in l and re.search(r"search|get_|list_", l): got.add("Gmail")
        if ("shiftlog" in l or "__sl_" in l) and "sl_" in l: got.add("ShiftLog")
        if "drive" in l and re.search(r"search|list_|read_|download|get_", l): got.add("Drive")
        if "brain_search" in l or "brain_get" in l or "brain_mail_check" in l: got.add("Brain")
    return got

def main():
    try:
        data = json.load(sys.stdin)
        if data.get("stop_hook_active"):
            return 0  # block once only
        path = data.get("transcript_path")
        rows = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
    except Exception:
        return 0  # fail open
    # last real user message = start of this turn
    start = 0
    for i, r in enumerate(rows):
        if isinstance(r, dict) and r.get("type") == "user":
            c = (r.get("message") or {}).get("content")
            if isinstance(c, str) or (isinstance(c, list) and any(b.get("type") == "text" for b in c if isinstance(b, dict))):
                if not r.get("isMeta") and not r.get("isSidechain"):
                    start = i
    turn = rows[start + 1:]
    names, final, posts = [], "", []
    for r in turn:
        if not isinstance(r, dict) or r.get("type") != "assistant":
            continue
        c = (r.get("message") or {}).get("content") or []
        text = "".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
        for b in c:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                names.append(b.get("name", ""))
                posts.append(posted_text(b.get("name", ""), b.get("input")))
        if text.strip():
            final = text  # last assistant text = the final reply
    # also allow data["last_assistant_message"] if present
    final = str(data.get("last_assistant_message") or final or "")
    final = "\n".join([x for x in posts if x] + [final or ""])  # what Mario sees, plus typed text
    hit = claim_in(final)
    if not hit or DISCLOSE.search(final):
        return 0
    missing = [s for s in ("Gmail", "ShiftLog", "Drive", "Brain") if s not in sources_run(names)]
    if not missing:
        glog("missing-check", "allow", "searched all four")
        return 0
    glog("missing-check", "BLOCK", hit)
    reason = ("MISSING-CLAIM CHECK: your reply says something is missing / not received / not found, "
              "but this turn did not search: " + ", ".join(missing) + ". "
              "Search those now (Gmail search_threads, ShiftLog sl_* tools, Drive search_files, brain_search) "
              "and fix the reply. If a source truly cannot be searched, add a line 'NOT SEARCHED: <source> (<why>)' "
              "and say what was and was not checked.")
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0

def pre():
    """PreToolUse on post_message / post_widget: the same check BEFORE Mario sees the post (the Stop version only fires after)."""
    import _common as C
    d = json.load(sys.stdin)
    text = posted_text(d.get("tool_name"), d.get("tool_input"))
    if not text:
        return
    hit = claim_in(text)
    if not hit or DISCLOSE.search(text):
        return
    L = C.load(d.get("transcript_path") or "")
    missing = [x for x in ("Gmail", "ShiftLog", "Drive", "Brain") if x not in sources_run([n for n, _ in C.calls(C.turn(L))])]
    if not missing:
        glog("missing-check", "allow", "pre: searched all four"); return
    if C.refusals("missingpre", str(d.get("session_id") or "") + "t%d" % C.turn_id(L), add=True) > 2:
        glog("missing-check", "allow-after-2", "pre " + hit); return
    glog("missing-check", "BLOCK", "pre " + hit)
    C.deny("MISSING-CLAIM CHECK: this post says something is missing / not found ('%s') but this turn did not search: %s. Search them (Gmail, ShiftLog, Drive, brain_search) and say what each returned, or add a line 'NOT SEARCHED: <source> (<why>)'." % (hit, ", ".join(missing)))

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "pre":
        try:
            pre()
        except Exception:
            pass
        sys.exit(0)
    try:
        code = main()
    except Exception:
        code = 0  # fail open
    sys.exit(code or 0)
