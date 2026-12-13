# Heru mods

Small Claude Code mods for Heru Networks.

- **model-switch**: one-tap model switch (Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2) with effort set to medium, plus /opus, /sonnet, /haiku, /fable and /models.

Install:

```
/plugin install model-switch --marketplace HeruNetworks/claude-mods
```

Or from a shell (used by the cloud environment's setup script):

```
claude plugin marketplace add HeruNetworks/claude-mods
claude plugin install model-switch@heru-mods
```

## heru-brain

Every Claude Code chat starts briefed and is recorded, by code:

- On the first message the chat is registered with the Heru Brain, renamed to its dated title, and given the briefing (company facts, hard lines, what is waiting, the last 48 hours, live app versions).
- Each message, each final reply and each app release is saved to the Brain's recorder.

It uses the chat's own Heru Brain connector, so it holds no keys. Without that connector it does nothing.

`claude plugin install heru-brain@heru-mods`

The plugin also loads these guards in every chat (they fail open on any error; end-of-turn checks block once):

- **resolve guard**: a chat cannot be closed unless its last message was read in the same turn (logs to `slip-ups/resolve-guard.log`).
- **paste guard**: a message passed to another chat must start with the quoted words and not auto-attach (logs to `slip-ups/paste-guard.log`; escape `[no-quote: reason]`).
- **apology check**: a reply saying "my mistake", "I was wrong", "I got that wrong", "my error" or "slip-up" must log it in the slip-ups register first.
- **missing-claim check**: saying something is MISSING needs Gmail, ShiftLog, Drive and the Brain searched in the same turn.
- **list guard** (0.3.0): a "Needs you" list or a bulleted list of chats must link every chat, say what Mario does there and carry a Live line.
- **claim-read check** (0.3.0): saying a linked chat is finished, idle or blocked needs that chat read in the same turn.
- **slip brief** (0.3.0): every new chat is shown the last 48 hours of slips at the start.
- **checked line** (0.3.0): a money or sent/paid claim needs a "Checked:" line.
- **release gates** (0.3.0): a deploy needs a one-line description, and a passed phone, iPad and computer screen check in the last 90 minutes (`tools/screen-check.js`) or "NO UI: reason" in the description.

From 0.3.0 every one of these writes its decisions to `slip-ups/guards.log` in the project files, so a guard with no lines can be seen to be dead. Chats opened inside the Command-Center, Cable-Log or Shift-Log folders also load the older repo copies, so a block there can show twice.

From 0.3.0 the apology check, missing-claim check and checked line also read what the chat POSTED (post_message / post_widget), which is what Mario sees in project chats, not only typed text. The missing-claim check skips claims that are plainly about code (a file, a 404, a test); MISSING in capitals always counts. These three run at the end of a turn, so they catch a bad post after it went out and make the chat correct it in the same turn.
