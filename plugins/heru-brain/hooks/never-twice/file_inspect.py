#!/usr/bin/env python3
"""Heru file-inspect check (Claude Code Stop hook), 17 Dec 2026.
Lesson (Mario, 17 Dec): the better model found the answer by looking at what the file REALLY was (vector lines, not a scan).
1) A reply that calls a drawing / PDF / image / plan job done must follow a real inspection of the file in the same turn
   and carry a line "File type: <vector or scan, real lines, layers, text>".
2) After two failed attempts on the same job, a third attempt needs brain_ask_fable to have run, or a line "NOT ESCALATED: <reason>".
Checks that the inspection RAN, not that it was good. Fails open on any error. Escape: "NOT INSPECTED: <why>".
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from _glog import glog as _glog
    import _common as C
except Exception:
    sys.exit(0)

def glog(guard, decision, note=""):
    """Writes the shared guards.log AND its own file: guards run in parallel and append to a network mount, so a line in the
    shared log can be lost when another guard writes at the same moment (0.4.5 retest showed a refusal with no line)."""
    _glog(guard, decision, note)
    try:
        import datetime
        base = next((b for b in ("/mnt/attach/project-files", "/mnt/project-files") if os.path.isdir(b + "/slip-ups")), None)
        path = os.environ.get("HERU_GUARD_LOG")
        path = (path + ".file-inspect") if path else (base + "/slip-ups/file-inspect.log" if base else None)
        if path:
            with open(path, "a") as f:
                f.write(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S ") + decision + " " + str(note)[:80].replace("\n", " ") + "\n")
    except Exception:
        pass
OFF = "/mnt/project-files/hooks/file-inspect/OFF"   # rollback switch: create this file and the guard does nothing

JOB = re.compile(r"\.(pdf|png|jpe?g|svg|dwg|dxf|tiff?)\b|\b(drawing|floor ?plan|master plan|route picture|plan image|scan(?:ned)?)\b", re.I)
DONE = re.compile(r"\b(done|finished|complete[d]?|ready|built|extracted|traced|drawn|published|live|fixed)\b", re.I)
INSPECT_CMD = re.compile(r"\b(pdfimages|pdftotext|pdffonts|pdfinfo|mutool|qpdf|identify|exiftool|pdfplumber|pymupdf|fitz|get_drawings|get_images|file\s+\S+\.(?:pdf|png|jpe?g))\b", re.I)
FILETYPE_LINE = re.compile(r"^\s*File type\s*:\s*\S.{10,}", re.I | re.M)
NOT_INSPECTED = re.compile(r"NOT INSPECTED\s*:\s*\S", re.I)
NOT_ESCALATED = re.compile(r"NOT ESCALATED\s*:\s*\S.{10,}", re.I)
FAIL = re.compile(r"\b(failed|did not work|didn'?t work|wrong|redo|try again|still blank|still wrong|not what mario|garbled|empty result)\b", re.I)

def turn_rows(rows):
    start = 0
    for i, r in enumerate(rows):
        if r.get("type") == "user":
            c = (r.get("message") or {}).get("content")
            if (isinstance(c, str) or (isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "text" for b in c))) \
               and not r.get("isMeta") and not r.get("isSidechain"):
                start = i
    return rows[start + 1:]

def main():
    if os.path.exists(OFF):
        glog("file-inspect", "skip", "OFF file")
        return 0
    mode = sys.argv[1] if len(sys.argv) > 1 else "stop"
    try:
        data = json.load(sys.stdin)
        rows = [json.loads(x) for x in open(data.get("transcript_path"), encoding="utf-8") if x.strip()]
    except Exception:
        return 0
    try:
        turn = turn_rows(rows)
        tools, cmds, final, texts, posted = [], [], "", [], []
        for r in turn:
            if r.get("type") != "assistant":
                continue
            c = (r.get("message") or {}).get("content") or []
            t = "".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
            if t.strip():
                final = t; texts.append(t)
            for b in c:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    tools.append(b.get("name", ""))
                    if str(b.get("name", "")).endswith(("post_message", "post_widget")) and isinstance((b.get("input") or {}).get("text"), str):
                        posted.append(b["input"]["text"])
                    if not str(b.get("name", "")).startswith("mcp__hearthbot__"):   # words in a post are not an inspection
                        cmds.append(json.dumps(b.get("input") or {})[:4000])
        final = data.get("last_assistant_message") or final
        if mode == "pre":
            final = str((data.get("tool_input") or {}).get("text") or "")
        elif posted:
            final = posted[-1] + "\n" + final   # thread chats talk to Mario through post_message, not plain text
            texts.extend(posted)
        if not final:
            glog("file-inspect", "skip", mode + " no text")
            return 0
        reasons = []
        # 1) done claim about a drawing job needs an inspection and a File type line
        if JOB.search(final) and DONE.search(final) and not NOT_INSPECTED.search(final):
            ran = any(INSPECT_CMD.search(c) for c in cmds)
            if not ran or not FILETYPE_LINE.search(final):
                reasons.append("FILE-INSPECT CHECK: your reply calls a drawing/PDF/image job done, but "
                    + ("no file inspection ran this turn (pdfimages, pdftotext, mutool, identify, exiftool, or a python look at vectors vs scan). " if not ran else "")
                    + ("The reply has no line 'File type: <vector or scan, real lines, layers, text>'. " if not FILETYPE_LINE.search(final) else "")
                    + "Inspect what the source really is first and state it. If you truly cannot, add 'NOT INSPECTED: <why>'.")
        # 2) third attempt after two failures needs Fable
        fails = sum(1 for t in texts[:-1] if FAIL.search(t))
        if fails >= 2 and JOB.search(" ".join(texts)) and not any("brain_ask_fable" in n for n in tools) and not NOT_ESCALATED.search(final):
            reasons.append("ESCALATE CHECK: this turn shows two failed attempts on a drawing/file job. Stop trying a third time: "
                "call brain_ask_fable with what the file really is and what failed, or add 'NOT ESCALATED: <reason, 10+ chars>'.")
        if not reasons:
            job = bool(JOB.search(final) and DONE.search(final))
            glog("file-inspect", "allow", mode + (" job-claim with inspection/escape" if job else " no drawing-job claim"))
        if reasons:
            sid = str(data.get("session_id") or "")
            if C.refusals("fileinspect", sid + "t%d" % C.turn_id(rows), add=True) > 2:
                glog("file-inspect", "allow-after-2", mode)
                return 0
            glog("file-inspect", "BLOCK", ("pre " if mode == "pre" else "stop ") + ("inspect" if reasons[0].startswith("FILE-INSPECT") else "escalate"))
            if mode == "pre":
                C.deny(" ".join(reasons))
            else:
                print(json.dumps({"decision": "block", "reason": " ".join(reasons)}))
    except Exception:
        return 0
    return 0

if __name__ == "__main__":
    sys.exit(main())
