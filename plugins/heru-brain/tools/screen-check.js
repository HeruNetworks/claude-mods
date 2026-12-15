#!/usr/bin/env node
/* Screen check (Mario, 5 Dec 2026): every UI change is looked at on a PHONE, an IPAD and a COMPUTER before it is released.
   Loads a screen read-only at 412x915, 820x1180 and 1280x860, takes a screenshot of each, and fails on a console error, a page error,
   a 5xx answer, raw SQL or error text on screen, or a page wider than the screen (sideways scroll).
   On a pass it writes /tmp/heru-screen-check.json, which the deploy hook (hooks/release/screen-check.py in this plugin) looks for.
   Look only: --click is for navigation (tabs, rows). A click on a button whose text says Approve, Pay, Send, Save, Delete, Mark, Submit, Query is refused.
   Preview a draft: add --override /new/office.js=./office-draft.js (any number).
   Use:  node tools/screen-check.js --app shiftlog --url https://www.shiftlog.uk/new/ --state state.json --click '[data-act="o:tab"][data-v="ts"]' --out ./shots
   Need playwright (preinstalled in cloud chats). Exit 0 = pass, 1 = fail. */
const fs = require('fs'), path = require('path');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.error('playwright not found'); process.exit(2); }
const a = process.argv.slice(2), arg = (k, d) => { const i = a.indexOf('--' + k); return i >= 0 ? a[i + 1] : d; }, all = k => a.reduce((r, x, i) => (x === '--' + k && a[i + 1] ? r.concat(a[i + 1]) : r), []);
const app = arg('app', 'app'), url = arg('url'), state = arg('state'), out = arg('out', '/tmp/heru-shots'), clicks = all('click'), overrides = all('override').map(x => x.split('=')), waitMs = Number(arg('wait', 3500));
if (!url) { console.error('need --url'); process.exit(2); }
const VIEWS = [['phone', 412, 915, { hasTouch: true, isMobile: true }], ['ipad', 820, 1180, { hasTouch: true, isMobile: true }], ['computer', 1280, 860, {}]];
const BAD_TEXT = /(relation "[^"]+" does not exist|SQLSTATE|syntax error at|Unexpected token|undefined is not|\[object Object\]|NaN%|Internal Server Error|Cannot read properties)/i;
const DENY = /\b(approve|pay|paid|send|save|delete|remove|mark|submit|query|schedule|reject|sign out|sign in|confirm)\b/i;
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(); const results = []; let fail = false;
  for (const [name, w, h, extra] of VIEWS) {
    const ctx = await b.newContext(Object.assign({ viewport: { width: w, height: h }, storageState: state && fs.existsSync(state) ? state : undefined, serviceWorkers: 'block' }, extra));
    const p = await ctx.newPage(), problems = [];
    p.on('console', m => { if (m.type() === 'error' && !/favicon|manifest|Failed to load resource: net::ERR/i.test(m.text())) problems.push('console: ' + m.text().slice(0, 160)); });
    p.on('pageerror', e => problems.push('page error: ' + String(e.message).slice(0, 160)));
    p.on('response', r => { if (r.status() >= 500) problems.push(r.status() + ' ' + r.url().slice(0, 120)); });
    /* --override /new/office.js=./draft.js : preview a draft file on the real signed-in app, before release. Service workers are blocked so the draft is what loads. */
    for (const [u, f] of overrides) await p.route(x => new URL(x).pathname === u, r => r.fulfill({ path: f, contentType: u.endsWith('.css') ? 'text/css' : 'application/javascript', headers: { 'cache-control': 'no-store' } }));
    try {
      await p.goto(url, { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(waitMs);
      for (const sel of clicks) {
        const el = p.locator(sel).first();
        if (!(await el.count())) { problems.push('nothing to click: ' + sel); continue; }
        const t = ((await el.innerText().catch(() => '')) || '').trim();
        if (!/o:(open|tab|wk|filter)|data-nav/.test(sel) && DENY.test(t)) { problems.push('refused to click an action button: ' + t.slice(0, 40)); continue; }
        await el.click({ timeout: 8000 }).catch(e => problems.push('click failed: ' + sel)); await p.waitForTimeout(2500);
      }
      const body = await p.innerText('body').catch(() => ''); const bad = body.match(BAD_TEXT); if (bad) problems.push('error text on screen: ' + bad[0]);
      const wide = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth); if (wide > 2) problems.push('page is ' + wide + 'px wider than the screen');
      if (/login|sign in with your email/i.test(body.slice(0, 400)) && state) problems.push('landed on the sign-in page: the saved login did not work');
      await p.screenshot({ path: path.join(out, app + '-' + name + '.png'), fullPage: false });
    } catch (e) { problems.push('could not load: ' + e.message.slice(0, 120)); }
    results.push({ view: name, problems }); if (problems.length) fail = true; await ctx.close();
  }
  await b.close();
  results.forEach(r => console.log((r.problems.length ? 'FAIL ' : 'ok   ') + r.view + (r.problems.length ? ': ' + r.problems.join(' | ') : '')));
  if (!fail) fs.writeFileSync('/tmp/heru-screen-check.json', JSON.stringify({ app, url, at: Date.now(), views: VIEWS.map(v => v[0]), shots: out }));
  console.log(fail ? 'SCREEN-CHECK FAIL' : 'SCREEN-CHECK PASS phone ipad computer (' + out + ')'); process.exit(fail ? 1 : 0);
})();
