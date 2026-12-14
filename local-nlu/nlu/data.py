"""Evaluate view filters on the seed data (used to resolve descriptions like 'die Tour ab Krefeld morgen')."""
from . import lexicon as L

DRV = {d["id"]: d for d in L.DRIVERS}
VEH = {v["id"]: v for v in L.VEHICLES}
CUS = {c["id"]: c for c in L.CUSTOMERS}
STOPS = [
    {"id": f"{t['id']}#{s['seq']}", "transport": t["id"], "seq": s["seq"], "type": s["type"],
     "place": s["place"], "actions": s["actions"], "tasks": s["tasks"]}
    for t in L.TRANSPORTS.values() for s in t["stops"]
]
TABLE = {"transport": list(L.TRANSPORTS.values()), "shipment": list(L.SHIPMENTS.values()),
         "order": list(L.ORDERS.values()), "driver": L.DRIVERS, "vehicle": L.VEHICLES,
         "customer": L.CUSTOMERS, "stop": STOPS}

PLATE_PREFIX_CITY = {"HH": "Hamburg", "HB": "Bremen", "H": "Hannover", "DO": "Dortmund", "L": "Leipzig"}


def order_of_transport(tid):
    return [oid for oid, o in L.ORDERS.items() if tid in (o.get("transports") or [])]


def transports_of_order(oid):
    o = L.ORDERS.get(oid)
    return list(o.get("transports") or []) if o else []


def vehicle_city(vid):
    v = VEH.get(vid)
    if not v:
        return None
    pref = v["plate"].split("-")[0].upper()
    return PLATE_PREFIX_CITY.get(pref)


def driver_transports_at_place(did, place=None, active_only=True):
    out = []
    for tid, t in L.TRANSPORTS.items():
        if t.get("driver") != did:
            continue
        if active_only and t.get("status") not in ("running", "planned", "draft"):
            continue
        if place is None or any(s["place"] == place for s in t["stops"]):
            out.append(tid)
    return out


def values(ent, rec, field):
    """All values of a (possibly dotted) field on a record, as a list (relations can give several)."""
    if ent == "transport":
        if field == "stop_place":
            return [s["place"] for s in rec["stops"]]
        if field.startswith("shipment."):
            f = field.split(".", 1)[1]
            return [L.SHIPMENTS[s][f] for s in rec["shipments"]]
        if field.startswith("driver."):
            d = DRV.get(rec["driver"])
            return [d[field.split(".", 1)[1]]] if d else [None]
        if field.startswith("vehicle."):
            v = VEH.get(rec["vehicle"])
            return [v[field.split(".", 1)[1]]] if v else [None]
    if ent == "shipment" and field.startswith("transport."):
        t = L.TRANSPORTS.get(rec["transport"])
        return [t[field.split(".", 1)[1]]] if t else [None]
    return [rec.get(field)]


def match(f, vals):
    op, v = f["op"], f.get("value")
    def one(x):
        if op == "eq":
            return x == v
        if op == "ne":
            return x != v
        if op == "in":
            return x in v
        if op == "not_in":
            return x not in v
        if op == "is_null":
            return x is None
        if op == "not_null":
            return x is not None
        if x is None:
            return False
        if op == "gt":
            return x > v
        if op == "gte":
            return x >= v
        if op == "lt":
            return x < v
        if op == "lte":
            return x <= v
        if op == "between":
            return v["from"] <= x <= v["to"]
        return False
    if op in ("ne", "not_in"):
        return all(one(x) for x in vals)
    return any(one(x) for x in vals)


def run(ent, filters):
    out = []
    for r in TABLE[ent]:
        if all(match(f, values(ent, r, f["field"])) for f in filters):
            out.append(r["id"])
    return out
