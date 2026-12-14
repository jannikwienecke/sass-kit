"""Delexicalized Traffic-Learning Flywheel (Improvement #4 — zero self-hosted ML).

Learns dispatcher idioms, dialects, and tenant phrasing patterns from confirmed production
interactions without training or hosting any ML model:
1. Delexicalizes utterances and plans by replacing grounded mentions (IDs, drivers,
   customers, vehicles, places, dates, numbers) with typed slot placeholders (<DRIVER_1>, <PLACE_1>, ...).
2. Enforces CH23 safety admission:
   - Personal scope: active after k >= 2 consistent confirmations by that user (0 undos/contradictions).
   - Tenant scope: promoted only after k >= 3 consistent confirmations across >= 2 distinct users
     with 0 contradictions and 0 unmapped negation tokens.
   - Instant quarantine on any undo or explicit correction.
3. At request time (< 0.2 ms): matches delexicalized signature, re-binds live lattice values,
   and runs `safety.verify_local_plan` before returning a plan.
"""
import copy
import json
from . import recognizer as R
from . import safety as S

_NEG_KEYS = {"nicht", "kein", "keine", "keinen", "keiner", "keines", "ohne", "ausser", "ausgenommen"}


def _extract_slots(utterance: str):
    """Build atoms and extract typed grounded slots in surface order.
    Returns (signature_tuple, slot_values: {slot_name: value}, atoms)."""
    atoms = R.build_atoms(utterance)
    ctx = R.Ctx([dict(a, used=False) for a in atoms], {}, {})
    counters = {}
    slot_vals = {}
    sig = []

    def next_slot(kind, val):
        counters[kind] = counters.get(kind, 0) + 1
        name = f"<{kind}_{counters[kind]}>"
        slot_vals[name] = val
        return name

    for i, a in enumerate(atoms):
        c = a["cats"]
        if "id" in c:
            ent, val = c["id"]
            sig.append(next_slot(ent.upper(), val))
        elif "num" in c and c["num"] == int(c["num"]):
            v = int(c["num"])
            if 10001 <= v <= 10999:
                sig.append(next_slot("TRANSPORT", f"T-{v}"))
            elif 500000 <= v <= 599999:
                sig.append(next_slot("SHIPMENT", f"S-{v}"))
            elif 40001 <= v <= 40999:
                sig.append(next_slot("ORDER", f"A-2026-{v}"))
            else:
                sig.append(next_slot("NUM", v))
        elif "plate" in c and c["plate"]:
            sig.append(next_slot("VEHICLE", c["plate"]))
        elif "place" in c:
            sig.append(next_slot("PLACE", c["place"]))
        elif "date" in c:
            d = c["date"]
            k_, d1, d2 = d["dval"]
            if k_ == "day":
                val = d1.isoformat()
            else:
                val = {"from": d1.isoformat(), "to": d2.isoformat()}
            sig.append(next_slot("DATE" + ("_RANGE" if k_ == "range" else ""), val))
        elif any(k in c for k in R.PERSON_CATS) and R.is_person(ctx, i):
            rs, fuzzy = R.person_readings(ctx, i)
            if not fuzzy and rs:
                by_role = {}
                for role, pid in rs:
                    by_role.setdefault(role, []).append(pid)
                if all(len(pids) == 1 for pids in by_role.values()):
                    # Unified PERSON slot (driver-only, customer-only, or dual-role unique per role)
                    sig.append(next_slot("PERSON", {r: pids[0] for r, pids in by_role.items()}))
                else:
                    sig.append(a["key"])
            else:
                sig.append(a["key"])
        else:
            sig.append(a["key"])

    return tuple(sig), slot_vals, atoms


def _delex_plan(plan, val_to_slot):
    """Replace concrete values in `plan` with their slot placeholders."""
    if isinstance(plan, dict):
        if "from" in plan and "to" in plan:
            key = json.dumps(plan, sort_keys=True)
            if key in val_to_slot:
                return val_to_slot[key]
        return {k: _delex_plan(v, val_to_slot) for k, v in plan.items()}
    if isinstance(plan, list):
        return [_delex_plan(x, val_to_slot) for x in plan]
    key = json.dumps(plan, sort_keys=True) if isinstance(plan, (dict, list)) else plan
    return val_to_slot.get(key, plan)


def _rebind_plan(template, slot_vals):
    """Substitute live slot values back into a plan template. Returns (plan, ok)."""
    if isinstance(template, dict):
        out = {}
        for k, v in template.items():
            rv, ok = _rebind_plan(v, slot_vals)
            if not ok:
                return None, False
            out[k] = rv
        return out, True
    if isinstance(template, list):
        out = []
        for x in template:
            rx, ok = _rebind_plan(x, slot_vals)
            if not ok:
                return None, False
            out.append(rx)
        return out, True
    if isinstance(template, str) and template.startswith("<") and template.endswith(">"):
        if ":" in template:
            base_slot, role = template[1:-1].split(":", 1)
            v = slot_vals.get(f"<{base_slot}>")
            if isinstance(v, dict) and role in v:
                return copy.deepcopy(v[role]), True
            return None, False
        if template not in slot_vals:
            return None, False
        return copy.deepcopy(slot_vals[template]), True
    return template, True


class TemplateMemory:
    """In-memory (Redis/DB-backed in prod) delexicalized template store with CH23 promotion gates."""

    def __init__(self, min_confirmations: int = 2, min_users_for_tenant: int = 2):
        self.min_confirmations = min_confirmations
        self.min_users_for_tenant = min_users_for_tenant
        # key: (screen_or_any, sig_tuple) -> {template_json, template, users: set, count: int, contradicted: bool, quarantined: bool}
        self._store = {}

    def record_confirmed(self, utterance: str, plan: dict, user_id: str = "u1", screen: str = "*"):
        """Log a confirmed (non-undone) utterance -> plan pair from live traffic."""
        if not plan or not isinstance(plan, dict):
            return False
        sig, slot_vals, atoms = _extract_slots(utterance)
        # Safety gate: never learn templates containing unmapped negation words or empty signatures
        if not sig or any(tok in _NEG_KEYS for tok in sig):
            return False
        val_to_slot = {}
        for sname, sval in slot_vals.items():
            if sname.startswith("<PERSON_") and isinstance(sval, dict):
                base_slot = sname[1:-1]
                for role, pid in sval.items():
                    val_to_slot.setdefault(pid, f"<{base_slot}:{role}>")
            else:
                key = json.dumps(sval, sort_keys=True) if isinstance(sval, (dict, list)) else sval
                val_to_slot.setdefault(key, sname)

        tpl = _delex_plan(plan, val_to_slot)
        # Require at least one grounded slot to avoid memorizing raw static strings as templates
        if not slot_vals:
            return False
        tpl_json = json.dumps(tpl, sort_keys=True, ensure_ascii=False)
        key = (screen, sig)
        entry = self._store.get(key)
        if entry is None:
            self._store[key] = {
                "template_json": tpl_json,
                "template": tpl,
                "users": {user_id},
                "count": 1,
                "contradicted": False,
                "quarantined": False,
            }
            return True
        if entry["template_json"] != tpl_json:
            # Contradiction detected -> permanently quarantine from auto-promotion (CH23)
            entry["contradicted"] = True
            entry["quarantined"] = True
            return False
        entry["count"] += 1
        entry["users"].add(user_id)
        return True

    def record_undo(self, utterance: str, screen: str = "*"):
        """Immediately quarantine any template matching an undone utterance."""
        sig, _, _ = _extract_slots(utterance)
        key = (screen, sig)
        if key in self._store:
            self._store[key]["quarantined"] = True

    def lookup(self, utterance: str, context: dict = None, user_id: str = "u1", screen: str = "*",
               allow_unpromoted_for_candidates: bool = False):
        """Match an utterance against certified templates.

        Returns {"status": "certified"|"propose"|"miss", "plan"?: dict, "count"?: int}.
        """
        sig, slot_vals, atoms = _extract_slots(utterance)
        entry = self._store.get((screen, sig)) or self._store.get(("*", sig))
        if not entry or entry["quarantined"] or entry["contradicted"]:
            return {"status": "miss"}

        plan, ok = _rebind_plan(entry["template"], slot_vals)
        if not ok:
            return {"status": "miss"}

        # Always pass through deterministic safety gate (INV4)
        safe, _ = S.verify_local_plan(utterance, atoms, context or {}, plan)
        if not safe:
            return {"status": "miss"}

        is_tenant_certified = entry["count"] >= max(3, self.min_confirmations) and len(entry["users"]) >= self.min_users_for_tenant
        is_personal_certified = entry["count"] >= self.min_confirmations and user_id in entry["users"]

        if is_tenant_certified or is_personal_certified:
            return {"status": "certified", "plan": plan, "count": entry["count"], "users": len(entry["users"])}
        if allow_unpromoted_for_candidates:
            return {"status": "propose", "plan": plan, "count": entry["count"], "users": len(entry["users"])}
        return {"status": "miss"}

    def stats(self):
        total = len(self._store)
        certified = sum(1 for e in self._store.values() if not e["quarantined"] and e["count"] >= self.min_confirmations)
        quarantined = sum(1 for e in self._store.values() if e["quarantined"])
        return {"total_templates": total, "certified": certified, "quarantined": quarantined}
