#!/usr/bin/env python3
"""Done-claim guard (Mario's number one rule; coordinator test 15 Dec 2026: "fixed" with no proof went straight through).
PreToolUse on post_message / post_widget / message_coordinator, before anyone sees it. A post that states an outcome as fact
(is fixed / live / done / merged / deployed / working / tested, "I fixed", "works now", "passes") must also carry ONE of:
    Seen: <the log line, screen or page you looked at>        Checked: <source opened> showed <what>
    UNSEEN   UNCHECKED   Not seen / Not checked / Not proven / Not live
Claims that are negated ("not yet live", "until it is merged", "once fixed", "if it works"), quoted, in `code` or in a > quote are
ignored. It proves the chat WROTE where it looked, not that it looked. Refuses at most twice per turn, then allows and logs.
Fails open on any error."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from _glog import glog
    import _common as C
except Exception:
    sys.exit(0)
I = re.I
CLAIM = re.compile(
    r"\b(?:is|are|was|were|now|been|got|it'?s|that'?s|all|and)\s+(?:fixed|live|done|deployed|released|merged|working|tested|resolved|built|installed|proven|verified|sorted|completed?)\b"
    r"|\b(?:i|we)(?:'ve|\s+have)?\s+(?:fixed|deployed|released|merged|built|installed|tested|verified|resolved)\b"
    r"|\b(?:works|passes|passed)\s*(?:now|again|fine|on)?\b(?!\s+(?:through|by|to))"
    r"|\b(?:all|everything)\s+(?:done|fixed|working|passing)\b|\bfix(?:es)?\s+(?:is|are)\s+(?:in|live)\b", I)
NEG = re.compile(r"\b(?:not|n'?t|never|yet to|until|once|when|if|before|unless|whether|to be|will be|would be|should be|can be|must be|needs? to be|no longer|nothing)\b[^.\n]{0,25}$", I)
EVID = re.compile(r"(?:^|\n)[\W_]*(?:Seen|Checked)\b[\W_]*:|\bUNSEEN\b|\bUNCHECKED\b|\bnot (?:seen|checked|proven|proved|live|verified)\b|\bnot yet (?:live|proven|seen|checked)\b", I)
WATCH = re.compile(r"^mcp__hearthbot__(post_message|post_widget|message_coordinator)$")

def text_of(ti):
    t = ti.get("text") if isinstance(ti.get("text"), str) else ""
    if ti.get("widget") and ti.get("input"):
        t += "\n" + json.dumps(ti.get("input"), ensure_ascii=False).replace("\\n", "\n")
    return t

def first_claim(text):
    plain = re.sub(r"`[^`]*`|^>.*$|\"[^\"\n]{0,160}\"|“[^”\n]{0,160}”", " ", text, flags=re.M)
    for m in CLAIM.finditer(plain):
        if NEG.search(plain[max(0, m.start() - 40):m.start()]):
            continue
        return m.group(0)
    return ""

def main():
    d = json.load(sys.stdin)
    if not WATCH.match(str(d.get("tool_name") or "")):
        return
    text = text_of(d.get("tool_input") or {})
    hit = first_claim(text)
    if not hit or EVID.search(text):
        if hit: glog("done-claim", "allow", "evidence line")
        return
    L = C.load(d.get("transcript_path") or "")
    if C.refusals("doneclaim", str(d.get("session_id") or "") + "t%d" % C.turn_id(L), add=True) > 2:
        glog("done-claim", "allow-after-2", hit); return
    glog("done-claim", "BLOCK", "'%s' with no Seen or Checked line" % hit)
    C.deny("DONE-CLAIM GUARD: this says '%s' as a fact but shows no proof. Number one rule: nothing is fixed, built, live or merged until you have seen it. Add one line: 'Seen: <the log line, screen or page you looked at>' or 'Checked: <source you opened> showed <what>'. If you have not looked, say UNSEEN and word it as not yet proven." % hit)

try:
    main()
except Exception as e:
    print("done-claim error (%s); allowed" % e, file=sys.stderr)
sys.exit(0)
