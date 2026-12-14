"""Deterministic Dispatch Feasibility Engine & Compound Action Splitter (Improvement #8).

Implements INV1 (every fact computed in code from D) and INV7 (three-valued PASS / FAIL / UNKNOWN
logic — stale or missing data is never treated as PASS) over `seed.json`:
- `replacement(driver_id, date)`: finds affected tours, ranks all eligible replacement drivers
  with exact reasons, lists excluded drivers with violated rules (licence class, ADR cert,
  expiry date, availability, tour conflict), and flags UNKNOWN data gaps.
- `suggest_driver(transport_id)`: same feasibility kernel for a specific transport.
- `workload(driver_id, date_or_range)`: exact tour count, total distance, shipments, stops.
- `capacity(date)`: unassigned tours vs available drivers and vehicles on that date.
- `split_compound(utterance)`: splits multi-action utterances ("Maier ist ab morgen krank und
  wer kann seine Touren übernehmen?") into ordered, previewable steps without dropping any clause.
"""
import datetime as dt
import re
from . import lexicon as L
from . import data as D
from .text import fold

TODAY = dt.date.fromisoformat(L.SEED["today"])
LIC_RANK = {"B": 1, "C1E": 2, "C": 3, "CE": 4}
VTYPE_MIN_LIC = {"van": "B", "rigid": "C", "tractor": "CE", "reefer": "CE", "tanker": "CE"}


def _required_licence(transport):
    vid = transport.get("vehicle")
    v = D.VEH.get(vid) if vid else None
    vtype = v["vehicle_type"] if v else "tractor"
    return VTYPE_MIN_LIC.get(vtype, "CE")


def _needs_adr(transport):
    return any(L.SHIPMENTS[s]["adr"] for s in transport.get("shipments", []) if s in L.SHIPMENTS)


def check_driver_feasibility(driver_id: str, transport_id: str):
    """Three-valued feasibility kernel F(driver, transport, D) -> PASS | FAIL | UNKNOWN."""
    d = D.DRV.get(driver_id)
    t = L.TRANSPORTS.get(transport_id)
    if not d or not t:
        return {"verdict": "FAIL", "reasons": ["record_not_found"], "unknowns": []}

    t_date = dt.date.fromisoformat(t["date"])
    fails = []
    unknowns = []
    reasons = []

    # 1. Availability status (for today / active conflict)
    if t_date == TODAY and d["status"] in ("sick", "vacation", "off"):
        fails.append(f"status={d['status']}")
    elif t_date > TODAY and d["status"] in ("sick", "vacation"):
        # Unknown whether sickness/vacation extends to future date without end-date metadata
        unknowns.append(f"current_status_{d['status']}_end_unknown")

    # 2. Existing tour conflict on the same date
    same_day = [
        ot["id"] for ot in L.TRANSPORTS.values()
        if ot["driver"] == driver_id and ot["date"] == t["date"]
        and ot["id"] != transport_id and ot["status"] not in ("cancelled", "completed")
    ]
    if same_day:
        fails.append(f"conflict_tours={','.join(same_day)}")

    # 3. Licence class check
    req_lic = _required_licence(t)
    if not d.get("license_class"):
        unknowns.append("license_class_missing")
    elif LIC_RANK.get(d["license_class"], 0) < LIC_RANK[req_lic]:
        fails.append(f"license={d['license_class']}<{req_lic}")

    # 4. Licence & Code 95 expiry on effective tour date (INV7: missing or corrupt = UNKNOWN)
    for field, label in (("license_expiry", "license_expired"), ("code95_expiry", "code95_expired")):
        exp = d.get(field)
        if not exp:
            unknowns.append(f"{field}_missing")
        else:
            try:
                if dt.date.fromisoformat(exp) < t_date:
                    fails.append(f"{label}({exp})")
            except ValueError:
                unknowns.append(f"{field}_invalid({exp})")

    # 5. ADR certificate check
    if _needs_adr(t):
        if d.get("adr_cert") is None:
            unknowns.append("adr_cert_missing")
        elif not d["adr_cert"]:
            fails.append("no_adr_cert")
        else:
            reasons.append("ADR_ok")

    # Ranking score (lower is better): home-base match, available status, weekly load
    same_base = d.get("home_base") == t["stops"][0]["place"] if t.get("stops") else False
    if same_base:
        reasons.append(f"same_base({d['home_base']})")
    week_start = t_date - dt.timedelta(days=t_date.weekday())
    week_end = week_start + dt.timedelta(days=6)
    week_tours = sum(
        1 for ot in L.TRANSPORTS.values()
        if ot["driver"] == driver_id and ot["status"] != "cancelled"
        and week_start <= dt.date.fromisoformat(ot["date"]) <= week_end
    )
    reasons.append(f"week_tours={week_tours}")

    if fails:
        verdict = "FAIL"
    elif unknowns:
        verdict = "UNKNOWN"
    else:
        verdict = "PASS"

    cost = (0 if same_base else 10) + week_tours * 3 + (0 if d["status"] == "available" else 5)
    return {
        "driver": driver_id,
        "name": f"{d['first_name']} {d['last_name']}",
        "home_base": d["home_base"],
        "verdict": verdict,
        "cost": cost,
        "reasons": reasons,
        "fails": fails,
        "unknowns": unknowns,
    }


def suggest_driver(transport_id: str, exclude_driver: str = None):
    """Compute ranked feasible, conditional/unknown, and excluded drivers for a transport."""
    t = L.TRANSPORTS.get(transport_id)
    if not t:
        return {"error": f"Transport {transport_id} existiert nicht"}
    results = []
    for d in L.DRIVERS:
        if d["id"] == exclude_driver:
            continue
        results.append(check_driver_feasibility(d["id"], transport_id))
    feasible = sorted([r for r in results if r["verdict"] == "PASS"], key=lambda x: (x["cost"], x["driver"]))
    unknown = sorted([r for r in results if r["verdict"] == "UNKNOWN"], key=lambda x: (x["cost"], x["driver"]))
    infeasible = [r for r in results if r["verdict"] == "FAIL"]
    return {
        "transport": transport_id,
        "date": t["date"],
        "origin": t["stops"][0]["place"] if t.get("stops") else None,
        "destination": t["stops"][-1]["place"] if t.get("stops") else None,
        "needs_adr": _needs_adr(t),
        "required_license": _required_licence(t),
        "feasible": feasible,
        "unknown": unknown,
        "infeasible_count": len(infeasible),
        # INV7 / D4: only assert "niemand" when BOTH feasible and unknown are empty!
        "closure_nobody": len(feasible) == 0 and len(unknown) == 0,
    }


def replacement(driver_id: str, date_iso: str):
    """Disruption engine: find affected tours of an absent driver and pre-compute replacements."""
    affected = [
        t["id"] for t in L.TRANSPORTS.values()
        if t["driver"] == driver_id and t["date"] >= date_iso and t["status"] not in ("cancelled", "completed")
    ]
    per_tour = [suggest_driver(tid, exclude_driver=driver_id) for tid in sorted(affected)]
    return {
        "absent_driver": driver_id,
        "from_date": date_iso,
        "affected_tours": sorted(affected),
        "recommendations": per_tour,
    }


def workload(driver_id: str, date_spec):
    if isinstance(date_spec, dict):
        d1, d2 = date_spec["from"], date_spec["to"]
    else:
        d1 = d2 = date_spec
    tours = [
        t for t in L.TRANSPORTS.values()
        if t["driver"] == driver_id and t["status"] != "cancelled" and d1 <= t["date"] <= d2
    ]
    return {
        "driver": driver_id,
        "from": d1,
        "to": d2,
        "tour_count": len(tours),
        "total_km": sum(t.get("distance_km", 0) for t in tours),
        "shipment_count": sum(len(t.get("shipments", [])) for t in tours),
        "tours": [t["id"] for t in tours],
    }


def capacity(date_iso: str):
    day_tours = [t for t in L.TRANSPORTS.values() if t["date"] == date_iso and t["status"] != "cancelled"]
    unassigned = [t["id"] for t in day_tours if not t.get("driver")]
    busy_drivers = {t["driver"] for t in day_tours if t.get("driver")}
    avail_drivers = [d["id"] for d in L.DRIVERS if d["id"] not in busy_drivers and d["status"] not in ("sick", "vacation", "off")]
    avail_vehicles = [v["id"] for v in L.VEHICLES if v["status"] == "available"]
    return {
        "date": date_iso,
        "total_tours": len(day_tours),
        "unassigned_tours": unassigned,
        "free_drivers": len(avail_drivers),
        "free_vehicles": len(avail_vehicles),
    }


_CLAUSE_SPLIT_RE = re.compile(r"\s*(?:;\s*|,\s*(?:und\s+|dann\s+)?|\s+und\s+(?:dann\s+)?|\s+dann\s+)", re.I)
_PREDICATE_CUES = {
    "zeig", "zeige", "liste", "offne", "oeffne", "stornier", "storniere", "stornieren", "losch", "losche",
    "verschieb", "verschiebe", "weise", "gib", "tausch", "tausche", "meld", "melde", "setz", "setze",
    "leg", "lege", "erstell", "erstelle", "wer", "wann", "warum", "wie", "krank", "urlaub", "frei",
    "soll", "ubernimmt", "fahrt", "anlegen", "erfassen", "canceln", "abziehen", "entfernen", "hinzufugen",
    "markier", "markiere", "schick", "ruf",
}


def split_compound(utterance: str):
    """Split a compound multi-action utterance into ordered clauses ONLY when both sides carry their own predicate.
    Preserves value coordination like 'Touren nach Berlin und Hamburg' or 'heute und morgen' as a single clause."""
    parts = [p.strip() for p in _CLAUSE_SPLIT_RE.split(utterance) if p.strip()]
    if len(parts) <= 1:
        return [utterance]

    def has_pred(clause):
        words = set(re.findall(r"[a-z0-9-]+", fold(clause)))
        return bool(words & _PREDICATE_CUES)

    merged = [parts[0]]
    for part in parts[1:]:
        if has_pred(merged[-1]) and has_pred(part):
            merged.append(part)
        else:
            merged[-1] = merged[-1] + " und " + part
    return merged
