"""English restatement of a plan, for Jev options. Names ids so the model can match them to the German text."""
import datetime as dt
from nlu import lexicon as L
from nlu.data import DRV, VEH, CUS

WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def day(s):
    try:
        d = dt.date.fromisoformat(s)
        return f"{WD[d.weekday()]} {d.day:02d}.{d.month:02d}."
    except Exception:
        return str(s)


def name(v):
    if not isinstance(v, str):
        return v
    if v in DRV:
        d = DRV[v]
        return f"driver {d['first_name']} {d['last_name']} ({v}, base {d['home_base']}, {d['status']})"
    if v in CUS:
        c = CUS[v]
        return f"customer {c['name']} ({v}, {c['city']})"
    if v in VEH:
        vh = VEH[v]
        return f"vehicle {vh['plate']} ({v}, {vh['vehicle_type']}, {vh['status']})"
    if v in L.TRANSPORTS:
        t = L.TRANSPORTS[v]
        stops = t.get("stops") or []
        route = f"{stops[0]['place']}→{stops[-1]['place']}" if stops else ""
        return f"transport {v} ({day(t['date'])}, {route}, {t['status']})"
    if len(v) == 10 and v[4] == "-" and v[7] == "-":
        return day(v)
    return v


def val(v):
    if isinstance(v, dict) and "from" in v:
        return f"from {val(v.get('from')) or 'open'} to {val(v.get('to')) or 'open'}"
    if isinstance(v, list):
        return " or ".join(str(val(x)) for x in v)
    if isinstance(v, bool):
        return "yes" if v else "no"
    return name(v)


OPS = {"eq": "=", "ne": "is not", "lt": "before/below", "lte": "at most", "gt": "after/above", "gte": "at least",
       "in": "is one of", "between": "", "contains": "contains"}


def filt(f):
    op = OPS.get(f["op"], f["op"])
    return f"{f['field']} {op} {val(f['value'])}".replace("  ", " ")


def render(p):
    if p is None:
        return "?"
    i = p.get("intent")
    if i in ("view", "count"):
        fs = "; ".join(filt(f) for f in p.get("filters", [])) or "no filter"
        s = f"{'Show list of' if i == 'view' else 'Count'} {p['entity']}s where {fs}"
        if p.get("sort"):
            s += f", sorted by {p['sort']}"
        if p.get("limit"):
            s += f", top {p['limit']}"
        return s
    if i == "open":
        return f"Open the detail page of {name(p['id']) if p['id'] in DRV or p['id'] in CUS or p['id'] in VEH else p['entity'] + ' ' + str(p['id'])}"
    if i == "navigate":
        return f"Go to screen {p['target']}"
    if i == "assign_driver":
        return f"Assign {name(p['driver'])} to transport {p['transport']}"
    if i == "assign_vehicle":
        return f"Assign {name(p['vehicle'])} to transport {p['transport']}"
    if i in ("unassign_driver", "unassign_vehicle"):
        return f"Remove the {i.split('_')[1]} from transport {p['transport']}"
    if i == "update":
        sets = ", ".join(f"{k} := {val(v)}" for k, v in p.get("set", {}).items())
        return f"Change {p['entity']} {p['id']}: {sets}"
    if i in ("cancel", "delete"):
        return f"{i.capitalize()} {p['entity']} {p['id']}"
    if i == "create":
        fs = ", ".join(f"{k}={val(v)}" for k, v in p.get("fields", {}).items())
        return f"Create new {p['entity']} with {fs}"
    if i in ("add_task", "remove_task"):
        return f"{'Add' if i == 'add_task' else 'Remove'} task {p['task']} at stop {p.get('stop')} of transport {p['transport']}"
    if i == "record_action":
        return f"Record action {p['action']} at stop {p.get('stop')} of transport {p['transport']}"
    if i == "set_driver_status":
        return f"Set {name(p['driver'])} status to {p['status']} from {val(p.get('from')) or 'now'} to {val(p.get('to')) or 'open end'}"
    if i == "question":
        sl = ", ".join(f"{k}={val(v)}" for k, v in (p.get("slots") or {}).items())
        return f"Answer question type {p['type']} ({sl})"
    if i == "undo":
        return "Undo the last action"
    return str(p)


def context_summary(ctx):
    if not ctx:
        return {}
    out = {"screen": ctx.get("screen")}
    sel = ctx.get("selected")
    if sel:
        out["selected_record"] = name(sel.get("id") if isinstance(sel, dict) else sel)
    prev = ctx.get("prev") or []
    if prev:
        out["previous_turns"] = [{"user_said": t.get("utterance"), "system_did": render(t.get("plan"))} for t in prev[-3:]]
    return out
