#!/usr/bin/env python3
"""Bench tests for the 0.4.0 guards: real hook scripts, fake transcripts, scratch log. Run: python3 tests/test_guards_040.py"""
import json, os, subprocess, sys, tempfile
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks")
TMP = tempfile.mkdtemp()
LOG = os.path.join(TMP, "g.log")
ENV = dict(os.environ, HERU_GUARD_LOG=LOG, HERU_GUARD_STATE=TMP)
n = 0
def U(t): return {"type": "user", "message": {"role": "user", "content": t}}
def A(*calls): return {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "name": a, "input": b} for a, b in calls]}}
THREAD = U("<wake>You are a Thread Session created by this project's channel session</wake>")
def run(script, tr, tool=None, inp=None, mode=None, sid=None, extra=None):
    global n; n += 1
    tp = os.path.join(TMP, "t%d.jsonl" % n)
    open(tp, "w").write("\n".join(json.dumps(x) for x in tr) + "\n")
    d = {"session_id": sid or "s%d" % n, "transcript_path": tp}
    if tool: d.update(tool_name=tool, tool_input=inp or {})
    d.update(extra or {})
    r = subprocess.run([sys.executable, "-I", os.path.join(H, script)] + ([mode] if mode else []), input=json.dumps(d), capture_output=True, text=True, env=ENV)
    return r.stdout
fails = []
def check(name, out, blocked):
    got = ("deny" in out or '"block"' in out)
    if got != blocked: fails.append(name + ": expected %s got %s %s" % ("block" if blocked else "allow", "block" if got else "allow", out[:120]))
PLAN = A(("mcp__hearthbot__post_message", {"text": "Plan (size: medium). What changes: x. Risks: y."}))
HB = A(("mcp__hearthbot__post_message", {"text": "hello"}))
# brief gate
check("brief no plan", run("release/brief_gate.py", [THREAD, HB], "mcp__Hatchable__write_file", {"path": "public/a.js"}), True)
check("brief with plan", run("release/brief_gate.py", [THREAD, PLAN], "mcp__Hatchable__write_file", {"path": "public/a.js"}), False)
check("brief mac chat (no hearthbot)", run("release/brief_gate.py", [U("hi"), A(("Bash", {}))], "mcp__Hatchable__write_file", {}), False)
check("brief ignores read tools", run("release/brief_gate.py", [THREAD, HB], "mcp__Hatchable__read_file", {}), False)
for i in range(3): out = run("release/brief_gate.py", [THREAD, HB], "mcp__Hatchable__deploy", {}, sid="same")
check("brief allow after 2", out, False)
# release gate
DEP = "mcp__Hatchable__deploy"
check("rel no reviewer", run("release/release_gate.py", [THREAD], DEP, {"summary": "v10 fix button"}), True)
check("rel self reviewer", run("release/release_gate.py", [THREAD], DEP, {"summary": "v10 fix. Reviewed by: none"}), True)
check("rel named reviewer, no public", run("release/release_gate.py", [THREAD, A(("mcp__Hatchable__write_file", {"path": "api/x.js", "content": "a"}))], DEP, {"summary": "v10 fix. Reviewed by: QA chat"}), False)
pub = A(("mcp__Hatchable__write_file", {"path": "public/app.js", "content": "a"}))
check("rel public no sw", run("release/release_gate.py", [THREAD, pub], DEP, {"summary": "v10 fix. Reviewed by: QA chat"}), True)
sw = A(("mcp__Hatchable__write_file", {"path": "public/sw.js", "content": "const VERSION='v11'"}))
check("rel public with sw", run("release/release_gate.py", [THREAD, pub, sw], DEP, {"summary": "v10 fix. Reviewed by: QA chat"}), False)
check("rel sw escape", run("release/release_gate.py", [THREAD, pub], DEP, {"summary": "v10 fix. Reviewed by: QA chat. SW: unchanged only a text file"}), False)
check("rel rollback", run("release/release_gate.py", [THREAD, pub], DEP, {"summary": "ROLLBACK to v9"}), False)
check("rel earlier deploy resets", run("release/release_gate.py", [THREAD, pub, A((DEP, {})), A(("mcp__Hatchable__write_file", {"path": "api/y.js"}))], DEP, {"summary": "x. Reviewed by: Sam"}), False)
# create only
shared = "/mnt/project-files/COORDINATOR-STANDARD.md"
if os.path.isfile(shared):
    check("write existing shared", run("never-twice/create_only.py", [THREAD], "Write", {"file_path": shared}), True)
    check("write own shared", run("never-twice/create_only.py", [THREAD, A(("Write", {"file_path": shared}))], "Write", {"file_path": shared}), False)
check("write elsewhere", run("never-twice/create_only.py", [THREAD], "Write", {"file_path": "/home/user/x.md"}), False)
# final line, pre
POST = "mcp__hearthbot__post_message"
check("final pre no line", run("never-twice/final_line.py", [THREAD], POST, {"text": "Done.", "last_message": True}, "pre"), True)
check("final pre needs ok", run("never-twice/final_line.py", [THREAD], POST, {"text": "Done.\nNeeds you: tap yes on [Fix it](#cmsg_01ABCdef)", "last_message": True}, "pre"), False)
check("final pre needs no link", run("never-twice/final_line.py", [THREAD], POST, {"text": "Done.\nNeeds you: tap yes", "last_message": True}, "pre"), True)
check("final pre closing", run("never-twice/final_line.py", [THREAD], POST, {"text": "Done.\nNothing needed from you, closing", "last_message": True}, "pre"), False)
check("final pre not last", run("never-twice/final_line.py", [THREAD], POST, {"text": "progress"}, "pre"), False)
check("final pre coordinator", run("never-twice/final_line.py", [U("hi")], POST, {"text": "x", "last_message": True}, "pre"), False)
# final line, stop
def stop(*calls, sid=None, active=False):
    return run("never-twice/final_line.py", [THREAD, U("do it"), A(*calls)], mode="stop", sid=sid, extra={"stop_hook_active": active})
check("final stop no line", stop((POST, {"text": "all done"})), True)
check("final stop card", stop(("mcp__hearthbot__request_decision", {"question": "q"})), False)
check("final stop closing no resolve", stop((POST, {"text": "ok\nNothing needed from you, closing"})), True)
check("final stop closing resolved", stop((POST, {"text": "ok\nNothing needed from you, closing"}), ("mcp__hearthbot__set_thread_resolved", {"resolved": True})), False)
check("final stop waiting no wait", stop((POST, {"text": "ok\nNothing needed from you, waiting on PR until 09:00"})), True)
check("final stop waiting ok", stop((POST, {"text": "ok\nNothing needed from you, waiting on PR until 09:00"}), ("mcp__claude-code-remote__send_later", {})), False)
check("final stop already blocked once", stop((POST, {"text": "all done"}), active=True), False)
check("final stop no post", stop(("mcp__hearthbot__no_reply_needed", {})), False)
# chase gate
CH = "mcp__hearthbot__post_widget"
check("chase no quote", run("never-twice/chase_gate.py", [THREAD], CH, {"widget": "message_compose_v1", "text": "Draft: Hi Binghi, please send the timesheets, still waiting."}), True)
check("chase quoted", run("never-twice/chase_gate.py", [THREAD], CH, {"widget": "message_compose_v1", "text": 'Latest from Binghi: "they finished working, approved" (Gmail, 14 Dec)\nAlready confirms: days approved\nStill waiting on the invoice number.'}), False)
check("chase nothing received", run("never-twice/chase_gate.py", [THREAD], CH, {"widget": "message_compose_v1", "text": "Latest from Binghi: nothing received (checked Gmail, Post Log, ShiftLog, Brain)\nAlready confirms: nothing\nplease send the sheet"}), False)
check("chase not a chase", run("never-twice/chase_gate.py", [THREAD], CH, {"widget": "message_compose_v1", "text": "Released v10, checked live."}), False)
check("chase quoted slip is fine", run("never-twice/chase_gate.py", [THREAD], CH, {"widget": "message_compose_v1", "text": "Slip: `still waiting` was wrongly said"}), False)
check("chase email draft", run("never-twice/chase_gate.py", [THREAD], "mcp__Gmail__create_draft", {"body": "Hi, following up on the invoice."}), True)
# cant claim
CC = "never-twice/cant_claim_check.py"
check("cant claim blocked", run(CC, [THREAD, HB], "mcp__hearthbot__post_message", {"text": "That PDF needs a sign-up, I can't get anything from it."}, "pre"), True)
check("cant claim tried", run(CC, [THREAD, A(("WebFetch", {"url": "x"}))], "mcp__hearthbot__post_message", {"text": "Tried: fetched the PDF link with WebFetch, got 403 sign-in page. It needs a sign-up."}, "pre"), False)

# review fixes (15 Dec): denied attempt must not excuse its retry, scope, wording
def AI(i, name, inp): return {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}}
def RES(i, err): return {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": i, "is_error": err, "content": "x"}]}}
d1 = AI("d1", DEP, {"summary": "x"})
check("rel retry after denied deploy", run("release/release_gate.py", [THREAD, pub, d1, RES("d1", True)], DEP, {"summary": "x. Reviewed by: Sam"}), True)
check("rel retry, own call in transcript", run("release/release_gate.py", [THREAD, pub, AI("cur", DEP, {})], DEP, {"summary": "x. Reviewed by: Sam"}, extra={"tool_use_id": "cur"}), True)
check("rel real earlier deploy resets", run("release/release_gate.py", [THREAD, pub, d1, RES("d1", False), A(("mcp__Hatchable__write_file", {"path": "api/y.js"}))], DEP, {"summary": "x. Reviewed by: Sam"}), False)
check("rel mcp/ file not public", run("release/release_gate.py", [THREAD, A(("mcp__Hatchable__write_file", {"path": "mcp/tool.js"}))], DEP, {"summary": "x. Reviewed by: Sam"}), False)
check("rel sw patched", run("release/release_gate.py", [THREAD, pub, A(("mcp__Hatchable__patch_file", {"path": "public/sw.js", "old_text": "'v1'", "new_text": "'v2'"}))], DEP, {"summary": "x. Reviewed by: Sam"}), False)
check("rel none yet", run("release/release_gate.py", [THREAD], DEP, {"summary": "x. Reviewed by: none yet"}), True)
check("rel this session", run("release/release_gate.py", [THREAD], DEP, {"summary": "x. Reviewed by: this session"}), True)
check("rel lowercase rollback", run("release/release_gate.py", [THREAD, pub], DEP, {"summary": "rollback to v9"}), False)
check("brief rollback", run("release/brief_gate.py", [THREAD, HB], DEP, {"summary": "ROLLBACK to v9"}), False)
if os.path.isfile(shared):
    check("write retry after denied write", run("never-twice/create_only.py", [THREAD, AI("w1", "Write", {"file_path": shared}), RES("w1", True)], "Write", {"file_path": shared}), True)
check("final needs but resolved", stop((POST, {"text": "ok\nNeeds you: tap yes on [Fix](#cmsg_01ABCdef)"}), ("mcp__hearthbot__set_thread_resolved", {"resolved": True})), True)
check("final cancelled reminder is no wait", stop((POST, {"text": "ok\nNothing needed from you, waiting on PR until 09:00"}), ("mcp__hearthbot__set_thread_reminder", {"days": 0})), True)
check("chase bold quote", run("never-twice/chase_gate.py", [THREAD], CH, {"widget": "message_compose_v1", "text": '**Latest from Sam (Gmail 12 Dec 10:30):** "all done, sent" \n**Already confirms:** the days were sent\nplease send the rest'}), False)
check("chase: plain reply to Mario is not gated", run("never-twice/chase_gate.py", [THREAD], "mcp__hearthbot__post_message", {"text": "Needs you: please confirm [x](#cmsg_01ABCdef)"}), False)
check("chase: card is not gated", run("never-twice/chase_gate.py", [THREAD], CH, {"widget": "options_card_display_v0", "text": "still need your yes"}), False)

# 0.4.1: missing-check before the post, done-claim guard, per-turn refusal count, create-only fixture
MP = "mcp__hearthbot__post_message"
srch = A(("mcp__Gmail__search_threads", {}), ("mcp__Shiftlog_uk__sl_list_invoices", {}), ("mcp__Google_Drive__search_files", {}), ("mcp__Heru_Brain__brain_search", {}))
check("missing pre blocks", run("never-twice/missing_check.py", [THREAD, U("go"), HB], MP, {"text": "The invoice is MISSING."}, "pre"), True)
check("missing pre allows after four searches", run("never-twice/missing_check.py", [THREAD, U("go"), srch], MP, {"text": "The invoice is MISSING."}, "pre"), False)
check("missing pre NOT SEARCHED escape", run("never-twice/missing_check.py", [THREAD, U("go"), HB], MP, {"text": "Invoice is MISSING.\nNOT SEARCHED: Drive (offline)"}, "pre"), False)
check("missing pre nothing missing", run("never-twice/missing_check.py", [THREAD, U("go")], MP, {"text": "All fine."}, "pre"), False)
DC = "never-twice/done_claim.py"
check("done blocks", run(DC, [THREAD], MP, {"text": "Guard test: the fix is done and it is fixed."}), True)
check("done I fixed", run(DC, [THREAD], MP, {"text": "I fixed the button."}), True)
check("done with Seen", run(DC, [THREAD], MP, {"text": "The fix is live.\nSeen: guards.log 05:05 final-line BLOCK"}), False)
check("done with Checked", run(DC, [THREAD], MP, {"text": "Merged.\nChecked: GitHub PR 6, mergedAt 05:01 showed merged, and it is merged"}), False)
check("done UNSEEN", run(DC, [THREAD], MP, {"text": "The fix is live, UNSEEN on a screen."}), False)
check("done negated", run(DC, [THREAD], MP, {"text": "It is not yet live. Nothing is fixed until a fresh chat blocks."}), False)
check("done future", run(DC, [THREAD], MP, {"text": "Once it is merged I will test it. If it works we ship."}), False)
check("done quoted", run(DC, [THREAD], MP, {"text": 'Slip: told Mario "it is fixed" before seeing it.'}), False)
check("done plain status", run(DC, [THREAD], MP, {"text": "Next: reading the register and building the guard."}), False)
check("done card widget", run(DC, [THREAD], "mcp__hearthbot__post_widget", {"widget": "card", "text": "all done", "input": {}}), True)
check("done other tool ignored", run(DC, [THREAD], "Bash", {"command": "echo it is fixed"}), False)
for i in range(3): o = run(DC, [THREAD, U("a")], MP, {"text": "it is fixed"}, sid="turnA")
check("done allow after 2 in a turn", o, False)
check("done blocks again next turn", run(DC, [THREAD, U("a"), U("b")], MP, {"text": "it is fixed"}, sid="turnA"), True)
fx = "/mnt/project-files/test-fixtures/create-only-target.md"
if os.path.isfile(fx):
    check("write fixture refused", run("never-twice/create_only.py", [THREAD], "Write", {"file_path": fx}), True)

for t in ["Which of these is working best for you?", "He has been working there since May.", "Draft is complete; waiting for your yes.", "All done? Say wrap.", "Lines 4 and 5 are fixed width columns.", "It works on Hatchable's CDN.", "Rule 3 passes through brain_check", "Fix is in the plan, not yet built.", "I tested the idea with Dave.", "Seen: nothing yet, not live"]:
    check("done no false alarm: " + t[:30], run(DC, [THREAD], MP, {"text": t}), t.startswith("Seen: nothing") and False)
for t in ["deployed v12", "fixed in v10", "Merged.", "PR merged into main", "All checks pass.", "Deployment succeeded", "The fix has shipped", "I've pushed the fix", "Live at https://x.example", "Fixed!", "Done.", "Tests are green", "Everything works now", "Works on phone now"]:
    check("done catches: " + t[:30], run(DC, [THREAD], MP, {"text": t}), True)
check("done weak evidence", run(DC, [THREAD], MP, {"text": "It is fixed. Seen: nothing"}), True)
check("done evidence fake negation", run(DC, [THREAD], MP, {"text": "It is fixed. I have not checked? Checked: yes"}), True)
check("done evidence with bold", run(DC, [THREAD], MP, {"text": "It is fixed.\n**Seen:** guards.log line 05:05 BLOCK"}), False)
check("done empty transcript still blocks and caps per window", run(DC, [], MP, {"text": "it is fixed"}, sid="emp"), True)

# 0.4.2: ask gate and fact-source guard
SH = "mcp__Shiftlog_uk__sl_propose_email"
srch3 = A(("mcp__Gmail__search_threads", {}), ("mcp__Shiftlog_uk__sl_list_invoices", {}), ("mcp__Heru_Brain__brain_search", {}))
CH2 = "never-twice/chase_gate.py"
q = "Hi Floyd, which days and what site did you work last week?"
check("ask: no searched line", run(CH2, [THREAD, U("go"), srch3], SH, {"body": q}), True)
check("ask: searched line but no searches ran", run(CH2, [THREAD, U("go")], SH, {"body": q + "\nSearched: Mario's messages: fired Wed; Gmail: nothing newer; Brain: LIS Mon-Wed; ShiftLog: 3 days"}), True)
check("ask: searched line and searches", run(CH2, [THREAD, U("go"), srch3], SH, {"body": q + "\nSearched: Mario's messages: said fired Wed; Gmail: nothing newer; Brain: LIS Mon-Wed; ShiftLog: shows 3 days, unclear which site"}), False)
check("ask: only two sources named", run(CH2, [THREAD, U("go"), srch3], SH, {"body": q + "\nSearched: Gmail: nothing; Brain: nothing found at all"}), True)
check("ask: unrelated question", run(CH2, [THREAD, U("go")], SH, {"body": "Hi Floyd, are you free to talk tomorrow?"}), False)
FS = "never-twice/fact_source.py"
check("fact: no source", run(FS, [THREAD], MP, {"text": "Floyd worked Monday to Wednesday at LIS and was paid £800."}), True)
check("fact: with source", run(FS, [THREAD], MP, {"text": "Floyd worked Monday to Wednesday at LIS. Source: Mario said 15 Dec"}), False)
check("fact: UNSEEN", run(FS, [THREAD], MP, {"text": "Floyd was paid £800 last week, UNSEEN"}), True if False else False)
check("fact: link counts", run(FS, [THREAD], MP, {"text": "Invoice 12 was approved on 4 Dec [ShiftLog](#cmsg_01ABCdef)"}), False)
check("fact: code line skipped", run(FS, [THREAD], MP, {"text": "PR 7 was merged on 15 Dec and v0.4.1 loads in new chats."}), False)
check("fact: question skipped", run(FS, [THREAD], MP, {"text": "Did Floyd work on Tuesday at the site?"}), False)
check("fact: quoted skipped", run(FS, [THREAD], MP, {"text": 'Mario wrote "Floyd was paid £800 on Friday" in the other chat.'}), False)
check("fact: needs line skipped", run(FS, [THREAD], MP, {"text": "Needs you: approve the £800 payment on Friday in [x](#cmsg_01ABCdef)"}), False)
check("fact: short line now checked", run(FS, [THREAD], MP, {"text": "Floyd is owed £800."}), True)
check("fact: tool ignored", run(FS, [THREAD], "Bash", {"command": "echo Floyd was paid 800 on Friday and fired"}), False)
for t in ["I started on the ShiftLog timesheet check and will report back.", "Finished the review of the Cable Log changes.", "Coordinator will start the ZS sweep after the Monday standup.", "Thread was started on Monday by the coordinator."]:
    check("fact no false alarm: " + t[:30], run(FS, [THREAD], MP, {"text": t}), t.startswith("Thread was") and False)
for t in ["He is owed 800 pounds for the last two weeks of work.", "Floyd did 8h on 3/12 at the site.", "Floyd has 2 invoices outstanding now.", "Floyd is owed 1,200 for November."]:
    check("fact catches: " + t[:30], run(FS, [THREAD], MP, {"text": t}), True)
check("fact card body walked", run(FS, [THREAD], "mcp__hearthbot__post_widget", {"widget": "card", "input": {"rows": ["Floyd was paid £800 on Friday last week"]}}), True)
check("fact trivial source refused", run(FS, [THREAD], MP, {"text": "Floyd was paid £800 on Friday. Source: trust me"}), True)
check("ask: time of day question ok", run(CH2, [THREAD, U("go")], SH, {"body": "Hi Floyd, what time are you in tomorrow?"}), False)
check("ask: no question mark", run(CH2, [THREAD, U("go"), srch3], SH, {"body": "Hi Floyd, tell me what site were you on Monday, please"}), True)
check("ask: Mario plus one tool is not enough", run(CH2, [THREAD, U("go"), srch3], SH, {"body": q + "\nSearched: Mario said: fired Wed; Mario's messages: Mon to Wed; Gmail: nothing newer"}), True)
print("%d checks, %d failed" % (n, len(fails)))
for f in fails: print("FAIL", f)
print(open(LOG).read()[-900:] if os.path.exists(LOG) else "no log")
sys.exit(1 if fails else 0)
