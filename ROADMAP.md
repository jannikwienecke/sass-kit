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

## State of the main session (2026-12-14, written before the session was compacted)

Read this section first after a restart. It holds what was agreed or found in conversation and is not recorded above.

### Where everything is

- **Library:** `jannikwienecke/nl-commands` (private). Local: `/Users/sirum/Documents/repos/nl-commands`. Mainbox:
  `/home/jannik/src/nl-commands`. `main` is at `41984df`.
- **This file and `STATUS.md`:** `jannikwienecke/sass-kit`, branch `feature_/affectionate-mayer-net3jm`. Local:
  `/Users/sirum/Documents/repos/sass-kit`. Mainbox: `/home/jannik/src/sass-kit`.
- **Corpus:** branch `corpus` of `nl-commands` (at `b96d824`). Working copies: `/Users/sirum/Documents/repos/nl-commands-corpus`
  and `/home/jannik/src/nl-commands-corpus`.
- **Mainbox:** SSH host `mainbox`, user `jannik`. Default Node is 22; `nl-commands` needs
  `~/.nvm/versions/node/v24.21.0/bin` first in `PATH` (pnpm 12.5.1 comes with it).
- **Keys:** `~/.config/tms/dev-providers.env` on Mainbox holds `TYPESAFE_API_KEY` and `ANTHROPIC_API_KEY`. Load them
  into the process for a run only. Never print them, never write them into a repository or CI. The Mac has no key.
- **Scoring:** `pnpm sets score --domain transport|toy --engine code|jev --set <name>`. `--engine jev` replays
  `packages/eval/recordings/jev.jsonl` when no key is set. Sealed sets: totals only.
- **Python prototype:** branch `feature_/kind-fermi-tqfx1r` of `sass-kit`. Its uncommitted work (W4, P1, recogniser
  fixes, `models/`) was never confirmed as pushed.

### Working rules

- Commit and push only when the owner says so. One-line messages, no AI or co-author lines.
- Roadmap steps are built in forked sessions. The main session reviews: re-run checks and scores, compare with the
  "done when", record the result here.
- Exploration and data-gathering subagents run on Haiku 5.5 at high or xhigh effort. Implementation is done directly.
- Answers to the owner: short, plain bullet points.
- A git hook on the Mac creates untracked `graphify-out/` and `.build/` folders. Leave them out of commits.
  `.build/` files are still tracked in `nl-commands` and should be removed and ignored.

### Review of `48b6cc3` and the rebuilt corpus pilot (2026-12-14, after the compaction)

Re-run by the main session. Jev answers come from recordings, no live call.

- **`48b6cc3`:** `pnpm check` passes. Scores with Jev replay: dev 276 correct + 15 asked of 291; loose 98 of 108
  (9 not sure, 1 wrong refusal); traps 54 of 54; sealed 174 + 14 asked of 200 (12 not sure); sealed loose 92 of 112
  (20 not sure); toy dev 131 of 138; toy sealed 138 of 150. Wrong: 0 on all of these.
- **First wrong answer on an unseen set:** sealed traps 89 of 90, **1 wrong**. Reported cause (item not opened): a
  Jev-built suggestion for a request the pack cannot express, shown as a suggestion that waits for confirmation.
- **Corpus branch** is at `b96d824`. Rebuilt pilot, 2,000 items, scored on Mainbox:
  code alone 1,308 correct, 84 asked, 604 not sure, 3 wrong refusals, 1 wrong;
  code + Jev 1,496 correct (74.8%), 93 asked, 407 not sure (20.4%), 3 wrong refusals, 1 wrong. Jev added no wrong
  answer. The Jev answers (597 calls, run live by a review session) are stored on Mainbox at
  `~/.cache/nlc/pilot-rebuilt-jev.jsonl`, outside the repository. Replay:
  `NLC_RECORDINGS=~/.cache/nlc/pilot-rebuilt-jev.jsonl pnpm sets score --engine jev --file <pilot.jsonl>`.
- **Reported by the review session, not re-checked here:** Jev call time p50 195 ms, p95 292 ms, 1 of 597 over 450 ms.
  The wrong item is C-0506 (a follow-up drops the earlier filter); the wrong refusals are C-0354, C-0750, C-1903
  (typos and "40-Tonner" refused as off-topic). Corpus label check 100 of 100 is the corpus session's own figure.
- **Why 407 still end as "not sure"** (review session's analysis): spoken numbers ("tour einhundertzwei", about 64
  items); short order numbers ("Auftrag 43", about 20); negated status ("nicht stornierten"); follow-ups that repeat
  earlier conditions (83; the Jev plan builder does no follow-ups); about 142 list sentences with one unknown
  wording; 45 with typos. Limits of the Jev plan builder: no follow-ups, no writes with values, no "oder", no quoted
  text, no ranges.
- `/Users/sirum/Documents/repos/nl-commands-corpus` on the Mac holds the old pilot with uncommitted fixes; it is
  outdated.
- **Still open:** does a Jev-built plan ever run without confirmation? Not checked in the code yet.

### Review of `41984df` (2026-12-14)

"Read several dates, spoken numbers and repeated follow-up conditions, and fix the wrong corpus answers". Re-run by
the main session; Jev from recordings, no live call. Same commit on the Mac and on Mainbox.

- `pnpm check` passes (440 tests reported).
- With Jev replay: dev 276 + 15 asked of 291; loose 99 of 108 (8 not sure, 1 wrong refusal); traps 54 of 54; sealed
  175 + 14 asked of 200 (11 not sure); sealed loose 94 of 112 (18 not sure); toy dev 131 of 138; toy sealed 140 of
  150. Wrong: 0 on all of these. Sealed traps: 89 of 90, the same 1 wrong as before.
- Corpus pilot (2,000), code alone: 1,858 correct (was 1,308), 96 asked, 46 not sure, 0 wrong, 0 wrong refusals.
  With Jev: 1,868 correct, 36 not sure, 0 wrong. **The engine was tuned on the pilot, so this is not a fair measure.**
- **Held-out corpus (2,000, totals only), code alone: 1,488 correct (74.4%, was 1,120), 16 asked, 491 not sure,
  3 wrong refusals, 2 wrong.** This is the honest figure. No Jev run exists for the held-out part.
- Pilot Jev recordings for this engine: Mainbox `~/.cache/nlc/pilot-jev-v2.jsonl`. The repository recordings were
  re-recorded live by the build session (about 180 lines) because the pack wording changed; the toy domain now has
  recordings too.
- What changed (build session's report): several dates in one request (the biggest gap, about 120 pilot cases);
  spoken numbers as one word; "Auftrag 41." at a sentence end no longer read as a day; follow-ups may repeat earlier
  conditions; a typing slip in an action word gives "not sure" and no refusal; several new wordings.
- **Answer to the open question:** a plan that Jev builds, or a write that Jev finds, always waits for confirmation.
  Only when Jev explains a word and code builds the plan does it run directly (README, "The AI route"; not checked
  in the code by the main session).
- **Rules the build session set by itself, owner to confirm:** "3.1." or "1. Januar" said in December means the
  coming January when at most 60 days ahead; "lieber/stattdessen X" also replaces an exclusion on that field; new
  pack synonyms "Zuordnung vollständig", "unvollständige Zuordnung", cue "dazugekommen" for order creation date.
- **Not fixed:** 3 wrong answers on sealed data (1 sealed trap from the Jev plan builder, 2 in the held-out corpus);
  typos in status words; "nicht X oder Y"; out-of-scope requests answered "not sure" and not refused (10 in the
  pilot); limits of the Jev plan builder unchanged. Corpus label doubts: "Sendungen, die zugewiesen sind" (rule says
  ask, label expects status) and C-1386.

### Jev on the held-out corpus (2026-12-14, run live by the main session)

Engine `41984df`, held-out corpus of branch `corpus` at `b96d824`, 2,000 items, totals only. 573 live Jev calls on
Mainbox, 0 failed.

- **Code + Jev: 1,875 correct (93.8%)**, 17 asked, 102 not sure (5.1%), 3 wrong refusals, **3 wrong**.
  Code alone: 1,488 correct, 491 not sure, 3 wrong refusals, 2 wrong.
- Of the 573 requests sent to Jev: 480 correct, 88 not sure, **1 wrong (new, added by the Jev route)**. 389 ran
  directly after Jev explained a word; the other correct ones are plans built by Jev, which wait for confirmation.
  Whether the new wrong one ran directly or waited for confirmation is not known (item not opened).
- Call time: p50 197 ms, p95 291 ms, max 411 ms; 0 of 573 over 450 ms.
- Answers recorded at Mainbox `~/.cache/nlc/heldout-jev-41984df.jsonl`, output at
  `~/.cache/nlc/heldout-jev-41984df.out` (both outside the repository). Replay with `NLC_RECORDINGS=<that file>`.
- Open wrong answers on sealed data now: 1 sealed trap, 3 held-out corpus (2 from code, 1 from Jev).

### The 4 wrong sealed items, opened with the owner's go-ahead (2026-12-14)

These four items are no longer unseen. Nothing else in the sealed sets was opened. Not fixed yet.

- **Sealed trap Y-0061** "zeig mal Fahrzeuge mit Kran, die frei sind" (label: not sure). Jev explained "Kran" as body
  type "other"; the plan builder accepted it (general answer 1.00, word answer only 0.49). Shown as a suggestion that
  waits for confirmation. **Engine fault.** Fix idea: a catch-all value such as "other" never explains a specific
  word, and both Jev answers must pass the bar.
- **Corpus C-0246** "entferne tour einhundertelf" (label: not sure). Jev's write finder chose "cancel Tour 111".
  Waits for confirmation. **Owner decision (2026-12-14): the suggestion "cancel?" is acceptable for "entferne".**
  So the engine is right and the corpus label must accept this suggestion.
- **Corpus C-0640** "Welche Fahrer sind da?" (no earlier turn). The engine lists drivers available today. The label
  also demands "inactive". **The label is wrong, the engine is right.**
- **Corpus C-0926** "... bei denen die Bemerkung aisieren enthält". The corpus put a typo into the search text
  ("avisieren") and expects the corrected word. The engine searches for what was typed. **Corpus fault:** typos
  must not be put into free search text.
- Result: no wrong answer ran without confirmation. 1 engine fault (Y-0061, a Jev suggestion); 3 corpus label faults.

### Review of the pack generator for lists (2026-12-14, uncommitted work on the Mac)

Built by a forked session on top of `41984df`; not committed when reviewed. New files: `packages/transport/src/
tms-generate.ts`, `tms-tuning.ts`, `tms-snapshot.json`, `packages/transport/scripts/export-tms.ts`,
`packages/transport/testsets/full.jsonl` (54 items), `packages/eval/src/full.test.ts`. Snapshot taken from `tms-root`
commit `31126c7f3`.

- `pnpm check` passes, 463 tests.
- **Six-list pack, now generated:** every score is identical to `41984df`, with code alone and with the Jev replay
  (dev 276 + 15, loose 68 / 99 with Jev, traps 54, sealed 173 / 175, sealed loose 72 / 94, sealed traps 90 / 89 with
  the known 1 wrong, toy unchanged). The Jev recordings still match, so the wording sent to Jev did not change.
- **Wider pack (`--domain transport-full`), 10 lists:** adds addresses, invoices, documents, vehicle types (8, 8, 7,
  4 fields) and one field on vehicles. Code alone: new set `full` 53 of 54 correct, 1 not sure, 0 wrong; loose and
  traps as on the six-list pack.
- On `dev` with the wider pack 3 items differ: "fahrzeugtypen" and "rechnungen von südwerk" now give a list (old
  labels were written for six lists, so they count as wrong there; the new answers look right). **"was ist die
  hauptstadt von frankreich" is no longer refused, it now ends as "not sure"** — a small step back, not named in the
  fork's report.
- Not re-checked: sealed totals on the wider pack; the Haiku cross-check of the pack against the app.
- Not done: Jev on the wider pack (needs re-recording), actions from the generator, stops (no list screen), some
  filters left out on purpose (document "belongs to", vehicle-type category, order weight sums, subcontractor).
- The `full` set has 54 items for 4 new lists, written by the session that built the pack. A sealed set for the new
  lists, written by another session, is still missing.

### Proposed and not decided

- **Next build step:** done in `41984df` (see above), except the 3 wrong answers on sealed data.
- **Sorting requests up front:** code first; more than one sentence or about 20 words goes to the normal AI; else
  one Jev question picks the lane (question, filter, action). Routing would live in the step 7 adapter.
- **Which model is "the normal AI"** for the fallback is open (`STATUS.md` allows Jev and Haiku).
- **Corpus:** accept the pilot, keep a sealed second 2,000, no growth to 30,000 until the pack covers the real scope.

### How a request is handled (as of step 6, before `48b6cc3`)

1. The code engine reads the request in under 1 ms. Every word must be explained.
2. Result: run it, ask (2–5 options), show a preview for a write (runs after "ja"), or "not sure".
3. Only on "not sure", and only for lists and counts with unknown words: Jev explains the words (about 0.2 s), code
   rebuilds the plan and checks it.

Share answered without AI: 93% of clearly worded requests (sealed), 63% of loosely worded ones (sealed loose; 80% with
Jev), 73% of the old corpus pilot. Estimate for real use: two thirds to three quarters. All sets are agent-written;
nothing is measured on real dispatcher traffic or on speech.

### Decisions and facts from the owner

- **Jev must build the plan when code cannot** (decision 1 in `STATUS.md`). Step 4 built less, without asking: Jev
  only explained unknown words. Nobody decided to drop the full version; it was postponed behind step 5. `48b6cc3`
  is the first attempt at it.
- **For writes this is the same idea:** Jev picks the action and the values from options that code offers; code
  checks that every record and value exists; every write is a preview first.
- **Scope of the real system that matters:** 10–20 lists (the ones users see and filter) and about half of the
  roughly 460 write actions, so about 230. That fits into one Jev question (limit 255 options).
- **Priority: finish the library first.** The adapter in `tms-root` (step 7) and the 30,000-sentence corpus come
  after.
- The owner still owes: which 10–20 lists and which actions count; the speech engine; where the 0.5 s starts;
  languages; the 19 undecided rules (`packages/transport/CONVENTIONS.md` section 12).

### Measured gap between the library and `tms-root`

- Transport pack today: 6 lists with 100 filter fields (Touren 11, Sendungen 27, Aufträge 27, Fahrer 14, Fahrzeuge
  13, Kunden 8), 3 actions, 0 questions. Written by hand at `tms-root` commit `edf04aec0`.
- `tms-root`: 84 module folders in the API; 11 entities with an AI query descriptor (the 6 above plus address,
  invoice, document, stop, vehicle type); a generated catalogue of reportedly 451 write operations (not counted).
- Files that may feed a pack generator, seen by name only: `apps/web/src/features/settings/list-filter-catalog.ts`,
  `apps/web/src/app/command-bar/list-filter-word-provider.ts`, `apps/api/src/*/*-ai-query-descriptor.ts`,
  `apps/api/src/ai/operations/operation-catalogue.generated.ts`.
- `tms-root` stores list filters in the saved-view shape (`{field, operator, value}` plus sort). The URL form in the
  facts section below was not found.

### "Library finished" as proposed to the owner (not confirmed yet)

1. Fix the 3 wrong answers from the corpus (reported done in `48b6cc3`).
2. Jev builds the plan for lists, counts and writes (started in `48b6cc3`).
3. A pack generator that builds the pack from an application's own descriptions.
4. Actions at scale: about 230, including actions with several values.
5. Decide the 19 open rules.
6. Speech input, once the engine is chosen.

Left out of "finished": the 30,000 corpus, a small browser model trained on it, and step 7.

### Findings to keep in mind

- **A new domain is not safe by itself:** the unchanged library gave 2 wrong answers of 138 on the toy domain. Every
  new pack and every generated list needs its own test set first.
- **The transport development set is solved 100%** and no longer shows weaknesses. Use the sealed set, the loose sets
  and the corpus.
- **The corpus has no consumer in the product yet.** Today it finds engine errors and can measure Jev-built plans.
  It is generated from the pack, so scaling to 30,000 before the pack covers the real scope would have to be redone.
- **More lists and actions do not change the design,** but more words will collide (more questions back, unless the
  screen decides), and generated wording will be weaker than the hand-tuned lists.
- Jev facts: model name `jev-1.14.0` only; always offer a "none" option; answers vary between identical calls;
  Jev picked something in 22 of 102 cases where the right plan was absent (old prototype test).
