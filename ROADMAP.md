# ROADMAP — natural-language command library

> **The roadmap moved to `tms-root` (`docs/plans/nl-commands-roadmap.md`) on 2026-12-15, together with the library
> (`packages/nl-commands`).** This file is kept as the log of how it got there and is not updated any more.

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

### Restart here (written 2026-12-14 evening, before the second compaction)

**First job after the restart: step 1 below, done by the main session itself** (owner's word: "after compacting, you
can do the step one").

**Next steps agreed with the owner (2026-12-14):**
1. **Fix the 18 wrong answers of the code engine on the corpus** (pilot 12, held-out 6; held-out totals only, never
   opened). Pilot causes: invoice number prefix cut ("INV-2026…" → "2026…": C-0027, C-0552, C-0674, C-1040, C-1621);
   "für … ausgestellt" adds an unasked status (C-1087, C-1883); count follow-up "Wie viele Fahrzeuge sind es?" loses
   the earlier filter (C-0159, C-1434); "nicht zugewiesen" on shipments (C-1036, C-1194, C-1363). Also: write into
   `CONVENTIONS.md` KB = 1,000 bytes, "entferne Tour" suggests cancel, "nicht zugewiesen" on shipments asks back like
   "zugewiesen"; restore refusal of off-topic requests on the wider pack ("hauptstadt von frankreich", "gedicht über
   den winter" now end as "not sure"); inflect verbs on "-ern/-eln" ("ändere"). Done when: pilot 0 wrong, held-out
   0 wrong (totals), every other set unchanged or better, 0 wrong everywhere with code and Jev replay.
   How: score with `--domain transport-full --file <corpus>/pilot.jsonl`; the corpus files are on branch `corpus`
   (`eb60e47`), on Mainbox in `~/src/nl-commands-corpus/packages/transport/corpus/`, copies on the Mac in
   `/private/tmp/claude-502/s/633672395040/scratchpad/corpus/` (scratch, may vanish; re-copy with scp). Work in
   `/Users/sirum/Documents/repos/nl-commands` (main). The owner allows fixes without asking; commit only on his word.
2. **Corpus batch 2 for the commands** by the external corpus agent (prompt given to the owner on 2026-12-14; files
   `pilot-actions.jsonl` / `heldout-actions.jsonl`, 1,000 each, sets `corpus-actions` / `sealed-corpus-actions`).
   Runs at the same time as step 1, on branch `corpus`, so it does not touch main's working tree. Review it when the
   owner pastes its report. **Steps 1 and 2 are done** (see "Step 1" and "Step 2" below); branch `corpus` still
   has to be merged into main.
3. **Live Jev run on both new sealed halves** (corpus held-out and actions held-out), by the main session on Mainbox.
4. **Close the coverage gap** from pilot failures only (held-out code 67% today).
5. **`tms-root` work, separate track, owner has not said who does it:** German verbs and field labels as annotations
   next to each operation (brings the 19 shadow operations alive, replaces the tuning file); unblock the 14
   preview-bound operations (dispatch, change Tour date …); a general prefilled form for any operation (today 5
   driver forms only); pack generator inside the app's build.
6. Later: records inside a record (absences, inspections: the other 10 shadow operations); speech (engine not
   chosen); step 7 (command bar first, then chat and lists; retire the app's interpreter part by part).

### Where everything is

- **Library:** `jannikwienecke/nl-commands` (private). Local: `/Users/sirum/Documents/repos/nl-commands`. Mainbox:
  `/home/jannik/src/nl-commands`. `main` is at `4bedfd7` on GitHub, the Mac and Mainbox (CI was running when this was
  written; check `gh run list -L 2`). The agent worktree `.claude/worktrees/agent-a0266f0536c87f2df` (branch
  `worktree-agent-a0266f0536c87f2df`, same commit) can be removed.
- **This file and `STATUS.md`:** `jannikwienecke/sass-kit`, branch `feature_/affectionate-mayer-net3jm`. Local:
  `/Users/sirum/Documents/repos/sass-kit`. Mainbox: `/home/jannik/src/sass-kit`.
- **Corpus:** branch `corpus` of `nl-commands` at `eb60e47` (list corpus for the wider pack, pilot + held-out 2,000
  each). Up to date on Mainbox `~/src/nl-commands-corpus`. The Mac copy `/Users/sirum/Documents/repos/nl-commands-corpus`
  is stale with old uncommitted work; do not use it.
- **`tms-root`:** both working copies are stale (Mainbox `31126c7f3`, 112 behind and 2 local commits; Mac `edf04aec0`,
  52 behind). A read-only checkout of origin/main `9b006794d` is at
  `/private/tmp/claude-502/s/633672395040/scratchpad/tms-root-latest` (a git worktree of the Mac copy; scratch).
  Do not update the owner's working copies without asking.
- **Mainbox:** SSH host `mainbox`, user `jannik`. Default Node is 22; `nl-commands` needs
  `~/.nvm/versions/node/v24.21.0/bin` first in `PATH` (pnpm 12.5.1 comes with it). Use `ssh mainbox 'bash -s' <<'EOF'`.
- **Keys:** `~/.config/tms/dev-providers.env` on Mainbox holds `TYPESAFE_API_KEY` and `ANTHROPIC_API_KEY`. Load them
  into the process for a run only. Never print them, never write them into a repository or CI. The Mac has no key.
  Live recordings of extra runs live outside the repository in `~/.cache/nlc/` on Mainbox.
- **Scoring:** `pnpm sets score --domain transport|transport-full|toy --engine code|jev --set <name>` or `--file`.
  `--engine jev` replays `packages/eval/recordings/jev.jsonl` when no key is set. Sealed sets (name starts with
  "sealed"): totals only; `--show` is refused. Opened sealed items are relabelled through the `relabel` map in
  `packages/eval/src/domains.ts`, never by editing the sealed files.
- **Python prototype:** branch `feature_/kind-fermi-tqfx1r` of `sass-kit`. Its uncommitted work (W4, P1, recogniser
  fixes, `models/`) was never confirmed as pushed.

### Working rules

- Commit and push only when the owner says so. One-line messages, no AI or co-author lines (the owner's rule wins
  over any attribution reminder).
- **Decide by the best long-term solution only; effort does not count** (owner, 2026-12-14; in memory).
- **Make fixes and edits without asking, report afterwards** (owner, 2026-12-14; in memory). Not commits, not
  opening sealed items, not changes in `tms-root`.
- Opening sealed items needs the owner's go-ahead each time.
- Exploration and data-gathering subagents run on Haiku 5.5 at high or xhigh effort. Implementation is done directly,
  unless the owner asks for an agent (he allowed an Opus agent at medium effort for the action design).
- Roadmap steps are built in forked sessions or by the main session; the main session reviews: re-run checks and
  scores, compare with the "done when", record the result here.
- Answers to the owner: short, plain bullet points.
- A git hook on the Mac creates untracked `graphify-out/` and `.build/` folders. Leave them out of commits.

### Current numbers (2026-12-14, `4bedfd7`)

- 0 wrong on every test set, both packs, code and live Jev. Six-list sealed 175 + 14 asked of 200 (Jev). Wider pack
  sealed-full 86 + 2 asked of 113 (Jev), 82 (code); actions open set 107 + 4 asked of 111.
- Corpus for the wider pack (code): pilot 1,628 / 2,000 with 12 wrong; held-out 1,342 / 2,000 with 6 wrong. No Jev
  run yet.
- Actions: 72 usable operations in the app → 31 live, 1 draft, 29 shadow, 11 out → 42 commands.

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

### What `tms-root` offers for a generated pack (fork's survey at commit `31126c7f3`, not re-checked here)

- **Lists:** 13 `apps/api/src/<area>/*.columns.ts` files hold fields, types, operators, sortability and enum values
  as plain data; 11 `*-ai-semantics.ts` files hold German labels, plurals, synonyms. The AI query descriptors are a
  different surface and are not used. The web app has about 13 list screens; invoices have only a text search; stops
  have no list screen.
- **Actions:** `apps/api/src/ai/operations/operation-catalogue.generated.ts` has 448 write operations with typed
  fields. Only 84 are marked usable; 364 are out (233 hidden, 50 with a reference that cannot be found, and others).
  131 have no summary text; summaries mix German and English. The web app's own action registry has roughly 91
  action ids on 8 record types.
- **Action target: about 90–100, not 230. Confirmed by the owner on 2026-12-14.** (Usable today: 72, see below.) This replaces the earlier
  "about 230" in this file.
- Blocked in the catalogue today: dispatching a Tour and assigning a vehicle to a Tour (need a preview binding).
  Driver or vehicle changes go through one plan-edit operation. Cancel and revert need the Tour's version number.
- **`tms-root` already has its own sentence-to-action pipeline** (`apps/api/src/ai/operations/proposal/`), not
  evaluated. Decision needed before step 7: replace it or feed it.
- Cross-check suggestions for the owner: invoices "überfällig", documents by vehicle or order, Tours by
  subcontractor, orders by weight; extra words "Storno", "POD", "Inland".

### Owner decisions on the open rules (2026-12-14)

The owner accepted every recommendation of the main session. Not yet written into `CONVENTIONS.md`.

1. "Touren nicht von Yilmaz oder Nowak": exclude both.
2. "auch übermorgen" after a single day: show both days.
3. "auch X" on a field with no filter yet: a normal new filter.
4. "wie viele sind das?" after a plan with a limit: count all matches, not only the limited ones.
5. "die offenen Sendungen" while a Tour is open: only the shipments of this Tour.
6. "öffne Kunde Südwerk", then "die Aufträge": only this customer's orders.
7. "sortiert nach Priorität": highest priority first.
8. "nächsten Montag" said on a Monday: the Monday in 7 days.
9. A bare name without an entity word ("öffne Krüger"): open if exactly one record matches, else ask.
10. Partial names ("Mercedes", "Frankfurt"): run if exactly one match, else ask.
11. "Touren ohne Fahrer oder ohne Fahrzeug": read as "assignment incomplete".
12. Extra entity words of the app (Route, Umlauf, Ware, Job, Personal, Firma): accept those that mean exactly one
    list; the others ask.
13. Words for model values that have none yet: decide after the real pack is in.

Also confirmed, as set by the build session of `41984df`: "3.1." or "1. Januar" said in December means the coming
January when at most 60 days ahead; "lieber/stattdessen X" also replaces an exclusion on that field; the synonyms
"Zuordnung vollständig", "unvollständige Zuordnung" and the cue "dazugekommen".

Further: speech input is postponed (engine not chosen). "Rebuild the corpus" means a new pilot of 2,000 plus a
sealed held-out 2,000 for the new pack. A fork (ai-nl-fork-7) is doing: commit of the pack generator, the "Kran"
fix, the corpus label fixes, actions from the generator, Jev on the wider pack, a sealed set for the new parts.

### `tms-root` at its newest commit: action catalogue and the app's own pipeline (2026-12-14)

Read by two Haiku agents at `tms-root` origin/main `9b006794d` (12 Dec); counts and the dispatch facts re-checked by
the main session. **Both working copies are stale:** Mainbox is at `31126c7f3` (9 Dec, 112 behind, 2 local commits),
the Mac at `edf04aec0` (11 Dec, 52 behind). List inputs did not change since `31126c7f3`, so the list snapshot is
valid. This section corrects the survey above where they differ.

**Action catalogue**
- 449 write operations, **72 usable** (not 84), 377 out: hidden 259, unfindable reference 39, read-like 30,
  unresolved precondition 17, needs preview binding 14, nested input 12, upload 3, untyped field 3.
- "Usable" is computed by `apps/api/src/ai/operations/catalogue-builder.ts`; hidden areas are hand-kept in
  `catalogue-exposure.ts`. The 72: Tour 8, shipment 3, order 15, driver 14, vehicle 10, customer 7, invoice 1,
  document 4, address 3, other 7. All 72 have a German summary.
- **What "blocked" means:** the write needs a value that only a preview can supply (for example the user's
  decisions on planning warnings), and no preview is linked to it, so the AI card cannot build the request. Only
  two writes have a linked preview today (plan edit, Tour composition).
- Everyday actions: assign or change driver and vehicle **works** (through the plan-edit operation); add or remove
  a shipment on a Tour works; cancel a Tour and take a dispatched Tour back to planned work; order confirm,
  complete, cancel work. **Out:** dispatch a Tour, change a Tour's date, create an order, create a shipment, create
  an invoice, upload a document. Not found as a write at all: undo of a cancel, mark a shipment delivered.
- To unblock dispatch in `tms-root`: a preview route for dispatch, linked with `@AiPreviewFor`, plus an
  `@AiPreconditions` entry for the Tour version (cancel and revert have one, dispatch does not).

**The app's own sentence-to-action code**
- Two separate paths. Chat side panel: `apps/api/src/ai/operations/proposal/` (30 files, about 6,400 lines).
  Command bar: `apps/api/src/ai/intent/`, which can execute only 2 kinds of action (feedback case, comment).
- Chat path: Jev decides the kind of request, code finds the named records, Jev picks the action from at most 20
  candidates ranked by code, a normal AI model fills values, code checks ids and values, a card is shown; the write
  happens in the browser after confirmation; undo per step. A "fast lane" added on 10 Dec skips the normal model
  when Jev and code are sure (0.3–0.5 s by the app's notes, not measured here); doubt falls back to the model loop.
- Normal model: `openai/gpt-6-luna` by default (`AI_MODEL_FAST`). Jev budgets: 600 ms for the first decision,
  2,500 ms for the pick; a pick is accepted at confidence 0.6.
- Their measured accuracy predates the fast lane (about 97–99% right operation on their own cases, p95 near 3 s).
  No sealed sets. No figure for the fast lane.
- Other language routes: list filter from text (`/ai/assistant/read-filter`, Jev), AI SQL for questions.

**Owner rule (2026-12-14): decide by the best long-term solution only; effort does not count.**

**Recommendation of the main session under that rule (not decided):**
- One system that understands language, not three. The library becomes the only interpreter for command bar, chat
  and lists; the app's own interpreting code (first Jev decision, candidate ranking, pick, fast lane, list filter
  from text, the command-bar intent service) is retired step by step, each part only after the library beats it on
  the same sealed tests.
- One system that executes. The app's record search, checks, card, preview, preconditions and undo stay and become
  the only write path; the library never writes.
- The app's catalogue is the single source of truth. Every blocked action is fixed in the app (previews for the 14
  preview-bound writes, flat inputs or prefilled forms for create order, shipment, invoice), not worked around.
- The pack is generated inside `tms-root`'s build from the catalogue and list columns, so it cannot go stale.
- Long text and open questions go to the normal AI; the library hands over, with one rule for when.

### Review of `ca03b09` to `8fe98e8`: generated lists, the "Kran" fix, generated actions (2026-12-14)

Re-run by the main session on Mainbox; Jev from recordings. Commits: `ca03b09` (pack generator, lists), `d99b864`
(a built plan may not give an unknown word a meaning its own word judgement did not give), `9f6fb5e` (write commands
generated from the app's operation catalogue, open test set), `a582cce`, `8fe98e8` (labelling rules for commands with
values, AI route results on the wider pack).

- `pnpm check` passes, 470 tests.
- **Six-list pack with Jev: sealed traps now 90 of 90, so 0 wrong on every set.** Dev 276 + 15 asked, loose 99,
  traps 54, sealed 175 + 14 asked, sealed loose 94, toy 131 and 140. Unchanged except the fixed trap.
- **Wider pack (10 lists, generated actions):** new lists 53 of 54, 0 wrong; **actions 57 of 57, 0 wrong**, with code
  alone and with Jev; loose 97 of 108 with Jev; traps 54 of 54.
- On `dev` with the wider pack, 3 count as wrong only because their labels were written for six lists and 3 actions
  ("fahrzeugtypen", "rechnungen von südwerk", "weise tour 106 anna müller zu" — the new answers are right).
  **Two off-topic requests ("hauptstadt von frankreich", "gedicht über den winter") are no longer refused; they end
  as "not sure".** Worth fixing: an off-topic request should be refused.
- Reported by the fork, not re-checked: 39 commands built from 29 of the 72 usable operations, the other 43 left
  out with a written reason each; `TMS_ACTION_BINDINGS` maps each command to operation id, path and fields;
  "dispatch" stays in the pack but is marked not usable. Sealed sets scored on the wider pack show 1 wrong each on
  sealed and sealed loose (items not opened, probably six-list labels). A separate writer is writing a sealed set
  for the wider pack (`sealed-full.jsonl`).
- The open action set (57 items) was written by the session that built the actions. The sealed set is the real test.

### Review of `dbae993`: sealed set for the wider pack (2026-12-14)

Re-run by the main session on Mainbox, Jev from recordings. `pnpm check` passes, 472 tests.

- `sealed-full.jsonl`: 113 items (new lists 44, write commands 59, traps 18 by the fork's report), written by a
  separate agent that never ran the engine. No document commands, because the test data has no documents.
- **Code alone: 82 correct (72.6%), 2 asked, 29 not sure, 0 wrong.**
- **With Jev: 85 correct (75.2%), 2 asked, 25 not sure, 1 wrong** (38 requests went to Jev; item not opened).
- Reading: the open sets written by the builder (new lists 53 of 54, actions 57 of 57) were too easy. On unseen
  requests a quarter of the new lists and commands still end as "not sure", and Jev adds one wrong answer.
- Unopened wrong answers on the wider pack: sealed 1, sealed loose 1 (both probably six-list labels), sealed-full 1.
- **Actions: 39 commands from 29 of the 72 usable operations. The 90–100 target cannot be reached with today's
  catalogue;** it needs the blocked actions fixed in `tms-root`.

### The 3 wrong sealed items on the wider pack, opened with the owner's go-ahead (2026-12-14)

Engine `dbae993`, wider pack (`--domain transport-full`), Jev from recordings. These three items are no longer
unseen. Not fixed yet.

- **Sealed S-0184** "weise Becker der Tour 106 zu" (label: not sure). The engine suggests "change driver of Tour 106
  to Thomas Becker", waiting for confirmation. Becker is the only record with that name. **Label fault:** written
  for the six-list pack, which had no driver command. Right on the wider pack.
- **Sealed loose L-0184** "Zu den Fahrzeugtypen, bitte." (label: navigate to the page). The engine opens the vehicle
  type list. `CONVENTIONS.md` already makes "view with no filters" and "navigate" acceptable for each other, but
  lists vehicle types as a page only, which was true for six lists. **Label and rule fault:** on the wider pack
  vehicle types, addresses and documents are lists, so the rule must be updated and both answers accepted.
- **Sealed-full SF-0040** "dokumente größer als 5 mb" (label: not sure). Jev route built "documents with size
  **equal to** 5,000,000 bytes", waiting for confirmation. **Engine fault:** "größer" was taken as the field word
  "Größe", and Jev's answer that "als" means nothing ("other", confidence 1.00) let the comparison disappear.
  Fix ideas: read "größer als / kleiner als / über / unter" as comparisons; "größer" is not the field word "Größe";
  a plan built from Jev's answers must never drop a word that can carry a comparison or a negation.
- Result: no wrong answer ran without confirmation. 1 engine fault (SF-0040, Jev route); 2 label faults from the
  six-list time. With the labels fixed, the wider pack has 1 wrong answer left on all sealed sets.

### Fix for comparisons before a number (2026-12-14, `nl-commands` `ae10a5b`)

Done by a fork of the main session on top of `dbae993`. Not committed.

- **Found while fixing SF-0040: a worse case than the opened item.** "fahrzeuge oberhalb 10 tonnen": Jev called
  "oberhalb" meaningless, and code then ran "exactly 10 t" **directly, without confirmation**. Any unknown word right
  before a number could do this.
- Changes: `packages/engine/src/german.ts` reads "größer / höher / schwerer / länger als" as "more than" and
  "kleiner / niedriger / leichter / kürzer als" as "less than" (the lists offer only "at least / at most", so these
  end as "not sure", as `CONVENTIONS.md` demands). `packages/engine/src/index.ts`: an unknown word right before a
  number is never handed to Jev. `packages/builder/src/compose.ts`: the plan builder never builds a measure when an
  unknown word stands right before it. New test in `packages/builder/src/builder.test.ts`. 8 new Jev answers
  recorded live on Mainbox (`packages/eval/recordings/jev.jsonl`).
- `pnpm check` passes, 473 tests. Every six-list score is unchanged, 0 wrong. Wider pack: **sealed-full 86 correct,
  0 wrong** (was 85 and 1 wrong); full 53 of 54, actions 57 of 57.
- **The two outdated labels are handled per pack, not in the sealed files.** `packages/eval/src/domains.ts` has a
  new `relabel` map for the wider pack (S-0184 "Becker as driver of Tour 106", L-0184 "the vehicle-type list is as
  good as the page"); the six-list pack keeps the original labels. The three six-list sealed sets are now also
  registered on the wider pack. `pnpm check` passes, 479 tests.
- **Wider pack, sealed sets, totals: 0 wrong everywhere.** With Jev: sealed 174 + 14 asked, sealed loose 94, sealed
  traps 90 of 90, sealed-full 86 + 2 asked. Code alone: 172, 71, 90, 82; 0 wrong.
- Owner rule (2026-12-14): fixes and edits are made without asking; commits still only when the owner says so.
- The "not sure" gap on new lists and actions (29 of 113 on sealed-full by code) was not worked on: the open sets
  are solved, and the sealed set may not be tuned on. It needs the corpus rebuilt for the wider pack first.

### Review of `ae10a5b` by the main session (2026-12-14)

Re-run on Mainbox, Jev from recordings. `pnpm check` passes, 479 tests; CI green.

- **0 wrong on every sealed set, on both packs, with code alone and with Jev.** Six-list pack unchanged (sealed 175 +
  14 asked, sealed loose 94, sealed traps 90). Wider pack with Jev: sealed 174 + 14, sealed loose 94, sealed traps
  90, sealed-full 86 + 2 asked of 113 (code alone 82). Open sets: new lists 53 of 54, actions 57 of 57.
- The relabelling of S-0184 and L-0184 is done by a map in `packages/eval/src/domains.ts`, not in the sealed files;
  the six-list pack keeps the original labels.
- **Known, not opened:** the fork's discarded comparison test showed two more sealed items that read differently on
  the two packs (ids seen, contents not). Both score correct on each pack today.
- **Remaining gap:** a quarter of new-list and command requests in sealed-full end as "not sure" (29 by code, 25 with
  Jev). The open sets are solved and the sealed set may not be tuned on, so the next lever is the corpus rebuilt for
  the wider pack.

### Corpus rebuilt for the wider pack (2026-12-14, branch `corpus` at `eb60e47`)

Built by an external agent in `~/src/nl-commands-corpus` on Mainbox (branch `corpus`, merged with `ae10a5b` as local
commit `d233aad`; committed and pushed as `eb60e47` on the owner's word). The Mac copy of that branch is stale and
holds old uncommitted work.
Re-run by the main session: both files 2,000 items, 0 validation problems; code-engine scores below match the report.

- Pilot 2,000 and sealed held-out 2,000 for `transport-full`. New lists are about 31% of list requests; 66% have 2–3
  filters; follow-ups with 1–3 earlier turns; held-out has 11 new pattern types (29% of its items). Blind label
  check 98 of 100 on each file (agent's figure). Registered as sets `corpus` and `sealed-corpus`.
- **Code alone: pilot 1,628 correct (81%), 307 not sure, 12 wrong; held-out 1,342 correct (67%), 594 not sure,
  6 wrong.** First wrong answers from code on an unseen set since `41984df`, all on the new lists or follow-ups.
- Pilot wrong causes (agent's analysis): invoice number prefix cut ("INV-2026…" read as "2026…", 5); "für …
  ausgestellt" adds an unasked status (2); count follow-up loses the earlier filter (2); "nicht zugewiesen" on
  shipments (3).
- **Gap in the brief:** actions are only the 3 old Tour commands (dispatch 21, cancel 16, revert 14 in the pilot),
  although 39 generated commands now exist and dispatch is not usable in the app. A second batch with the 39
  commands is needed.
- Rule gaps to write into `CONVENTIONS.md`: KB = 1,000 bytes; "entferne Tour" suggests cancel (owner decision);
  "nicht zugewiesen" on shipments asks, like "zugewiesen"; "lies mir die nachrichten vor" (off-topic or not sure);
  113 of 385 field/operator pairs still have no wording.
- No Jev run on this corpus yet.

### Action design: every usable operation gets a computed status (2026-12-14)

Owner question: why only 39 commands from 72 usable operations? The left-out 43 were decided by hand. Proposal of the
main session, reviewed by an independent Opus agent, which agreed with the direction and made it stricter:

- **No hand-kept in/out list.** Every usable operation gets a computed status: `live` (preview, runs after "ja"),
  `draft` (the app opens its form, prefilled with what was said), `shadow` (recognised, answer "not sure"), `out`
  (computed reason). **A new operation from the app starts as `shadow`** and goes live only with test coverage.
- **New result type "draft"**: operation, values read, missing fields. The app decides card or form. The app today
  has prefill only for 5 driver forms and a workflow block nobody uses; a general form per operation is app work.
- **Completeness:** "all required fields given" is not enough (38 of 72 operations have no required field a
  sentence must fill). Preview only when every word is used, the record is known and the change is determined.
- **Wording never from operation summaries** (they would make list requests read as writes). Meaning clashes
  (driver status "sick" vs a sick absence) ask back. A reason is still never taken from the request (§8a).
- **Values:** code plus Jev closed choices for records, choices, days, spans, numbers; long forms open as drafts.
  No model ever picks the operation.
- **Long-term home of hand-kept words:** annotations in `tms-root` next to each operation; the tuning file is a bridge.
- Facts from the review: all 72 usable summaries are German; the catalogue has no structured German field labels;
  64 of the 72 cannot be undone.
- Owner said: if the reviewer agrees, an Opus agent at medium effort implements it. Built on 2026-12-14 in worktree
  `nl-commands/.claude/worktrees/agent-a0266f0536c87f2df` (branch `worktree-agent-a0266f0536c87f2df`, base
  `ae10a5b`); pushed to `main` as `4bedfd7` on the owner's word. Review below.

### Review of the status-based action generator (2026-12-14, `nl-commands` `4bedfd7`)

Re-run by the main session: code scores on the Mac, Jev **live** on Mainbox from a copy of the worktree (171 new
calls, 0 failed, every call under 450 ms; the new answers are copied into the worktree's `jev.jsonl`, no key in it).

- `pnpm check` passes, 598 tests. All 72 usable operations have a computed status: **31 live, 1 draft (new driver),
  29 shadow** (19 "no German wording", 10 "records inside a driver or vehicle"), **11 out**. They give 41 commands
  (42 with dispatch). The hand-kept omit list is gone.
- **0 wrong on every set, both packs, code and live Jev.** Six-list pack and toy unchanged. Wider pack: dev 274 + 15
  asked (the 3 old six-list labels are relabelled); actions 107 + 4 asked of 111 (open set, doubled by the agent);
  sealed-full code 79 + 2 asked + 1 extra step + **3 drafted**, Jev 83 + 2 + 1 + 3 drafted (was 82 / 86).
  Loose with Jev 95 (was 97). Corpus pilot and held-out read exactly as before (1,628 / 1,342, same 12 / 6 wrong).
- Engine time with all commands: p99 about 4 ms.
- **The 4 "drafted" sealed items, opened with the owner's go-ahead: all 4 drafts are right.** SF-0054 "tausch den
  lkw bei tour 104" (change vehicle, vehicle missing), SF-0060 "melde eine störung bei tour 101" (report disruption,
  cause missing), SF-0085 "schick petrov eine nachricht" (message, text missing), toy TS-0116 "neue Aufgabe am 17.12."
  (title missing). The labels predate drafts; relabelled as drafts in the `relabel` map of `domains.ts`. These 4 are
  no longer unseen. After that: sealed-full code 82 + 2 asked, Jev 86 + 2; toy sealed 138 / 140; 0 wrong.
- Known limits from the agent: verbs on "-ern/-eln" ("ändere") are not inflected; "lege einen neuen fahrer an" stays
  "not sure"; 19 operations need German wording, which should come from `tms-root` annotations.

### Step 1: the wrong corpus answers fixed (2026-12-14, main session, uncommitted on `nl-commands` main) — done

Done by the main session after the second compaction. Code scores on the Mac, Jev **live** on Mainbox from a copy of
the working tree (all sets plus the pilot; 0 failed, no call over 450 ms). 354 new Jev answers are in
`packages/eval/recordings/jev.jsonl` (1,369 lines, checked: no key in it). Not committed yet.

- **Causes fixed in the engine (computed rules, no word lists per item):**
  - A text as typed starts at the field word furthest from the verb whose text has no space. "INV" is a word
    `tms-root` gives the invoice number, so "Rechnungsnummer mit INV-2026 beginnt" used to cut the prefix.
  - A word for the record's own date (`defaultDateField`: "ausgestellt" for invoices) right after "für/an" and a
    record says for whom it was made, not its status. Without a date, "die ausgestellt wurden" is "not sure"
    (a paid invoice was issued too). Later events keep their status ("an Südwerk zugestellt" → delivered).
  - "sind es / sind das / ist das" point at the list just shown, even with the entity word ("Wie viele Fahrzeuge
    sind es?"). The count of a limited list is the count of what it was cut from (this changes one old dev test:
    "wie viele sind das" after "die ersten 5 Aufträge" now counts all orders; with a new condition still "not sure").
  - "nicht zugewiesen" is now a word for `assignmentState unassigned` too, so shipments ask back like "zugewiesen".
  - Off topic: a value word alone ("Frankreich", a customer's country) no longer makes a request one for the app;
    an exact entity word does, whatever its length ("LKW"). "hauptstadt von frankreich" is refused again on both packs.
  - One shared function for command forms of a verb: "-ern/-eln" now give "ändere", "änder", "ändre", "wechsle",
    "wechsel". "entfernen" is a wording of `transport.cancel` (a Tour is never deleted).
- `CONVENTIONS.md` has the new rules: invoices and documents table (INV prefix, "ausgestellt", KB = 1,000 bytes),
  "nicht zugewiesene Sendungen" asks back, count follow-ups, "entferne Tour" = cancel, "-ern/-eln" verbs, off topic.
- `pnpm check` passes, 626 tests (24 new in `packages/engine/src/wording.test.ts`). Engine p99 about 8 ms on the pilot.
- **Corpus, code:** pilot 1,647 correct + 54 asked, **0 wrong** (was 1,628 / 12 wrong); held-out 1,356 + 57 asked,
  **2 wrong** (was 1,342 / 6; totals only, never opened). **Pilot with live Jev: 1,690 + 65 asked, 0 wrong.**
- **Every other set: 0 wrong, code and Jev, same or better**, except sealed-full: 3 items whose label is "not sure"
  now open a draft (code 79 + 3 drafted, Jev 83 + 3 drafted, were 82 / 86). Nothing runs for them; they are most
  likely "ändere …" commands without a value, written before drafts and "-ern" verbs existed, like the 4 opened
  before. Wider pack dev 275 (was 274); loose with Jev 97 (was 95); six-list sealed-loose Jev 95 (was 94).
- **Then opened with the owner's go-ahead (no longer unseen):** the 2 wrong held-out items and the 3 sealed-full
  drafts.
  - C-0289 "rechnungen mit fälligkeit, die ab dem 17.12. ausgestellt wurden": engine fault. "Fälligkeit" after "mit"
    only asks for a due date, but was counted as the date's word, so "ausgestellt" became a status. Fixed: a date
    field word after "mit/ohne/kein" is no date word, and with "wurde/wurden" and a date the word is the date's.
  - C-0370 "storniere auftrag fünfundvierzig": label out of date. The corpus was written when only the three Tour
    commands existed; `order.cancel` is a live command of the wider pack. Relabelled as that plan (a write, shown
    and confirmed). Relabels can now name the file (`heldout.jsonl#C-0370`), because pilot and held-out reuse ids.
  - SF-0052 "wechsel mal den fahrer bei tour 107", SF-0073 "ändere die priorität von auftrag 46", SF-0090 "ändere
    den status von PM-X 450": all 3 drafts are right; relabelled as drafts.
- **After that, step 1 is done:** pilot code 1,659 + 54 asked, **0 wrong**; held-out code 1,368 + 57 asked,
  **0 wrong**; sealed-full code 82, Jev 86 (as before); full set 54 of 54. 0 wrong on every set, code and Jev
  replay; `pnpm check` 627 tests. The pilot was last run with live Jev before this last fix (1,690, 0 wrong).

### Step 2: the action corpus, reviewed by the main session (2026-12-14) — done

- **Built by the external corpus agent** on branch `corpus` (`4b1c398`, on top of `4bedfd7`): `pilot-actions.jsonl`
  (seed `20261216`) and `heldout-actions.jsonl` (seed `20261217`), 1,000 items each, sets `corpus-actions` and
  `sealed-corpus-actions` in `domains.ts`. Outside `packages/transport/corpus/` it only registers the sets (also
  `corpus` / `sealed-corpus` for the list corpus). Merges into main without conflicts; **not merged yet**.
- Mix per file: 560 plans, 140 drafts, 70 ask-backs, 220 "not sure" (80 shadow operations, 150 traps …), 10 off topic.
  0 overlap with every test set and the list corpus. Both files validate. Blind label check: pilot 100/100, held-out
  99/100 (HA-0096 "Erfasse für B-TM 1201 eine HU": generated "not sure", reader a vehicle absence draft; a rule gap,
  section 8a does not say how to recognise an inspection request).
- **Re-scored by the main session.** On `4bedfd7` (the agent's base): as reported, 0 wrong. On main `6fcff26`
  (step 1): pilot 0 wrong, **held-out 1 wrong** — step 1's "-ern" verbs made "ändere" a wording of the status
  command.
- **Opened with the owner's go-ahead:** HA-0597 "ändere den urlaub von fahrer maier" (gold "not sure": changing an
  absence is a shadow operation) gave "set Maier's status to vacation". Engine fixed: a value word right after a
  definite article with no preposition before it is the object, a thing that exists ("den Urlaub"), not the value
  to set; "einen Urlaub eintragen" and "in die Reparatur schicken" still give one. Label was right; no relabel.
- **After the fix (code engine, uncommitted on `nl-commands` main):** actions pilot 686 + 60 asked of 1,000,
  0 wrong; actions held-out 505 + 25 asked, 0 wrong; list corpus pilot 1,659 / held-out 1,368, 0 wrong; every other
  set unchanged, 0 wrong with code and Jev replay; `pnpm check` 628 tests. The actions sets go to the code engine
  almost entirely, so Jev replay gives the same numbers; live Jev is step 3.
- **Gaps the corpus shows (for step 4, from the pilot only):** commands that pick a record of the previous list
  ("die zweite stornieren", 80 follow-ups, all deferred); corrections after a preview ("nein, Fahrzeug P-LG 341",
  40, deferred or refused: the engine has no pending-preview state); typos and voice in writes; names that fit
  several drivers. Rule gaps the agent lists: ordinals after a list, corrections after a preview, open spans
  ("ab morgen") as a missing value, HU/inspection requests.

### Steps 3, 4, 5 and 7 (2026-12-14 night; built by sub-agents, reviewed by the main session; all uncommitted)

- **Where:** `nl-commands` branch `step4-coverage` (on `86d61ac`, uncommitted: steps 4, 5, 7 library parts and the
  C-1677 fix). `tms-root` worktree `/Users/sirum/Documents/repos/tms-root-nl`, branch `nl/command-library` (on
  origin/main `9b006794d`, uncommitted: steps 5 and 7).
- **Step 4 (coverage, tuned on open pilots only):** places in a shown list ("die zweite"), corrections after a
  preview ("nein, bis Donnerstag"), "stelle … auf …", wish frames ("kannst du …"), slips in writes (asks when two
  names fit), years on days. New context fields `Turn.shown`, `CommandContext.preview`. Code engine: corpus-actions
  686 → 910 (+69 asked), sealed-corpus-actions 505 → 885, corpus 1,659 → 1,669, sealed-corpus 1,368 → 1,383; 0 wrong
  everywhere; p99 under 4 ms.
- **Step 3 (live Jev, Mainbox, 1,323 calls, 0 failed):** corpus-actions 910, sealed-corpus-actions 887, corpus 1,697,
  sealed-corpus 1,666; 0 wrong except 1 in sealed-corpus. Opened with the owner's go-ahead: C-1677 "… fakturen, die
  für spreewald frischkost ausgestellt wurden und die am montag und dienstag angelegt wurden" added `status issued`;
  an engine fault (the "für X ausgestellt" rule was off when any date was in the request). Fixed; replay of the live
  answers now 0 wrong. One call took 566 ms (limit 500). Live answers at Mainbox `~/.cache/nlc/step4-live.jsonl`.
- **Step 5 (wording in the app):** `apps/api/src/<module>/<entity>-command-words.ts` per list, `@AiCommands(...)` on
  routes, generator `scripts/foundation/generation/generate-command-pack.ts` → `apps/api/src/ai/command-pack/
  command-pack.generated.json` (staleness spec). The library syncs it (`pnpm tms:sync`); its tuning files and snapshots
  are gone. Pack identical to before; scores identical. 12 of 19 unworded operations now worded, kept shadow until an
  open test item reads them (switching them on gave 2 wrong on the pilot); 7 stay unworded on purpose.
- **Step 7 (Leitstand, proof of concept):** `packages/nl-commands` in tms-root holds the library's browser build
  (sync script, `SOURCE.json` with the commit). Pack from `GET /ai/assistant/command-pack`; confirm cards from
  `POST /ai/assistant/command-card`; world (ids, numbers, names) read once per sign-in from the API, refreshed every
  2 minutes. The command runner asks the library first, else the assistant unchanged. Leitstand decision D-56.
- **Main session checked in the browser** (Leitstand on Mainbox, tunnel to localhost:5180, workspace Dispo):
  "offene Touren" → tour list with the status filter, 10 tours, no assistant call; "die zweite stornieren" → card for
  T-26-3 (second tour shown), reason "bitte angeben", confirm disabled; "melde Fahrer Müller krank" → asks status or
  absence; "wie viele Fahrzeuge sind in der Werkstatt" → 1; weather → assistant answers; priority of ORD-2026-000020
  → card, confirmed, saved "Hoch", set back to "Normal" with "ja".
- **Found in the browser check:** the cancel card was offered for T-26-3, which is "Unterwegs", although the command
  is "Noch nicht begonnene Tour stornieren". The pack does not carry which record states a command allows, so the
  library offers writes the app will refuse. Fix: the app states the allowed states next to the wording; the library
  checks them against the world and answers "not possible" instead of a card.
- **Not done yet:** generic lists (drivers, vehicles, orders) do not read a filter or report shown ids, so those go
  to the assistant; once Leitstand turns the dock into a chat window, list follow-ups go to the assistant.

### Target design agreed in conversation (2026-12-14)

- One interpreter, one executor (see the recommendation above). The owner asked for a short summary and then
  confirmed the follow-up: **when the library cannot answer, the request goes to the real AI.**
- **Owner's idea for the app, not the library: thinking mode.** When a request looks complex, the app offers to
  raise the model's effort. Proposed by the main session: the library's hand-over decision supplies the "complex"
  signal; the app offers and never switches silently; the choice is remembered per conversation; never offered for
  what the library can answer. Belongs to step 7.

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
