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
- **Lives in a new GitHub repository** (name not chosen yet).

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

- Name of the new repository.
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
