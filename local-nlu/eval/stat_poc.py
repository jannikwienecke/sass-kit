"""Proof of concept: tiny CPU-only statistical layer on top of the deterministic NLU.

Three models, one report:
  1. OOS firewall  (char n-gram linear classifier)  -> fewer off-topic requests reaching a hosted model
  2. Trust gate    (calibrated logistic regression) -> fewer silent wrong local executions
  3. Reranker      (pairwise linear ranker)         -> better shortlists for the hosted selector

Honesty rules used here:
  * The reranker and the OOS firewall are trained on the dev split only and reported on the sealed test split.
  * The trust gate cannot be trained on dev: dev contains zero wrong local executions. It is therefore reported
    with nested cross-validation over all 1000 items (each item is scored by a model that never saw it, and the
    threshold is chosen inside the training folds). That is an out-of-fold estimate, not a sealed test result.
  * No model ever produces a plan. It only blocks, demotes or reorders what deterministic code built.

Usage: python3 eval/stat_poc.py testsets/W1.jsonl testsets/W2.jsonl testsets/W3.jsonl
"""
import argparse
import json
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from eval.score import split_of, classify, norm
from nlu import recognizer as R
from nlu import candidates as C
from nlu import stat as ST

K = 50
GATE_PARAMS = {"l2": 1e-3, "epochs": 40, "lr": 0.3, "pos_weight": 5.0}


def build_runs(items):
    """One pass over the data: strict decision, candidate list, atoms, timings."""
    runs = []
    for it in items:
        u, ctx = it["utterance"], it.get("context")
        t0 = time.perf_counter()
        out = R.recognize(u, ctx)
        t1 = time.perf_counter()
        scored, total = C.candidates(u, ctx, k=K, scores=True)
        t2 = time.perf_counter()
        atoms = R.build_atoms(u)
        sr = False
        if out.get("status") == "exec" and out.get("plan"):
            try:
                sr = C.single_reading(u, ctx, out["plan"])
            except Exception:
                sr = False
        runs.append({"id": it["id"], "utt": u, "ctx": ctx, "out": out,
                     "cands": [p for _, p in scored], "gen_scores": [sc for sc, _ in scored], "total": total,
                     "atoms": atoms, "single_reading": sr,
                     "ms_recognize": (t1 - t0) * 1000, "ms_cands": (t2 - t1) * 1000})
    return runs


def gold_positions(it, cands):
    """Indices of the gold plan (or of every gold clarify option) inside the candidate list."""
    g = it["gold"]
    cn = [norm(c) for c in cands]
    if g["kind"] == "plan":
        golds = [norm(g["plan"])] + [norm(a) for a in it.get("acceptable", [])]
        return [cn.index(x) for x in golds if x in cn]
    if g["kind"] == "clarify":
        gopts = [norm(o) for o in g["options"]]
        if all(o in cn for o in gopts):
            return [cn.index(o) for o in gopts]
    return []


def auc(scores, labels):
    pos = [s for s, y in zip(scores, labels) if y]
    neg = [s for s, y in zip(scores, labels) if not y]
    if not pos or not neg:
        return float("nan")
    c = 0.0
    for p in pos:
        for n in neg:
            c += 1.0 if p > n else (0.5 if p == n else 0.0)
    return c / (len(pos) * len(neg))


def threshold_grid(probs):
    """Candidate thresholds from the observed probabilities (a fixed grid misses calibrated tails)."""
    vals = sorted(set(probs))
    if len(vals) > 200:
        step = len(vals) / 200.0
        vals = [vals[int(i * step)] for i in range(200)]
    return [0.0] + vals


def pick_threshold(probs, labels, target_pct):
    """Highest coverage whose wrong share stays under the target. Falls back to the safest threshold."""
    best_t, best_keep = None, -1
    for t in threshold_grid(probs):
        keep = [i for i, p in enumerate(probs) if p >= t]
        if not keep:
            continue
        wrong = sum(1 for i in keep if labels[i])
        if 100.0 * wrong / len(keep) <= target_pct and len(keep) > best_keep:
            best_t, best_keep = t, len(keep)
    if best_t is None:
        best_t = max(probs) if probs else 1.0
    return best_t


def pick_cost_threshold(probs, labels, lam):
    """Cost-sensitive rule: keep a local exec when it is worth more than lam times the risk of a wrong action."""
    best_t, best_val = 0.0, None
    for t in threshold_grid(probs):
        keep = [i for i, p in enumerate(probs) if p >= t]
        if not keep:
            continue
        wrong = sum(1 for i in keep if labels[i])
        val = len(keep) - lam * wrong
        if best_val is None or val > best_val:
            best_t, best_val = t, val
    return best_t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--max-wrong-pct", type=float, default=2.0, help="target wrong-of-executed for the gate")
    ap.add_argument("--max-false-block-pct", type=float, default=1.5, help="target false OOS blocks")
    a = ap.parse_args()

    items = [json.loads(l) for f in a.files for l in open(f) if l.strip()]
    t0 = time.perf_counter()
    runs = build_runs(items)
    print(f"built {len(runs)} runs in {time.perf_counter() - t0:.1f}s")

    for it, r in zip(items, runs):
        r["item"] = it
        r["split"] = split_of(it["id"])
        r["cat"] = classify(it, r["out"])
        r["is_oos"] = it["gold"]["kind"] == "out_of_scope"
        r["gold_pos"] = gold_positions(it, r["cands"])

    dev = [r for r in runs if r["split"] == "dev"]
    test = [r for r in runs if r["split"] == "test"]
    print(f"items {len(runs)}  dev {len(dev)}  test {len(test)}")

    # ------------------------------------------------------------------ 1. OOS firewall
    oos_dev_y = [1 if r["is_oos"] else 0 for r in dev]
    oos_test_y = [1 if r["is_oos"] else 0 for r in test]
    n_in_dev = sum(1 for r in dev if not r["is_oos"])
    configs = []
    for words in (False, True):
        for l2 in (1e-5, 1e-3, 1e-2):
            for epochs in (5, 25):
                g = ST.OOSGate(words=words, l2=l2, epochs=epochs)
                X = g._x([r["utt"] for r in dev])
                z = g.oof_logits(X, oos_dev_y)
                configs.append((auc(z, oos_dev_y), words, l2, epochs, z))
    configs.sort(key=lambda c: -c[0])
    dev_auc, words, l2, epochs, z_oof = configs[0]
    oos = ST.OOSGate(words=words, l2=l2, epochs=epochs)
    oos.fit([r["utt"] for r in dev], oos_dev_y)
    pl = ST.Platt().fit(z_oof, oos_dev_y)
    p_oof = [pl.apply(z) for z in z_oof]
    # threshold: block as many OOS as possible while false blocks stay under the dev budget
    # thresholds are chosen on dev only, one per false-block budget
    dev_thresholds = {}
    for budget in (a.max_false_block_pct, 0.5):
        best_t, best_blocked = 0.5, -1
        for t in threshold_grid(p_oof):
            blocked = sum(1 for p, y in zip(p_oof, oos_dev_y) if y and p >= t)
            false = sum(1 for p, y in zip(p_oof, oos_dev_y) if not y and p >= t)
            if 100.0 * false / n_in_dev <= budget and blocked > best_blocked:
                best_t, best_blocked = t, blocked
        dev_thresholds[budget] = best_t
    oos.threshold = dev_thresholds[a.max_false_block_pct]

    def oos_eval(rs, y):
        oos_items = [r for r in rs if r["is_oos"]]
        in_items = [r for r in rs if not r["is_oos"]]
        rule_blocked = sum(1 for r in oos_items if not r["cands"])
        stat_blocked = sum(1 for r in oos_items if oos.blocks(r["utt"]))
        both = sum(1 for r in oos_items if (not r["cands"]) or oos.blocks(r["utt"]))
        return {"oos_n": len(oos_items), "rule_blocked": rule_blocked, "stat_blocked": stat_blocked,
                "combined_blocked": both, "in_n": len(in_items),
                "false_blocks": sum(1 for r in in_items if oos.blocks(r["utt"])),
                "auc": auc([oos.prob(r["utt"]) for r in rs], y)}

    oos_dev, oos_test = oos_eval(dev, oos_dev_y), oos_eval(test, oos_test_y)

    # ------------------------------------------------------------------ 2. trust gate (nested CV)
    def gate_xy(rs):
        X, y, keep = [], [], []
        for r in rs:
            if r["out"].get("status") != "exec":
                continue
            f = ST.gate_features(r["utt"], r["ctx"], r["atoms"], r["out"], r["cands"], r["total"],
                                 r["out"].get("plan"), r["single_reading"])
            X.append(ST.TrustGate._scale(f))
            y.append(1 if r["cat"] == "correct" else 0)
            keep.append(r)
        return X, y, keep

    Xall, yall, exec_runs = gate_xy(runs)
    ywrong = [0 if y else 1 for y in yall]  # 1 = the code's exec was silently wrong
    n = len(Xall)
    order = list(range(n))
    random.Random(11).shuffle(order)
    oof_p = [0.0] * n
    folds = 5
    fold_models = []
    for f in range(folds):
        hold = set(order[f::folds])
        tr = [i for i in range(n) if i not in hold]
        Xtr, ytr = [Xall[i] for i in tr], [yall[i] for i in tr]
        yw_tr = [ywrong[i] for i in tr]
        z_in = ST.cv_out_of_fold(Xtr, ytr, folds=4, **GATE_PARAMS)
        pl_in = ST.Platt().fit(z_in, ytr)
        m = ST.Linear(**GATE_PARAMS).fit(Xtr, ytr)
        fold_models.append((hold, pl_in, m, [pl_in.apply(z) for z in z_in], yw_tr))
        for i in hold:
            oof_p[i] = pl_in.apply(m.score(Xall[i]))
    wrong_all = sum(ywrong)

    # operating points: the threshold is chosen inside the training folds, per cost weight
    op_points = []
    for lam in (5, 10, 20, 50):
        kept = []
        for hold, pl_in, m, p_tr, yw_tr in fold_models:
            t = pick_cost_threshold(p_tr, yw_tr, lam)
            kept += [i for i in hold if pl_in.apply(m.score(Xall[i])) >= t]
        w = sum(1 for i in kept if ywrong[i])
        op_points.append({"lam": lam, "kept": len(kept), "coverage": 100.0 * len(kept) / n, "wrong": w,
                          "wrong_pct": 100.0 * w / max(1, len(kept))})

    det_keep = [i for i, r in enumerate(exec_runs) if r["single_reading"]]
    det_wrong = sum(1 for i in det_keep if ywrong[i])
    # equal-coverage comparison: the learned ranking at the deterministic gate's coverage
    ranked = sorted(range(n), key=lambda i: -oof_p[i])
    same_cov = ranked[:len(det_keep)]
    same_cov_wrong = sum(1 for i in same_cov if ywrong[i])

    # risk-coverage curve on the out-of-fold probabilities
    curve = []
    for cov in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        k = max(1, int(cov * n))
        sel = ranked[:k]
        w = sum(1 for i in sel if ywrong[i])
        curve.append((cov, k, w, 100.0 * w / k))

    # ------------------------------------------------------------------ 3. reranker (dev -> sealed test)
    def groups(rs):
        out = []
        for r in rs:
            if r["is_oos"] or not r["cands"]:
                continue
            u = r["utt"].lower()
            gs = r["gen_scores"]
            best_gs = min(gs) if gs else None
            feats = [ST.cand_features(p, r["atoms"], u, i, r["total"], r["out"].get("plan"), r["cands"],
                                      gs[i], best_gs)
                     for i, p in enumerate(r["cands"])]
            out.append((feats, r["gold_pos"], r))
        return out

    def recall_of(gs, model, hard_only=False):
        """Recall over all in-scope items that produced candidates (the same denominator as eval/recall.py),
        plus mean reciprocal rank, which is a smoother selector than a saturated top-k."""
        hit = {1: 0, 3: 0, 5: 0, 20: 0}
        n = 0
        mrr = 0.0
        for feats, golds, r in gs:
            if hard_only and not (golds and min(golds) > 0):
                continue
            n += 1
            if not golds:
                continue
            if model is None:
                pos = list(golds)
            else:
                order_r = model.rank(feats)
                pos = [order_r.index(g) for g in golds]
            need = max(pos) if r["item"]["gold"]["kind"] == "clarify" else min(pos)
            mrr += 1.0 / (need + 1)
            for k in hit:
                hit[k] += 1 if need < k else 0
        return {k: (hit[k], 100.0 * hit[k] / max(1, n)) for k in hit}, n, mrr / max(1, n)

    g_dev, g_test = groups(dev), groups(test)

    # Settings are chosen on dev only, by 3-fold cross-validation inside dev, on mean reciprocal rank.
    grid = [{"l2": 1e-4, "epochs": 25, "lr": 0.4, "hard_negatives": True, "hard_weight": 1.0},
            {"l2": 1e-3, "epochs": 25, "lr": 0.4, "hard_negatives": True, "hard_weight": 1.0},
            {"l2": 1e-4, "epochs": 25, "lr": 0.4, "hard_negatives": False, "hard_weight": 1.0},
            {"l2": 1e-4, "epochs": 25, "lr": 0.4, "hard_negatives": True, "hard_weight": 3.0},
            {"l2": 1e-3, "epochs": 25, "lr": 0.4, "hard_negatives": True, "hard_weight": 3.0},
            {"l2": 1e-3, "epochs": 25, "lr": 0.4, "hard_negatives": False, "hard_weight": 3.0}]

    def weighted(gs, hw):
        return [(f, g, hw if (g and min(g) > 0) else 1.0) for f, g, _ in gs]

    fold_of = [i % 3 for i in range(len(g_dev))]
    cv_rows = []
    for params in grid:
        p = {k: v for k, v in params.items() if k != "hard_weight"}
        mrr = 0.0
        n_eval = 0
        for f in range(3):
            tr = [g for g, ff in zip(g_dev, fold_of) if ff != f]
            te = [g for g, ff in zip(g_dev, fold_of) if ff == f]
            m = ST.Reranker(**p).fit(weighted(tr, params["hard_weight"]))
            _, n_f, mrr_f = recall_of(te, m)
            mrr += mrr_f * n_f
            n_eval += n_f
        cv_rows.append((mrr / max(1, n_eval), params))
    cv_rows.sort(key=lambda x: -x[0])
    best_params = cv_rows[0][1]
    rr = ST.Reranker(**{k: v for k, v in best_params.items() if k != "hard_weight"}).fit(
        weighted(g_dev, best_params["hard_weight"]))

    base_rec, n_test_groups, base_mrr = recall_of(g_test, None)
    rr_rec, _, rr_mrr = recall_of(g_test, rr)
    base_hard, n_hard, _ = recall_of(g_test, None, hard_only=True)
    rr_hard, _, _ = recall_of(g_test, rr, hard_only=True)

    # ------------------------------------------------------------------ latency of the statistical layer
    gate_full = ST.TrustGate().fit(Xall, yall)
    lat = {"oos": [], "gate": [], "rerank": []}
    for r in test:
        t0 = time.perf_counter()
        oos.prob(r["utt"])
        lat["oos"].append((time.perf_counter() - t0) * 1000)
        if r["out"].get("status") == "exec":
            f = ST.TrustGate._scale(ST.gate_features(r["utt"], r["ctx"], r["atoms"], r["out"], r["cands"],
                                                     r["total"], r["out"].get("plan"), r["single_reading"]))
            t0 = time.perf_counter()
            gate_full.platt.apply(gate_full.model.score(f))
            lat["gate"].append((time.perf_counter() - t0) * 1000)
        if r["cands"]:
            u = r["utt"].lower()
            gs = r["gen_scores"]
            best_gs = min(gs) if gs else None
            feats = [ST.cand_features(p, r["atoms"], u, i, r["total"], r["out"].get("plan"), r["cands"],
                                      gs[i], best_gs)
                     for i, p in enumerate(r["cands"])]
            t0 = time.perf_counter()
            rr.rank(feats)
            lat["rerank"].append((time.perf_counter() - t0) * 1000)
    lat_oos = sorted(lat["oos"])
    lat_rr = sorted(lat["rerank"])
    lat_gate = sorted(lat["gate"])

    # ------------------------------------------------------------------ report
    print("\n=== 1) OOS FIREWALL (blocks before any hosted call) ===")
    print(f"   config chosen on dev out-of-fold AUC: words={words} l2={l2} epochs={epochs}  dev OOF AUC {dev_auc:.3f}")
    print(f"   dev  OOS {oos_dev['oos_n']}: rules {oos_dev['rule_blocked']}, rules+stat {oos_dev['combined_blocked']}, "
          f"false blocks {oos_dev['false_blocks']}/{oos_dev['in_n']}")
    print(f"   test OOS {oos_test['oos_n']}: rules alone {oos_test['rule_blocked']}, rules+stat "
          f"{oos_test['combined_blocked']} (+{oos_test['combined_blocked'] - oos_test['rule_blocked']}), "
          f"false blocks {oos_test['false_blocks']}/{oos_test['in_n']}, test AUC {oos_test['auc']:.3f}")
    print(f"   threshold {oos.threshold:.3f} was fixed on dev (false-block budget {a.max_false_block_pct}%). "
          f"Both operating points below were selected on dev, then applied to test unchanged:")
    for budget, t in sorted(dev_thresholds.items(), reverse=True):
        blocked = sum(1 for r in test if r["is_oos"] and oos.prob(r["utt"]) >= t)
        both = sum(1 for r in test if r["is_oos"] and ((not r["cands"]) or oos.prob(r["utt"]) >= t))
        false = sum(1 for r in test if not r["is_oos"] and oos.prob(r["utt"]) >= t)
        print(f"     dev budget {budget:4.1f}% -> threshold {t:5.3f}: OOS blocked {blocked:2d} "
              f"(with rules {both:2d} of {oos_test['oos_n']}), in-scope sent to AI {false:3d} of {oos_test['in_n']}")

    print("\n=== 2) TRUST GATE (demotes a risky local exec to a defer, never promotes) ===")
    print(f"   dev has {sum(1 for r in dev if r['out'].get('status') == 'exec' and r['cat'] != 'correct')} wrong "
          f"execs, so a dev-trained gate has no error signal. Reported as nested CV over all {n} exec items "
          f"({wrong_all} wrong).")
    print("   operating points (threshold chosen inside the training folds):")
    for p in op_points:
        print(f"     cost weight {p['lam']:3d}: keep {p['kept']:4d}/{n} ({p['coverage']:5.1f}%), "
              f"wrong {p['wrong']:3d} ({p['wrong_pct']:5.2f}% of kept)")
    print(f"   deterministic reference (single reading only): keep {len(det_keep)}/{n} "
          f"({100.0 * len(det_keep) / n:.1f}%), wrong {det_wrong}")
    print(f"   learned ranking at the same coverage: keep {len(same_cov)}, wrong {same_cov_wrong}")
    print("   risk-coverage on out-of-fold scores:")
    for cov, k, w, pct in curve:
        print(f"     coverage {int(cov * 100):3d}%  kept {k:4d}  wrong {w:3d}  ({pct:5.2f}% of kept)")

    print("\n=== 3) RERANKER (shortlist for the hosted selector), sealed test ===")
    print(f"   settings chosen on dev by 3-fold CV (mean reciprocal rank {cv_rows[0][0]:.3f}): {best_params}")
    print(f"   denominator: {n_test_groups} in-scope test items with candidates (same as eval/recall.py)")
    for k in (1, 3, 5, 20):
        print(f"   top-{k:<2}  code {base_rec[k][0]:4d} ({base_rec[k][1]:5.1f}%)   "
              f"reranked {rr_rec[k][0]:4d} ({rr_rec[k][1]:5.1f}%)   delta {rr_rec[k][1] - base_rec[k][1]:+.1f} pp")
    print(f"   MRR {base_mrr:.3f} -> {rr_mrr:.3f}")
    print(f"   hard items only (gold not at code rank 1, n={n_hard}): "
          f"top-1 {base_hard[1][1]:.1f}% -> {rr_hard[1][1]:.1f}%, "
          f"top-3 {base_hard[3][1]:.1f}% -> {rr_hard[3][1]:.1f}%, "
          f"top-5 {base_hard[5][1]:.1f}% -> {rr_hard[5][1]:.1f}%")

    print("\n=== 4) COST OF THE STATISTICAL LAYER ===")
    for name, arr in (("oos gate", lat_oos), ("trust gate", lat_gate), ("rerank 50", lat_rr)):
        if arr:
            print(f"   {name:10s} ms p50 {statistics.median(arr):.3f}  p99 {arr[int(0.99 * (len(arr) - 1))]:.3f}")
    print(f"   weights: oos {len(oos.model.w)} features, reranker {len(rr.model.w)} features "
          f"(plain dicts, JSON-serialisable)")

    print("\n=== 5) TOP WEIGHTS (auditable) ===")
    print("   gate:", ", ".join(f"{k}={v:+.2f}" for k, v in gate_full.weights(10)))
    print("   reranker:", ", ".join(f"{k}={v:+.2f}" for k, v in rr.weights(10)))

    out = {
        "oos": {"config": {"words": words, "l2": l2, "epochs": epochs}, "dev_oof_auc": dev_auc,
                "threshold": oos.threshold, "dev": oos_dev, "test": oos_test},
        "gate": {"method": "nested 5-fold CV over all exec items", "params": GATE_PARAMS,
                 "exec_n": n, "wrong_all": wrong_all, "operating_points": op_points,
                 "deterministic_reference": {"kept": len(det_keep), "wrong": det_wrong},
                 "learned_at_same_coverage": {"kept": len(same_cov), "wrong": same_cov_wrong},
                 "curve": curve, "weights": gate_full.weights(25)},
        "reranker": {"params": best_params,
                     "dev_cv": [{"mrr": r[0], "params": r[1]} for r in cv_rows],
                     "base": base_rec, "reranked": rr_rec, "mrr": {"base": base_mrr, "reranked": rr_mrr},
                     "hard": {"n": n_hard, "base": base_hard, "reranked": rr_hard},
                     "weights": rr.weights(25)},
        "latency_ms": {"oos_p99": lat_oos[int(0.99 * (len(lat_oos) - 1))] if lat_oos else None,
                       "rerank_p99": lat_rr[int(0.99 * (len(lat_rr) - 1))] if lat_rr else None},
        "n": {"dev": len(dev), "test": len(test)},
    }
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stat_poc_result.json")
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=1, default=str)
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
