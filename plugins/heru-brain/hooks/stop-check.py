#!/usr/bin/env python3
"""Stop hook: no chat goes idle mid-list (Mario 10 Dec, stress test #17). Plain code, no AI.
Blocks the end of a turn ONCE when the latest progress checklist still has open steps (lines starting with the
in-progress or not-started marks) and this turn made none of the four allowed endings: a decision card, a resolve,
a dated wait (send_later / trigger / wakeup / reminder), or a checklist updated so nothing is left open.
Fails open on ANY error, missing file or unknown input. Blocks at most once per turn (stop_hook_active).
Scope: only sessions (or git branches, e.g. claude/project-thread-xxxxxx) listed in /mnt/project-files/hooks/stop-check/enabled.txt (one session id per line, or ALL).
Off switch: create /mnt/project-files/hooks/stop-check/OFF. Every decision is logged to log.txt there (best effort)."""
import json, os, sys, datetime
CFG = os.environ.get("STOPCHECK_DIR", "/mnt/project-files/hooks/stop-check")
SYNTHETIC = ("<system-reminder", "<task-notification", "Stop hook feedback", "[Subagent")
OPEN_MARKS = ("✱", "○")  # in progress, not started
def log(s, line):
    try:
        with open(os.path.join(CFG, "log.txt"), "a") as f:
            f.write(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S ") + (s or "?")[:12] + " " + line + "\n")
    except Exception:
        pass
def enabled(sid, branch=""):
    try:
        if os.path.exists(os.path.join(CFG, "OFF")):
            return False
        ids = [l.strip() for l in open(os.path.join(CFG, "enabled.txt")) if l.strip() and not l.startswith("#")]
        if not ("ALL" in ids or sid in ids or (branch and branch in ids)):
            log(sid, "not-listed branch=" + branch)
            return False
        return True
    except Exception:
        return False
def open_steps(text):
    return [l.strip() for l in (text or "").splitlines() if l.strip().lstrip("-*\u2022 ").startswith(OPEN_MARKS)]
def is_ending(name, inp):
    try:
        return _is_ending(name, inp if isinstance(inp, dict) else {})
    except Exception:
        return False
def _is_ending(name, inp):
    n = name.split("__")[-1]
    if n == "request_decision":
        return True
    if n == "set_thread_resolved":
        return inp.get("resolved") is not False
    if n in ("send_later", "create_trigger", "ScheduleWakeup", "CronCreate"):
        return not inp.get("stop")
    if n == "set_thread_reminder":
        return int(inp.get("days") or 0) > 0
    return False
def main():
    d = json.load(sys.stdin)
    sid = d.get("session_id") or ""
    if d.get("stop_hook_active"):
        return
    path = d.get("transcript_path")
    if not path:
        return
    branch = ""
    try:
        for line in open(path, encoding="utf-8", errors="replace"):
            if '"gitBranch"' in line:
                branch = str(json.loads(line).get("gitBranch") or "")
                break
    except Exception:
        pass
    if not enabled(sid, branch):
        return
    checklist, turn_end_ok = None, False
    for line in open(path, encoding="utf-8", errors="replace"):
        try:
            ev = json.loads(line)
        except Exception:
            continue
        m = ev.get("message") if isinstance(ev, dict) else None
        if not isinstance(m, dict) or ev.get("isSidechain") or ev.get("isMeta"):
            continue
        c = m.get("content")
        if m.get("role") == "user":
            txt = c if isinstance(c, str) else " ".join(str(b.get("text") or "") for b in c if isinstance(b, dict) and b.get("type") == "text") if isinstance(c, list) else ""
            if txt.strip() and not txt.lstrip().startswith(SYNTHETIC):
                turn_end_ok = False  # new turn starts
        elif m.get("role") == "assistant" and isinstance(c, list):
            for b in c:
                if not (isinstance(b, dict) and b.get("type") == "tool_use"):
                    continue
                name, inp = str(b.get("name") or ""), b.get("input")
                if name.endswith("update_progress_checklist"):
                    checklist = str(inp.get("text") or "") if isinstance(inp, dict) else ""
                    turn_end_ok = not open_steps(checklist)  # closed list = ok; a newly opened list needs a later ending
                if is_ending(name, inp):
                    turn_end_ok = True
    steps = open_steps(checklist)
    if not steps or turn_end_ok:
        log(sid, "allow")
        return
    log(sid, "BLOCK open=%d" % len(steps))
    print(json.dumps({"decision": "block", "reason":
        "Stop-check: your checklist still has open steps (" + "; ".join(s[:60] for s in steps[:3]) + ") and this turn ended with no card, "
        "resolve or dated wait. Mario's rule: never stop mid-list. Do ONE of: (1) carry on with the next step; "
        "(2) post a decision card (request_decision) if you need him; (3) set a dated wait (send_later) if you are waiting on something; "
        "(4) set_thread_resolved if the work is finished; (5) update the checklist so only real remaining work is listed. "
        "Then end with a hearthbot call as usual."}))
try:
    main()
except Exception as e:
    print("stop-check error (" + str(e) + "); allowed", file=sys.stderr)
sys.exit(0)
