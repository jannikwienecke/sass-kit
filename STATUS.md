# STATUS — natural-language control for the transport workspace (as of 2026-12-14, updated after the consulting session)

Read this instead of the code. It is meant to give a new session the whole picture in a few thousand tokens.
Open files only when a task needs them; the map at the end says where things are.

## 0. Update from the consulting session (2026-12-14, later the same day)

Nothing was implemented in this session. It produced live Jev numbers and two decisions.

### Decisions (agreed with the product owner, not started yet)

1. **Jev builds the plan when the code recogniser cannot.** The recogniser stays first and unchanged. If it does not
   answer, Jev gets several small choice questions (intent, entity, each filter, sort/limit), each with a fixed option
   list; code assembles the plan from the answers and verifies it (values exist, every word accounted for).
   Pass → run and store as a template; unsure → clarify chips; fail → Haiku tries, then the same check.
   This replaces "Jev picks 1 of 8 candidates" as the main AI path.
2. **Build a large synthetic corpus** (many thousands of utterance→plan pairs). Uses: preloaded templates, a small
   CPU plan parser to compare against Jev, reranker training, and a sealed W5.

"Code builds every plan" (the key principle in section 2) is **not** a product requirement. The owner confirmed it was
only a direction for the first agent. The requirements are speed and "never wrong"; be pragmatic about the means.
The product is meant to be **voice-controlled**; speech-to-text engine and where the 0.5 s is counted from are still
open questions to the owner.

### Live Jev measurement (first real numbers)

Run on the **committed** state of `feature_/kind-fermi-tqfx1r` (without the uncommitted work listed in section 9),
`eval/jev_run.py`, model `jev-1.14.0`, 4 workers, from a cloud container.

| | W1–W3 dev (394) | W1–W3 test (606) |
|---|---|---|
| Jev latency p50 / p95 / max | 130 / 172 / 524 ms | 132 / 185 / 744 ms |
| Picked right / wrong / none | 302 / 18 / 74 | 389 / 38 / 179 |
| Gold plan among the 8 candidates | 358 of 363 plan items | 450 of 552 plan items |
| Recogniser exec AND Jev agrees | 269 executed, 0 wrong | 301 executed, 5 wrong |

Only the requests the recogniser does not execute (the ones the AI route is for):

| | dev (75) | test (253) |
|---|---|---|
| Gold plan among the 8 | 39 | 108 (43%) |
| Jev right / wrong / none, no guard | 29 / 8 / 38 | 90 / 29 / 134 |
| Same with `covered` ≥ 0.8 | 10 / 0 / 65 | 37 / 2 / 214 |

Reading: latency is no longer a concern (several Jev calls fit into 0.5 s). Jev picks well when the plan is present
(90 of 108) but also picks when it is absent (22 of 102 on test), so it must never run unguarded. The candidate gap
is confirmed as the bottleneck, which is the reason for decision 1.

### Facts learned

- Only the full model name `jev-1.14.0` is accepted; `jev-1.14` and `jev-1.13` return "Unknown model".
  `GET /v1/models` lists only `jev-latest` and `jev-preview`.
- A choice question needs `instructions` and `criteria` (a map option-key → description), not `options`.
- `eval/render.py` `filt()` crashes on filters without a value (`is_null` / `not_null`); `jev_run.py` cannot run
  until that is fixed. Fixed only in a scratch copy, **not in the repo**.
- Cloud environment `tms-root1` allows `api.typesafe.ai` and `api.anthropic.com` and holds the TypeSafe key (proxy
  injects it; any dummy Bearer value works) and `ANTHROPIC_API_KEY` (variable, visible only after a session
  restart). Its setup script expects the other repository (`tms-root`), so a new session for this repository on that
  environment fails to start. Move a running session onto its network instead, or create a dedicated environment.
- **The uncommitted work listed in section 9 is not on the remote.** `feature_/kind-fermi-tqfx1r` ends at the commit
  "Add handoff note for the statistical layer PoC". Today's recogniser fixes, W4, P1, `settings.py`, the reranker
  hook and `models/` exist only in the session that wrote them. Until they are pushed, the W4 and P1 numbers in
  section 4 cannot be reproduced.

## 1. Goal and hard constraints

German transport-management SaaS for dispatchers (Remix app in `app/`, Prisma). **Everything a user can click must also
be doable by natural language** (typed or spoken German): filters/views, navigation, open record, forms/writes
(create, update, assign, status, tasks), workflows, and open dispatch questions ("wer kann die Tour übernehmen?").

| Constraint | Value |
|---|---|
| Latency | filters, forms, workflows ≤ 0.5 s; open questions 3–4 s |
| Correctness | **never show a wrong answer**: defer or ask instead of guessing |
| Models | no self-hosted LLMs. Allowed hosted: **Jev** (TypeSafe, `api.typesafe.ai`) and **Claude Haiku**. A small CPU-only learned model (e.g. ranker) is OK |
| Runtime cost | normal SaaS cost: no extra deployments to buy, no humans in the loop. "Unlimited resources" applies only to development agents |

## 2. Architecture (current prototype, Python, `local-nlu/`)

```mermaid
flowchart TD
    U[utterance + context<br/>screen, selected id, prev turns] --> OOS{detect_oos}
    OOS -- off-topic --> REF[REFUSE]
    OOS --> REC[Local recogniser<br/>pure Python, strict<br/>p50 0.4 ms, p99 ~10 ms]
    REC -- exec --> CC[contribution_check<br/>every word must matter]
    CC --> SG[safety.verify_local_plan]
    SG -- ok --> EX[EXEC / PREVIEW for writes]
    REC -- clarify --> CL[CLARIFY chips<br/>2-5 options]
    REC -- unknown --> TM[template memory<br/>delexicalised, learned from traffic]
    CC -- fails --> TM
    SG -- fails --> TM
    TM -- certified --> EX
    TM --> CG[candidate generator<br/>top-50 plans, scores]
    CG --> RR[reranker optional<br/>stat.py, CPU linear]
    RR --> J[Jev Choice<br/>pick 1 of 8 or none<br/>deadline 340/870 ms]
    J -- timeout / 429 --> H[Haiku secondary]
    J --> VD[verifier.decide_after_selector]
    H --> VD
    VD --> EX
    VD --> CL
    VD --> DEF[defer: honest 'not sure']
```

**Key principle:** plans are only ever built by deterministic code. LLMs and learned models only **choose among,
reorder, block or demote** code-built candidates. Safety/verifier keep the final veto.

**Plan language** (JSON, defined in `local-nlu/spec/catalogue.md`):
`{intent, entity, filters:[{field, op, value}], sort, limit}` for view/count; writes use `id` + `set`/`fields`;
questions use `{intent:"question", type, slots}`. Ops: eq, ne, in, not_in, between({from,to}), gt/lt, is_null,
not_null. Entities: transport (Tour), shipment (Sendung), order (Auftrag), driver, vehicle, customer, stop.
Intents seen: view, count, open, navigate, create, update, delete, cancel, undo, assign/unassign driver/vehicle,
set_driver_status, add/remove_task, record_action, question (eta, suggest_driver, delay_reason, workload, capacity…).
Seed data: `local-nlu/data/seed.json`, ids like T-10011, S-500021, A-2026-40001, D-1xx, V-3xx, K-20xx.
**"Today" is fixed: Monday 2026-12-14.**

### Recogniser internals (`nlu/recognizer.py`, ~3.3k lines)

```mermaid
flowchart LR
    A[tokenise + fold umlauts<br/>typo correction, voice ITN] --> B[build_atoms<br/>each word -> categories:<br/>ent, status, place, date, drvlast,<br/>cust, flag, neg, prep, filler...]
    B --> C[_explore readings<br/>ambiguous atoms branch]
    C --> D[interpret: handlers in order<br/>nav, create, open, ... , try_query]
    D --> E[build_query<br/>filters, sort, limit,<br/>follow-up ops, lists]
    E --> F[_decide: 1 plan = exec,<br/>several = clarify, 0 = unknown]
```

A handler raises `Fail(reason)` to give up; `finish()` rejects plans with unused content words.
Follow-ups: `prev[-1].plan` becomes the base list and the new utterance edits it.

## 3. Behaviour decided with the product owner (also in `blueprint/A-convention-book.md`)

- **Exact name wins** (typed or spoken). An exact surname match is that record, even with sound-alikes.
  Setting `NLU_EXACT_NAME_WINS` in `nlu/settings.py` (default on).
- **Same name for a driver and a customer**, with context not deciding → clarify chips/dropdown.
- **Sort without direction:** numbers descending (km, kg, €), names/dates ascending.
- **Sick note on one day** → open-ended; day off / holiday on one day → that day only.
- **"die ersten N"** = limit only, keep the current order.
- **Follow-ups operate on the previous list:**
  - cue words "auch/dazu/plus/zusätzlich" → widen to `in`;
  - "doch/wieder (rein)" → remove that value from the exclusion;
  - "ohne / auch nicht / raus / weg" → extend the exclusion into `not_in`;
  - "statt/lieber/nur/sondern/meinte" → replace;
  - "und X?" without a cue → replace.
- **On a detail screen**, "die Stopps", "Touren von dem", "wie viele Sendungen hat die?" → scoped to the open record.
- **"und für T-10055?"** after a question → the same question for the new record.
- **Lists:**
  - "oder"/"und"/comma on one field → `in` / `not_in`; negation covers the whole list.
  - "oder" across different fields → defer (not expressible).
  - "und" on multi-valued fields (stop places, shipment customers) → defer (both or either?).
- **Dates:** "Montag und Dienstag" → range; "Montag und Mittwoch" → list (never fill the gap). A shipment date with
  no pickup/delivery cue → defer.
- **Open product questions (P1 and W1/W3 disagree; current code follows W):**
  1. "Touren am Montag" when today is Monday: today, or ask?
  2. "Kühltouren": tours with refrigerated shipments, or ask?

## 4. Measurement

**Labels:** correct, clarify_ok, clarify_cost (one extra tap), deferred (to AI), clarify_bad, WRONG.

**Test sets** (`local-nlu/testsets/*.jsonl`):
- Each item has `{id, utterance, context, gold(plan|clarify|out_of_scope), acceptable, tags}`.
- Split rule: `sha1(id)%100 < 40` → dev, else test.

| Set | Size | Status |
|---|---|---|
| W1–W3 | 1000 | Built early. **Test split is contaminated:** an architect agent tuned on it (literals copied from test sentences) |
| W4 | 300 | Fresh, independent agent. Slightly seen through the convention fixes. **Look at totals only, never at failures** |
| P1 | 500 | Practice set for follow-ups and lists. Free to debug against |
| W5 | — | Needed for an honest final number |

**Current local recogniser results** (no AI involved):

| Set | Correct | WRONG | Note |
|---|---|---|---|
| W1–W3 dev | 316 / 394 (80%) | 0 | |
| W1–W3 test | 341 / 606 (56%) | 11 (1.8%) | |
| W4 | 160 / 300 (53%) | 1 | was 151 / 11 before today's fixes |
| P1 | 295 / 500 (59%) | 2 | both are the open product questions above |

The rest of each set is deferred to the AI route. On W1–W3 test, Route L (the architect's certified-execution gate,
`safety.certify_route_l`) executed 35% of requests with 3 wrong. Note: `certify_route_l` is defined but **not called
anywhere in the runtime**.

**How to run** (from `local-nlu/`):
```
python3 eval/score.py --split dev|test|all testsets/W1.jsonl testsets/W2.jsonl testsets/W3.jsonl
python3 eval/score.py --split all --json out.json testsets/P1.jsonl   # per-item results
python3 eval/stat_selftest.py && python3 eval/stat_poc.py [--save-reranker models/reranker.json] testsets/W1.jsonl testsets/W2.jsonl testsets/W3.jsonl
python3 eval/certify.py --split test testsets/W1.jsonl testsets/W2.jsonl testsets/W3.jsonl   # architect's suite incl. router fault injection
```
`score.py` counts a crash as "deferred" but reports it in its output. Check for crashes after big changes.

## 5. Statistical layer (proof of concept, `nlu/stat.py`, CPU-only, no numpy)

| Model | What it does | Result | Decision |
|---|---|---|---|
| Reranker (pairwise linear) | reorders the top-50 candidates before Jev sees 8 | top-3 recall 78.6% → 81%; on hard items 34% → 66% | **use**, wired into `router.py` as optional `reranker=` (off by default); model file `models/reranker.json` |
| OOS firewall (char n-grams) | blocks off-topic requests | AUC 0.76, small gain | shadow mode only |
| Trust gate | demotes risky local execs | no signal (too few wrong examples) | do not ship |

**Gold plan among the 8 sent to the hosted selector** (requests the recogniser itself does not answer):

| Set | Without reranker | With reranker |
|---|---|---|
| W1–W3 test | 52.8% | 57.9% |
| W4 | 38.9% | 43.2% |
| P1 | 41.9% | 43.8% |

The reranker was trained on only ~400 dev items, which explains the weak transfer to new sets. **About half of the
deferred requests have no correct plan among the candidates at all**, so the hosted selector cannot pick it. That is
the biggest known bottleneck.

Shortlist cost: p50 ~10 ms, p99 ~145 ms, almost all of it candidate generation (the same cost at k=8 or k=50).

## 6. Not yet verified / unknown

- **Live Jev is measured (section 0). Live Haiku is not yet measured.** Keys are stored on the cloud environment
  `tms-root1`, never in chat.
  - Jev facts: `POST /v1/systemone` with Bearer auth; body `{model, state, questions{choice|noul|score}}`;
    a choice has ≤255 options; pin the model version (`jev-1.14.0`).
  - Jev's confidence saturates, so always include an explicit "none" option.
- Latency numbers come from one process on this machine, not from a loaded server.
- German UI labels for clarify chips are not written yet.

## 7. Next steps (ordered by expected value)

Superseded at the top by the two decisions in section 0. Order now:

- **A. Recover and push the uncommitted work** (section 9) from the session that holds it.
- **B. Experiment: Jev builds the plan part by part**, measured against the selector numbers in section 0 on the
  same sets (decision 1). Extend the "every word accounted for" check to Jev-built plans.
- **C. Synthetic corpus** (decision 2), then templates, a small CPU parser, reranker retraining, W5.
- **D. Live Haiku measurement** as fallback builder (needs a session that sees `ANTHROPIC_API_KEY`).

Earlier list, kept for reference:

1. ~~Live end-to-end measurement with Jev~~ done, see section 0. Haiku still open.
2. **Candidate generation recall.** The right plan is often not in the top-8 or even the top-50. Analyse the misses on
   P1 and the W1–W3 dev split (not W4), and add generators for the missing shapes.
3. **Big synthetic training set for the reranker** (the originally planned approach: many thousands of agent-generated
   utterance→plan pairs across phrasings, typos, voice, follow-ups). Retrain, then measure on W4/P1 totals.
4. Wire `certify_route_l` or remove it. Decide whether Route L adds anything over the strict recogniser + safety gate.
5. Build **W5** (fresh, sealed) for an honest final number.
6. German clarify-chip labels; settle the 2 open product questions.

## 8. Ideas — unproven, open for discussion

| Idea | Expected effect | Doubt |
|---|---|---|
| Generate candidates by delexicalised templates from logged traffic (template memory exists) | higher recall on real phrasings | needs real traffic; poisoning risk (there is quarantine logic) |
| Let Haiku *build* a plan when no candidate fits, then verify it with code (round-trip render + safety) | covers the ~50% candidate gap | breaks the "code builds every plan" rule; needs a strong verifier; latency |
| Jev `score` per candidate instead of a single choice | better calibration | more calls, cost |
| Trust gate again after ~200 real wrong local actions (undo/rephrase signals or mutation generator) | fewer silent wrong answers | data may never be enough |
| Learned ranker on a bigger synthetic corpus | more shortlist recall | synthetic ≠ real speech |
| Speculative AI call while the user is still typing/speaking (router has a `typing_lead` credit) | hides Jev latency | wasted calls |

## 9. Working rules

- **Commits:** only when the user explicitly says so. One-line messages that only say what changed. Never mention
  AI tools, model names or co-author lines. Branch `feature_/kind-fermi-tqfx1r`, draft PR #1.
  A Stop hook keeps asking for commit/push; decline unless the user asked.
- **Privacy:** no personal or project details in external requests.
- **Test sets:**
  - Keep W4 (and future W5) sealed; never tune on their failures.
  - Develop against P1 and the dev split.
  - Re-check W1–W3 dev WRONG = 0 after every change.
- **Uncommitted at the time of writing:** today's recogniser fixes (contribution check, follow-up ops, lists, detail
  scope, elliptic questions, date lists), `settings.py`, `router.py` reranker hook, `stat_poc.py --save-reranker`,
  `models/`, convention-book entries, W4, P1, this file.

## 10. File map (open only when needed)

| Path | What |
|---|---|
| `blueprint/00-12*.md` | formal design (challenges, architecture, plan language, dialogue, writes, latency, eval/ops) |
| `blueprint/A-convention-book.md` | all labelling conventions + product decisions |
| `blueprint/B-evidence-register.md` | evidence for design claims |
| `research_notes/`, `reports/` | prior-art research |
| `local-nlu/spec/catalogue.md` | domain, actions, plan format |
| `local-nlu/nlu/recognizer.py` | the local recogniser (atoms, handlers, build_query, contribution check) |
| `local-nlu/nlu/candidates.py` | candidate generator (`candidates(u, ctx, k, scores=)`, `single_reading`) |
| `local-nlu/nlu/router.py` | ResilientRouter: tiers, deadlines, circuit breakers, cache, reranker hook |
| `local-nlu/nlu/safety.py` / `verifier.py` | OOS detection, local plan veto, Route L, post-selector decision |
| `local-nlu/nlu/stat.py` | statistical models |
| `local-nlu/nlu/voice.py`, `template_memory.py`, `dispatch_engine.py` | voice normalisation, traffic templates, driver-replacement/feasibility engine |
| `local-nlu/eval/` | score, recall, certify, jev_run (Jev runner with cache), stat_poc |
| `local-nlu/RESULTS.md`, `STAT_POC.md`, `HANDOFF.md` | earlier result write-ups |
