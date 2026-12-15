#!/usr/bin/env python3
"""Chase gate (Mario 15 Dec 2026, ZS sweep: "you didnt see that email or the fact that we already confirmed that??").
Before a chase or a "still needed / still waiting for" claim goes to anyone, the text must carry the other person's LATEST
line on that topic, quoted, and what it already confirms:
    Latest from <name>: "<their words>" (<where: Gmail, Post Log, Brain, ShiftLog>, <date>)
    Already confirms: <what that settles>
Runs on PreToolUse of message drafts shown to Mario (post_widget message_compose), Post Log sends, ShiftLog/Gmail email drafts. Not on plain replies to Mario. Not a check that the quote is real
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
LATEST = re.compile(r"Latest from [^\n]{2,80}?:\s*(?:[\"“'‘][^\n]{6,}|nothing received[^\n]*(?:gmail)[^\n]*)", re.I)
CONFIRMS = re.compile(r"Already confirms?:\s*\S.{5,}|Confirms nothing", re.I)
WATCH = re.compile(r"^mcp__(hearthbot__post_widget|Post_Log__post_(send|reply)|Shiftlog_uk__sl_propose_email|Gmail__(create_draft|send_message|reply|update_draft)|Hatchable_MCP__(create_draft|update_draft))$")

def texts(inp):
    out = []
    def walk(v):
        if isinstance(v, str): out.append(v)
        elif isinstance(v, dict): [walk(x) for x in v.values()]
        elif isinstance(v, list): [walk(x) for x in v]
    walk(inp)
    return "\n".join(out)

# Mario 15 Dec 05:14: a chat asked Floyd which days and site he worked when Mario had already said. A question to a person about
# days / site / hours / money must list what was searched for that person's latest status, and what each source returned.
ASKQ = re.compile(r"\b(?:which|what|how many|how much|when did|what time|can you (?:tell|confirm)|could you (?:tell|confirm)|please (?:tell|confirm))\b[^.?\n]{0,50}\b(?:days?|sites?|hours?|amounts?|rate|dates?|pay|paid|owed|invoice|worked|start(?:ed)?|finish(?:ed)?)\b", re.I)
SRC = {"Mario": r"Mario(?:'s)?\s+(?:messages?|words|said)|Mario said|thread", "Gmail": r"Gmail|e-?mail", "Brain": r"Brain", "ShiftLog": r"ShiftLog",
       "Post Log": r"Post Log", "Drive": r"Drive"}
def searched_line_ok(txt):
    m = re.search(r"(?:^|\n)[\W_]*Searched\s*:([^\n]{20,})", re.sub(r"[*_]", "", txt))
    if not m:
        return False
    body, got = m.group(1), 0
    for rx in SRC.values():
        mm = re.search(r"(?:%s)\s*[:\-–—(=]\s*\S{3,}|(?:%s)[^;,\n]{0,15}\b(?:returned|showed|found|nothing|none|says?|said)\b" % (rx, rx), body, re.I)
        got += bool(mm)
    return got >= 3 and sum(1 for k, rx in SRC.items() if k != "Mario" and re.search(rx, body, re.I)) >= 2

def main():
    d = json.load(sys.stdin)
    tool = str(d.get("tool_name") or "")
    if not WATCH.match(tool):
        return
    ti = d.get("tool_input") or {}
    if tool.endswith("post_widget") and "message_compose" not in str(ti.get("widget") or ""):
        return  # only drafts go to someone else; cards and replies to Mario are not chases
    txt = texts(ti)
    clean = re.sub(r"[*_]", "", txt)
    plain = re.sub(r"`[^`]*`|^>.*$", "", txt, flags=re.M)  # quoting a past message or code is not a chase
    ask = ASKQ.search(plain) if re.search(r"\?|please|can you|could you|how much|which|what site|what days", plain, re.I) else None
    if ask and not CHASE.search(plain):
        L0 = C.load(d.get("transcript_path") or "")
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from missing_check import sources_run
        ran = sources_run([n for n, _ in C.calls(C.turn(L0))])
        if searched_line_ok(txt) and len(ran) >= 3:
            glog("chase-gate", "allow", "ask: searched line + %d searches" % len(ran)); return
        n = C.refusals("askgate", str(d.get("session_id") or "") + "t%d" % C.turn_id(L0), add=True)
        if n > 2:
            glog("chase-gate", "allow-after-2", "ask " + ask.group(0)[:40]); return
        glog("chase-gate", "BLOCK", "question to a person ('%s') with no Searched line" % ask.group(0)[:40])
        C.deny("ASK GATE: this asks someone a question about days, site, hours or money ('%s'). Number one rule: never ask what you can look up. First search Mario's earlier messages, Gmail (both mailboxes), the Brain and ShiftLog for that person's latest status (this turn ran searches of: %s). Then add one line: 'Searched: Mario's messages: <what he said>; Gmail: <what it returned>; Brain: <...>; ShiftLog: <...>' with at least three sources. Drop the question if any of them already answers it." % (ask.group(0)[:60], ", ".join(sorted(ran)) or "none"))
        return
    if not CHASE.search(plain):
        return
    if LATEST.search(clean) and CONFIRMS.search(clean):
        glog("chase-gate", "allow", "quote present"); return
    n = C.refusals("chase", str(d.get("session_id") or "") + "t%d" % C.turn_id(C.load(d.get("transcript_path") or "")), add=True)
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
