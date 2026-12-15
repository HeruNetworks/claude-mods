"""One log for every guard, so "is it working" is a lookup. Best effort: never raises.
Line: UTC time, guard name, decision, short note. File: <project files>/slip-ups/guards.log"""
import os, datetime
def glog(guard, decision, note=""):
    try:
        path = os.environ.get("HERU_GUARD_LOG")  # tests point this at a scratch file so bench runs never reach the live log
        if not path:
            base = next((b for b in ("/mnt/attach/project-files", "/mnt/project-files") if os.path.isdir(b + "/slip-ups")), None)
            if not base:
                return
            path = base + "/slip-ups/guards.log"
        with open(path, "a") as f:
            f.write(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S ") + guard + " " + decision + (" " + str(note)[:80].replace("\n", " ") if note else "") + "\n")
    except Exception:
        pass
