#!/usr/bin/env python3
"""Final-line guard (Mario 15 Dec 2026: "why i gotta ask it what it needs from me for it to close"). Plain code.
Applies only to project THREAD chats (opening wake says "You are a Thread Session created by"). The last post_message of a
turn must end with ONE of these lines:
  Needs you: <one thing> [chat title](#cmsg_...)           (link to this chat, so Mario can open it)
  Nothing needed from you, closing                          (and then the chat MUST call set_thread_resolved in the same turn)
  Nothing needed from you, waiting on <what> until <when>   (only when the turn also set a dated wait: send_later, trigger,
                                                              wakeup or reminder; a chat that is waiting is not closing)
A turn that ends on a decision card (request_decision), or posts nothing, is fine: the card is the ask.
Modes: "pre" = PreToolUse on post_message with last_message true (refuses before Mario sees a message with no line);
       "stop" = Stop hook (catches a last post that was not marked last_message, and 'closing' without the resolve).
Refuses at most twice per chat, then allows and logs allow-after-2. Fails open on any error. Does not decide whether the
'Needs you' item is true; it only makes the chat say it."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from _glog import glog
    import _common as C
except Exception:
    sys.exit(0)

NEEDS = re.compile(r"^\W*Needs you:\s*\S.{5,}\]\(#cmsg_[A-Za-z0-9]+\)", re.I)
CLOSE = re.compile(r"^\W*Nothing needed from you, closing\W*$", re.I)
WAIT = re.compile(r"^\W*Nothing needed from you, waiting on\s+\S.*\buntil\b\s+\S.*$", re.I)
WAITERS = ("send_later", "create_trigger", "ScheduleWakeup", "CronCreate", "set_thread_reminder")

def last_line(text):
    ls = [l.strip() for l in str(text or "").splitlines() if l.strip()]
    return ls[-1] if ls else ""

def classify(line):
    if CLOSE.match(line): return "close"
    if NEEDS.match(line): return "needs"
    if WAIT.match(line): return "wait"
    return ""

HELP = ("Mario should never have to ask what you need. End the message with exactly one last line: "
        "'Needs you: <the one thing, with this chat's link like [title](#cmsg_...)>', or "
        "'Nothing needed from you, closing' (then call set_thread_resolved), or, if you set a dated wait, "
        "'Nothing needed from you, waiting on <what> until <when>'.")

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "stop"
    d = json.load(sys.stdin)
    sid = str(d.get("session_id") or "")
    L = C.load(d.get("transcript_path") or "")
    if not C.is_thread_session(L):
        return
    if mode == "pre":
        if not str(d.get("tool_name") or "").endswith("post_message"):
            return
        ti = d.get("tool_input") or {}
        if not ti.get("last_message"):
            return
        kind = classify(last_line(ti.get("text")))
        if kind:
            glog("final-line", "allow", kind); return
        n = C.refusals("finalline", sid + "t%d" % C.turn_id(L), add=True)
        if n > 2:
            glog("final-line", "allow-after-2", "pre"); return
        glog("final-line", "BLOCK", "pre: last line is '%s'" % last_line(ti.get("text"))[:50])
        C.deny("FINAL-LINE GUARD: " + HELP)
        return
    # stop mode
    if d.get("stop_hook_active"):
        return
    T = C.turn(L)
    calls = list(C.calls(T))
    posts = [(n, i) for n, i in calls if C.short(n) in ("post_message", "request_decision")]
    if not posts or C.short(posts[-1][0]) == "request_decision":
        return
    kind = classify(last_line(posts[-1][1].get("text")))
    okset = {(n, json.dumps(i, sort_keys=True)) for _, n, i in C.ok_calls(T)}
    resolved = any(C.short(n) == "set_thread_resolved" and json.loads(j).get("resolved") is not False for n, j in okset)
    waited = any(C.short(n) in WAITERS and not i.get("stop") and i.get("enabled") is not False and (C.short(n) != "set_thread_reminder" or int(i.get("days") or 0) > 0) for n, i in calls)
    problem = ""
    if kind == "needs" and resolved:
        problem = "the last line says 'Needs you' but this turn also resolved the chat. A chat that needs Mario stays open: un-resolve it (set_thread_resolved resolved false) or end with 'Nothing needed from you, closing'."
    elif not kind:
        problem = "the last message has no closing line. " + HELP
    elif kind == "close" and not resolved:
        problem = "you said 'Nothing needed from you, closing' but this chat is not resolved. Call set_thread_resolved now (or, if something is still open, post 'Needs you: ...' instead)."
    elif kind == "wait" and not waited:
        problem = "you said you are waiting but set no dated wait this turn. Set one (send_later) or use one of the other two lines."
    if not problem:
        glog("final-line", "allow", kind); return
    n = C.refusals("finalline", sid + "t%d" % C.turn_id(L), add=True)
    if n > 2:
        glog("final-line", "allow-after-2", "stop"); return
    glog("final-line", "BLOCK", "stop: " + problem[:50])
    print(json.dumps({"decision": "block", "reason": "FINAL-LINE GUARD: " + problem}))

try:
    main()
except Exception as e:
    print("final-line error (%s); allowed" % e, file=sys.stderr)
sys.exit(0)
