"""Resilient Multi-Provider Orchestrator with Deadline Ladder & Circuit Breaker (Improvement #9).

Coordinates:
  Tier 0 (0-25 ms)   : Certified Local Parser + Delexicalized Template Memory (0 remote calls)
  Tier 1 (25-340 ms) : Speculative / Primary Hosted Verifier (pinned Jev, 0 retries, hash cache)
  Tier 2 (fallback)  : Hedged Secondary Hosted Verifier (e.g. prompt-cached Haiku/Flash-Lite JSON schema)
  Tier 3 (degraded)  : Local Top-3 CLARIFY / PROPOSE (INV8: never guess when providers are slow/down)
"""
import hashlib
import json
import time
from collections import deque
from . import recognizer as R
from . import candidates as C
from . import safety as S
from . import verifier as V


class CircuitBreaker:
    """Rolling-window circuit breaker: opens for `cooldown_s` on 429 or >=5 misses in last 20 calls."""

    def __init__(self, window: int = 20, fail_threshold: int = 5, cooldown_s: float = 30.0):
        self.window = deque(maxlen=window)
        self.fail_threshold = fail_threshold
        self.cooldown_s = cooldown_s
        self.open_until = 0.0

    def is_open(self, now: float) -> bool:
        return now < self.open_until

    def record_ok(self):
        self.window.append(1)

    def record_fail(self, now: float, immediate_open: bool = False):
        self.window.append(0)
        fails = sum(1 for x in self.window if x == 0)
        if immediate_open or fails >= self.fail_threshold:
            self.open_until = now + self.cooldown_s


class ResilientRouter:
    def __init__(
        self,
        primary_fn=None,
        secondary_fn=None,
        template_memory=None,
        fast_deadline_ms: float = 340.0,
        late_deadline_ms: float = 870.0,
        cache_ttl_s: float = 600.0,
    ):
        self.primary_fn = primary_fn
        self.secondary_fn = secondary_fn
        self.template_memory = template_memory
        self.fast_deadline_ms = fast_deadline_ms
        self.late_deadline_ms = late_deadline_ms
        self.cache_ttl_s = cache_ttl_s
        self.primary_breaker = CircuitBreaker()
        self.secondary_breaker = CircuitBreaker()
        self.cache = {}  # hash -> (expires_at, selector_result)

    def _cache_key(self, utterance, context, cands):
        payload = json.dumps({"u": utterance, "c": context, "k": cands}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha1(payload.encode()).hexdigest()

    def route(self, utterance: str, context: dict = None, now: float = None, typing_lead_ms: float = 0.0):
        """Route one request and return (response_dict, telemetry_dict)."""
        now = time.monotonic() if now is None else now
        t0 = time.perf_counter()
        context = context or {}

        # Tier 0a: Local certified parser (< 5 ms, 0 external calls)
        local = R.recognize(utterance, context)
        local_ms = (time.perf_counter() - t0) * 1000.0

        if local.get("oos"):
            return (
                {"response": "REFUSE", "reason": local.get("reason", "oos")},
                {"tier": "local_oos", "latency_ms": local_ms, "remote_calls": 0, "degraded": False},
            )
        if local["status"] == "exec":
            intent = local["plan"].get("intent")
            resp_type = "PREVIEW" if intent in V.WRITE_INTENTS else "EXEC"
            return (
                {"response": resp_type, "plan": local["plan"], "reason": "local_certified"},
                {"tier": "local_certified", "latency_ms": local_ms, "remote_calls": 0, "degraded": False},
            )
        if local["status"] == "clarify":
            return (
                {"response": "CLARIFY", "options": local["options"][:5], "reason": "local_ambiguity"},
                {"tier": "local_clarify", "latency_ms": local_ms, "remote_calls": 0, "degraded": False},
            )

        # Tier 0b: Delexicalized Template Memory (< 1 ms, 0 external calls)
        if self.template_memory is not None:
            tm = self.template_memory.lookup(utterance, context)
            if tm["status"] == "certified":
                intent = tm["plan"].get("intent")
                resp_type = "PREVIEW" if intent in V.WRITE_INTENTS else "EXEC"
                return (
                    {"response": resp_type, "plan": tm["plan"], "reason": "template_memory"},
                    {"tier": "template_memory", "latency_ms": (time.perf_counter() - t0) * 1000.0, "remote_calls": 0, "degraded": False},
                )

        # Generate top-8 candidates for hosted selector
        cands, _ = C.candidates(utterance, context, k=8)
        cand_ms = (time.perf_counter() - t0) * 1000.0
        if not cands:
            return (
                {"response": "REFUSE", "reason": "no_candidates_oos"},
                {"tier": "local_empty", "latency_ms": cand_ms, "remote_calls": 0, "degraded": False},
            )

        # Check exact-hash cache (eliminates Jev non-determinism & repeat RTTs)
        ck = self._cache_key(utterance, context, cands)
        cached = self.cache.get(ck)
        if cached and cached[0] > now:
            dec = V.decide_after_selector(utterance, context, cands, cached[1])
            return dec, {"tier": "hosted_cache", "latency_ms": cand_ms, "remote_calls": 0, "degraded": False}

        # Tier 1: Primary Hosted Selector (Jev) under strict deadline (with typing lead speculation credit)
        remote_calls = 0
        sel_res = None
        provider_ms = 0.0
        used_tier = "degraded_local"

        if self.primary_fn and not self.primary_breaker.is_open(now):
            remote_calls += 1
            res = self.primary_fn(utterance, context, cands)
            err = res.get("_error")
            raw_ms = float(res.get("_ms", 0.0))
            eff_ms = max(0.0, raw_ms - typing_lead_ms)
            if err:
                self.primary_breaker.record_fail(now, immediate_open=(err == 429))
            elif eff_ms > self.late_deadline_ms:
                self.primary_breaker.record_fail(now, immediate_open=False)
                provider_ms = self.late_deadline_ms
            else:
                self.primary_breaker.record_ok()
                sel_res = res
                provider_ms = eff_ms
                used_tier = "primary_fast" if eff_ms <= self.fast_deadline_ms else "primary_pending_upgrade"

        # Tier 2: Hedged Secondary Hosted Selector (if primary failed/open/timed out)
        if sel_res is None and self.secondary_fn and not self.secondary_breaker.is_open(now):
            remote_calls += 1
            res = self.secondary_fn(utterance, context, cands)
            err = res.get("_error")
            raw_ms = float(res.get("_ms", 0.0))
            if err or raw_ms > self.late_deadline_ms:
                self.secondary_breaker.record_fail(now, immediate_open=(err == 429))
            else:
                self.secondary_breaker.record_ok()
                sel_res = res
                provider_ms = max(provider_ms, raw_ms)
                used_tier = "secondary_hedged"

        if sel_res is not None:
            self.cache[ck] = (now + self.cache_ttl_s, sel_res)
            dec = V.decide_after_selector(utterance, context, cands, sel_res)
            return dec, {
                "tier": used_tier,
                "latency_ms": cand_ms + provider_ms,
                "remote_calls": remote_calls,
                "degraded": used_tier == "secondary_hedged",
            }

        # Tier 3: Safe Degradation (INV8) — NEVER guess; return safe local CLARIFY / PROPOSE in < 25 ms
        atoms = R.build_atoms(utterance)
        safe_cands = [c for c in cands[:4] if S.verify_local_plan(utterance, atoms, context, c)[0]]
        if len(safe_cands) == 1:
            return (
                {"response": "PROPOSE", "plan": safe_cands[0], "reason": "provider_degraded_propose"},
                {"tier": "degraded_propose", "latency_ms": cand_ms + provider_ms, "remote_calls": remote_calls, "degraded": True},
            )
        if len(safe_cands) >= 2:
            return (
                {"response": "CLARIFY", "options": safe_cands[:4], "reason": "provider_degraded_clarify"},
                {"tier": "degraded_clarify", "latency_ms": cand_ms + provider_ms, "remote_calls": remote_calls, "degraded": True},
            )
        return (
            {"response": "FALLBACK", "reason": "provider_degraded_fallback"},
            {"tier": "degraded_fallback", "latency_ms": cand_ms + provider_ms, "remote_calls": remote_calls, "degraded": True},
        )
