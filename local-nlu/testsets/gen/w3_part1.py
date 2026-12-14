import json
SEED = json.load(open("/home/user/sass-kit/local-nlu/data/seed.json"))
TR = {t["id"]: t for t in SEED["transports"]}

TODAY, TOM, UEB, GEST = "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-13"
def d(n): return f"2026-12-{n:02d}"
WEEK = {"from": d(14), "to": d(20)}
NEXTW = {"from": d(21), "to": d(27)}
LASTW = {"from": d(7), "to": d(13)}

def F(f, op, v=None):
    x = {"field": f, "op": op}
    if op not in ("is_null", "not_null"): x["value"] = v
    return x
def eq(f, v): return F(f, "eq", v)
def bw(f, a, b): return F(f, "between", {"from": a, "to": b})
def view(e, *fl, sort=None, limit=None):
    p = {"intent": "view", "entity": e, "filters": list(fl)}
    if sort: p["sort"] = [{"field": s[0], "dir": s[1]} for s in sort]
    if limit: p["limit"] = limit
    return p
def count(e, *fl): return {"intent": "count", "entity": e, "filters": list(fl)}
def T(n): return f"T-{n}"
def S(n): return f"S-{n}"
def A(n): return f"A-2026-{n}"
def open_(e, i): return {"intent": "open", "entity": e, "id": i}
def assign(t, dr): return {"intent": "assign_driver", "transport": t, "driver": dr}
def unassign(t): return {"intent": "unassign_driver", "transport": t}
def assignv(t, v): return {"intent": "assign_vehicle", "transport": t, "vehicle": v}
def unassignv(t): return {"intent": "unassign_vehicle", "transport": t}
def seq(t, place, typ=None):
    s = [x["seq"] for x in TR[t]["stops"] if x["place"] == place and (typ is None or x["type"] == typ)]
    assert len(s) == 1, (t, place, s)
    return s[0]
def task(t, st, k, remove=False):
    assert any(x["seq"] == st for x in TR[t]["stops"]), (t, st)
    return {"intent": "remove_task" if remove else "add_task", "transport": t, "stop": st, "task": k}
def action(t, st, a):
    assert any(x["seq"] == st for x in TR[t]["stops"]), (t, st)
    return {"intent": "record_action", "transport": t, "stop": st, "action": a}
def update(e, i, **kw): return {"intent": "update", "entity": e, "id": i, "set": kw}
def cancel(e, i): return {"intent": "cancel", "entity": e, "id": i}
def delete(e, i): return {"intent": "delete", "entity": e, "id": i}
def create(e, **kw): return {"intent": "create", "entity": e, "fields": kw}
def status(dr, s, fr, to=None):
    p = {"intent": "set_driver_status", "driver": dr, "status": s, "from": fr}
    if to: p["to"] = to
    return p
def q(t, **slots): return {"intent": "question", "type": t, "slots": slots}
def nav(t): return {"intent": "navigate", "target": t}
UNDO = {"intent": "undo"}

def P(p): return {"kind": "plan", "plan": p}
def C(*ps): return {"kind": "clarify", "options": list(ps)}
OOS = {"kind": "out_of_scope"}

ITEMS = []
def add(utt, gold, tags, screen="dashboard", sel=None, prev=(), acc=()):
    ITEMS.append({"utterance": utt,
                  "context": {"screen": screen, "selected": sel,
                              "prev": [{"utterance": u, "plan": p} for u, p in prev]},
                  "gold": gold, "acceptable": list(acc), "tags": list(tags)})
