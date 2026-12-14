# ROADMAP — natural-language command library

Companion to `STATUS.md`. This file is the shared goal and task list. Each step is built in a forked session; this
(main) session reviews the result and adjusts the list before the next step starts.

## Goal

A reusable TypeScript library that turns typed or spoken German commands into structured plans that an application
executes exactly as if the user had clicked.

- **Fast:** the code path answers in milliseconds, in the browser, with no backend call.
- **Never wrong:** every plan passes a code check; otherwise the system asks or says "not sure".
- **Independent:** the library imports nothing from any application. An application supplies a domain pack and
  plugs in an AI provider, a speech engine and storage.
- **Lives in its own GitHub repository:** `jannikwienecke/nl-commands` (private).

## Working loop

1. Fork this conversation and build one step in the fork.
2. Notify the main session with: what was built, the numbers, what differed from the plan, open questions.
3. The main session checks the result against this file and either confirms the next step or changes the list.
4. Repeat.

## Steps

| # | Step | Deliverable | Done when |
|---|---|---|---|
| 0 | **Repository** | New private repository with a TypeScript workspace, tests, lint, CI | A trivial test runs in CI and in a browser build |
| 1 | **Contracts** | Plan format, domain pack format, provider interface, result types (run / ask / not sure / refuse), test-item format | Types and schemas exist; about 30 hand-written example sentences with plans, for transport and for a toy domain, validate against them; plans translate into the `tms-root` list-filter format without loss |
| 2 | **Transport domain pack and test sets** | Domain pack v0 derived from the real `tms-root` model; regenerated test sets (development set plus a sealed set); scorer in TypeScript with the labels from `STATUS.md` section 4 | Scorer runs on the sets; the sealed set is written by an agent that never sees the engine |
| 3 | **Engine core** | Language layer (normalising, dates, numbers, negation, lists), word categories, alternative readings, "every word must matter" check; covers view, count, open, navigate | Development set: zero wrong answers; correct share reported; runs in a browser; size and speed measured |
| 4 | **Jev plan builder** | Jev fills in the plan part by part behind the provider interface; code assembles and checks it | Measured on the same sets against the selector baseline in `STATUS.md` section 0; wrong answers after the check reported |
| 5 | **Dialogue and writes** | Follow-ups on the previous list, clarifying questions, writes with preview and undo | Follow-up and write items in the development set pass with zero wrong answers |
| 6 | **Toy domain** | A second, small domain pack (for example a simple order list or CRM) | It works with no change to the library; every change that was needed is listed |
| 7 | **Integration into `tms-root`** | Thin adapter: command bar provider, URL filter state, existing AI route as fallback | A spoken or typed command sets the same filters as a click, in the real app |

### Progress

- **Steps 0, 1, 2: done** (2026-12-14, commit `30a3784`, CI green in Node and Chromium). Reviewed by the main session:
  checks, 77 tests and set validation pass locally.
- Sets: development 291 items, sealed 200 items. Baseline with no engine: 28 correct, 263 deferred, 0 wrong.
- Differences from the plan:
  - The plan translates into the saved-view shape (`{field, operator, value}` plus sort). The fork did not find the
    URL form `filter=field:op:value` listed in the facts below.
  - Pack v0 covers only what the six main lists can filter today. Tours by place or customer, late Tours, strict
    number bounds, stops, documents, most writes and open dispatch questions are labelled "not sure". Those labels
    change when the features arrive.
  - Dates are plain days; instant encoding for some fields is left for step 7.
  - The schema bundle is about 450 kB (zod). The engine must not need it at run time; core without schemas is 11 kB.
- Open: about 19 labelling cases the rule book does not decide (`packages/transport/CONVENTIONS.md` section 12).
- **Step 3: done** (2026-12-14, commit `3906ac1`, CI green in Node and Chromium). New package `packages/engine`.
  Numbers reproduced in review on the Mac and on Mainbox (185 tests pass, scores identical):
  - Development: 231 of 291 correct, 14 asked rightly, 46 deferred, 0 wrong.
  - Sealed: 133 of 200 correct, 14 asked rightly, 1 asked one tap too many, 52 deferred, 0 wrong (totals only).
  - Speed 0.09 ms median; browser bundle 41.6 kB including core.
  - Differences from the plan: the pack format got optional word hints; known cities were added to the fixture as
    vocabulary; follow-ups, writes and questions answer "not sure" until step 5.
  - Open: scoping lists on detail screens, "da" as "available", typo tolerance on names ("Bäcker" read as Becker).
- Both repositories also exist on Mainbox under `/home/jannik/src` (needs Node 24: `nvm use 24.21.0`).
- **Step 4: built and measured, not committed yet** (2026-12-14, working tree on Mainbox only). New packages
  `packages/builder` and `packages/jev`. The main session replayed all six sets from the recorded Jev answers
  (no key needed) and got the same totals; 212 tests pass.

  | Set | Items | Code engine | With Jev | Deferred | Wrong |
  |---|---|---|---|---|---|
  | Development | 291 | 231 | 231 | 46 | 0 |
  | Loose (open) | 108 | 66 | 86 | 21 | 0 |
  | Traps (open) | 54 | 54 | 54 | 0 | 0 |
  | Sealed | 200 | 133 | 135 | 50 | 0 |
  | Sealed loose | 112 | 70 | 89 | 23 | 0 |
  | Sealed traps | 90 | 90 | 90 | 0 | 0 |

  - Latency (as reported): median 170–240 ms per call, 4 of 275 calls above the 450 ms deadline.
  - **Differs from decision 1 in `STATUS.md`:** Jev does not answer intent, entity and filter questions. It only
    explains unknown words, and the code engine builds the plan. So it does not help when all words are known and
    only the sentence structure is unusual. That is most of what is still deferred on the loose sets.
  - Four new sets (loose, traps, and a sealed half of each). The loose paraphrases were written by agents and not
    label-checked by a second reader. One valid request in the open loose set is refused as off-topic.
  - Jev's answers vary between identical calls (86 to 89 on the open loose set). No run gave a wrong answer.
  - Not built: Haiku as fallback, a plan-level check by Jev, unknown entity words.
- Step 4 was committed and pushed afterwards as `b6eb119`, CI green.
- **Step 5: done** (2026-12-14, commit `0ecce76`). Follow-ups
  on the previous list, clarifying questions, a session that holds a write until it is confirmed, undo. Scored by
  the main session (Jev answers replayed from the recordings); 317 tests pass.

  | Set | Items | Correct | Asked, rightly | Deferred | Wrong |
  |---|---|---|---|---|---|
  | Development | 291 | 276 | 15 | 0 | 0 |
  | Sealed, code engine | 200 | 171 | 14 (+1 one tap too many) | 14 | 0 |
  | Sealed, with Jev | 200 | 173 | 14 (+1 one tap too many) | 12 | 0 |
  | Loose and sealed loose | 108 / 112 | unchanged from step 4 | | | 0 |
  | Traps and sealed traps | 54 / 90 | all | | 0 | 0 |

  - The development set is now fully solved, so it no longer shows where the engine is weak. The sealed set is the
    only honest signal for carefully worded requests, and the loose sets for free wording.
  - Writes cover only the three Tour commands of pack v0 (dispatch, back to planning, cancel). Create, update and
    assign are not in the pack yet.
- **Step 6: done** (2026-12-14, commit `66529a6`, CI green). The toy domain is a team's task list with three writes
  and one question. Scored by the main session; 374 tests pass; all six transport sets score as after step 5.

  | Toy set | Items | Correct | Asked, rightly | Deferred | Wrong |
  |---|---|---|---|---|---|
  | Development | 138 | 131 | 5 | 2 | 0 |
  | Held-out | 150 | 138 | 7 | 5 | 0 |

  - **"Works with no change to the library" was not met.** Twelve library changes were needed; they are listed in
    `README.md` of `nl-commands`, section "The second domain". None names a domain, and the pack format did not
    change.
  - **The unchanged library gave 2 wrong answers on the new domain** (of 138), 1 after the pack was completed. So
    "never wrong" does not carry over to a new domain by itself; a new pack needs its own test set before use.
  - The held-out toy set first scored 1 wrong. That item was opened with the owner's go-ahead, judged a labelling
    gap, and the label and the rule book were corrected. The engine was not changed for it.
  - The library now reads commands with values, free text and pack questions, which the transport pack does not
    use yet.
- **Next: step 7.** Open beside it: Jev deciding structure (decision 1 in full), checking the loose labels, more
  writes in the transport pack, the corpus pilot on branch `corpus`.
- Corpus pilot, as reported by its session and not yet reviewed here: 2,000 items, 0 validation problems; an
  independent check agreed on 95 of 100 labels; the current engine scores 1,455 correct, 457 deferred and 3 wrong on
  it. The 3 are reported as real engine errors ("welche fahrer fahren gerade" returns all drivers; "die auf tour
  101" on the shipment list opens the Tour). The fixes are uncommitted in a working copy on the Mac.

## Agreed conventions carried over

- Behaviour rules for names, sorting, follow-ups, lists and dates: `STATUS.md` section 3 and the convention book on
  branch `feature_/kind-fermi-tqfx1r`.
- The Python prototype is the reference for the method, not for the domain. Its statuses and identifiers are made
  up; the real ones come from `tms-root`.
- Sealed test sets are never used for tuning. Only totals are looked at.

## Not confirmed yet (candidates for later steps)

- Synthetic corpus at scale (agreed in principle; size and timing open).
- Machine-written rules: an automated loop in which strong models write and test rules offline.
- Distilled plan model: a very small CPU model trained on labels from large models.
- Speech and plan decided together, using the speech engine's top guesses and the real names in the data.
- Guaranteed error rate: a statistical threshold for "run or ask".
- Measuring the check with deliberately wrong plans.

## Open questions for the product owner

- Which speech-to-text engine, and from when the 0.5 s is counted.
- German only, or several languages from the start.

## Facts about `tms-root` that shape the library (from four agent reports, not re-verified)

- Stack: NestJS API with Drizzle and Postgres; React web app with TanStack Router and Query; a separate Leitstand
  app. The iOS app is for drivers only.
- List state is the URL: `filter=field:op:value,...` and `sort=field:dir`. The wire format has 13 operators
  (`packages/types/src/list-filter-wire.ts`).
- Lists up to 500 rows (orders 200) are fully loaded in the browser and filtered locally.
- Per-entity AI descriptors with German synonyms and status values exist
  (`apps/api/src/*/*-ai-query-descriptor.ts`), plus generated field lists and German labels in `de.json`.
- A generated catalogue of 451 write operations exists
  (`apps/api/src/ai/operations/operation-catalogue.generated.ts`).
- Real identifiers: tours `T-{YY}-{counter}`, shipments `S-{YY}-{counter}`, orders `ORD-{year}-{NNNNNN}`.
- Real tour statuses: planned, dispatched, in_progress, completed, cancelled.
- Jev is already used there as `jev-latest` with a 12 s timeout; the platform default model is from OpenAI. Claude
  Haiku is not a platform path.
- Repository rule: no code for hypothetical consumers. The web app and the Leitstand app are two real consumers.
