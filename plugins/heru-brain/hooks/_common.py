"""Shared helpers for the 0.4.0 guards: transcript reading, scope test, refuse-twice counter. Plain code, no AI."""
import json, os, re, tempfile

def load(tp):
    L = []
    try:
        for l in open(tp, encoding="utf-8", errors="replace"):
            try:
                L.append(json.loads(l))
            except Exception:
                pass
    except Exception:
        pass
    return L

def _text(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join(str(b.get("text") or "") for b in c if isinstance(b, dict))
    return ""

def user_texts(L):
    for o in L:
        if o.get("type") == "user" and not o.get("isSidechain"):
            c = (o.get("message") or {}).get("content")
            if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                continue
            yield _text(c)

def is_thread_session(L):
    """True for a project thread chat (not the coordinator, not a Mac chat): its opening wake says so."""
    for i, t in enumerate(user_texts(L)):
        if "You are a Thread Session created by" in t:
            return True
        if i > 6:
            break
    return False

def turn(L):
    """Entries since Mario's / the harness wake that started this turn (tool results and system notices do not start one)."""
    s = 0
    for i, o in enumerate(L):
        if o.get("type") == "user":
            c = (o.get("message") or {}).get("content")
            if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                continue
            t = _text(c)
            if t and not t.lstrip().startswith(("<system-reminder", "<task-notification", "Stop hook", "<wake reason=\"project-activity")):
                s = i
    return L[s:]

def turn_id(L):
    """Index where this turn starts: refuse-twice counts are per turn, so a guard keeps working for the whole chat."""
    if not L:  # no readable transcript: a 2-minute window, so the count cannot pile up for the whole chat
        import time
        return int(time.time() // 120)
    s = 0
    for i, o in enumerate(L):
        if o.get("type") == "user":
            c = (o.get("message") or {}).get("content")
            if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                continue
            t = _text(c)
            if t and not t.lstrip().startswith(("<system-reminder", "<task-notification", "Stop hook", "<wake reason=\"project-activity")):
                s = i
    return s

def calls(T):
    for o in T:
        if o.get("type") == "assistant":
            for b in (o.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    yield str(b.get("name") or ""), (b.get("input") or {})

def ok_calls(L, exclude_id=None):
    """(index, name, input) for tool calls that really ran: skips the call being judged right now and any call whose
    result came back as an error (a denied call is an error result), so a refused attempt cannot excuse its own retry."""
    bad = set()
    for o in L:
        if o.get("type") == "user":
            c = (o.get("message") or {}).get("content")
            if isinstance(c, list):
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error"):
                        bad.add(b.get("tool_use_id"))
    out = []
    for i, o in enumerate(L):
        if o.get("type") == "assistant":
            for b in (o.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and (exclude_id is None or b.get("id") != exclude_id) and b.get("id") not in bad:
                    out.append((i, str(b.get("name") or ""), b.get("input") or {}))
    return out

def short(name):
    return name.split("__")[-1]

def deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))

def refusals(guard, sid, add=False):
    """Count refusals per chat so a guard can never leave a chat unable to act: callers allow after 2."""
    d = os.environ.get("HERU_GUARD_STATE") or tempfile.gettempdir()
    p = os.path.join(d, "heru-guard-%s-%s.n" % (guard, re.sub(r"\W", "", sid or "nosid%d" % os.getppid())[:40]))
    n = 0
    try:
        n = int(open(p).read() or 0)
    except Exception:
        pass
    if add:
        try:
            open(p, "w").write(str(n + 1))
        except Exception:
            pass
        n += 1
    return n
