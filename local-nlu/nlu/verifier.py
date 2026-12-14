"""Deterministic Post-Jev / Post-LLM Verifier & Calibrated Decision Policy (Improvement #3).

Enforces INV2, INV4, INV10 after a hosted selector (Jev or hedged fast-LLM) picks a candidate:
- Never executes a candidate that violates polarity parity, drops explicit IDs/plates,
  triggers the passive-future status trap, or fails write-safety checks.
- Applies calibrated probability + margin + unaccounted-token thresholds; converts uncertain
  or close picks into a 2-4 option one-click CLARIFY instead of guessing.
- Never silently EXECs an R1+ write: always emits PREVIEW (INV2).
"""
from . import recognizer as R
from . import safety as S

WRITE_INTENTS = {
    "update", "assign_driver", "unassign_driver", "assign_vehicle", "unassign_vehicle",
    "add_task", "remove_task", "record_action", "cancel", "delete", "set_driver_status",
}


def calibrated_prob_threshold(n_options: int, base: float = 0.85) -> float:
    """Option-count-aware probability threshold (blueprint 10 §3.2: avoids Jev's confidence formula distortion)."""
    if n_options <= 2:
        return min(0.95, base + 0.05)
    if n_options <= 5:
        return base
    return max(0.75, base - 0.03)


def decide_after_selector(
    utterance: str,
    context: dict,
    candidates: list,
    selector_result: dict,
    *,
    prob_base: float = 0.85,
    margin_min: float = 0.15,
    covered_min: float = 0.80,
    unaccounted_max: float = 0.25,
):
    """Apply deterministic verification + selective prediction over a hosted selector's output.

    `selector_result` expected shape:
      {
        "choice_idx": int | None,         # None means NONE / abstain
        "probs": [float, ...],            # per-candidate probabilities (optional)
        "covered": float,                 # Noul probability in [0, 1]
        "unaccounted": float,             # Noul probability that something in utterance was missed
        "mode": str,                      # "single_clear" | "ambiguous" | "out_of_scope" | "missing"
      }

    Returns:
      {"response": "EXEC"|"PREVIEW"|"CLARIFY"|"PROPOSE"|"REFUSE"|"FALLBACK",
       "plan"?: dict, "options"?: [dict], "reason": str, "vetoed_by"?: str}
    """
    atoms = R.build_atoms(utterance)
    is_oos, oos_cat = S.detect_oos(utterance, atoms)
    if is_oos:
        return {"response": "REFUSE", "reason": oos_cat}

    mode = selector_result.get("mode", "single_clear")
    if mode == "out_of_scope":
        return {"response": "REFUSE", "reason": "selector_oos"}

    idx = selector_result.get("choice_idx")
    covered = float(selector_result.get("covered", 0.0))
    unaccounted = float(selector_result.get("unaccounted", 0.0))
    probs = selector_result.get("probs") or []

    if idx is None or not (0 <= idx < len(candidates)):
        if candidates and mode == "ambiguous":
            return {"response": "CLARIFY", "options": candidates[:4], "reason": "selector_ambiguous"}
        return {"response": "FALLBACK", "reason": "selector_none"}

    picked = candidates[idx]

    # 1. Deterministic Code Gate (INV4): verify the picked plan independently of the model!
    ok, why = S.verify_local_plan(utterance, atoms, context, picked)
    if not ok:
        # Filter candidates to only those passing deterministic safety, offer as CLARIFY or FALLBACK
        safe_opts = [c for c in candidates[:6] if S.verify_local_plan(utterance, atoms, context, c)[0]]
        if safe_opts:
            return {"response": "CLARIFY", "options": safe_opts[:4], "reason": f"verifier_veto:{why}", "vetoed_by": why}
        return {"response": "FALLBACK", "reason": f"verifier_veto:{why}", "vetoed_by": why}

    # 2. Check probability, margin, covered, unaccounted
    p1 = probs[idx] if idx < len(probs) else covered
    other_probs = sorted([p for j, p in enumerate(probs) if j != idx], reverse=True)
    p2 = other_probs[0] if other_probs else 0.0
    theta = calibrated_prob_threshold(len(candidates), prob_base)

    # Conformal / margin-based CLARIFY when top-2 are close or mode is ambiguous
    if mode == "ambiguous" or (probs and (p1 - p2) < margin_min):
        ranked_idxs = sorted(range(len(candidates)), key=lambda j: -(probs[j] if j < len(probs) else 0.0))
        opts = [candidates[j] for j in ranked_idxs[:4] if S.verify_local_plan(utterance, atoms, context, candidates[j])[0]]
        if len(opts) >= 2:
            return {"response": "CLARIFY", "options": opts[:4], "reason": "low_margin_or_ambiguous"}
        return {"response": "PROPOSE", "plan": picked, "reason": "low_margin_single"}

    if p1 < theta or covered < covered_min or unaccounted > unaccounted_max:
        return {"response": "PROPOSE", "plan": picked, "reason": f"below_threshold(p1={p1:.2f},cov={covered:.2f},unacc={unaccounted:.2f})"}

    # 3. Write safety ceiling (INV2): R1+ writes ALWAYS return PREVIEW, never EXEC
    if picked.get("intent") in WRITE_INTENTS:
        return {"response": "PREVIEW", "plan": picked, "reason": "verified_write_preview"}

    return {"response": "EXEC", "plan": picked, "reason": "verified_hosted_exec"}
