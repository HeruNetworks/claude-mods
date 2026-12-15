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
    r"\b(?:is|are|was|were|now|it'?s|that'?s|has been|have been|all|and)\s+(?:fixed(?!\s+(?:width|price|rate|term|fee|cost|amount))|live|done|deployed|released|merged|resolved|installed|proven|verified)\b"
    r"|\b(?:is|are|now|it'?s|that'?s)\s+(?:working|tested|built)\b"
    r"|\b(?:i|we)(?:'ve|\s+have)?\s+(?:fixed|deployed|released|merged|installed|verified|resolved|pushed|shipped)\b"
    r"|\bworks\s+(?:now|again|fine|on\s+(?:my\s+|the\s+|your\s+)?(?:phone|iphone|ipad|android|mobile|screen|live))\b"
    r"|\b(?:all\s+)?(?:tests?|checks?)\s+(?:all\s+)?pass(?:es|ed)?\b|\ball\s+(?:tests|checks)\s+pass\b|\btests?\s+(?:are\s+)?(?:green|passing)\b"
    r"|\b(?:deployed|released|merged|shipped|fixed)\s+(?:in\s+|to\s+)?v?\d+|\blive\s+at\s+https?://"
    r"|\b(?:deployment|build)\s+succeeded\b|\b(?:fix|change|pr|update)\s+(?:has\s+)?(?:shipped|merged)\b"
    r"|\bfix(?:es)?\s+(?:is|are)\s+(?:live|in\s+(?:v?\d+|main|prod|production|place))\b|\bno\s+longer\s+crash\w*"
    r"|^\W*(?:fixed|done|merged|deployed|released|shipped|live)\W*$", I | re.M)
NEG = re.compile(r"\b(?:not|n'?t|never|yet to|until|once|when|if|before|unless|whether|to be|will be|would be|should be|can be|must be|needs? to be|no longer|nothing)\b[^.\n]{0,25}$", I)
AFTER = re.compile(r"[^.\n]{0,30}\b(?:not yet|waiting|when you|once|until|if)\b", I)
EVID = re.compile(r"^[\W_]*(?:Seen|Checked)\s*:[\W_]*(?!(?:nothing|none|n/a|yes|ok|done)\b)\S{6,}|^[\W_]*Not\s+(?:seen|checked|proven)\b|\bUNSEEN\b|\bUNCHECKED\b", re.M)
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
        tail = plain[m.end():m.end() + 60]
        if "?" in re.split(r"[.!\n]", tail)[0] or AFTER.match(tail):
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
