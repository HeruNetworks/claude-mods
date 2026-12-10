"""Heru Assistant helper: persistent memory, Asks ledger reader, offline Brain search.
Plain Python 3, standard library only, no model needed. Everything is code so figures never come from a model.
"""
import json, os, re, time, shutil, datetime

HOME = os.environ.get("HERU_ASSISTANT_HOME", os.path.expanduser("~/Documents/Heru Assistant"))
MEM_DIR = os.path.join(HOME, "memory")
MEM_FILE = os.path.join(MEM_DIR, "MEMORY.md")
FACTS = os.path.join(MEM_DIR, "facts.jsonl")
LEDGER = os.path.join(MEM_DIR, "ledger.md")
BRAIN_DIR = os.environ.get("HERU_BRAIN_DIR", os.path.join(HOME, "brain-offline"))
CAP = 4000  # bytes kept in MEMORY.md; older lines roll to archive/

def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

# ---- 1. memory ----
def remember(fact, source, kind="fact"):
    """Add one dated, sourced line. kind='correction' (Mario's words) always wins when shown."""
    if not fact.strip() or not source.strip():
        raise ValueError("a fact needs text and a source")
    os.makedirs(MEM_DIR, exist_ok=True)
    row = {"t": _now(), "kind": kind, "fact": fact.strip(), "source": source.strip()}
    with open(FACTS, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    _rebuild()
    return row

def _rows():
    if not os.path.exists(FACTS):
        return []
    out = []
    for line in open(FACTS, encoding="utf-8"):
        line = line.strip()
        if line:
            try: out.append(json.loads(line))
            except ValueError: pass  # a torn line never breaks start-up
    return out

def _line(r):
    tag = "CORRECTION " if r["kind"] == "correction" else ""
    return f"- [{r['t']}] {tag}{r['fact']} (source: {r['source']})"

def _rebuild():
    rows = _rows()
    rows.sort(key=lambda r: (r["kind"] != "correction", r["t"]), reverse=False)
    corr = [r for r in rows if r["kind"] == "correction"]
    rest = sorted([r for r in rows if r["kind"] != "correction"], key=lambda r: r["t"], reverse=True)
    keep, spill, size = [], [], 0
    for r in corr + rest:
        n = len(_line(r).encode()) + 1
        if size + n <= CAP or r["kind"] == "correction":
            keep.append(r); size += n
        else:
            spill.append(r)
    if spill:
        os.makedirs(os.path.join(MEM_DIR, "archive"), exist_ok=True)
        with open(os.path.join(MEM_DIR, "archive", datetime.date.today().isoformat() + ".md"), "a", encoding="utf-8") as f:
            for r in spill: f.write(_line(r) + "\n")
        with open(FACTS, "w", encoding="utf-8") as f:
            for r in keep: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp = MEM_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("# Heru Assistant memory (written by code; Mario's corrections first)\n")
        for r in keep: f.write(_line(r) + "\n")
    os.replace(tmp, MEM_FILE)

def load_memory():
    return open(MEM_FILE, encoding="utf-8").read() if os.path.exists(MEM_FILE) else ""

# ---- 2. ledger ----
def sync_ledger(src):
    """Copy the Asks ledger in. src = path to the synced ASKS-LEDGER.md copy."""
    os.makedirs(MEM_DIR, exist_ok=True)
    shutil.copyfile(src, LEDGER)

def open_asks(max_age_hours=24):
    """Returns (text, warning). Open asks first; warns if the copy is stale or missing."""
    if not os.path.exists(LEDGER):
        return "", "LEDGER MISSING: no copy of ASKS-LEDGER.md on this Mac yet"
    age = (time.time() - os.path.getmtime(LEDGER)) / 3600
    warn = f"LEDGER STALE: copy is {age:.0f}h old" if age > max_age_hours else ""
    rows = [l for l in open(LEDGER, encoding="utf-8") if re.match(r"\|\s*\d+\s*\|", l)]
    done = re.compile(r"\|\s*(DONE|STANDING)\s*\|", re.I)
    openrows = [l.rstrip() for l in rows if not done.search(l)]
    return "\n".join(openrows), warn

# ---- 3. offline Brain ----
def _cards():
    cards = []
    if not os.path.isdir(BRAIN_DIR):
        return cards
    for fn in sorted(os.listdir(BRAIN_DIR)):
        if not fn.endswith(".json"): continue
        try: data = json.load(open(os.path.join(BRAIN_DIR, fn), encoding="utf-8"))
        except ValueError: continue
        items = data if isinstance(data, list) else data.get("cards") or data.get("items") or list(data.values())
        for c in items:
            if isinstance(c, dict):
                cid = str(c.get("id") or c.get("slug") or c.get("title") or "")
                body = " ".join(str(c.get(k, "")) for k in ("title", "body", "text", "summary"))
                cards.append((cid, str(c.get("title") or cid), body))
    return cards

def _words(s):
    return set(w for w in re.findall(r"[a-z0-9£]+", s.lower()) if len(w) > 2)

def ask_brain(question, n=3):
    """Top n cards with their names. No match returns MISSING: never a guess."""
    q = _words(question)
    scored = []
    for cid, title, body in _cards():
        s = len(q & _words(title)) * 3 + len(q & _words(body))
        if s >= 2: scored.append((s, cid, title, body))
    scored.sort(reverse=True)
    if not scored:
        return {"answer": "MISSING", "sources": []}
    top = scored[:n]
    return {"answer": top[0][3][:600], "sources": [{"card": c, "title": t} for _, c, t, _ in top]}

# ---- start-up bundle for the local model ----
def start_bundle():
    asks, warn = open_asks()
    parts = ["## MEMORY\n" + load_memory(), "## OPEN ASKS" + (f" ({warn})" if warn else "") + "\n" + asks]
    return "\n\n".join(parts)

if __name__ == "__main__":
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else "bundle"
    if cmd == "remember": print(remember(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "fact"))
    elif cmd == "ask": print(json.dumps(ask_brain(" ".join(sys.argv[2:])), indent=1))
    elif cmd == "sync": sync_ledger(sys.argv[2])
    else: print(start_bundle())
