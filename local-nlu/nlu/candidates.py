"""Candidate generator: every plausible plan for an utterance, ranked, for a downstream chooser (Jev).

The strict recogniser decides only when it is sure. This module instead collects readings from every handler
independently, with leftover words allowed (penalised), single words dropped, the entity forced from each list
screen, date alternatives, every ambiguous reading, and simple intent transforms (view <-> count,
workload question <-> transport list). Plans are code-built (real ids, real dates); a chooser only picks.
"""
import copy, json
from . import recognizer as R
from . import safety as S
from . import voice as V

SCREENS = ["transport_list", "shipment_list", "order_list", "driver_list", "vehicle_list", "customer_list"]


def _key(p):
    q = {k: v for k, v in p.items() if not k.startswith("_")}
    if "filters" in q:
        q["filters"] = sorted(json.dumps(f, sort_keys=True, ensure_ascii=False) for f in q["filters"])
    return json.dumps(q, sort_keys=True, ensure_ascii=False)


def _handlers():
    def drv(ctx):
        return R.try_driver_status(ctx) if ctx.has("dss") else None
    def nav(ctx):
        return R.try_nav(ctx) if ctx.has("nav") else None
    def create(ctx):
        return R.try_create(ctx) if ctx.has("vcreate") else None
    def undo(ctx):
        if not ctx.has("undo"):
            return None
        for i in ctx.has("undo"):
            ctx.use(i)
        return R.finish(ctx, {"intent": "undo"}, R.UNDO_EXTRA)
    return [undo, R.try_correction, R.try_relational, R.match_question, drv, R.try_cancel_delete, R.try_assign,
            R.try_task, R.try_action, R.try_update, nav, create, R.try_open, R.try_query]


HANDLERS = _handlers()


def _run_all(atoms0, context, penalty, out):
    """Run every handler on fresh atoms, exploring ambiguous readings."""
    for h_i, h in enumerate(HANDLERS):
        stack, seen = [dict()], 0
        while stack and seen < 16:
            ch = stack.pop()
            seen += 1
            atoms = [dict(a, used=False) for a in atoms0]
            ctx = R.Ctx(atoms, context, ch)
            try:
                p = h(ctx)
            except R.Ambiguous as e:
                for r in range(len(e.readings)):
                    c2 = dict(ch)
                    c2[e.i] = r
                    stack.append(c2)
                continue
            except (R.Fail, KeyError, TypeError, ValueError, IndexError, AttributeError):
                continue
            if p:
                left = p.get("_left", 0)
                if left == 0 and not any(not a["used"] and not R.leftovers.__defaults__ is None for a in []):
                    pass
                out.append((penalty + 3 * left, p))


def _transforms(p):
    t = []
    if p.get("intent") == "view":
        q = dict(p, intent="count"); q.pop("sort", None); q.pop("limit", None); t.append(q)
    if p.get("intent") == "count":
        t.append(dict(p, intent="view"))
    if p.get("intent") == "question" and p.get("type") == "workload":
        s = p.get("slots", {})
        fs = [{"field": "driver", "op": "eq", "value": s.get("driver")}]
        d = s.get("date")
        if isinstance(d, dict):
            fs.append({"field": "date", "op": "between", "value": d})
        elif d:
            fs.append({"field": "date", "op": "eq", "value": d})
        t.append({"intent": "view", "entity": "transport", "filters": fs})
        t.append({"intent": "count", "entity": "transport", "filters": fs})
    return t


def candidates(utterance, context=None, k=20):
    context = context or {}
    out = []
    # 1) strict reading first
    strict = R.recognize(utterance, context)
    if strict["status"] == "exec":
        out.append((-10, strict["plan"]))
    elif strict["status"] == "clarify":
        for o in strict["options"]:
            out.append((-5, o))
    R.RELAX["on"] = True
    try:
        base = R.build_atoms(utterance)
        variants = [(0, base)]
        for j, a in enumerate(base):
            d = a["cats"].get("date")
            if d and d.get("alt"):
                v2 = list(base)
                v2[j] = dict(a, cats=dict(a["cats"], date=dict(d, dval=d["alt"], alt=None)))
                variants.append((0, v2))
        for pen, atoms0 in list(variants):
            _run_all(atoms0, context, pen, out)
            # forced entity from each list screen (no entity word said)
            if not any("ent" in a["cats"] for a in atoms0):
                for scr in SCREENS:
                    c2 = dict(context, screen=scr, prev=context.get("prev") or [])
                    if c2.get("screen") != context.get("screen"):
                        for h in (R.try_query,):
                            try:
                                atoms = [dict(a, used=False) for a in atoms0]
                                p = h(R.Ctx(atoms, c2, {}))
                                if p:
                                    out.append((pen + 2 + 3 * p.get("_left", 0), p))
                            except Exception:
                                pass
        # 2) drop one content word at a time (a misread word should not block the rest)
        content = [j for j, a in enumerate(base) if not ("filler" in a["cats"] and len(a["cats"]) == 1)]
        if len(content) <= 12:
            for j in content:
                _run_all(base[:j] + base[j + 1:], context, 4, out)
    finally:
        R.RELAX["on"] = False
    # transforms
    for sc, p in list(out):
        for q in _transforms(p):
            out.append((sc + 2, q))
    best = {}
    order = []
    for sc, p in out:
        key = _key(p)
        if key not in best:
            order.append(key)
            best[key] = (sc, {k_: v for k_, v in p.items() if not k_.startswith("_")})
        elif sc < best[key][0]:
            best[key] = (sc, best[key][1])
    ranked = sorted(order, key=lambda x: (best[x][0], order.index(x)))
    return [best[x][1] for x in ranked[:k]], len(ranked)


# ------------------------------------------------------------------------------------------------------------
# type-driven enumeration: every action the recognised things allow (the chooser picks the intent)

CUES = {
    "assign_driver": {"an", "auf", "gib", "geben", "ubernimmt", "ubernehmen", "nimm", "nehmen", "fahrt", "macht", "machen",
                      "bekommt", "kriegt", "gegen", "tausch", "tausche", "drauf", "einteilen", "einplanen", "soll", "gebmer"},
    "assign_vehicle": {"an", "auf", "gib", "mit", "nimm", "nehmen", "drauf", "fur"},
    "cancel": {"storno", "stornieren", "storniere", "cancel", "canceln", "absagen", "abgesagt", "streichen", "streich"},
    "delete": {"losch", "losche", "loschen", "entfernen", "weg"},
    "eta": {"wann", "ankunft", "rechtzeitig", "schon", "dauert", "lange", "wo", "eta", "ankommen", "an"},
    "delay_reason": {"warum", "wieso", "weshalb", "grund", "spat", "verspatet", "verspatung"},
    "suggest_driver": {"wer", "kann", "konnte", "fahrer", "fahren", "who", "drive", "vorschlag"},
    "replacement": {"ersetzt", "einspringen", "springt", "ein", "vertritt", "ersatz", "statt", "fur"},
    "workload": {"viel", "unterwegs", "auslastung", "tun", "fahrt", "zu"},
    "open": {"offne", "offnen", "zeig", "zeige", "details", "auf", "mal"},
    "remove_task": {"raus", "weg", "entfernen", "remove", "nicht", "kein", "keine", "brauchts", "streichen", "nimm"},
    "add_task": {"soll", "machen", "lassen", "add", "hinzufugen", "dazu", "noch", "werden", "muss"},
}
ACTION_FAMILY = [("entlad", ["unloading_start", "unloading_end"]), ("ablad", ["unloading_start", "unloading_end"]),
                 ("ausgelad", ["unloading_start", "unloading_end"]), ("belad", ["loading_start", "loading_end"]),
                 ("verlad", ["loading_start", "loading_end"]), ("geladen", ["loading_end"]),
                 ("ankunft", ["arrival"]), ("angekommen", ["arrival"]), ("abfahrt", ["departure"]),
                 ("abgefahren", ["departure"]), ("losgefahren", ["departure"])]


def _refs(ctx, ent):
    """Records of type ent the utterance may refer to: ids, numbers, selection, previous turn, previous list."""
    out = []
    for i, e, v in R.ref_ids(ctx, ent):
        if R._exists(e, v):
            out.append(v)
    sel = ctx.context.get("selected")
    if R._ent_of_id(sel) == ent:
        out.append(sel)
    prev = ctx.context.get("prev") or []
    if prev:
        p = prev[-1].get("plan") or {}
        for k in ("id", ent):
            if isinstance(p.get(k), str) and R._ent_of_id(p[k]) == ent:
                out.append(p[k])
        sl = p.get("slots") or {}
        if isinstance(sl.get(ent), str):
            out.append(sl[ent])
        if p.get("intent") == "view" and p.get("entity") == ent:
            try:
                ids = R.D.run(ent, p.get("filters") or [])
                if len(ids) <= 6:
                    out += ids
            except Exception:
                pass
    seen = []
    for x in out:
        if x not in seen:
            seen.append(x)
    return seen


def _persons(ctx):
    rs = []
    for c in R.PERSON_CATS:
        for i in ctx.has(c):
            try:
                r, _ = R.person_readings(ctx, i)
            except Exception:
                r = []
            for x in r:
                if x not in rs:
                    rs.append(x)
    for i in ctx.has("id"):
        e, v = ctx.cat(i, "id")
        if e in ("driver", "customer") and (e, v) not in rs:
            rs.append((e, v))
    return rs


def _vehicles(ctx):
    vs = [ctx.cat(i, "plate") for i in ctx.has("plate")]
    vs += [ctx.cat(i, "id")[1] for i in ctx.has("id") if ctx.cat(i, "id")[0] == "vehicle"]
    sel = ctx.context.get("selected")
    if R._ent_of_id(sel) == "vehicle":
        vs.append(sel)
    prev = ctx.context.get("prev") or []
    if prev:
        p = prev[-1].get("plan") or {}
        if p.get("intent") == "view" and p.get("entity") == "vehicle":
            try:
                ids = R.D.run("vehicle", p.get("filters") or [])
                if len(ids) <= 6:
                    vs += ids
            except Exception:
                pass
    return [v for i, v in enumerate(vs) if v and v not in vs[:i]]


def _days(ctx):
    out = []
    for i in ctx.has("date"):
        d = ctx.cat(i, "date")
        for dv in [d["dval"]] + ([d["alt"]] if d.get("alt") else []):
            if dv[0] == "day":
                out.append(dv[1].isoformat())
    return out


def _cue(keys, intent):
    return 0 if keys & CUES.get(intent, set()) else 3


def enumerate_typed(utterance, context):
    atoms = [dict(a, used=False) for a in R.build_atoms(utterance)]
    ctx = R.Ctx(atoms, context or {}, {})
    keys = set(a["key"] for a in atoms) | set(a.get("orig_key", a["key"]) for a in atoms)
    raw = " ".join(keys)
    out = []
    T = _refs(ctx, "transport")
    S = _refs(ctx, "shipment")
    A = _refs(ctx, "order")
    P = _persons(ctx)
    drivers = [x for r, x in P if r == "driver"]
    V = _vehicles(ctx)
    days = _days(ctx)
    places = [ctx.cat(i, "place") for i in ctx.has("place")]
    tasks = [ctx.cat(i, "task") for i in ctx.has("task")]
    acts = set()
    for i in ctx.has("action"):
        v = ctx.cat(i, "action")
        fam = next((f for s, f in ACTION_FAMILY if v.startswith(s.split("_")[0])), None)
        acts |= {v} | set(x for s, f in ACTION_FAMILY for x in f if v.split("_")[0] in x)
    for k in keys:
        for stem, fam in ACTION_FAMILY:
            if stem in k:
                acts |= set(fam)
    ords = [int(ctx.cat(i, "num")) for i in ctx.has("num") if 1 <= ctx.cat(i, "num") <= 9] + \
           [ctx.cat(i, "ord") for i in ctx.has("ord") if ctx.cat(i, "ord") > 0]

    def stops_for(t, pred=lambda s: True):
        st = R.L.TRANSPORTS[t]["stops"]
        cand = [s for s in st if pred(s)]
        pl = [s for s in cand if s["place"] in places]
        on = [s for s in cand if s["seq"] in ords]
        return [(0 if (s in pl or s in on) else 2, s["seq"]) for s in cand]

    for t in T:
        base = 6
        t_rec = R.L.TRANSPORTS.get(t, {})
        out.append((base + _cue(keys, "open"), {"intent": "open", "entity": "transport", "id": t}))
        for typ in ("eta", "delay_reason", "suggest_driver"):
            out.append((base + _cue(keys, typ), {"intent": "question", "type": typ, "slots": {"transport": t}}))
        out.append((base + _cue(keys, "cancel"), {"intent": "cancel", "entity": "transport", "id": t}))
        for d in drivers:
            # Penalize no-op driver assignment (already assigned)
            noop_pen = 4 if t_rec.get("driver") == d else 0
            out.append((base - 1 + noop_pen + _cue(keys, "assign_driver"), {"intent": "assign_driver", "transport": t, "driver": d}))
        for v in V:
            noop_pen = 4 if t_rec.get("vehicle") == v else 0
            out.append((base - 1 + noop_pen + _cue(keys, "assign_vehicle"), {"intent": "assign_vehicle", "transport": t, "vehicle": v}))
        if not drivers and t_rec.get("driver") is not None:
            out.append((base + 2, {"intent": "unassign_driver", "transport": t}))
        for d in days:
            # Penalize no-op date update (tour is already on that date)
            noop_pen = 5 if t_rec.get("date") == d else 0
            out.append((base + 1 + noop_pen, {"intent": "update", "entity": "transport", "id": t, "set": {"date": d}}))
        for task in tasks:
            for sc, seq in stops_for(t):
                st_tasks = t_rec.get("stops", [])[seq - 1].get("tasks", []) if seq <= len(t_rec.get("stops", [])) else []
                for it in ("add_task", "remove_task"):
                    rm_pen = 2 if (it == "remove_task" and task not in st_tasks) else 0
                    out.append((base + sc + rm_pen + _cue(keys, it) - 1, {"intent": it, "transport": t, "stop": seq, "task": task}))
        for act in acts:
            for sc, seq in stops_for(t, lambda s: act in s["actions"]):
                out.append((base + sc - 1, {"intent": "record_action", "transport": t, "stop": seq, "action": act}))
        out.append((base + 3, {"intent": "view", "entity": "shipment", "filters": [{"field": "transport", "op": "eq", "value": t}]}))
    for s in S:
        out.append((6 + _cue(keys, "open"), {"intent": "open", "entity": "shipment", "id": s}))
        out.append((6 + _cue(keys, "eta"), {"intent": "question", "type": "eta", "slots": {"shipment": s}}))
        out.append((6 + _cue(keys, "cancel"), {"intent": "cancel", "entity": "shipment", "id": s}))
        out.append((6 + _cue(keys, "delete"), {"intent": "delete", "entity": "shipment", "id": s}))
        for d in days:
            out.append((7, {"intent": "update", "entity": "shipment", "id": s, "set": {"delivery_date": d}}))
            out.append((8, {"intent": "update", "entity": "shipment", "id": s, "set": {"pickup_date": d}}))
    for a in A:
        out.append((6 + _cue(keys, "open"), {"intent": "open", "entity": "order", "id": a}))
        out.append((6 + _cue(keys, "cancel"), {"intent": "cancel", "entity": "order", "id": a}))
    if not T:
        for r, x in P:
            out.append((7 + _cue(keys, "open"), {"intent": "open", "entity": r, "id": x}))
            if r == "driver":
                out.append((7 + _cue(keys, "replacement"), {"intent": "question", "type": "replacement",
                                                             "slots": {"driver": x, "date": days[0] if days else R.TODAY.isoformat()}}))
            if r == "customer":
                out.append((8, {"intent": "view", "entity": "order", "filters": [{"field": "customer", "op": "eq", "value": x}]}))
    sel = (context or {}).get("selected")
    if R._ent_of_id(sel) == "customer":
        out.append((8, {"intent": "view", "entity": "order", "filters": [{"field": "customer", "op": "eq", "value": sel}]}))
    return out


_old_candidates = candidates


def candidates(utterance, context=None, k=20):
    ranked, total = _old_candidates(utterance, context, k=200)
    pool = [(i * 0.01 + (0 if i < 3 else 5 + i * 0.1), p) for i, p in enumerate(ranked)]
    try:
        pool += enumerate_typed(utterance, context)
    except Exception:
        pass
    best = {}
    for sc, p in pool:
        kk = _key(p)
        if kk not in best or sc < best[kk][0]:
            best[kk] = (sc, p)
    out = sorted(best.values(), key=lambda x: x[0])
    return [p for sc, p in out[:k]], len(out)


# ------------------------------------------------------------------------------------------------------------
# query enumeration: each recognised thing may fill any field it could mean

import itertools
PLACE_F = {"transport": ["destination", "origin", "stop_place"], "shipment": ["destination", "origin"],
           "driver": ["home_base"], "customer": ["city"], "stop": ["place"], "vehicle": [], "order": []}
DATE_F = {"transport": ["date"], "shipment": ["pickup_date", "delivery_date"], "order": ["order_date"],
          "driver": ["license_expiry", "code95_expiry"], "vehicle": ["next_service"], "customer": [], "stop": []}
PERSON_F = {"transport": {"driver": ["driver"], "customer": ["shipment.customer"]},
            "shipment": {"customer": ["customer"], "driver": ["transport.driver"]},
            "order": {"customer": ["customer"]}, "driver": {"driver": ["id"]}, "customer": {"customer": ["id"]},
            "vehicle": {}, "stop": {}}
NEG = {"nicht", "kein", "keine", "keinen", "ohne", "ausser", "auser", "ausgenommen"}


def enumerate_queries(utterance, context):
    atoms = [dict(a, used=False) for a in R.build_atoms(utterance)]
    ctx = R.Ctx(atoms, context or {}, {})
    keys = [a["key"] for a in atoms]
    ents = list(dict.fromkeys(ctx.cat(i, "ent") for i in ctx.has("ent")))
    prev = (context or {}).get("prev") or []
    pplan = prev[-1].get("plan") if prev else None
    bases = [[]]
    if pplan and pplan.get("intent") in ("view", "count") and pplan.get("entity"):
        if not ents or pplan["entity"] in ents:
            ents = ents or [pplan["entity"]]
            bases = [list(pplan.get("filters") or []), []]
    if not ents:
        scr = (context or {}).get("screen", "")
        ents = [e for e in ("transport", "shipment", "driver", "order", "vehicle") if scr.startswith(e)] or \
               ["transport", "shipment", "driver", "order", "vehicle"]
    elif "driver" in ents and "transport" not in ents and any(k in ("fahren", "fahrt", "unterwegs") for k in keys) and ctx.has("date"):
        # "welche Fahrer fahren morgen?" -> also consider transport view for that date
        ents.append("transport")
    ents = ents[:3]
    counting = bool(ctx.has("count"))
    out = []
    for ent in ents:
        slots = []  # each: list of alternative filters for one atom
        for i, a in enumerate(atoms):
            c = a["cats"]
            neg = i > 0 and keys[i - 1] in NEG or (i > 1 and keys[i - 2] in NEG)
            alts = []
            if "place" in c:
                for f in PLACE_F.get(ent, []):
                    alts.append({"field": f, "op": "ne" if neg else "eq", "value": c["place"]})
            if "date" in c:
                for f in DATE_F.get(ent, []):
                    for dv in [c["date"]["dval"]] + ([c["date"]["alt"]] if c["date"].get("alt") else []):
                        alts.append(R.date_filter(f, dict(c["date"], dval=dv)))
            if "status" in c:
                v = R.L.STATUS_F.get(ent, {}).get(c["status"]) if isinstance(c["status"], str) else None
                if v:
                    alts.append({"field": "status", "op": "ne" if neg else "eq", "value": v})
            if "flag" in c:
                fl = c["flag"]
                fmap = {"transport": {"adr": "shipment.adr", "reefer": "shipment.reefer", "delayed": "delayed"},
                        "shipment": {"adr": "adr", "reefer": "reefer"}, "driver": {"adr": "adr_cert", "adr_cert": "adr_cert"},
                        "vehicle": {"adr": "adr_approved"}}.get(ent, {})
                if fl in fmap:
                    alts.append({"field": fmap[fl], "op": "eq", "value": not neg})
            if "vtype" in c:
                f = {"vehicle": "vehicle_type", "transport": "vehicle.vehicle_type"}.get(ent)
                if f:
                    alts.append({"field": f, "op": "eq", "value": c["vtype"]})
            if any(k in c for k in R.PERSON_CATS):
                try:
                    rs, _ = R.person_readings(ctx, i)
                except Exception:
                    rs = []
                for role, pid in rs:
                    for f in PERSON_F.get(ent, {}).get(role, []):
                        alts.append({"field": f, "op": "ne" if neg else "eq", "value": pid})
                    if ent == "driver" and role == "driver" and neg:
                        alts.append({"field": "last_name", "op": "ne", "value": R.D.DRV[pid]["last_name"]})
            if "id" in c and c["id"][0] == "transport" and ent in ("shipment", "stop"):
                alts.append({"field": "transport", "op": "eq", "value": c["id"][1]})
            if "num" in c and ent in ("shipment", "stop") and 10001 <= c["num"] <= 10999:
                alts.append({"field": "transport", "op": "eq", "value": f"T-{int(c['num'])}"})
            if alts:
                slots.append(alts)
        if ent == "stop":
            if any(k in ("ladestelle", "ladestellen", "abholung", "beladestelle") for k in keys):
                slots.append([{"field": "type", "op": "eq", "value": "pickup"}])
            if any(k in ("entladestelle", "entladestellen", "abladestelle", "lieferstelle") for k in keys):
                slots.append([{"field": "type", "op": "eq", "value": "delivery"}])
        if not slots and not bases[0]:
            continue
        combos = list(itertools.islice(itertools.product(*slots), 48)) if slots else [()]
        for b_i, base in enumerate(bases):
            for ci, combo in enumerate(combos):
                fs = {f["field"]: f for f in base}
                for f in combo:
                    fs[f["field"]] = f
                if len(fs) < len(base) + len(set(f["field"] for f in combo)) - 0 and False:
                    continue
                filters = list(fs.values())
                score = 10 + b_i * 2 + ci * 0.2
                for intent in (("count", "view") if counting else ("view", "count")):
                    out.append((score + (0 if intent == ("count" if counting else "view") else 2),
                                {"intent": intent, "entity": ent, "filters": filters}))
    return out


_cand2 = candidates


def candidates(utterance, context=None, k=20):
    ranked, total = _cand2(utterance, context, k=200)
    pool = [(i * 0.01 if i < 3 else 6 + i * 0.1, p) for i, p in enumerate(ranked)]
    try:
        pool += enumerate_queries(utterance, context)
    except Exception as e:
        pass
    best = {}
    for sc, p in pool:
        kk = _key(p)
        if kk not in best or sc < best[kk][0]:
            best[kk] = (sc, p)
    out = sorted(best.values(), key=lambda x: x[0])
    return [p for sc, p in out[:k]], len(out)


# ------------------------------------------------------------------------------------------------------------
# descriptions -> records, driver status, create, ranges; spoken digits

import re as _re
_DIG = {"null": "0", "eins": "1", "ein": "1", "zwei": "2", "zwo": "2", "drei": "3", "vier": "4", "funf": "5", "fünf": "5",
        "sechs": "6", "sieben": "7", "acht": "8", "neun": "9", "zehn": "10", "elf": "11", "zwolf": "12", "zwölf": "12"}


def spoken_digits(u):
    """'zehn null null drei vier' -> '10034' (only runs of 3+ number words, so 'zwei Tage' stays)."""
    toks = u.split()
    out, run = [], []
    def flush():
        if len(run) >= 3:
            out.append("".join(_DIG[w.lower()] for w in run))
        else:
            out.extend(run)
        run.clear()
    for t in toks:
        if t.lower() in _DIG:
            run.append(t)
        else:
            flush()
            out.append(t)
    flush()
    return " ".join(out)


def described_records(utterance, context, ent, limit=4):
    """Records of type ent that a description in the utterance picks out (query enumeration, few hits only)."""
    found = []
    for sc, q in enumerate_queries(utterance, dict(context or {}, prev=[])):
        if q["intent"] != "view" or q["entity"] != ent or not q["filters"]:
            continue
        try:
            ids = R.D.run(ent, q["filters"])
        except Exception:
            continue
        if 1 <= len(ids) <= limit:
            for x in ids:
                if x not in found:
                    found.append(x)
        if len(found) >= 8:
            break
    return found


def _person_tours(ctx, days):
    """Tours of a named driver (genitive 'Schneiders Freitagstour', 'die Tour von Schäfer'), on the date if given."""
    out = []
    for c in ("drvlast", "drvfirst", "drvphon"):
        for i in ctx.has(c):
            rs, _ = R.person_readings(ctx, i)
            for role, pid in rs:
                if role != "driver":
                    continue
                fs = [{"field": "driver", "op": "eq", "value": pid}]
                ids = R.D.run("transport", fs + ([{"field": "date", "op": "eq", "value": days[0]}] if days else []))
                if 1 <= len(ids) <= 4:
                    out += [(pid, t) for t in ids]
    return out


WEEKDAY_COMPOUND = {"montagstour": 0, "dienstagstour": 1, "mittwochstour": 2, "donnerstagstour": 3, "freitagstour": 4,
                    "samstagstour": 5, "sonntagstour": 6}


def enumerate_more(utterance, context):
    atoms = [dict(a, used=False) for a in R.build_atoms(utterance)]
    ctx = R.Ctx(atoms, context or {}, {})
    keys = set(a["key"] for a in atoms) | set(a.get("orig_key", "") for a in atoms)
    days = _days(ctx)
    for k in keys:
        for w, wd in WEEKDAY_COMPOUND.items():
            if k.startswith(w[:-4]) and k.endswith(("tour", "touren", "fahrt")):
                days.append(R._wd(wd).isoformat())
    out = []
    P = _persons(ctx)
    drivers = [x for r, x in P if r == "driver"]
    sel = (context or {}).get("selected")
    if R._ent_of_id(sel) == "driver" and sel not in drivers:
        drivers.append(sel)
    # 1) records picked out by a description -> the record-level intents
    T = described_records(utterance, context, "transport")
    for pid, t in _person_tours(ctx, days):
        if t not in T:
            T.append(t)
    S = described_records(utterance, context, "shipment")
    for t in T[:6]:
        out.append((9 + _cue(keys, "open"), {"intent": "open", "entity": "transport", "id": t}))
        out.append((9 + _cue(keys, "cancel"), {"intent": "cancel", "entity": "transport", "id": t}))
        for d in drivers:
            out.append((8 + _cue(keys, "assign_driver"), {"intent": "assign_driver", "transport": t, "driver": d}))
        acts = set()
        for i in ctx.has("action"):
            acts.add(ctx.cat(i, "action"))
        for k in keys:
            for stem, fam in ACTION_FAMILY:
                if stem in k:
                    acts |= set(fam)
        places = [ctx.cat(i, "place") for i in ctx.has("place")]
        for act in acts:
            for s in R.L.TRANSPORTS[t]["stops"]:
                if act in s["actions"]:
                    out.append((8 + (0 if s["place"] in places else 3), {"intent": "record_action", "transport": t,
                                                                         "stop": s["seq"], "action": act}))
    for s in S[:6]:
        out.append((9 + _cue(keys, "open"), {"intent": "open", "entity": "shipment", "id": s}))
        out.append((9 + _cue(keys, "cancel"), {"intent": "cancel", "entity": "shipment", "id": s}))
        out.append((9 + _cue(keys, "delete"), {"intent": "delete", "entity": "shipment", "id": s}))
    # 2) driver status: person x status word x date reading
    sts = set(ctx.cat(i, "dss") for i in ctx.has("dss"))
    if sts and drivers:
        spans = []
        ds = [ctx.cat(i, "date") for i in ctx.has("date")]
        for d in ds:
            k_, a_, b_ = d["dval"]
            f, t_ = a_.isoformat(), b_.isoformat()
            if d["mod"] == "bis":
                spans += [{"from": R.TODAY.isoformat(), "to": t_}]
            elif d["mod"] in ("ab", "seit"):
                spans += [{"from": f}]
            else:
                spans += [{"from": f, "to": t_}, {"from": f}]
        if len(ds) == 2:
            spans.append({"from": ds[0]["dval"][1].isoformat(), "to": ds[1]["dval"][2].isoformat()})
        if not ds:
            spans = [{"from": R.TODAY.isoformat()}, {"from": R.TODAY.isoformat(), "to": R.TODAY.isoformat()}]
        for d in drivers[:6]:
            for st in sts:
                for sp in spans:
                    out.append((7, dict({"intent": "set_driver_status", "driver": d, "status": st}, **sp)))
    # 3) workload over ranges
    for d in drivers[:6]:
        for i in ctx.has("date"):
            dv = ctx.cat(i, "date")["dval"]
            if dv[0] == "range":
                out.append((8 + _cue(keys, "workload"), {"intent": "question", "type": "workload",
                            "slots": {"driver": d, "date": {"from": dv[1].isoformat(), "to": dv[2].isoformat()}}}))
    # 4) create: entity word + fields from atoms
    if ctx.has("vcreate"):
        for i in ctx.has("ent"):
            ent = ctx.cat(i, "ent")
            fields_alts = []
            pl = [ctx.cat(j, "place") for j in ctx.has("place")]
            if ent in ("transport", "shipment"):
                if len(pl) == 1:
                    fields_alts.append([{"origin": pl[0]}, {"destination": pl[0]}])
                elif len(pl) == 2:
                    fields_alts.append([{"origin": pl[0], "destination": pl[1]}])
            if ent == "customer" and pl:
                fields_alts.append([{"city": pl[0]}])
            cust = [x for r, x in P if r == "customer"]
            if cust and ent in ("shipment", "order"):
                fields_alts.append([{"customer": c} for c in cust[:3]])
            if drivers and ent == "transport":
                fields_alts.append([{"driver": d} for d in drivers[:3]])
            V = _vehicles(ctx)
            if V and ent == "transport":
                fields_alts.append([{"vehicle": v} for v in V[:2]])
            if days:
                f = {"transport": "date", "shipment": "pickup_date", "order": "order_date"}.get(ent)
                if f:
                    fields_alts.append([{f: d} for d in days[:2]])
            fl = [ctx.cat(j, "flag") for j in ctx.has("flag")]
            if ent == "shipment":
                for x in fl:
                    if x in ("adr", "reefer"):
                        fields_alts.append([{x: True}])
            for j in ctx.has("num") + ctx.has("numunit"):
                c = atoms[j]["cats"]
                if "num" in c and j + 1 < len(atoms) and atoms[j + 1]["key"] in R.L.NUM_FIELDS:
                    fld, scale = R.L.NUM_FIELDS[atoms[j + 1]["key"]]
                    v = c["num"] * scale
                    fields_alts.append([{fld: int(v) if v == int(v) else v}])
            for combo in itertools.islice(itertools.product(*fields_alts), 12):
                fields = {}
                for f in combo:
                    fields.update(f)
                out.append((7, {"intent": "create", "entity": ent, "fields": fields}))
    return out


_cand3 = candidates


def candidates(utterance, context=None, k=20, scores=False):
    """Ranked candidate plans. With scores=True each item is (generator_score, plan); lower is better.

    The score is the generator's own penalty (leftover words, dropped words, forced entity, intent transform),
    which a downstream ranker can use as a feature instead of only the position.
    """
    u2 = V.normalize_spoken(utterance)
    base_atoms = R.build_atoms(u2)
    is_oos, _ = S.detect_oos(utterance, base_atoms)
    if is_oos:
        return [], 0
    ranked, total = _cand3(u2, context, k=200)
    pool = [(i * 0.01 if i < 6 else 6 + i * 0.1, p) for i, p in enumerate(ranked)]
    try:
        pool += enumerate_more(u2, context)
    except Exception:
        pass
    best = {}
    for sc, p in pool:
        kk = _key(p)
        if kk not in best or sc < best[kk][0]:
            best[kk] = (sc, p)
    out = sorted(best.values(), key=lambda x: x[0])
    if scores:
        return [(sc, p) for sc, p in out[:k]], len(out)
    return [p for sc, p in out[:k]], len(out)


def single_reading(utterance, context, plan):
    """True when a view/count plan is the ONLY reading: one entity, every content atom has exactly one
    possible filter, no names, no typo fixes, no earlier-turn dependence, no date alternatives."""
    if not plan or plan.get("intent") not in ("view", "count"):
        return False
    if context and (context.get("prev") or context.get("selected")):
        return False
    atoms = R.build_atoms(utterance)
    if any(a.get("fuzzy") or a["cats"].get("fuzzy") for a in atoms):
        return False
    ctx = R.Ctx([dict(a, used=False) for a in atoms], context or {}, {})
    ents = set(ctx.cat(i, "ent") for i in ctx.has("ent"))
    if ents != {plan["entity"]}:
        return False
    for a in atoms:
        c = a["cats"]
        if any(k in c for k in R.PERSON_CATS):
            return False
        if "date" in c and c["date"].get("alt"):
            return False
    readings = [p for sc, p in enumerate_queries(utterance, context) if p["intent"] == plan["intent"]]
    keys = {_key(p) for p in readings}
    return len(keys) <= 1 and (not keys or _key(plan) in keys)
