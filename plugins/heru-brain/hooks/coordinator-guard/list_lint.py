#!/usr/bin/env python3
"""Blocks a coordinator project-chat LIST of chats that is badly formed. Plain code.
Hook: PreToolUse on post_message / post_widget (text or body only). Exit 2 = block. Any internal error = allow (never stall a thread).
A post is a LIST only if: its first line starts 'Needs you' / 'Waiting on you', OR it has 2+ chat links (#cmsg_), OR 2+ bullets that say chat/thread.
Checks on a LIST: every #cmsg link title exact (vs fresh snapshot); every line with a link has an action (3+ words after a dash or 'Do:');
 all chat-ish bullets have a link; if header is 'Needs you', every unresolved blocked chat is listed and a 'Live:' line is present.
"""
import sys, re, json, os, time
import os as _o, sys as _s
_s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
try:
    from _glog import glog
except Exception:
    def glog(*a, **k): pass
SNAP=os.environ.get('HERU_SNAPSHOT','/mnt/project-files/hooks/coordinator-guard/snapshot.json')
LINK=re.compile(r'\[((?:[^\[\]]|\[[^\]]*\])+)\]\(#(cmsg_[A-Za-z0-9]+)\)')
norm=lambda s: re.sub(r'[*_`]','',s.replace('’',"'").replace('‘',"'")).strip().lower()
def text_of(raw):
    try:
        j=json.loads(raw); ti=j.get('tool_input',j)
        return ti.get('text') or ti.get('body') or ''
    except Exception: return raw
def check(txt):
    if txt.strip().startswith('[guard-skip]'): return []
    lines=txt.splitlines()
    links=LINK.findall(txt)
    chatb=[l for l in lines if re.match(r'\s*([-*•|]|\d+[.)])\s*',l) and re.search(r'\b(chats?|threads?)\b',l,re.I)]
    head=bool(re.match(r'\s*[*#_ ]*(needs you|waiting on you)',txt,re.I))
    bul=[l for l in lines if re.match(r'\s*([-*•|]|\d+[.)])\s+',l)]
    head=head and len(bul)>=2  # a one-line question that opens 'Waiting on you' is not a list
    if not (head or len(links)>=2): return []
    errs=[]; snap=None; glog('list-guard','checked')
    try:
        if os.path.exists(SNAP):
            if time.time()-os.path.getmtime(SNAP)<600:
                d=json.load(open(SNAP)); snap={s['thread_id']:s for s in (d.get('sessions',d) if isinstance(d,dict) else d)}
            elif head: errs.append('snapshot older than 10 min: run list_threads, save to snapshot.json, run sweep.py, then post')
        elif head: errs.append('no snapshot.json: run list_threads and sweep.py first')
    except Exception: snap=None
    listed=set(i for _,i in links)
    for ln in lines:
        m=LINK.findall(ln)
        if m:
            for title,tid in m:
                if snap is not None:
                    if tid not in snap: errs.append(f'unknown chat id ...{tid[-8:]}')
                    elif norm(snap[tid]['title'])!=norm(title): errs.append(f'title not exact: "{title[:40]}" is really "{snap[tid]["title"][:40]}"')
            rest=LINK.sub('',ln)
            act=re.split(r'\s[-–—]\s|Do:|\|',rest,maxsplit=1)[-1] if re.search(r'\s[-–—]\s|Do:|\|',rest) else ''
            if (head or re.match(r'\s*([-*•|]|\d+[.)])\s*',ln)) and len(re.findall(r'[A-Za-z]{2,}',act))<3: errs.append('no "what Mario does there": '+ln.strip()[:70])
    for b in (chatb if head else []):
        if not LINK.search(b): errs.append('chat named with no link: '+b.strip()[:70])
    if head:
        if snap is not None:
            miss=[s['title'] for i,s in snap.items() if s.get('state')=='blocked' and not s.get('resolved') and i not in listed]
            if miss: errs.append(f'{len(miss)} blocked chats missing: '+'; '.join(m[:35] for m in miss[:6]))
        if not re.search(r'Live:\s*\d',txt): errs.append('missing "Live: HH:MM, N blocked" line')
    return errs
def main():
    try: raw=sys.stdin.read() if len(sys.argv)<2 else open(sys.argv[1]).read(); errs=check(text_of(raw))
    except Exception as e: sys.stderr.write(f'guard error (allowed): {e}\n'); return 0
    if errs: glog('list-guard','BLOCK',errs[0])
    if errs:
        msg='BLOCKED by list guard:\n- '+'\n- '.join(errs)+'\nFix the list and post again.'
        if len(sys.argv)<2: print(json.dumps({'hookSpecificOutput':{'hookEventName':'PreToolUse','permissionDecision':'deny','permissionDecisionReason':msg}})); return 0
        sys.stderr.write(msg+'\n'); return 2
    return 0
sys.exit(main())
