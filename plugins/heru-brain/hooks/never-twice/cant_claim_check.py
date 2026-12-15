#!/usr/bin/env python3
"""Heru CAN'T-CLAIM CHECK (prototype, 14 Dec 2026; not installed).

Slip it stops: telling Mario "I can't / not possible / it needs a sign-up / it's not there"
without having tried anything (Mario 14 Dec: "Isn't that you saying things to me without
checking the source of your comment").

Where it runs:
  PreToolUse on mcp__hearthbot__post_message, post_widget, request_decision, message_coordinator
    -> reads the text Mario will SEE, before it is posted, and denies the post.
  Stop (arg "stop")
    -> reads the typed final reply (Mac / terminal chats where Mario reads typed text).

A post with a can't-claim passes only if BOTH:
  1. this turn ran at least one real attempt (any tool other than talking/notes tools), and
  2. the post says what was tried and what came back ("Tried: opened the link, got 403"),
     naming something that was actually run this turn (Drive, Gmail, fetch, browser...).
Honest escape: a line "NOT TRIED: <why>" (e.g. "NOT TRIED: needs your passkey, only you can type it").
Claims inside "quotes", `code` or > quoted lines are ignored (quoting Mario or a past slip is fine).
Safety: fails open on any error; after 2 refusals in one turn it lets the post through and logs
"allow-after-2" so a thread can never be stuck unable to talk.
"""
import json, os, re, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
GUARD = "cant-claim"
DENY_MARK = "CAN'T-CLAIM CHECK"

def log(decision, note=""):
    try:
        path = os.environ.get("HERU_GUARD_LOG")
        if not path:
            base = next((b for b in ("/mnt/attach/project-files", "/mnt/project-files") if os.path.isdir(b + "/slip-ups")), None)
            if not base:
                return
            path = base + "/slip-ups/guards.log"
        with open(path, "a") as f:
            f.write(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S ") + GUARD + " " + decision
                    + (" " + str(note)[:90].replace("\n", " ") if note else "") + "\n")
    except Exception:
        pass

P = json.load(open(os.path.join(HERE, "patterns.json"), encoding="utf-8"))
I = re.I
CANT = [(n, re.compile(rx, I)) for n, rx in P["cant"]]
GATED = set(P["gated"])
THING, COND = re.compile(P["thing"], I), re.compile(P["conditional"], I)
EXEMPT, TIME_AFTER, QUOTE_LEAD = re.compile(P["exempt_around"], I), re.compile(P["time_after"], I), re.compile(P["quote_lead"], I)
SUBJECT = re.compile(P["subject_before"], I)
TRIED, EVIDENCE, NOT_TRIED = re.compile(P["tried"], I), re.compile(P["evidence"], I), re.compile(P["not_tried"])

# Tools that are talking, notes or rule look-ups: they are not an attempt at the thing.
NOT_ATTEMPT = re.compile(r"^mcp__hearthbot__|^ToolSearch$|^Task(Create|Update|List|Get|Stop)$|^TodoWrite$|^Skill$|^(Write|Edit|NotebookEdit)$"
                         r"|^mcp__memory__|brain_(start|route|brief|check|wrap|done|record|write|slip|intent)$", I)
# Words that, in the "tried" text, can name a tool that ran: actions and sources only, never the object
# (pdf, page, link), so "Tried Gmail: the PDF needs a sign-up" does not pass on a web fetch.
ALIAS = {
    "bash": "ran command curl wget terminal shell downloaded opened fetched pdftotext script",
    "read": "opened", "grep": "searched", "glob": "searched",
    "webfetch": "fetch fetched web opened downloaded",
    "websearch": "searched search web google",
    "agent": "fetch fetched web opened helper searched",
    "gmail": "gmail email mail inbox", "drive": "drive", "google_docs": "doc docs", "google_sheets": "sheet sheets",
    "shiftlog": "shiftlog", "starling": "starling bank", "heru_books": "quickbooks books",
    "heru_brain": "brain", "claude-in-chrome": "browser chrome clicked opened",
    "hatchable": "hatchable app live project deploy", "post_log": "post log chatgpt",
    "scripthaul": "youtube video transcript", "heru_sign": "heru sign document",
    "claude-artifacts": "artifact page", "monday": "monday",
}
STOPWORDS = {"mcp", "get", "list", "read", "search", "file", "files", "the", "and", "tool", "uk", "content", "download", "page", "link"}

def plain(t):
    t = str(t or "").replace("\u2019", "'").replace("\u2018", "'").replace("\u02bc", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub("[\u200b\u200c\u200d\u2060\ufeff\u00ad]", "", t)

def strip_quoted(t):
    """Drop code, > quote lines, and "quotes" that are plainly someone else's words (said/you/Mario... just before)."""
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"`[^`\n]*`", " ", t)
    t = re.sub(r'"[^"\n]{2,300}"', lambda m: " " if QUOTE_LEAD.search(t[max(0, m.start() - 60):m.start()]) else m.group(0).replace('"', " "), t)
    return "\n".join(l for l in t.split("\n") if not l.lstrip().startswith(">"))

def find_claims(text):
    """Return a list of (kind, words) can't-claims in what Mario will read."""
    t = strip_quoted(plain(text))
    out = []
    for name, rx in CANT:
        for m in rx.finditer(t):
            s, e = m.start(), m.end()
            if COND.search(t[max(0, s - 35):s]):
                continue  # "if it needs a sign-up I'll say so" is a plan, not a claim
            if EXEMPT.search(t[max(0, s - 60):e + 60]):
                continue  # RED items waiting on his yes; "impossible to miss"; "can't see any issues"
            if name in GATED and not THING.search(t[max(0, s - 60):e + 60]):
                continue  # about site work or people, not a tool or file
            if name in ("needs-signup", "behind-wall") and not SUBJECT.search(t[max(0, s - 40):s]):
                continue  # a person needing an account is not a claim about reaching a file
            if name in ("not-there", "needs-signup") and TIME_AFTER.search(t[e:e + 40]):
                continue  # "site access is not available until Monday"
            out.append((name, m.group(0)))
    return out

def tool_words(name):
    l = name.lower()
    words = set()
    for k, v in ALIAS.items():
        if k in l:
            words.update(v.split())
    for part in re.split(r"__|_|-", l):
        if len(part) >= 4 and part not in STOPWORDS:
            words.add(part)
    return words

def verdict(text, attempts, denials_so_far=0):
    """Pure check. attempts = tool names run this turn (already filtered). Returns (ok, reason, claims)."""
    claims = find_claims(text)
    if not claims:
        return True, "no claim", claims
    if NOT_TRIED.search(plain(text)):
        return True, "NOT TRIED disclosed", claims
    if denials_so_far >= 2:
        return True, "allow-after-2", claims
    said = ", ".join('"%s"' % w for _, w in claims[:3])
    if not attempts:
        return False, (DENY_MARK + ": this says %s but nothing was tried this turn. Try it now (open the link, fetch the file, "
                       "search the source), then say what you tried and what came back. If it truly can only be done by Mario "
                       "(passkey, payment, his own login), add a line 'NOT TRIED: <why>'." % said), claims
    body = strip_quoted(plain(text))
    if not TRIED.search(body) or not EVIDENCE.search(plain(text)):
        return False, (DENY_MARK + ": this says %s. Add what you tried and what it returned, e.g. 'Tried: opened the PDF link "
                       "with fetch, got 403 sign-in page.' Give the code or the exact words that came back. You ran: %s." % (said, ", ".join(sorted(set(attempts))[:6]))), claims
    words = set()
    for a in attempts:
        words |= tool_words(a)
    low = body.lower()
    if not any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in words):
        return False, (DENY_MARK + ": this says %s, but what it says was tried does not name anything run this turn "
                       "(you ran: %s). Name the real attempt and what came back." % (said, ", ".join(sorted(set(attempts))[:6]))), claims
    return True, "tried and named", claims

# ---- transcript ----
def load(path):
    rows = []
    for l in open(path, encoding="utf-8"):
        try: rows.append(json.loads(l))
        except Exception: pass
    return rows

def this_turn(rows):
    s = 0
    for i, o in enumerate(rows):
        if o.get("type") != "user" or o.get("isSidechain"):
            continue
        c = (o.get("message") or {}).get("content")
        if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            continue
        t = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if isinstance(b, dict)) if isinstance(c, list) else ""
        if t and not t.lstrip().startswith(("<system-reminder", "<task-notification", "Stop hook")):
            s = i
    return rows[s:]

def attempts_and_denials(turn):
    names, denials = [], 0
    for o in turn:
        c = (o.get("message") or {}).get("content")
        if not isinstance(c, list):
            continue
        for b in c:
            if not isinstance(b, dict):
                continue
            if o.get("type") == "assistant" and b.get("type") == "tool_use":
                n = b.get("name", "")
                if not NOT_ATTEMPT.search(n):
                    names.append(n)
            # only a real refusal by this guard counts (an is_error result carrying its reason), not a file that mentions it
            if b.get("type") == "tool_result" and b.get("is_error") and (DENY_MARK + ": this says") in json.dumps(b.get("content", ""), ensure_ascii=False):
                denials += 1
    return names, denials

def posted_text(tool, ti):
    if not isinstance(ti, dict):
        return ""
    if tool.endswith("__request_decision"):
        return "\n".join([str(ti.get("question", ""))] + [str(o.get("label", "")) + ": " + str(o.get("consequence", "")) for o in ti.get("options", []) if isinstance(o, dict)])
    for k in ("text", "body", "message"):
        if isinstance(ti.get(k), str) and ti.get(k):
            return ti[k]
    return json.dumps(ti, ensure_ascii=False)

WATCH = ("__post_message", "__post_widget", "__request_decision", "__message_coordinator")

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "pre"
    try:
        d = json.load(sys.stdin)
        turn = this_turn(load(d["transcript_path"])) if d.get("transcript_path") else []
        attempts, denials = attempts_and_denials(turn)
        if mode == "stop":
            if d.get("stop_hook_active"):
                return
            text = d.get("last_assistant_message") or ""
            if not text:
                for o in turn:
                    if o.get("type") == "assistant":
                        c = (o.get("message") or {}).get("content") or []
                        t = "".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
                        if t.strip(): text = t
            ok, why, claims = verdict(text, attempts, 0)
            if claims: log(("allow " if ok else "BLOCK ") + "stop", why if ok else claims[0][1])
            if not ok:
                print(json.dumps({"decision": "block", "reason": why}))
            return
        tool = str(d.get("tool_name") or "")
        if not tool.endswith(WATCH):
            return
        text = posted_text(tool, d.get("tool_input") or {})
        ok, why, claims = verdict(text, attempts, denials)
        if claims:
            log(("allow " if ok else "BLOCK ") + tool.split("__")[-1], why if ok else claims[0][1])
        if not ok:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                     "permissionDecisionReason": why}}))
    except Exception:
        pass  # fail open: a broken guard must never stop a thread talking

if __name__ == "__main__":
    main()
    sys.exit(0)
