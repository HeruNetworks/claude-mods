import json
def load(tp):
    L=[]
    for l in open(tp, encoding="utf-8"):
        try: L.append(json.loads(l))
        except Exception: pass
    return L
def turn(L):
    s=0
    for i,o in enumerate(L):
        if o.get("type")=="user":
            c=o.get("message",{}).get("content")
            if isinstance(c,list) and any(isinstance(b,dict) and b.get("type")=="tool_result" for b in c): continue
            t=c if isinstance(c,str) else " ".join(b.get("text","") for b in c if isinstance(b,dict)) if isinstance(c,list) else ""
            if t and not t.lstrip().startswith(("<system-reminder","<task-notification","Stop hook")): s=i
    return L[s:]
def calls(T):
    for o in T:
        if o.get("type")=="assistant":
            for b in o.get("message",{}).get("content",[]) or []:
                if isinstance(b,dict) and b.get("type")=="tool_use": yield b.get("name",""), b.get("input",{}) or {}
