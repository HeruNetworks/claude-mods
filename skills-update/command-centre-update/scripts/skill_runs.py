"""Per-skill runs and weighted tokens for one Claude Code chat transcript.

Usage: python3 -I skill_runs.py <transcript.jsonl>
Prints JSON rows: [{"day": "YYYY-MM-DD", "skill": "...", "runs": N, "weighted": W}]

A skill's cost = the tokens of every assistant message from the moment the skill
starts until the person's next message (later skills in the same turn take over).
weighted = input + 5 x output + 0.1 x cache_read + 1.25 x cache_write (as the usage page).
"""
import json, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo

UK = ZoneInfo("Europe/London")
CMD = re.compile(r"<command-name>/?([\w:.-]+)</command-name>")


def uk_day(ts):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(UK).date().isoformat()
    except Exception:
        return None


def short(name):
    return name.split(":", 1)[1] if ":" in name else name


def weighted(u):
    g = lambda k: u.get(k) or 0
    return g("input_tokens") + 5 * g("output_tokens") + 0.1 * g("cache_read_input_tokens") + 1.25 * g("cache_creation_input_tokens")


def main(path):
    events, usage = [], {}  # events in order; usage per message id (last line wins)
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                e = json.loads(line)
            except Exception:
                continue
            m = e.get("message") or {}
            content = m.get("content")
            if e.get("type") == "user":
                blocks = content if isinstance(content, list) else [{"type": "text", "text": content or ""}]
                if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in blocks):
                    continue
                text = " ".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
                cmd = CMD.search(text)
                if cmd:
                    events.append(("skill", short(cmd.group(1)), e.get("timestamp")))
                elif not e.get("isMeta") and text.strip() and not text.lstrip().startswith("<system-reminder"):
                    events.append(("human", None, e.get("timestamp")))
            elif e.get("type") == "assistant" and m.get("id"):
                if m["id"] not in usage:
                    events.append(("msg", m["id"], e.get("timestamp")))
                usage[m["id"]] = m.get("usage") or {}
                for b in content if isinstance(content, list) else []:
                    if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Skill":
                        s = (b.get("input") or {}).get("skill")
                        if s:
                            events.append(("skill", short(s), e.get("timestamp")))
    rows, cur = {}, None
    for kind, val, ts in events:
        if kind == "human":
            cur = None
        elif kind == "skill":
            cur = (uk_day(ts), val)
            r = rows.setdefault(cur, {"runs": 0, "weighted": 0.0})
            r["runs"] += 1
        elif kind == "msg" and cur:
            rows[cur]["weighted"] += weighted(usage.get(val, {}))
    out = [{"day": d, "skill": s, "runs": r["runs"], "weighted": round(r["weighted"])} for (d, s), r in rows.items() if d]
    print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1])
