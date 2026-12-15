#!/usr/bin/env python3
"""Fact-source guard (Mario 15 Dec 2026: "never say anything without a source"). PreToolUse on post_message / post_widget /
message_coordinator / message_thread. A line that states a fact about people, days, hours or money must carry its source on the
SAME line: Seen: / Checked: / Source: / "Mario said" / a link, or the word UNSEEN (or UNCHECKED). Fact lines are those with
an amount (£12, 4 hours, 3 days), a weekday or date, or a person-work status (paid, sent, fired, worked, approved, invoiced).
Skipped: questions, quoted text, `code`, lines about code (PR, version, guard, hook, test, plugin, deploy), the final 'Needs you' line.
Proves a source is NAMED on the line, not that it says that. Refuses at most twice per turn, then allows and logs. Fails open."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from _glog import glog
    import _common as C
except Exception:
    sys.exit(0)
I = re.I
FACT = re.compile(r"£\s?\d|\b\d+(?:\.\d+)?\s?(?:hours?|hrs?|days?|weeks?)\b|\b(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?\b|\b\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|\b(?:paid|unpaid|invoiced|fired|worked|approved|sacked|started|finished|signed off|was sent|were sent|has been sent)\b", I)
SRC = re.compile(r"\b(?:Seen|Checked|Source|Sources)\s*:|\bMario said\b|\bper Mario\b|\bMario(?:'s)?\s+(?:words|message|note)\b|\bUNSEEN\b|\bUNCHECKED\b|\(source|https?://|\]\(#|\bShiftLog (?:shows|says|record)|\bGmail (?:shows|says|from)|\bBrain (?:says|card)|\bStarling (?:shows|line)", re.I)
CODE = re.compile(r"\b(?:PR|pull request|version|v\d+|guard|hook|plugin|test(?:s|ed)?|deploy\w*|merge[dr]?|commit|branch|log line|guards\.log|checklist|reviewer|bench)\b|0\.\d\.\d", I)
WATCH = re.compile(r"^mcp__hearthbot__(post_message|post_widget|message_coordinator|message_thread)$")

def lines_of(ti):
    t = ti.get("text") if isinstance(ti.get("text"), str) else ""
    if isinstance(ti.get("input"), dict):
        t += "\n" + json.dumps(ti["input"], ensure_ascii=False).replace("\\n", "\n")
    t = re.sub(r"`[^`]*`|\"[^\"\n]{0,200}\"|“[^”\n]{0,200}”", " ", t)
    return [l.strip() for l in t.splitlines() if len(l.strip()) >= 25 and not l.lstrip().startswith(">")]

def main():
    d = json.load(sys.stdin)
    if not WATCH.match(str(d.get("tool_name") or "")):
        return
    bad = []
    for l in lines_of(d.get("tool_input") or {}):
        plain = l.replace("**", "")
        if re.match(r"\W*Needs you:|\W*Nothing needed from you", plain, I) or plain.rstrip().endswith("?") or CODE.search(plain):
            continue
        if FACT.search(plain) and not SRC.search(plain):
            bad.append(plain[:90])
    if not bad:
        return
    L = C.load(d.get("transcript_path") or "")
    if C.refusals("factsource", str(d.get("session_id") or "") + "t%d" % C.turn_id(L), add=True) > 2:
        glog("fact-source", "allow-after-2", bad[0][:50]); return
    glog("fact-source", "BLOCK", "no source on: " + bad[0][:55])
    C.deny("FACT-SOURCE GUARD: %d line(s) state a fact with no source on the same line, e.g. \"%s\". Mario's absolute rule: never say anything without a source. End each such line with the source (Seen: <what you opened>, Checked: <source> showed <what>, 'Mario said <date>', or a link), or write UNSEEN if you have not looked." % (len(bad), bad[0]))

try:
    main()
except Exception as e:
    print("fact-source error (%s); allowed" % e, file=sys.stderr)
sys.exit(0)
