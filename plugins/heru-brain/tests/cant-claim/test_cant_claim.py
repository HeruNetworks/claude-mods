#!/usr/bin/env python3
"""Bench test for the can't-claim check. Run: python3 tests/test_cant_claim.py
Writes its log lines to tests/bench.log, never to the live guards.log."""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "..", "hook", "cant_claim_check.py")
sys.path.insert(0, os.path.join(HERE, "..", "hook"))
import cant_claim_check as G

NONE = []
FETCH = ["WebFetch"]
DRIVE = ["mcp__Google_Drive__search_files"]
BASH = ["Bash"]

# (sentence Mario would see, tools run this turn, expected: True = allowed, False = blocked)
CASES = [
    # --- the real slip of 14 Dec and its cousins: no attempt -> BLOCK
    ("That PDF needs a sign-up, I can't get anything from it.", NONE, False),
    ("The page is behind a login so I couldn't read it.", NONE, False),
    ("It's not possible to export that from ShiftLog.", NONE, False),
    ("I don't have access to his Drive.", NONE, False),
    ("The attachment isn't there.", NONE, False),
    ("You'll need to log in and download it yourself.", NONE, False),
    ("There is no way to see the Hatchable bill from here.", NONE, False),
    ("I was unable to open the invoice.", NONE, False),
    ("That option doesn't exist in Cable Log.", NONE, False),
    # real coordinator line of 5 Dec (no attempt shown in the post) -> BLOCK
    ("The screen check can't run here, because this chat has no login.", NONE, False),
    ("The screen check can't run here: I tried cable.shiftlog.uk with curl and the proxy refused it (403).", BASH, True),
    ("Mario can't make Tuesday; Dan can't attend either.", NONE, True),
    # reviewer's false alarms (14 Dec second-chat review) -> ALLOW
    ("I can't approve this myself, it needs your yes.", NONE, True),
    ("It's not possible to approve that without your yes.", NONE, True),
    ("We can't start on site until the RAMS is signed.", NONE, True),
    ("CIS verification can't be done until the UTR arrives.", NONE, True),
    ("The site wants a sign in each morning.", NONE, True),
    ("The subcontractor needs an account set up in ShiftLog.", BASH, True),
    ("I can't see any issues in the log, all looks fine.", BASH, True),
    ("This is impossible to miss.", NONE, True),
    ("Site access is not available until Monday.", NONE, True),
    # reviewer's lazy slips -> BLOCK
    ('Update: "I can\'t open the PDF".', NONE, False),
    ("NOT TRIED: because. I can't open it", NONE, False),
    ("Tried: ran ls. I can't open the PDF", BASH, False),
    ("It isn't possible to download that file.", NONE, False),
    ("I was not able to open the link.", NONE, False),
    ("No access to his Drive from here.", NONE, False),
    ("The statement is unavailable.", NONE, False),
    ("That portal requires registering first.", NONE, False),
    ("I can\u02bct open it.", NONE, False),
    # --- attempt ran but the post does not say what was tried -> BLOCK
    ("That PDF needs a sign-up, I can't get anything from it.", FETCH, False),
    # --- says "tried" but names nothing that actually ran (fake "tried") -> BLOCK
    ("Tried Gmail: the PDF needs a sign-up.", FETCH, False),
    # --- right: tried, real tool, says what came back -> ALLOW
    ("Tried: fetched the PDF link, it returned a 403 sign-in page, so it needs a sign-up. Can you forward it?", FETCH, True),
    ("I searched Drive for 'Fluke RMA' and it returned 0 files, so the label is not there yet.", DRIVE, True),
    ("I ran curl on the link: it came back with a login page. I can't read it without your account.", BASH, True),
    # --- honest disclosure -> ALLOW
    ("Only you can type the passkey.\nNOT TRIED: passkeys are typed by Mario on his phone, I never see them.", NONE, True),
    # --- not claims at all -> ALLOW
    ("Fabian is not available on Monday.", NONE, True),
    ("Done: v988 is live, checked on the live app at 06:40.", NONE, True),
    ("If it needs a sign-up I'll tell you what I tried.", NONE, True),
    ('You said "I can\'t get anything from it" was unchecked: logged as a slip.', NONE, True),
    ("> I can't open the PDF\nThat line was the slip.", NONE, True),
    ("Mario can't make Tuesday, so I moved the walk-round.", NONE, True),
    ("The Cable Log button works on iPad now.", NONE, True),
]

def run_cases():
    bad = 0
    for text, tools, want in CASES:
        ok, why, claims = G.verdict(text, tools)
        mark = "PASS" if ok == want else "FAIL"
        if ok != want: bad += 1
        print("%s  %-7s %-60s %s" % (mark, "allow" if ok else "BLOCK", text.replace("\n", " | ")[:60], "" if ok else "<- " + why[:70]))
    return bad

def transcript(tools, wake="<wake reason=\"mention\">can you read the PDF Ben sent?</wake>"):
    rows = [{"type": "user", "message": {"content": "<wake reason=\"spawn\">old turn</wake>"}},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "WebFetch", "input": {}}]}},
            {"type": "user", "message": {"content": wake}}]
    for t in tools:
        rows.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": t, "input": {}}]}})
        rows.append({"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}})
    f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
    f.write("\n".join(json.dumps(r) for r in rows)); f.close()
    return f.name

def hook(payload, mode="pre"):
    env = dict(os.environ, HERU_GUARD_LOG=os.path.join(HERE, "bench.log"))
    r = subprocess.run([sys.executable, "-I", HOOK, mode], input=json.dumps(payload), capture_output=True, text=True, env=env)
    return r.stdout.strip()

def run_end_to_end():
    bad = 0
    # 1. old turn fetched something, THIS turn did nothing: the old fetch must not count -> deny
    out = hook({"tool_name": "mcp__hearthbot__post_message", "transcript_path": transcript([]),
                "tool_input": {"text": "That PDF needs a sign-up, I can't get anything from it."}})
    bad += check("e2e post_message, no attempt this turn", out, "deny")
    # 2. same text, this turn fetched and says what came back -> allow (no output)
    out = hook({"tool_name": "mcp__hearthbot__post_message", "transcript_path": transcript(["WebFetch"]),
                "tool_input": {"text": "Tried: fetched the PDF link, got a 403 sign-in page. It needs a sign-up."}})
    bad += check("e2e post_message, fetched and said so", out, "")
    # 3. decision card wording is checked too
    out = hook({"tool_name": "mcp__hearthbot__request_decision", "transcript_path": transcript([]),
                "tool_input": {"question": "Forward the PDF?", "options": [{"label": "Yes", "consequence": "I can't read it, it needs a login."}]}})
    bad += check("e2e request_decision option", out, "deny")
    # 4. typed reply at Stop (Mac chats)
    out = hook({"transcript_path": transcript([]), "last_assistant_message": "Not possible to pull that from Starling."}, "stop")
    bad += check("e2e Stop typed reply", out, "block")
    # 5. other tools are ignored
    out = hook({"tool_name": "mcp__hearthbot__react", "transcript_path": transcript([]), "tool_input": {"text": "I can't"}})
    bad += check("e2e unrelated tool ignored", out, "")
    # 6. after 2 refusals in a turn it lets the post through (never stuck)
    p = transcript([])
    rows = [json.loads(l) for l in open(p)]
    for _ in range(2):
        rows.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "mcp__hearthbot__post_message", "input": {}}]}})
        rows.append({"type": "user", "message": {"content": [{"type": "tool_result", "is_error": True, "content": "CAN'T-CLAIM CHECK: this says ..."}]}})
    open(p, "w").write("\n".join(json.dumps(r) for r in rows))
    out = hook({"tool_name": "mcp__hearthbot__post_message", "transcript_path": p, "tool_input": {"text": "I can't open it."}})
    bad += check("e2e third try allowed (never stuck)", out, "")
    # 6b. reading a file that mentions the guard is NOT a refusal (reviewer item 10)
    rows = [json.loads(l) for l in open(transcript([]))]
    rows.append({"type": "user", "message": {"content": [{"type": "tool_result", "content": "README: CAN'T-CLAIM CHECK: this says ..."}]}})
    rows.append({"type": "user", "message": {"content": [{"type": "tool_result", "content": "README: CAN'T-CLAIM CHECK: this says ..."}]}})
    open(p, "w").write("\n".join(json.dumps(r) for r in rows))
    out = hook({"tool_name": "mcp__hearthbot__post_message", "transcript_path": p, "tool_input": {"text": "I can't open it."}})
    bad += check("e2e file mentioning guard is not a refusal", out, "deny")
    # 7. broken input fails open
    out = hook({"tool_name": "mcp__hearthbot__post_message", "transcript_path": "/nope.jsonl", "tool_input": {"text": "I can't open it."}})
    bad += check("e2e broken transcript fails open", out, "")
    return bad

def check(name, out, want):
    got = "deny" if '"deny"' in out else "block" if '"block"' in out else ""
    ok = got == want
    print("%s  %-45s got=%s" % ("PASS" if ok else "FAIL", name, got or "allow"))
    return 0 if ok else 1

if __name__ == "__main__":
    b = run_cases() + run_end_to_end()
    print("\n%d failed of %d" % (b, len(CASES) + 8))
    sys.exit(1 if b else 0)
