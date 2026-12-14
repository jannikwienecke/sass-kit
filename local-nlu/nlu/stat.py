"""Tiny CPU-only statistical layer: OOS firewall, candidate reranker, calibrated trust gate.

No numpy, no GPU, no model server. Weights are plain dicts (a few KB of JSON), training takes seconds,
inference is a few hundred microseconds. That is the whole point: a statistical layer you can ship inside
the app process and audit by reading the weights.

Three rules keep it safe (the "safety sandwich"):

1. Statistical models only SCORE, RANK and CALIBRATE. Every plan is still built by deterministic code.
2. The trust gate can only DEMOTE an exec to a defer. It can never promote, never invent a value.
3. Deterministic invariants (nlu/safety.py, nlu/verifier.py) keep the final veto, after the models.

Everything here is domain-agnostic: features are derived from the parsed atoms, the plan structure and the
utterance text, never from transport-specific field names. A new Domain Pack gets the same models for free.
"""
import json
import math
import random
import zlib

# ------------------------------------------------------------------------------------------------ linear model


def _sig(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


class Linear:
    """Sparse logistic regression, mini-batch SGD with L2. Weights are a plain dict feature -> weight."""

    def __init__(self, l2=1e-4, epochs=30, lr=0.5, batch=16, seed=7, pos_weight=1.0):
        self.w = {}
        self.b = 0.0
        self.l2, self.epochs, self.lr, self.batch = l2, epochs, lr, batch
        self.seed, self.pos_weight = seed, pos_weight

    def score(self, x):
        return self.b + sum(self.w.get(k, 0.0) * v for k, v in x.items())

    def prob(self, x):
        return _sig(self.score(x))

    def fit(self, X, y, sample_weight=None):
        """Mini-batch SGD with L2 and Polyak averaging (the averaged weights are what we keep)."""
        rnd = random.Random(self.seed)
        n = len(X)
        sw = sample_weight or [1.0] * n
        w_sum, b_sum, steps = {}, 0.0, 0
        for ep in range(self.epochs):
            idx = list(range(n))
            rnd.shuffle(idx)
            lr = self.lr / (1.0 + 0.15 * ep)
            for s in range(0, n, self.batch):
                g, gb = {}, 0.0
                chunk = idx[s:s + self.batch]
                for i in chunk:
                    p = _sig(self.score(X[i]))
                    wt = sw[i] * (self.pos_weight if y[i] else 1.0)
                    d = (p - y[i]) * wt
                    gb += d
                    for k, v in X[i].items():
                        g[k] = g.get(k, 0.0) + d * v
                m = float(len(chunk))
                for k, v in g.items():
                    w = self.w.get(k, 0.0)
                    self.w[k] = w - lr * (v / m + self.l2 * w)
                    w_sum[k] = w_sum.get(k, 0.0) + self.w[k]
                self.b -= lr * gb / m
                b_sum += self.b
                steps += 1
        if steps:
            self.w = {k: v / steps for k, v in w_sum.items()}
            self.b = b_sum / steps
        return self

    def to_dict(self):
        return {"w": self.w, "b": self.b, "l2": self.l2, "epochs": self.epochs, "lr": self.lr,
                "batch": self.batch, "seed": self.seed, "pos_weight": self.pos_weight}

    @classmethod
    def from_dict(cls, d):
        m = cls(l2=d.get("l2", 1e-4), epochs=d.get("epochs", 30), lr=d.get("lr", 0.5), batch=d.get("batch", 16),
                seed=d.get("seed", 7), pos_weight=d.get("pos_weight", 1.0))
        m.w = dict(d.get("w", {}))
        m.b = d.get("b", 0.0)
        return m


class Platt:
    """Temperature scaling on standardised logits: sigmoid(a * (z - mu) / sd + b).

    Standardising first keeps the fit stable when raw logits are large (sparse n-gram models produce big scores).
    """

    def __init__(self, a=1.0, b=0.0, mu=0.0, sd=1.0):
        self.a, self.b, self.mu, self.sd = a, b, mu, sd

    def apply(self, z):
        return _sig(self.a * ((z - self.mu) / self.sd) + self.b)

    def fit(self, zs, y, epochs=400, lr=0.2):
        n = float(len(zs)) or 1.0
        self.mu = sum(zs) / n
        var = sum((z - self.mu) ** 2 for z in zs) / n
        self.sd = math.sqrt(var) if var > 1e-12 else 1.0
        for _ in range(epochs):
            ga = gb = 0.0
            for z, t in zip(zs, y):
                zz = (z - self.mu) / self.sd
                p = _sig(self.a * zz + self.b)
                d = p - t
                ga += d * zz
                gb += d
            self.a -= lr * ga / n
            self.b -= lr * gb / n
        return self

    def to_dict(self):
        return {"a": self.a, "b": self.b, "mu": self.mu, "sd": self.sd}

    @classmethod
    def from_dict(cls, d):
        return cls(d.get("a", 1.0), d.get("b", 0.0), d.get("mu", 0.0), d.get("sd", 1.0))


def cv_out_of_fold(X, y, folds=5, **kw):
    """Out-of-fold raw logits, so thresholds and calibration are chosen on data the model has not seen."""
    n = len(X)
    order = list(range(n))
    random.Random(11).shuffle(order)
    zs = [0.0] * n
    for f in range(folds):
        hold = set(order[f::folds])
        tr = [i for i in range(n) if i not in hold]
        if not tr or not hold:
            continue
        m = Linear(**kw).fit([X[i] for i in tr], [y[i] for i in tr])
        for i in hold:
            zs[i] = m.score(X[i])
    return zs


# ------------------------------------------------------------------------------------------------ features

FLAG_KEYS = {"filler", "fuzzy", "vview", "vcount", "vopen", "vcreate", "vundo", "vnav", "neg", "confirm"}


def _fold(s):
    return (s or "").lower()


def plan_text(plan):
    return _fold(json.dumps(plan, sort_keys=True, ensure_ascii=False, default=str))


def _cat_strings(cats):
    """Every string-ish value of an atom's categories, folded. Booleans are flags (cues), not evidence."""
    out = []
    for k, v in cats.items():
        if isinstance(v, bool) or k in FLAG_KEYS:
            continue
        if isinstance(v, dict):
            for kk, vv in v.items():
                if isinstance(vv, (str, int, float)) and not isinstance(vv, bool):
                    out.append(_fold(str(vv)))
                elif isinstance(vv, (list, tuple)):
                    out.extend(_fold(str(x)) for x in vv if isinstance(x, (str, int, float)))
        elif isinstance(v, (str, int, float)):
            out.append(_fold(str(v)))
    return [s for s in out if len(s) >= 3]


def semantic_atoms(atoms):
    """Atoms that carry meaning (a value), not cue words. Generic rule: any non-boolean category."""
    out = []
    for a in atoms:
        cats = a.get("cats") or {}
        if any(not isinstance(v, bool) and k not in FLAG_KEYS for k, v in cats.items()):
            out.append(a)
    return out


def coverage(atoms, plan):
    """How many semantic atoms the plan explains. Returns (explained, total)."""
    txt = plan_text(plan)
    sem = semantic_atoms(atoms)
    ok = 0
    for a in sem:
        raw = _fold(a.get("raw") or "")
        if raw and len(raw) >= 2 and raw in txt:
            ok += 1
            continue
        if any(s in txt for s in _cat_strings(a.get("cats") or {})):
            ok += 1
    return ok, len(sem)


def atom_features(atoms):
    f = {"n_atoms": float(len(atoms))}
    sem = semantic_atoms(atoms)
    f["n_semantic"] = float(len(sem))
    f["n_fuzzy"] = float(sum(1 for a in atoms if a.get("fuzzy") or (a.get("cats") or {}).get("fuzzy")))
    f["n_date_alt"] = float(sum(1 for a in atoms if isinstance((a.get("cats") or {}).get("date"), dict)
                                and (a["cats"]["date"] or {}).get("alt")))
    keys = {}
    for a in atoms:
        for k, v in (a.get("cats") or {}).items():
            if isinstance(v, bool) or k in FLAG_KEYS:
                continue
            keys[k] = keys.get(k, 0) + 1
    for k, v in keys.items():
        f["cat:" + k] = float(v)
    f["n_cat_kinds"] = float(len(keys))
    return f


def context_features(context):
    context = context or {}
    prev = context.get("prev") or []
    f = {"turn_depth": float(len(prev)), "has_prev": float(bool(prev)),
         "has_selected": float(bool(context.get("selected")))}
    scr = context.get("screen") or "none"
    f["screen:" + str(scr)] = 1.0
    return f


def plan_features(plan, utt_folded):
    f = {}
    if not isinstance(plan, dict):
        return {"plan:malformed": 1.0}
    f["intent:" + str(plan.get("intent"))] = 1.0
    if plan.get("entity"):
        f["entity:" + str(plan["entity"])] = 1.0
    filters = plan.get("filters") or []
    f["n_filters"] = float(len(filters))
    n_ctx_values = 0
    n_utt_values = 0
    for fl in filters:
        if not isinstance(fl, dict):
            continue
        f["field:" + str(fl.get("field"))] = 1.0
        f["op:" + str(fl.get("op"))] = 1.0
        v = fl.get("value")
        vals = v if isinstance(v, list) else [v]
        for x in vals:
            if isinstance(x, (str, int, float)) and not isinstance(x, bool):
                s = _fold(str(x))
                if len(s) < 3:
                    continue
                if s in utt_folded:
                    n_utt_values += 1
                else:
                    n_ctx_values += 1
    f["n_values_not_in_utt"] = float(n_ctx_values)
    f["n_values_in_utt"] = float(n_utt_values)
    f["uses_context_values"] = float(n_ctx_values > 0)
    for k in ("type", "transport", "driver", "vehicle", "customer"):
        if plan.get(k):
            f["slot:" + k] = 1.0
    return f


def cand_features(plan, atoms, utt_folded, rank, total, strict_plan, cands=None, gen_score=None, best_score=None):
    """Features of one candidate plan, for the reranker."""
    f = plan_features(plan, utt_folded)
    ok, tot = coverage(atoms, plan)
    f["cover_frac"] = ok / tot if tot else 1.0
    f["n_leftover"] = float(tot - ok)
    f["n_covered"] = float(ok)
    f["n_filters_minus_atoms"] = float(f.get("n_filters", 0.0) - tot)
    f["rank"] = float(rank)
    f["rank_log"] = math.log1p(rank)
    f["rank_frac"] = rank / max(1, total)
    f["is_top1_code"] = float(rank == 0)
    f["is_strict"] = float(strict_plan is not None and plan_text(plan) == plan_text(strict_plan))
    f["is_write"] = float(plan.get("intent") in WRITE_INTENTS)
    f["plan_len_log"] = math.log1p(len(plan_text(plan)))
    f.update(alignment_features(plan, atoms, utt_folded))
    if gen_score is not None:
        f["gen_score_log"] = math.log1p(max(0.0, gen_score))
        f["gen_score_gap"] = float(gen_score - (best_score if best_score is not None else gen_score))
        f["gen_score_is_best"] = float(best_score is not None and gen_score <= best_score)
    if cands:
        # How many other readings differ from this one in a single detail: a crowded neighbourhood means
        # the generator itself was unsure about this reading.
        near = 0
        for other in cands:
            if other is plan or plan_text(other) == plan_text(plan):
                continue
            if _one_detail_apart(other, plan):
                near += 1
        f["n_near_dupes"] = float(near)
        f["near_dupe_frac"] = near / max(1, len(cands))
    return f


def alignment_features(plan, atoms, utt_folded):
    """Does the plan filter on what was actually said? Generic: compares plan fields with atom categories."""
    f = {}
    if not isinstance(plan, dict):
        return f
    cat_keys, cat_values, flags = set(), set(), set()
    for a in atoms:
        for k, v in (a.get("cats") or {}).items():
            if isinstance(v, bool) or k in FLAG_KEYS:
                flags.add(k)
                continue
            cat_keys.add(k)
            for s in _cat_strings({k: v}):
                cat_values.add(s)
    fields = [fl.get("field") for fl in (plan.get("filters") or []) if isinstance(fl, dict)]
    fields = [x for x in fields if x]
    matched = sum(1 for x in fields if x in cat_keys or x.split(".")[0] in cat_keys)
    f["n_filters_match_cat"] = float(matched)
    f["n_filters_unmatched"] = float(len(fields) - matched)
    used = {x.split(".")[0] for x in fields}
    f["n_cat_keys_unused"] = float(len(cat_keys - used))
    ent = plan.get("entity")
    f["entity_mentioned"] = float(bool(ent) and (str(ent).lower() in cat_values or str(ent).lower() in utt_folded))
    intent = str(plan.get("intent"))
    for fl in flags:
        f["flag_intent:%s:%s" % (fl, intent)] = 1.0
    return f


def _one_detail_apart(a, b):
    """True when two plans differ in exactly one detail: the intent, or the value of one filter."""
    if not isinstance(a, dict) or not isinstance(b, dict):
        return False
    ka = {k: v for k, v in a.items() if k != "filters"}
    kb = {k: v for k, v in b.items() if k != "filters"}
    fa = a.get("filters") or []
    fb = b.get("filters") or []
    if len(fa) != len(fb):
        return False
    diffs = 0
    for x, y in zip(fa, fb):
        if not isinstance(x, dict) or not isinstance(y, dict):
            return False
        if x.get("field") != y.get("field") or x.get("op") != y.get("op"):
            return False
        if x.get("value") != y.get("value"):
            diffs += 1
    if ka != kb:
        keys = set(ka) | set(kb)
        diffs += sum(1 for k in keys if ka.get(k) != kb.get(k))
    return diffs == 1


WRITE_INTENTS = {
    "update", "assign_driver", "unassign_driver", "assign_vehicle", "unassign_vehicle",
    "add_task", "remove_task", "record_action", "cancel", "delete", "set_driver_status",
}


def _differs_only_in(plan_a, plan_b, keys):
    """True when two plans are equal except for the given top-level keys / filter fields."""
    a, b = dict(plan_a), dict(plan_b)
    for k in keys:
        a.pop(k, None)
        b.pop(k, None)
    fa = a.pop("filters", [])
    fb = b.pop("filters", [])
    if a != b:
        return False
    if len(fa) != len(fb):
        return False
    for x, y in zip(fa, fb):
        if x.get("field") != y.get("field") or x.get("op") != y.get("op"):
            return False
    return True


def gate_features(utterance, context, atoms, out, cands, total, strict_plan, single_reading):
    """Everything the trust gate may look at. No gold, no labels."""
    f = {}
    f.update(atom_features(atoms))
    f.update(context_features(context))
    utt_folded = _fold(utterance)
    f["utt_len_log"] = math.log1p(len(utterance))
    f["n_tokens"] = float(len(utt_folded.split()))
    if strict_plan is not None:
        f.update(plan_features(strict_plan, utt_folded))
        ok, tot = coverage(atoms, strict_plan)
        f["cover_frac"] = ok / tot if tot else 1.0
        f["n_leftover"] = float(tot - ok)
        f["is_write"] = float(strict_plan.get("intent") in WRITE_INTENTS)
    f["single_reading"] = float(bool(single_reading))
    f["cand_total_log"] = math.log1p(total)
    f["cand_total"] = float(total)
    if strict_plan is not None and cands:
        txts = [plan_text(c) for c in cands]
        st = plan_text(strict_plan)
        f["strict_rank"] = float(txts.index(st) if st in txts else len(cands))
        f["strict_is_top1"] = float(bool(txts) and txts[0] == st)
        same_ent = sum(1 for c in cands if c.get("entity") == strict_plan.get("entity"))
        same_int = sum(1 for c in cands if c.get("intent") == strict_plan.get("intent"))
        f["cands_same_entity"] = float(same_ent)
        f["cands_same_intent"] = float(same_int)
        f["cands_other_entity"] = float(len(cands) - same_ent)
        f["cands_only_date_diff"] = float(sum(1 for c in cands if c is not strict_plan
                                              and _differs_only_in(c, strict_plan, ()) and _dates_differ(c, strict_plan)))
        f["cands_only_intent_diff"] = float(sum(1 for c in cands if _differs_only_in(c, strict_plan, ("intent",))))
        f["n_distinct_entities"] = float(len({c.get("entity") for c in cands}))
        f["n_distinct_intents"] = float(len({c.get("intent") for c in cands}))
    else:
        f["strict_rank"] = float(len(cands))
        f["strict_is_top1"] = 0.0
    return f


def _dates_differ(a, b):
    fa = {x.get("field"): x.get("value") for x in (a.get("filters") or []) if isinstance(x, dict)}
    fb = {x.get("field"): x.get("value") for x in (b.get("filters") or []) if isinstance(x, dict)}
    return any(k in fa and k in fb and fa[k] != fb[k] for k in fa)


# ------------------------------------------------------------------------------------------------ OOS firewall

NGRAM_DIM = 8192
WORD_DIM = 4096


def oos_features(utterance, words=False):
    """Hashed character 3-5 grams plus a few shape signals. Handles German compounds and typos with no dictionary.
    With words=True, hashed word unigrams and bigrams are added (more precise, less robust to typos).
    Shape signals are log-compressed so a long sentence cannot dominate the n-gram evidence."""
    low = _fold(utterance).strip()
    t = "^" + low + "$"
    f = {}
    for n in (3, 4, 5):
        for i in range(len(t) - n + 1):
            g = t[i:i + n]
            k = "g%d:%d" % (n, zlib.crc32(g.encode("utf-8")) % NGRAM_DIM)
            f[k] = f.get(k, 0.0) + 1.0
    toks = low.split()
    if words:
        for i, w in enumerate(toks):
            k = "w1:%d" % (zlib.crc32(w.encode("utf-8")) % WORD_DIM)
            f[k] = f.get(k, 0.0) + 1.0
            if i + 1 < len(toks):
                k = "w2:%d" % (zlib.crc32((w + "_" + toks[i + 1]).encode("utf-8")) % WORD_DIM)
                f[k] = f.get(k, 0.0) + 1.0
    f["shape:n_tokens"] = math.log1p(len(toks))
    f["shape:has_digit"] = float(any(ch.isdigit() for ch in utterance))
    f["shape:len"] = math.log1p(len(utterance))
    f["shape:n_caps"] = math.log1p(sum(1 for ch in utterance if ch.isupper()))
    return f


class OOSGate:
    """Linear classifier over character n-grams. Blocks off-topic requests before any hosted call."""

    PARAMS = {"pos_weight": 8.0, "l2": 1e-5, "epochs": 25, "lr": 0.8}

    def __init__(self, threshold=0.5, words=False, **kw):
        self.words = words
        self.params = dict(self.PARAMS, **kw)
        self.model = Linear(**self.params)
        self.platt = Platt()
        self.threshold = threshold

    def _x(self, utterances):
        return [oos_features(u, self.words) for u in utterances]

    def fit(self, utterances, is_oos):
        X = self._x(utterances)
        y = [1 if v else 0 for v in is_oos]
        self.platt.fit(self.oof_logits(X, y), y)
        self.model.fit(X, y)
        return self

    def oof_logits(self, X, y, folds=5):
        """Out-of-fold logits, used both for calibration and for honest model selection on dev."""
        return cv_out_of_fold(X, y, folds=folds, **self.params)

    def prob(self, utterance):
        return self.platt.apply(self.model.score(oos_features(utterance, self.words)))

    def blocks(self, utterance):
        return self.prob(utterance) >= self.threshold

    def to_dict(self):
        return {"model": self.model.to_dict(), "platt": self.platt.to_dict(), "threshold": self.threshold,
                "words": self.words, "params": self.params}

    @classmethod
    def from_dict(cls, d):
        g = cls(threshold=d.get("threshold", 0.5), words=d.get("words", False), **d.get("params", {}))
        g.model = Linear.from_dict(d["model"])
        g.platt = Platt.from_dict(d["platt"])
        return g


# ------------------------------------------------------------------------------------------------ trust gate

class TrustGate:
    """P(local exec is correct) from runtime signals. Below the threshold an exec is demoted to a defer."""

    def __init__(self, threshold=0.5, **kw):
        self.model = Linear(l2=1e-3, epochs=40, lr=0.3, **kw)
        self.platt = Platt()
        self.threshold = threshold
        self.feature_names = []

    def fit(self, feats, labels):
        """labels: 1 when the code's exec plan equals the gold plan, 0 when it is a silent wrong action."""
        X = [self._scale(f) for f in feats]
        y = [1 if v else 0 for v in labels]
        self.feature_names = sorted({k for x in X for k in x})
        zs = cv_out_of_fold(X, y, folds=5, l2=1e-3, epochs=40, lr=0.3)
        self.platt.fit(zs, y)
        self.model.fit(X, y)
        return self

    @staticmethod
    def _scale(f):
        """Log-compress the heavy counters so one big count cannot dominate the linear model."""
        out = {}
        for k, v in f.items():
            out[k] = math.log1p(v) if (k.startswith(("n_", "cand", "rank", "turn")) or k in ("utt_len_log",)) else v
        return out

    def prob(self, feats):
        return self.platt.apply(self.model.score(self._scale(feats)))

    def allows(self, feats):
        return self.prob(feats) >= self.threshold

    def weights(self, top=15):
        return sorted(self.model.w.items(), key=lambda kv: -abs(kv[1]))[:top]

    def to_dict(self):
        return {"model": self.model.to_dict(), "platt": self.platt.to_dict(), "threshold": self.threshold,
                "feature_names": self.feature_names}

    @classmethod
    def from_dict(cls, d):
        g = cls(threshold=d.get("threshold", 0.5))
        g.model = Linear.from_dict(d["model"])
        g.platt = Platt.from_dict(d["platt"])
        g.feature_names = d.get("feature_names", [])
        return g


# ------------------------------------------------------------------------------------------------ reranker

class Reranker:
    """Pairwise linear ranker (RankNet without a network). Trained on feature differences of gold vs non-gold."""

    def __init__(self, l2=1e-4, epochs=25, lr=0.4, seed=3, hard_negatives=True, max_negatives=25):
        self.model = Linear(l2=l2, epochs=epochs, lr=lr, seed=seed)
        self.hard_negatives = hard_negatives
        self.max_negatives = max_negatives

    def fit(self, groups):
        """groups: list of (features_per_candidate, gold_indices) or (features, golds, group_weight)."""
        X, y, sw = [], [], []
        for g in groups:
            feats, golds = g[0], g[1]
            gw = g[2] if len(g) > 2 else 1.0
            gold = set(golds)
            if not gold or len(feats) < 2:
                continue
            for i in gold:
                if i >= len(feats):
                    continue
                negs = [j for j in range(len(feats)) if j not in gold][:self.max_negatives]
                for j in negs:
                    fj = feats[j]
                    w = gw * (1.0 / (1.0 + j) if self.hard_negatives else 1.0)
                    d = {k: feats[i].get(k, 0.0) - fj.get(k, 0.0) for k in set(feats[i]) | set(fj)}
                    X.append(d)
                    y.append(1)
                    sw.append(w)
                    X.append({k: -v for k, v in d.items()})
                    y.append(0)
                    sw.append(w)
        self.model.fit(X, y, sample_weight=sw)
        return self

    def rank(self, feats):
        scored = [(self.model.score(f), -i, i) for i, f in enumerate(feats)]
        scored.sort(reverse=True)
        return [i for _, _, i in scored]

    def weights(self, top=15):
        return sorted(self.model.w.items(), key=lambda kv: -abs(kv[1]))[:top]

    def to_dict(self):
        return {"model": self.model.to_dict()}

    @classmethod
    def from_dict(cls, d):
        r = cls()
        r.model = Linear.from_dict(d["model"])
        return r


# ------------------------------------------------------------------------------------------------ bundle

class StatBundle:
    """The three models as one loadable artefact, plus the composed runtime route."""

    def __init__(self, oos=None, gate=None, reranker=None):
        self.oos, self.gate, self.reranker = oos, gate, reranker

    def save(self, path):
        json.dump({"oos": self.oos.to_dict() if self.oos else None,
                   "gate": self.gate.to_dict() if self.gate else None,
                   "reranker": self.reranker.to_dict() if self.reranker else None},
                  open(path, "w"), ensure_ascii=False)

    @classmethod
    def load(cls, path):
        d = json.load(open(path))
        return cls(OOSGate.from_dict(d["oos"]) if d.get("oos") else None,
                   TrustGate.from_dict(d["gate"]) if d.get("gate") else None,
                   Reranker.from_dict(d["reranker"]) if d.get("reranker") else None)


def stat_route(utterance, context, bundle, k=5):
    """Composed runtime path: the statistical layer around the deterministic NLU.

    The models can only block (OOS), demote (gate) or reorder (reranker). They never build a plan and never
    turn a defer into an exec, so the safety invariants in nlu/safety.py keep the last word.
    """
    from . import recognizer as R
    from . import candidates as C

    if bundle.oos is not None and bundle.oos.blocks(utterance):
        return {"route": "oos_blocked", "plan": None, "shortlist": [], "p_correct": 0.0}

    out = R.recognize(utterance, context)
    atoms = R.build_atoms(utterance)
    scored, total = C.candidates(utterance, context, k=50, scores=True)
    cands = [p for _, p in scored]
    gs = [sc for sc, _ in scored]

    shortlist = cands[:k]
    if bundle.reranker is not None and cands:
        u = _fold(utterance)
        best_gs = min(gs) if gs else None
        feats = [cand_features(p, atoms, u, i, total, out.get("plan"), cands, gs[i], best_gs)
                 for i, p in enumerate(cands)]
        order = bundle.reranker.rank(feats)
        shortlist = [cands[i] for i in order[:k]]

    if out.get("status") == "exec":
        if bundle.gate is not None:
            f = gate_features(utterance, context, atoms, out, cands, total, out.get("plan"), False)
            p = bundle.gate.prob(f)
            if not bundle.gate.allows(f):
                return {"route": "defer_ai", "plan": None, "shortlist": shortlist, "p_correct": p,
                        "reason": "trust_gate"}
            return {"route": "exec", "plan": out["plan"], "shortlist": shortlist, "p_correct": p}
        return {"route": "exec", "plan": out["plan"], "shortlist": shortlist, "p_correct": None}
    if out.get("status") == "clarify":
        return {"route": "clarify", "options": out.get("options", []), "shortlist": shortlist, "p_correct": None}
    return {"route": "defer_ai", "plan": None, "shortlist": shortlist, "p_correct": None,
            "reason": out.get("reason")}
