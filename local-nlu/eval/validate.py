"""Validate a test-set JSONL file against the catalogue and the seed data.
Usage: python3 eval/validate.py testsets/W1.jsonl"""
import json, sys, re, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
seed = json.load(open(os.path.join(ROOT, "data/seed.json")))
IDS = {"driver": {d["id"] for d in seed["drivers"]}, "customer": {c["id"] for c in seed["customers"]},
       "vehicle": {v["id"] for v in seed["vehicles"]}, "transport": {t["id"] for t in seed["transports"]},
       "shipment": {s["id"] for s in seed["shipments"]}, "order": {o["id"] for o in seed["orders"]}}
PLACES = set(seed["places"])
ENTITIES = ["order","transport","shipment","stop","driver","vehicle","customer"]
FIELDS = {
 "order": {"customer","status","order_date","value_eur","transports","id"},
 "transport": {"date","status","driver","vehicle","origin","destination","stop_place","delayed","distance_km","id",
               "shipment.customer","shipment.adr","shipment.reefer","shipment.weight_kg","shipment.pallets",
               "driver.license_class","driver.adr_cert","driver.home_base","vehicle.vehicle_type","vehicle.adr_approved"},
 "shipment": {"transport","customer","origin","destination","pickup_date","delivery_date","weight_kg","pallets","adr",
              "reefer","status","id","transport.driver","transport.status","transport.vehicle"},
 "driver": {"first_name","last_name","status","license_class","adr_cert","home_base","license_expiry","code95_expiry","phone","id"},
 "vehicle": {"plate","vehicle_type","status","adr_approved","next_service","id"},
 "customer": {"name","city","id"},
 "stop": {"type","place","transport","actions","tasks"}}
ENUMS = {("transport","status"): {"draft","planned","running","completed","cancelled"},
 ("shipment","status"): {"created","scheduled","picked_up","in_transit","delivered","cancelled"},
 ("order","status"): {"new","confirmed","in_progress","done","cancelled"},
 ("driver","status"): {"available","on_tour","sick","vacation","off"},
 ("driver","license_class"): {"B","C1E","C","CE"}, ("transport","driver.license_class"): {"B","C1E","C","CE"},
 ("vehicle","vehicle_type"): {"tractor","rigid","van","reefer","tanker"},("transport","vehicle.vehicle_type"): {"tractor","rigid","van","reefer","tanker"},
 ("vehicle","status"): {"available","in_use","maintenance"}}
REF = {"driver":"driver","vehicle":"vehicle","customer":"customer","transport":"transport","shipment.customer":"customer",
       "transport.driver":"driver","transport.vehicle":"vehicle"}
PLACEF = {"origin","destination","stop_place","home_base","city","driver.home_base","place"}
OPS = {"eq","ne","in","not_in","gt","gte","lt","lte","between","is_null","not_null"}
INTENTS = {"view","count","open","create","update","assign_driver","unassign_driver","assign_vehicle","unassign_vehicle",
 "add_task","remove_task","record_action","cancel","delete","set_driver_status","question","navigate","undo","out_of_scope"}
QTYPES = {"replacement","suggest_driver","eta","delay_reason","workload","capacity"}
TASKS = {"photo","signature","scan_barcode","temperature_check","pallet_exchange","check_documents","call_customer"}
ACTIONS = {"arrival","departure","loading_start","loading_end","unloading_start","unloading_end"}
TARGETS = {"dashboard","transport_list","shipment_list","order_list","driver_list","vehicle_list","customer_list",
           "planning_board","map","back","settings"}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def check_value(ent, f, op, v, err):
    vals = v if op in ("in","not_in") else [v]
    if op in ("in","not_in") and not isinstance(v, list): err.append(f"{f}: {op} needs a list"); return
    if op == "between":
        if not (isinstance(v, dict) and "from" in v and "to" in v): err.append(f"{f}: between needs from/to"); return
        vals = [v["from"], v["to"]]
    for x in vals:
        if f in REF and x not in IDS[REF[f]]: err.append(f"{f}: unknown id {x}")
        if f in PLACEF and x not in PLACES: err.append(f"{f}: unknown place {x}")
        if (ent,f) in ENUMS and x not in ENUMS[(ent,f)]: err.append(f"{f}: bad enum {x}")
        if ("date" in f or "expiry" in f or f=="next_service") and not (isinstance(x,str) and DATE.match(x)): err.append(f"{f}: bad date {x}")

def check_plan(p, err):
    if not isinstance(p, dict) or p.get("intent") not in INTENTS: err.append(f"bad intent {p!r:.80}"); return
    it = p["intent"]
    if it in ("view","count"):
        ent = p.get("entity")
        if ent not in ENTITIES: err.append(f"bad entity {ent}"); return
        for fl in p.get("filters", []):
            f, op = fl.get("field"), fl.get("op")
            if f not in FIELDS[ent]: err.append(f"unknown field {ent}.{f}")
            if op not in OPS: err.append(f"bad op {op}")
            if op not in ("is_null","not_null"):
                if "value" not in fl: err.append(f"{f}: missing value")
                else: check_value(ent, f, op, fl["value"], err)
        for s in p.get("sort", []):
            if s.get("field") not in FIELDS[ent] or s.get("dir") not in ("asc","desc"): err.append(f"bad sort {s}")
        if it=="count" and ("sort" in p or "limit" in p): err.append("count has sort/limit")
    elif it in ("open","cancel","delete"):
        if p.get("entity") not in IDS or p.get("id") not in IDS[p["entity"]]: err.append(f"{it}: bad entity/id {p.get('entity')} {p.get('id')}")
    elif it == "create":
        if p.get("entity") not in ENTITIES or not isinstance(p.get("fields", {}), dict): err.append("create: bad entity/fields")
    elif it == "update":
        if p.get("entity") not in IDS or p.get("id") not in IDS[p["entity"]] or not isinstance(p.get("set"), dict): err.append("update: bad entity/id/set")
    elif it in ("assign_driver","unassign_driver","assign_vehicle","unassign_vehicle","add_task","remove_task","record_action"):
        if p.get("transport") not in IDS["transport"]: err.append(f"{it}: bad transport {p.get('transport')}")
        if it=="assign_driver" and p.get("driver") not in IDS["driver"]: err.append("assign_driver: bad driver")
        if it=="assign_vehicle" and p.get("vehicle") not in IDS["vehicle"]: err.append("assign_vehicle: bad vehicle")
        if it in ("add_task","remove_task") and p.get("task") not in TASKS: err.append("bad task")
        if it=="record_action" and p.get("action") not in ACTIONS: err.append("bad action")
        if it in ("add_task","remove_task","record_action") and not isinstance(p.get("stop"), int): err.append("stop must be int seq")
    elif it == "set_driver_status":
        if p.get("driver") not in IDS["driver"] or p.get("status") not in ENUMS[("driver","status")] or not DATE.match(str(p.get("from",""))): err.append("set_driver_status: bad driver/status/from")
    elif it == "question":
        if p.get("type") not in QTYPES or not isinstance(p.get("slots"), dict): err.append("question: bad type/slots")
    elif it == "navigate":
        if p.get("target") not in TARGETS: err.append(f"navigate: bad target {p.get('target')}")

def main(path):
    n = bad = 0; seen = set()
    for ln, line in enumerate(open(path), 1):
        if not line.strip(): continue
        n += 1; err = []
        try: it = json.loads(line)
        except Exception as e: print(f"line {ln}: invalid JSON: {e}"); bad += 1; continue
        if it.get("id") in seen: err.append("duplicate id")
        seen.add(it.get("id"))
        if not it.get("utterance"): err.append("no utterance")
        g = it.get("gold", {})
        if g.get("kind") == "plan": check_plan(g.get("plan"), err)
        elif g.get("kind") == "clarify":
            if len(g.get("options", [])) < 2: err.append("clarify needs ≥2 options")
            for o in g.get("options", []): check_plan(o, err)
        elif g.get("kind") != "out_of_scope": err.append("bad gold kind")
        for a in it.get("acceptable", []): check_plan(a, err)
        for pt in it.get("context", {}).get("prev", []): check_plan(pt.get("plan"), err)
        if err: bad += 1; print(f"line {ln} {it.get('id')}: " + "; ".join(err))
    print(f"{n} items, {bad} with errors")
    return bad
if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
