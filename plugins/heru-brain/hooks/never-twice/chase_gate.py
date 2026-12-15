#!/usr/bin/env python3
"""Chase gate (Mario 15 Dec 2026, ZS sweep: "you didnt see that email or the fact that we already confirmed that??").
Before a chase or a "still needed / still waiting for" claim goes to anyone, the text must carry the other person's LATEST
line on that topic, quoted, and what it already confirms:
    Latest from <name>: "<their words>" (<where: Gmail, Post Log, Brain, ShiftLog>, <date>)
    Already confirms: <what that settles>
Runs on PreToolUse of the posts Mario reads, Post Log sends, ShiftLog/Gmail email drafts. Not a check that the quote is real
(a chat could invent one); it makes the chat look first and puts the line where Mario can see it. Escape for a first chase
with nothing received yet: 'Latest from <name>: nothing received (checked Gmail, Post Log, ShiftLog, Brain)'.
Refuses at most twice per chat. Fails open on any error."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from _glog import glog
    import _common as C
except Exception:
    sys.exit(0)
CHASE = re.compile(r"\b(chase|chasing|chaser|still (?:need|needed|waiting|outstanding|missing|owe|owed|haven't|have not)|we(?:'re| are) still (?:waiting|missing)|(?:please|can you|could you) (?:send|confirm|reply|let me know)|reminder (?:to|that|about)|any update on|following up|follow up|haven't (?:heard|received)|not (?:yet )?received)\b", re.I)
LATEST = re.compile(r"Latest from [^:\n]{2,40}:\s*(?:[\"“'‘][^\n]{6,}|nothing received[^\n]*(?:gmail)[^\n]*)", re.I)
CONFIRMS = re.compile(r"Already confirms?:\s*\S.{5,}|Confirms nothing", re.I)
WATCH = re.compile(r"^mcp__(hearthbot__(post_message|post_widget|request_decision|message_coordinator)|Post_Log__post_(send|reply)|Shiftlog_uk__sl_propose_email|Gmail__(create_draft|send_message|reply|update_draft)|Hatchable_MCP__(create_draft|update_draft))$")

def texts(inp):
    out = []
    def walk(v):
        if isinstance(v, str): out.append(v)
        elif isinstance(v, dict): [walk(x) for x in v.values()]
        elif isinstance(v, list): [walk(x) for x in v]
    walk(inp)
    return "\n".join(out)

def main():
    d = json.load(sys.stdin)
    tool = str(d.get("tool_name") or "")
    if not WATCH.match(tool):
        return
    txt = texts(d.get("tool_input") or {})
    plain = re.sub(r"`[^`]*`|^>.*$", "", txt, flags=re.M)  # quoting a past message or code is not a chase
    if not CHASE.search(plain):
        return
    if LATEST.search(txt) and CONFIRMS.search(txt):
        glog("chase-gate", "allow", "quote present"); return
    n = C.refusals("chase", str(d.get("session_id") or ""), add=True)
    m = CHASE.search(plain).group(0)
    if n > 2:
        glog("chase-gate", "allow-after-2", m); return
    glog("chase-gate", "BLOCK", "chase words '%s' with no quoted latest line" % m)
    C.deny("CHASE GATE: this reads as a chase / 'still needed' ('%s') but does not quote the other person's latest line. First look: Gmail (both mailboxes), Post Log, ShiftLog, the Brain. Then add two lines: "
           "'Latest from <name>: \"<their exact words>\" (<where>, <date>)' and 'Already confirms: <what that settles>'. If nothing has come, write 'Latest from <name>: nothing received (checked Gmail, Post Log, ShiftLog, Brain)' and 'Already confirms: nothing'. "
           "Drop the chase if their line already answers it." % m)

try:
    main()
except Exception as e:
    print("chase gate error (%s); allowed" % e, file=sys.stderr)
sys.exit(0)
