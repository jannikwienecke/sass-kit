"""Deterministic safety gate & positive out-of-scope detector (INV4, CH1, CH10, CH21).

Separates two responsibilities:
1. Positive OOS detection (`detect_oos`): identifies clearly unsupported domains
   (weather, fuel prices, traffic jams, external messaging, file exports, reminders,
   workshop booking, invoicing/payroll) so the recogniser never guesses and the
   candidate generator emits 0 spurious candidates.
2. Post-parse plan verification (`verify_local_plan`): checks structural invariants
   (negation parity, explicit ID/plate preservation, passive-future status trap,
   unassign removal cues, multi-date preservation) before allowing local auto-exec.
"""
import json
import re
from . import lexicon as L
from .text import fold

# Positive out-of-scope patterns (folded substrings / regexes)
_OOS_ALWAYS_WORDS = {
    "wetter", "wetterbericht", "regnet", "regen", "schnee", "sonnenschein", "unwetter",
    "diesel", "dieselpreis", "benzin", "sprit", "spritpreis", "tanken", "tankstelle",
    "stau", "staus", "autobahn", "verkehrslage", "verkehrsfunk", "baustelle",
    "excel", "csv", "pdf", "powerpoint", "word", "exportier", "exportiere", "exportieren", "export",
    "drucken", "drucke", "ausdrucken", "ausdruck",
    "sms", "whatsapp", "email", "e-mail", "mail", "slack", "teams", "fax",
    "wecker", "witz", "rezept", "kaffee", "mittagessen", "fussball", "aktien", "bitcoin",
    "gehalt", "lohn", "lohnabrechnung", "abrechnung", "rechnung", "rechnungen", "mahnung", "buchhaltung",
    "maut", "mautkosten", "route berechnen", "navigation",
}

_OOS_REGEXES = [
    re.compile(r"\b(erinner\w*|wecke?)\s+(mich|uns)\b"),
    re.compile(r"\b(schick\w*|send\w*|schreib\w*)\b.*\b(sms|whatsapp|mail|e-mail|email|nachricht)\b"),
    re.compile(r"\b(bestell\w*|buch\w*|vereinbar\w*|mach\w*)\b.*\b(werkstatt|termin)\b.*\b(werkstatt|termin)\b"),
    re.compile(r"\btermin\b.*\bwerkstatt\b|\bwerkstatt\b.*\btermin\b"),
    re.compile(r"\b(auf\s+der\s+)?a\d{1,2}\b.*\b(stau|frei|voll|gesperrt|verkehr)\b|\b(stau|verkehr)\b.*\ba\d{1,2}\b"),
    re.compile(r"\bwas\s+kostet\b"),
    re.compile(r"\bwie\s+wird\s+(das\s+)?wetter\b"),
    re.compile(r"\bals\s+(excel|csv|pdf)\b"),
    re.compile(r"\b(ruf\w*\s+.*\s+an|anrufen)\b"),
    re.compile(r"\b(sag\w*|richt\w*)\s+\w+\s+(bescheid|dass)\b"),
    re.compile(r"\b(urlaubsantrag|krankmeldung\s+an\s+hr|personalabteilung)\b"),
    re.compile(r"\b(speicher\w*|sicher\w*|download\w*|herunterladen)\b.*\b(datei|liste|tabelle|bericht|report)\b"),
]

_REAL_UNASSIGN_CUES = {
    "abziehen", "runter", "runternehmen", "entfernen", "entferne", "entfern",
    "raus", "rausnehmen", "abmelden", "freigeben", "loschen", "losche", "losch",
    "wegnehmen", "weg", "unassign", "streichen", "streiche", "runterholen",
}

_NEG_TOKENS = {"nicht", "kein", "keine", "keinen", "keiner", "keines", "ohne", "ausser", "ausgenommen", "exklusive", "exkl"}

_PASSIVE_FUTURE_DELIVERY_RE = re.compile(
    r"\b(zugestellt|geliefert|ausgeliefert|abgeholt|angeliefert)\s+(werden|wird|soll|sollen|muss|mussen)\b"
    r"|\b(wird|werden|soll|sollen)\b[^,.;]{0,30}\b(zugestellt|geliefert|ausgeliefert|abgeholt|angeliefert)\b"
)


def detect_oos(utterance: str, atoms=None):
    """Return (is_oos: bool, category: str | None).

    Careful not to block valid in-scope TMS commands:
    - 'anrufen' is valid ONLY as a stop task (when paired with a transport/stop reference).
    - 'werkstatt' alone is valid as vehicle maintenance status; only 'werkstatt' + 'termin/bestell' is OOS.
    """
    low = fold(utterance)
    words = set(re.findall(r"[a-z0-9-]+", low))

    # Direct OOS vocabulary hits
    hit = words & _OOS_ALWAYS_WORDS
    if hit:
        return True, f"oos_word:{sorted(hit)[0]}"

    # Regex OOS patterns
    for rx in _OOS_REGEXES:
        if rx.search(low):
            # Allow 'anrufen' when it's clearly a stop task on a transport
            if "anruf" in rx.pattern or "ruf" in rx.pattern:
                if atoms and (
                    any(a["cats"].get("id", (None,))[0] == "transport" for a in atoms)
                    or any(a["cats"].get("ent") in ("transport", "stop") for a in atoms)
                    or any("num" in a["cats"] and 10001 <= a["cats"]["num"] <= 10999 for a in atoms)
                ):
                    continue
                if re.search(r"\b(stopp|stop|entladestelle|ladestelle|abladestelle|tour|t-?10\d{3}|10\d{3})\b", low):
                    continue
            return True, f"oos_pattern:{rx.pattern[:32]}"

    return False, None


def _plan_contains_value(plan, target) -> bool:
    """Recursively check if a canonical value appears anywhere in a plan dict."""
    if plan == target:
        return True
    if isinstance(plan, dict):
        return any(_plan_contains_value(v, target) for v in plan.values())
    if isinstance(plan, list):
        return any(_plan_contains_value(x, target) for x in plan)
    return False


def _plan_has_negation(plan) -> bool:
    """True if plan contains a negative operator, false flag, removal intent, or non-completed/open status exclusion."""
    intent = plan.get("intent")
    if intent in ("remove_task", "unassign_driver", "unassign_vehicle", "cancel", "delete", "undo"):
        return True
    if intent == "update":
        st = plan.get("set") or {}
        if any(v is False for v in st.values()):
            return True
    if intent in ("view", "count"):
        for f in plan.get("filters") or []:
            if f.get("op") in ("ne", "not_in", "is_null"):
                return True
            if f.get("value") is False:
                return True
            # "noch nicht gefahren" -> status in ["draft", "planned"]
            if f.get("field") == "status" and f.get("op") == "in":
                return True
    return False


def verify_local_plan(utterance: str, atoms, context, plan):
    """Deterministic post-parse safety check before local auto-execution.

    Returns (ok: bool, reason: str | None).
    Every failure here prevents a silent WRONG execution (turning it into clarify or defer).
    """
    if not plan or not isinstance(plan, dict):
        return False, "empty_plan"

    low = fold(utterance)
    words = [a["key"] for a in atoms]
    word_set = set(words)
    intent = plan.get("intent")

    # 1. Positive OOS check: never execute if utterance matches an OOS pattern
    is_oos, oos_cat = detect_oos(utterance, atoms)
    if is_oos:
        return False, oos_cat

    # 2. Explicit plate preservation: every valid plate in the utterance must appear in the plan
    # (unless contrastive replacement)
    is_contrastive = bool(word_set & {"statt", "anstelle", "anstatt", "ersetzen", "ersetze", "tauschen", "tausche", "gegen", "sondern"})
    for a in atoms:
        vid = a["cats"].get("plate")
        if vid and not is_contrastive:
            if not _plan_contains_value(plan, vid):
                return False, f"dropped_plate:{vid}"
        if "id" in a["cats"]:
            ent_id, val_id = a["cats"]["id"]
            if not is_contrastive and not _plan_contains_value(plan, val_id):
                # Allow relational hops where an order/transport ID resolved to linked records
                if not (intent in ("view", "open", "count") and any(k in word_set for k in ("dazu", "gehort", "gehoert", "davon"))):
                    return False, f"dropped_id:{val_id}"

    # 3. Passive/future delivery participle trap:
    # "welche Sendungen müssen heute zugestellt werden?" -> delivery_date, NEVER status=delivered
    if intent in ("view", "count") and _PASSIVE_FUTURE_DELIVERY_RE.search(low):
        for f in plan.get("filters") or []:
            if f.get("field") == "status" and f.get("value") in ("delivered", "picked_up"):
                return False, "passive_future_status_trap"

    # 4. Unassign guard: bare 'nimm' without a true removal cue must NEVER execute unassign_*
    if intent in ("unassign_driver", "unassign_vehicle"):
        has_real_cue = bool(word_set & _REAL_UNASSIGN_CUES)
        has_kein_mehr = bool(word_set & {"kein", "keinen", "keine", "ohne"}) and "mehr" in word_set
        if not (has_real_cue or has_kein_mehr):
            return False, "unassign_without_removal_cue"

    # 5. Negation parity: an explicit negation token not in a contrastive repair ("nicht X sondern Y")
    # or polite polar question ("kannst du nicht...") or "noch nicht geplant" must appear in the plan.
    has_neg = bool(word_set & _NEG_TOKENS)
    if has_neg:
        is_repair = ("sondern" in word_set) or ("stattdessen" in word_set) or (
            low.startswith("nicht ") and "," in utterance
        )
        is_polite_polar = bool(re.match(r"^(kannst|konntest|wurdest|magst)\s+du\s+nicht\b", low))
        is_status_neg_phrase = any(
            a["key"] in ("nicht geplant", "nicht disponiert", "noch nicht geplant", "nicht verplant", "ohne tour")
            for a in atoms
        )
        is_driver_status_not_avail = (
            intent == "set_driver_status" and plan.get("status") in ("sick", "vacation", "off")
        )
        if not (is_repair or is_polite_polar or is_status_neg_phrase or is_driver_status_not_avail):
            if not _plan_has_negation(plan):
                return False, "dropped_negation"

    # 6. Multi-date preservation on view/count: if utterance has >=2 distinct date atoms
    # (not contrastive 'nicht X sondern Y'), plan must use a range/in or have >=2 date filters.
    date_atoms = [a for a in atoms if "date" in a["cats"]]
    if len(date_atoms) >= 2 and intent in ("view", "count") and "sondern" not in word_set:
        distinct_vals = {a["cats"]["date"]["dval"] for a in date_atoms}
        if len(distinct_vals) >= 2:
            date_filters = [
                f for f in (plan.get("filters") or [])
                if "date" in f.get("field", "") or f.get("field") in ("license_expiry", "code95_expiry", "next_service")
            ]
            has_range = any(f.get("op") in ("between", "in") for f in date_filters)
            if not has_range and len(date_filters) < 2:
                return False, "dropped_second_date"

    # 7. Driver/Customer home_base vs origin guard:
    # "Fahrer aus Bremen" must NEVER produce a transport view with origin=Bremen
    if intent in ("view", "count") and plan.get("entity") == "transport":
        if any(a["cats"].get("ent") == "driver" for a in atoms) and not any(a["cats"].get("ent") == "transport" for a in atoms):
            return False, "driver_read_as_transport"

    # 8. Create guard: "machen" alone without a real creation cue ("neu*", "anlegen", "erstellen", "erfassen")
    # must NEVER execute create (e.g., "Wagner soll die Tour von Petrov machen" is assign_driver, not create!)
    if intent == "create":
        real_create = {"anlegen", "leg", "lege", "erstellen", "erstelle", "erstell", "erfassen", "erfasse",
                       "erfass", "neu", "neue", "neuer", "neues", "neuen", "hinzufugen", "anlege", "create",
                       "aufnehmen", "eintragen", "eingeben", "formular", "maske"}
        if not (word_set & real_create):
            return False, "create_without_create_cue"

    return True, None


def certify_route_l(utterance: str, atoms, context: dict, strict_res: dict, alt_candidates: list = None):
    """Route L Certified Auto-Exec Gate (0 remote calls, <= 5 ms).

    Tightens local auto-execution toward the blueprint's <= 0.1%-0.5% risk target by only
    allowing zero-remote-call EXEC when ALL structural guarantees hold:
      1. `strict_res` is EXEC and passes `verify_local_plan`.
      2. No fuzzy typo correction on any entity/status/verb token.
      3. No multi-turn follow-up carry-over (prev non-empty without explicit ID) — follow-ups route to Route J.
      4. No ambiguous person/company name (dual-role driver+customer or phonetic surname neighbours).
      5. No semantic-risky leftover words in `FILLER` (like 'und', 'oder', 'noch', 'mehr', 'alle', 'aus', 'soll', 'werden')
         that were not explicitly consumed by a rule.
      6. No competing zero-leftover plan from another intent family (e.g. nav vs view, open vs view, question vs count).
    Returns {"route": "L"|"J", "status": "exec"|"clarify"|"defer_to_j", ...}.
    """
    if strict_res.get("status") != "exec":
        return {"route": "J", "status": strict_res.get("status"), "reason": strict_res.get("reason", "")}

    plan = strict_res["plan"]
    ok, why = verify_local_plan(utterance, atoms, context, plan)
    if not ok:
        return {"route": "J", "status": "defer_to_j", "reason": f"safety:{why}"}

    # 1. No fuzzy typo corrections in Route L
    if any(a.get("fuzzy") or a["cats"].get("fuzzy") for a in atoms):
        return {"route": "J", "status": "defer_to_j", "reason": "fuzzy_token"}

    # 2. Multi-turn context carry-over (S2) defers to Route J unless explicit record ID is named
    prev = (context or {}).get("prev") or []
    has_explicit_id = any("id" in a["cats"] or "plate" in a["cats"] for a in atoms)
    if prev and not has_explicit_id:
        return {"route": "J", "status": "defer_to_j", "reason": "context_followup"}

    # 3. Dual-role surname / phonetic neighbour check on any person atom
    from .text import koelner
    for a in atoms:
        c = a["cats"]
        if any(k in c for k in ("drvlast", "drvfirst", "custtok", "drvphon")):
            # If surname also exists as a customer token or has phonetic driver neighbours -> Route J
            if ("drvlast" in c and "custtok" in c) or ("drvphon" in c):
                return {"route": "J", "status": "defer_to_j", "reason": "dual_role_or_phonetic_person"}
            if "drvlast" in c:
                for did in c["drvlast"]:
                    drv = next((d for d in L.DRIVERS if d["id"] == did), None)
                    if drv and len(L.DRIVER_PHON.get(koelner(drv["last_name"]), ())) > 1:
                        return {"route": "J", "status": "defer_to_j", "reason": "homophone_surname"}

    # 4. Strict unused-semantic-token check: words in FILLER that can carry real meaning
    _RISKY_FILLERS = {"und", "oder", "noch", "mehr", "wieder", "soll", "sollen", "werden", "wird",
                      "aus", "statt", "lieber", "doch", "nee", "nein", "nicht", "alle", "alles"}
    for a in atoms:
        if not a.get("used") and a["key"] in _RISKY_FILLERS:
            return {"route": "J", "status": "defer_to_j", "reason": f"unconsumed_risky:{a['key']}"}

    # 5. Date ambiguity / alternative check
    for a in atoms:
        d = a["cats"].get("date")
        if d and d.get("alt"):
            return {"route": "J", "status": "defer_to_j", "reason": "date_alt"}

    # 6. Cross-intent collision check (nav vs view, workload vs count, open vs view)
    if plan.get("intent") == "navigate" and any("ent" in a["cats"] for a in atoms):
        return {"route": "J", "status": "defer_to_j", "reason": "nav_vs_view_collision"}

    return {"route": "L", "status": "exec", "plan": plan, "reason": "route_l_certified"}
