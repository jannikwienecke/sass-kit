# Local recogniser: measured results (2026-12-14)

Pure Python with no model: normalisation, typo correction, phonetic names, phrase matching, rules, and a safety rule (execute only if every word is used; ask on ambiguity).
Test sets: W1 (400 clean, Opus), W2 (300 messy, Sonnet), W3 (300 context and traps, Opus). 1000 items in total, split by hash into dev (40%, used for tuning) and test (60%, run once).

| | dev W1+W2 | dev W3 | **test W1+W2** | **test W3** | **test all (606)** |
|---|---|---|---|---|---|
| correct, executed | 70.8% | 50.0% | 55.4% | 36.1% | **49.7%** |
| clarify (correct options) | 7.6% | 5.0% | 4.5% | 5.6% | 4.8% |
| deferred to AI | 21.2% | 44.2% | 37.3% | 50.6% | **41.3%** |
| WRONG executed | 0 | 0 | 9 (2.1%) | 13 (7.2%) | **22 (3.6%)** |
| wrong among executed | 0% | 0% | 3.7% | 16.7% | **6.8%** |
| latency p50 / p99 | 0.3 / 7 ms | | | | 0.3 / 9 ms |

Held-out wrong types:
- About 6 are convention disputes, e.g. workload vs view, a missing `to` on a one-day status, nav vs view.
- About 16 are real errors:
  - a plate filter dropped
  - "nimm Zimmermann" read as unassign
  - "Wagner soll die Tour von Petrov machen" read as create with the wrong driver
  - "heute und morgen" read as morgen only
  - "zugestellt werden" read as status delivered
  - "Fahrer aus Bremen" read as origin Bremen
  - "nächste Woche Mittwoch" read as this Wednesday
  - stale follow-up filters kept
  - a missed driver/customer ambiguity

## Candidate generator (step 1 of the Jev hybrid)

`nlu/candidates.py` builds up to 20 code-made plans per request; `eval/recall.py` checks whether the gold plan is among them.

| split | top-1 | top-3 | top-5 | top-10 | top-20 |
|---|---|---|---|---|---|
| dev (394) | 75.1% | – | 86.6% | 88.7% | 91.9% |
| held-out test (606, run once) | 63.7% | 72.4% | 76.0% | 78.1% | 81.3% |
| test W1+W2 | | | | | 84.5% |
| test W3 | | | | | 73.7% |

- Strict-deferred test items with gold in top-20: 135 of 228 (59.2%).
- Out-of-scope items always get candidates (0 of 22 empty): Jev must pick "none" there.
- Generator latency p50 2.4 ms, p99 56 ms.

Step 2: `eval/jev_run.py` (Choice over rendered candidates + "none", plus a bundled "covered" yes/no; answers cached in `eval/jev_cache.jsonl`). Needs a TypeSafe key.
