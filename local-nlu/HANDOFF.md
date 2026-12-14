# Handoff: statistical layer proof of concept (2026-12-14)

## Where things are

* Repo `jannikwienecke/sass-kit`, branch `feature_/kind-fermi-tqfx1r`, pushed, working tree clean.
* `ecc7d51` is the deterministic upgrade (safety gate, recall, voice, flywheel, feasibility engine, router).
* `3a5cf4a` is this proof of concept.
* Code lives in `local-nlu/`:
  * `nlu/stat.py` holds the three models, feature extraction, save/load and the composed route.
  * `eval/stat_poc.py` is the benchmark, `eval/stat_selftest.py` the 11-check self-test.
  * `STAT_POC.md` is the write-up, `eval/stat_poc_result.json` the raw numbers of the last run.
  * `nlu/candidates.py` gained `scores=True` (default behaviour unchanged).

## State: proof of concept only

Nothing is wired into the runtime. `nlu/router.py` does not import `nlu/stat.py`; only the eval scripts do.
Production behaviour is unchanged until someone wires it in.

## What the numbers say (sealed test split, 606 items, 584 with candidates)

| Model | Result | Verdict |
|---|---|---|
| Reranker | Gold plan in top-3 77.9% to 80.3%, top-5 80.5% to 82.5% | Ship it behind the hosted selector |
| Off-topic firewall | Test AUC 0.76; blocks 2 more off-topic requests, pushes 8 of 584 real ones to the AI | Shadow mode only |
| Trust gate | No signal: 13 wrong local actions in 1000 items; the existing rule is better at equal coverage | Do not ship |

On the 55 test items where the code's first guess is wrong, the gold plan reaches top-3 for 61.8% with the
reranker against 32.7% without it.

## Rules that must not be broken

* The models only block, demote or reorder. Every plan is still built by deterministic code.
* The gate can only turn an exec into a defer, never the reverse (`stat_route` in `nlu/stat.py`).
* `nlu/safety.py` and `nlu/verifier.py` keep the final veto.
* No numpy, no sklearn, no GPU: the self-test asserts it.
* No online training on live clicks. Retrain offline, promote only after the mutation suite, a replay diff and
  the sealed split.

## Reproduce

```
cd local-nlu
python3 eval/stat_selftest.py
python3 eval/stat_poc.py testsets/W1.jsonl testsets/W2.jsonl testsets/W3.jsonl
```

The benchmark retrains on the dev split and overwrites `eval/stat_poc_result.json`. It needs no API key.

## Next steps, in order

1. Wire the reranker behind the hosted selector and measure end to end with real keys.
2. Shadow-log the off-topic firewall until there are a few hundred real off-topic requests, then pick the
   threshold on traffic.
3. Collect about 200 labelled wrong local actions (undo signals, rephrases, or a mutation generator) before
   testing the trust gate again. Keep the deterministic single-reading rule until then.

## Not verified

* Live hosted accuracy (Jev, Haiku) was never measured: no `TYPESAFE_API_KEY` or `ANTHROPIC_API_KEY` here.
* Latency figures come from one process on this machine, not from a loaded server.
