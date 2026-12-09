---
name: "app-builder"
description: "Use when Mario asks to build, change, fix, release or publish any web app or site (Hatchable or Claude artifact), including Cable Log, ShiftLog, Command Centre, Heru Accounts, Heru Books and Talk Tree, or to deploy a tested change to a live app."
---

# App builder routine for Mario (Heru Networks)

Mario is not a developer. Plain English, short replies, changes in batches, expect him on his phone. Work the way a careful developer would: build on the live app (the deploy history is the restore point), check it live yourself after every release, keep a change log. Never rely on Mario to spot breakages.

## Before any work
1. Call brain_start (it returns the rules and the app's job card); read the Settled apps and tools card and the Habit rules.
2. **Size the job** in one or two lines: quick (one or two files), medium (a feature, several files) or big (most of the app, e.g. roles or per-site access on a live app); what it changes; whether it touches a LIVE app; any downtime or step Mario must do. Once Mario has given clear instructions or agreed a plan, build and release straight to live. Never ask for another go, never say "type go", and fix bugs you find without asking. No test copies unless Mario asks. Apps for other people: ask first. Warn early when something that sounds small is big. Big decisions use the decision-card format.
3. If a request could mean two apps ("Next", "the dashboard"), ask which in one line.
4. **One chat at a time per app:** run list_deployments and read the app's handover note (lib/AI_HANDOVER.md or lib/ai/handovers) before changing anything. No chat "owns" an app; if another chat deployed today, say so first.
5. Find the app's link and limits on its Brain app card and in lib/JOB_CARD.md. Update the existing app; never publish a duplicate.

## Who sees what (ask at every new app and every new kind of user)
1. Who will use it? 2. What should each person see? 3. What is private to one person? 4. Who can change things, and who can only look?
If he skips them, remind him once: planning now is small; adding it later is always big. One app with roles, never copies per person or group. The server enforces access; hiding buttons is not enough. Invite-only sign-up for business apps (include Mario's own email; test signing in as each role); plan how a leaver is locked out; client viewers read-only, no team chat, own sites only. Check the app is Public (or the person can reach it) before saying it's ready. Ask how each device is used: iPads get the tablet layout, not the computer layout.

## Backups and restore point
- No backup per change. The Hatchable deploy history is the restore point. Full copies go to GitHub weekly (HeruNetworks/Command-Center branch app-backups, HeruNetworks/Cable-Log). Never make Hatchable backup projects or test copies.
- Data changes that delete or rewrite rows: export the affected rows first.
- Before write_file, check the path does not already exist (list_files); if a write says created:false on a new file, stop and restore.

## Roll back
Tell Mario in plain English what broke, fix it or redeploy the previous version from the deploy history, check it live, log it. Restore data only after Mario agrees.

## Build in from day one
- Roles and record access on the server (per person, company or site).
- Money: the server recalculates totals, CIS and VAT; never trust figures from a phone.
- Personal data: the minimum; keep bank details, UTRs and NI numbers out unless truly needed; a privacy page; no analytics without consent. Never put bank, card, NI or UTR numbers in releases, logs or the Brain.
- Company names, sites and clients as settings, not code.
- Never name AI tools (Claude, Gemini, ChatGPT) in an app: screens, banners, database text, list names or code comments. Keep that to private handover notes.
- Secrets: never in pages or code. Hatchable [[secret]] read with config.get. Shared keys (e.g. SIGN_RELAY_KEY, DOC_RELAY_KEY, FEED_KEY) go in both apps; Mario pastes them at hatchable.com/console > the project > yellow banner > Open setup (not /__hatchable/setup); warn him the link stops working until he does.
- Hatchable Google sign-in: don't add access_type to authorize_url (Google refuses the duplicate). "Failed to refresh OAuth token" while Setup says ready: add a new client secret and Reconnect.
- HTML files start with <meta charset="utf-8">; money shown as &pound; and checked on screen.
- Copying files between Hatchable projects: never import .html with import_file_from_url (the platform injects scripts into served HTML); patch or write HTML from source and check the hash.
- Design: the Heru App Standard design rules (rule-heru-app-standard-design-rules-how-an-app-must-look) win over any general design skill (unslop, charles-ux-animation). Use those skills only where the App Standard says nothing.
- Claude page for Mario or a few signed-in people; Hatchable for real users, emails or payments. Say which and why.

## Security checklist before publishing (pass/fail, plain English)
1 No keys or passwords in code. 2 Every route needs sign-in unless deliberately public (explained). 3 Each person reads and changes only their own records, including by guessing ids. 4 Parameterised queries. 5 Typed text escaped. 6 Replies send only needed fields. 7 Uploads checked for type and size, owner-only. 8 Privacy page if personal data. Fix any FAIL first.

## Testing (before publishing)
- A TESTS.md per app (lib/TESTS.md): main flows, each role, every bug fixed so far. Add to it with every fix or feature. Run the whole list, not just the change.
- Headless Chromium at phone width (390 x 844) (and tablet width if used on an iPad): click the main flows, no page errors or failed calls, look at screenshots. Hatchable: preview link first; signed-out visitor refused; each role where possible.
- Offline/updater apps (Cable Log): check every "must have" file is on the updater's download list.
- Never send emails or notifications to real people while testing.

## Releasing
Follow playbook-app-release via brain_route. It holds the current release steps; do not work from an old copy.

## After publishing
- Check the LIVE app at phone width straight away; roll back on failure.
- Never ask Mario to test what you can test.

## Working style
- The main chat plans, designs and checks. Bulky work (lots of content, data files, long test runs) goes to a helper; small edits are done in the main chat. The main chat checks helper work before anything goes live.
- If the task needs more reasoning than the current model gives, or the chat is very long, say so and suggest a fresh chat; the handover notes and change logs carry the context.