# Proof of concept: a tiny statistical layer on top of the deterministic NLU

Three CPU-only models, no numpy, no GPU, no model server. Weights are plain dicts, the whole artefact is about
42 KB of JSON, training takes seconds, inference is under 0.15 ms at p99.

| Model | Job | Verdict on held-out data |
|---|---|---|
| Reranker | Reorder the code-built candidate plans before the hosted selector sees them | **Works.** Top-3 recall 77.9% -> 80.3%, top-5 80.5% -> 82.5% on the sealed test split |
| OOS firewall | Stop off-topic requests before any hosted call | **Weak but real.** Test AUC 0.76. At the dev-chosen threshold: +2 off-topic requests blocked, 8 of 584 in-scope requests pushed to the AI |
| Trust gate | Demote a risky local execution to a defer | **Does not work yet.** 13 labelled errors in 1000 items is not enough signal; the existing deterministic rule is better |

Everything below was produced by `python3 eval/stat_poc.py testsets/W1.jsonl testsets/W2.jsonl testsets/W3.jsonl`.

## Safety rules that were kept

* The models only block, demote or reorder. Every plan is still built by deterministic code.
* The gate can only turn an exec into a defer, never the other way round (`nlu/stat.py: stat_route`).
* The deterministic invariants in `nlu/safety.py` and `nlu/verifier.py` still have the final veto.
* `eval/stat_selftest.py` checks all of this (11/11 passing).

## 1. Reranker (the part that pays)

Trained on the dev split only, reported on the sealed test split (584 in-scope items with candidates).

| Metric | Code | With reranker | Delta |
|---|---|---|---|
| Gold in top-1 | 414 (70.9%) | 415 (71.1%) | +0.2 pp |
| Gold in top-3 | 455 (77.9%) | 469 (80.3%) | **+2.4 pp** |
| Gold in top-5 | 470 (80.5%) | 482 (82.5%) | **+2.1 pp** |
| Gold in top-20 | 490 (83.9%) | 493 (84.4%) | +0.5 pp |
| Mean reciprocal rank | 0.751 | 0.762 | +0.011 |

The gain concentrates exactly where it matters, on the items where the code's first guess is wrong (55 test items):

| Hard items only | Code | With reranker |
|---|---|---|
| Gold in top-1 | 0.0% | 16.4% |
| Gold in top-3 | 32.7% | 61.8% |
| Gold in top-5 | 58.2% | 80.0% |

Since the hosted selector only ever sees a shortlist, this means the correct plan is inside the shortlist for
12 more test items than before. Cost: 0.093 ms p99 to rerank 50 candidates.

Settings were chosen on dev by 3-fold cross-validation on mean reciprocal rank. The strongest weights are
`is_strict`, the generator rank, coverage of the utterance by the plan, and cue-to-intent agreement, which is
what a human would expect the model to learn.

## 2. OOS firewall

Character 3-5 gram linear classifier. Config chosen on dev out-of-fold AUC (0.756); test AUC 0.760.

| Dev budget for false blocks | Threshold | Off-topic blocked on test (with rules) | In-scope sent to AI |
|---|---|---|---|
| 1.5% | 0.125 | 13 of 22 (rules alone: 11) | 8 of 584 (1.4%) |
| 0.5% | 0.249 | 11 of 22 (rules alone: 11) | 0 of 584 |

The rules already catch half of the off-topic requests. The learned model adds 1 to 2 more, at a cost of up to
8 in-scope requests losing their local answer. With 13 off-topic examples in dev this is close to the ceiling of
what can be learned; a few hundred logged off-topic requests from production would change this picture.

## 3. Trust gate (negative result, reported as measured)

The dev split contains **zero** wrong local executions, so a dev-trained gate has no error signal at all. It is
reported with nested 5-fold cross-validation over all 667 local exec items (13 wrong), with the threshold chosen
inside the training folds.

| Rule | Kept | Wrong |
|---|---|---|
| Keep everything (today) | 667 | 13 (1.95%) |
| Deterministic single-reading gate | 117 | 1 |
| Learned gate at the same coverage | 117 | 5 |
| Learned gate, cost weight 50 | 541 | 12 |

The learned ranking is worse than the deterministic rule at equal coverage, and its risk-coverage curve is
nearly flat. Conclusion: with 13 labelled errors there is nothing to learn. This is a data problem, not a
modelling problem. Roughly 200 or more labelled wrong executions (from production undo signals, rephrases, or an
adversarial mutation generator) would be the point where a learned gate is worth testing again.

## 4. What it costs

| Step | p50 | p99 |
|---|---|---|
| OOS gate | 0.053 ms | 0.128 ms |
| Trust gate | 0.004 ms | 0.007 ms |
| Rerank 50 candidates | 0.029 ms | 0.093 ms |

No new dependency. `eval/stat_selftest.py` asserts that neither numpy nor sklearn is imported.

## 5. Recommendation

1. Ship the **reranker** behind the hosted selector. It is measurable, cheap, and it cannot create a wrong plan.
2. Keep the **OOS firewall** in shadow mode and log its decisions until there are a few hundred off-topic
   examples; then pick the threshold on real traffic.
3. Do not ship the **trust gate** yet. Keep the deterministic single-reading rule and start collecting labelled
   errors, which is also what the traffic-learning flywheel needs.

## Files

* `nlu/stat.py`: the three models, feature extraction, save/load, and the composed route.
* `eval/stat_poc.py`: the benchmark (dev training, sealed test reporting, nested CV for the gate).
* `eval/stat_selftest.py`: machinery and safety self-test.
* `eval/stat_poc_result.json`: the raw numbers of the last run.
* `nlu/candidates.py`: now optionally returns the generator score per candidate (`scores=True`), used as a
  reranker feature. Default behaviour is unchanged.
