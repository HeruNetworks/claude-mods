import json, os, sys, tempfile, time, importlib
d = tempfile.mkdtemp()
os.environ["HERU_ASSISTANT_HOME"] = d
os.environ["HERU_BRAIN_DIR"] = os.path.join(d, "brain")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import assistant_memory as m
os.makedirs(m.BRAIN_DIR)
json.dump([{"id":"rule-a","title":"LIS overtime rate","body":"LIS after 16:00 is 1.5x to client"},
           {"id":"rule-b","title":"Starling check","body":"Check Starling before saying MISSING on money"}],
          open(os.path.join(m.BRAIN_DIR,"c.json"),"w"))
# memory survives a fresh import (a restart)
m.remember("Binghi is at ZS Cabling Ltd","brain company card")
m.remember("Never send without Mario seeing text","Mario 10 Dec","correction")
importlib.reload(m)
assert "ZS Cabling" in m.load_memory() and m.load_memory().index("CORRECTION") < m.load_memory().index("Binghi")
# cap rolls older lines to archive
for i in range(200): m.remember(f"filler fact number {i} " + "x"*40, "test")
assert len(m.load_memory().encode()) < 4600 and "CORRECTION" in m.load_memory()
assert os.path.isdir(os.path.join(m.MEM_DIR,"archive"))
# torn line does not break
open(m.FACTS,"a").write("{broken\n"); m.load_memory(); m.remember("ok","t")
# ledger
assert m.open_asks()[1].startswith("LEDGER MISSING")
src=os.path.join(d,"L.md"); open(src,"w").write("| 1 | x | a | b | OPEN | n | p |\n| 2 | x | a | b | DONE | n | p |\n")
m.sync_ledger(src); t,w=m.open_asks(); assert "| 1 |" in t and "| 2 |" not in t and w==""
os.utime(m.LEDGER,(time.time()-90000,)*2); assert "STALE" in m.open_asks()[1]
# brain
r=m.ask_brain("what is the LIS overtime rate after 16:00"); assert r["sources"][0]["card"]=="rule-a"
assert m.ask_brain("best pizza topping")["answer"]=="MISSING"
print("ALL OK")
