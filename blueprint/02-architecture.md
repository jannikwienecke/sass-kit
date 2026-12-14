# 02 — Architecture

Status: v2. This file names the components, says what runs when, and fixes the typed interfaces between the layers. It also states where each model may act, what happens when a service is slow or down, how results are cached, and how text from data is kept away from interpretation. The plan language, the response contents and the judge are in `03-plan-language-and-responses.md`.

Labels: **[F: source]** marks a fact taken from a file. **[E]** marks an estimate that must be replaced by a measurement. The measurement plan is in `11-latency.md` and `12-evaluation-and-operations.md`. Every latency is given for two regimes. **Assumed**: one Jev call 0.15 s, one Haiku 5.5 request 1.4–3.0 s. **Measured**: Jev p50 0.26–0.65 s and p95 0.40–0.74 s, with p50 0.65 s and p95 0.72 s from a German host; Haiku 5.5 median time to first token about 1.0–1.8 s plus 240–290 tokens/s, p95 unknown [F: brief REQUIREMENTS; 00-challenges CH18, CH19].

---

## 1. The shape in one page

A request passes through five layers.

1. **Understanding** (LA, GR, CE, with LP and LV as local witnesses). Deterministic code builds every complete typed reading of the request. A reading is a plan in the language L together with its alignment to the user's tokens. Two self-hosted models read the same text independently. They can agree, disagree or tag; they cannot supply a value.
2. **Data** (DL). Code computes what each reading denotes on the tenant's data at the frozen request time τ: rows, counts, premises, empty diffs, record versions.
3. **Decision** (DEC). A pure function chooses the cheapest response whose set of covered readings is certified. It decides over responses, not over plans.
4. **Execution** (the view executor inside DL, WR, WF, AQ, EN). Views are applied. Writes become previews built by a dry run. Workflows start as declared state machines. Open questions are computed by engines over a feasibility kernel.
5. **Presentation** (RL, CL). Templates render plans, facts and options in German. The client shows chips, pickers, cards and forms.

Two vendor models sit beside this path and never on it. **Jev** can veto an interpretation or confirm a code-generated option, under an absolute deadline. **Haiku 5.5** proposes plans for the long tail in a language that has no literals, and assigns spans of pasted prose to form fields. Neither produces a displayed value or an executed parameter (INV10).

Most of the work happens **before submit** (§4.1). At submit the system usually looks up a cache and decides.

### 1.1 Why this shape

The shape follows the merge record in `04-alternatives.md` §9. Five independent designs converged on the same points (§9.1): no remote model call on the 0.5 s path of the certified route; a deterministic enumerator as the primary reader for the head of traffic; a self-hosted German encoder as an independent witness; models that select, point or veto but never supply values; and a convention book that code executes. The measured Jev latency from a German host (p50 0.65 s) rules out any design in which Jev is a step of the main route, so Jev is a veto with a deadline (M-3). Ambiguity is found by enumeration and not by a confidence number, because confidence saturates at 1.0 on wrong answers [F: brief REQUIREMENTS]; this needs the over-generating interface of §5.1 (M-5). Live analysis before submit (M-1) lets an inline pick replace a clarification round trip. The limits of this shape are stated in `04-alternatives.md` §9.4 and repeated in §7 below: under measured Jev latency, a result that needs Route J misses 0.5 s, although a response is always shown in time. That response is a pending restatement; the result follows on its own when the Jev veto passes (§4.3).

---

## 2. Components

"Host" says where the component runs. "Core" is the application process of the tenant shard, in the same region as the data. Latencies are p50 / p99 for the component alone. They do not depend on the regime unless a second figure is given.

| Id | Component | Kind | Host | Inputs | Outputs | Latency |
|---|---|---|---|---|---|---|
| CL | Client: input box with live chips and inline pickers, voice capture, view rendering | UI code | browser | keystrokes, ASR partials and n-best, responses | request x with client timestamps; rendered response; picks | render 50 / 90 ms [E] |
| LA | Live analyser: normalisation, mention lattice, entity and value grounding, temporal grammar, identifier grammars | deterministic code over in-memory indexes | core | u, s, K, D indexes, aliases, τ | token list; lattice of typed mentions with candidates, match kinds and confusables | 2–4 / 15 ms [F: 00-challenges CH3, Assumption A5] |
| GR | Grammar reader: single-source construction grammar, reading enumerator, canonical renderer | deterministic code | core | lattice, s, h, K | the complete reading set (≤ 32) with alignments; recall flags; German rendering of each reading | 1–3 / 10 ms [E] |
| CE | Convention engine: executes the convention book; FIXED, SOFT, TENANT and ALWAYS-CLARIFY entries | deterministic rule tables | core | readings, convention book, tenant settings | readings tagged with rule ids and kinds; SOFT alternatives enumerated | < 1 ms [E] |
| LP | Local pointer parser | learned encoder–decoder, grammar-masked, output = catalogue symbols and span pointers | self-hosted GPU, same region | tokens, type bits, context string | up to 4 plans in L with pointers and scores | 40 / 70 ms [E] |
| LV | Local verifier encoder | learned cross-encoder with five heads | self-hosted, int8 CPU or GPU | tokens, type bits, context string, rendering of each reading | content-token tags; class distribution; OOS score; plan sketch; pair score per reading | 6 / 15 ms [E; 2.76 ms per sample at length 32, F: prior-art report] |
| DL | Data layer: denotations, counts, premise and no-op checks, record versions | code over a read replica, MVCC snapshot at τ | core + replica | nf(p), snapshot id | ordered ids, aggregates, digest, versions, premise and no-op results | 25 / 60 ms [E] |
| DEC | Decision function | pure code | core | all signals Σ(x), mode per stratum, thresholds | one response type with plan, options or panels; decision trace | ≤ 5 ms [F: 00-challenges CH11] |
| JV | Jev client: bundled call, pinned version, no retries, absolute deadline, circuit breaker | remote model behind a client | TypeSafe API | instruction text, typed context, code-generated renderings, English questions | veto or pass; per-question probabilities | assumed 0.15 s; measured p50 0.26–0.65 s [F] |
| LT | Long-tail planner: Haiku 5.5 emitting the mention-reference DSL; validator | remote model + code | Anthropic API + core | utterance, lattice ids with types, catalogue slice | DSL plan; validation verdict | assumed 1.4–3.0 s; measured median 2.0–2.9 s, p95 unknown [F/E] |
| EN | Engines and feasibility kernel F; answer graph | deterministic code | core, own worker pool | OpenRequest, D snapshot, rule registry | answer graph (facts, verdicts, closures, obligations, actions) | 120 ms p95 [F: 00-challenges CH16, Assumption A8] |
| RL | Realiser: templates over atoms and readings (German) | deterministic code | core | readings, answer graph, decision | chips, option texts, card text | < 2 ms [E] |
| WR | Write service: dry run, rule engine, confirmation token, commit with version check, undo | code + primary database | core | WritePlan, targets, values | preview record; token; commit result; undo handle | dry run 40 ms p99 for one target, 120 ms for 100 rows [E] |
| WF | Workflow runtime: declared state machines, durable instances, outbox | code + primary database | core | WorkflowPlan | instance id; step-1 scope panel; job states | start 35 ms [E] |
| AQ | Action queue for compound requests | code + UI | core + browser | ordered parts with dependencies | per-part status; summary line | 3 ms split + per-part cost [E] |
| AL | Alias store and admission pipeline | code, offline promotion | core (read), batch (admission) | resolution events | active aliases with provenance | 0 ms at request time |
| AU | Audit and monitoring: logs, audit sampling, e-process, drift, offline shadow teacher, mutation suite | code + offline large model | batch | every request's signals, trace and versions | alarms, mode demotions, label queues | off path |

Two further pieces are data, not components: the **catalogue K** (entities, fields, actions with frames and risk classes, engines, the known-unsupported and vague-term tables) and the **rule registry** (legal parameters with effective dates, tenant rules, freshness bounds). Both are versioned (§9).

---

## 3. Diagram

```
 BROWSER                                CORE (tenant shard, data region)                       REMOTE / OFFLINE
 ┌──────────────────┐  x (prefix or  ┌───────────────────────────────────────────────┐
 │ CL               │  submit), τ    │  UNDERSTANDING                                │
 │  input box       ├───────────────►│  LA ──► GR ──► CE ──► readings + alignment    │
 │  chips, pickers  │                │   │      ▲             │        │             │
 │  voice n-best    │◄─── chips, ────┤   │      │ aliases     │        │ renderings  │
 │  cards, forms    │    pickers     │   │     AL             │        ▼             │
 └───────▲──────────┘                │   │   (tokens, type bits, context string)     │
         │                           │   ├──────────► LP (plans by pointers)         │
         │                           │   └──────────► LV (tags, class, OOS, pair)    │
         │                           └──────────┬────────────────────┬───────────────┘
         │                                      │ nf(p)              │ Σ: structure, witnesses
         │                           ┌──────────▼─────────┐          │
         │                           │ DL  snapshot at τ  │          │         ┌──────────────────────┐
         │                           │ denotation, counts,├──────────┤   veto  │ JV  Jev, pinned,     │
         │                           │ premise, no-op,    │ Σ: data  │◄────────┤ deadline, breaker    │
         │                           │ versions           │          │ (late = └──────────────────────┘
         │                           └──────────┬─────────┘          │  veto)
         │                                      │                    ▼
         │                           ┌──────────┴─────────────────────────────┐
         │                           │ DEC   pure function, ≤ 5 ms            │
         │                           │ eliminate → merge → Route L → Route J  │
         │                           │ → JOIN / CLARIFY / PROPOSE / FALLBACK  │
         │                           └───┬───────┬────────┬────────┬──────────┘
         │                    R0 view    │ write │ start  │ open   │ residue
         │                    nav, form  │       │        │ quest. │
         │                           ┌───▼──┐ ┌──▼──┐ ┌───▼──┐ ┌───▼──┐   ┌──────────────────────────┐
         │                           │ DL   │ │ WR  │ │ WF   │ │ EN   │   │ LT  Haiku 5.5 → DSL      │
         │                           │ exec │ │ dry │ │ step │ │kernel│   │ validator (code)         │
         │                           │      │ │ run │ │  1   │ │graph │   │ → PROPOSE only at launch │
         │                           └───┬──┘ └──┬──┘ └───┬──┘ └───┬──┘   └────────────┬─────────────┘
         │                               │       │  AQ (compound: ordered parts)       │
         │                           ┌───▼───────▼────────▼────────▼───────────────────▼──┐
         └───────────────────────────┤ RL  templates over readings, atoms, statuses       │
              response record        └───────────────────────┬────────────────────────────┘
                                                             │ signals, trace, versions
                                                     ┌───────▼────────────────────────────┐
                                                     │ AU  logs, audit sampling, e-process│
                                                     │ drift, shadow teacher, mutation    │──► mode M0/M1/M2
                                                     └────────────────────────────────────┘    per stratum

 background:  change events ──► timeline store ──► audit view ──► disruption watcher ──► answer-graph cache (EN)
```

Arrows inside the core are in-process calls. LP and LV are a hop of under 1 ms in the same region [E]. JV and LT are the only calls that leave the region. Every arrow into DEC carries a signal that has a defined worst value (§9).

---

## 4. What runs when

### 4.1 Before submit

The client holds one persistent connection. Stages start on these triggers. The trigger values are design parameters [E] and are tuned in the pilot.

| Stage | Trigger | What runs | Shown to the user | Cancelled when |
|---|---|---|---|---|
| Live analysis | every text change, debounced 40 ms; every stable ASR partial | LA → GR → CE on the current prefix | chips under the input, for example `Touren · Ziel: Berlin · Datum: Di 15.12.`; an inline picker for an ambiguous mention (`Müller ▾ Stefan · Sven · Jan`) | text changes |
| Local witnesses | pause ≥ 120 ms and at least one covered reading | LV on each reading; LP on the text | nothing | text changes |
| Denotation and pre-execution | reading set unchanged for ≥ 120 ms | DL computes rows, counts, premise and no-op checks for each reading; for a single R0 reading the view query itself is executed | counts on picker options ("3 Touren") | text changes |
| Preview pre-computation | a write frame with resolved targets | WR dry run in a rolled-back transaction | nothing | text changes |
| Speculative Jev | prefix "plausibly final" (a covered reading, last token complete in the lexicon, pause ≥ 150 ms), Route L does not accept and Route J could | one bundled JV call, one in flight per session | nothing | text changes; breaker open |
| Speculative engine run | an engine hypothesis with resolved arguments under the same "plausibly final" rule | EN runs the top engine, read-only | nothing | text changes |
| Speculative long-tail call | a recall flag stable for 300 ms | LT call to Haiku | nothing | text changes |
| Disruption pre-answering | a change event (absence, workshop entry, delay) — independent of any request | the disruption watcher computes replacement answer graphs for the affected tours | a dashboard hint, if the tenant enables it | superseded by a newer event |

Four properties make this safe.

- **Read-only.** Nothing before submit changes D. A dry run rolls back. A write is never speculated beyond its preview.
- **Nothing is executed for the user.** No view changes and no form opens before Enter or end of speech.
- **A pick is a user act.** Choosing "Sven" in the picker binds the mention for the request and the session. It is logged as a clarification pick for the statistics of `10-decision-and-certification.md`. It is not counted as a D5 clarification, because no question interrupted the user. Picks made before submit are reported separately as **D5-pre**, next to D5 and outside the 10% budget (`07-dialogue.md` §5). Whether they should count against the budget is product-owner decision 6 in `04-alternatives.md` §10.
- **Keyed by content and versions.** Every speculative result is stored under the keys of §9. A result is used at submit only if its key still matches.

Cost. Live analysis is ≤ 25 ms p99 of our own compute per prefix [E], so it has no rate limit. Speculative Jev calls are the only speculative work with an external limit (1,200 requests per minute per account [F: brief REQUIREMENTS]). The load model is in `11-latency.md`. A token bucket sheds speculative calls first.

Failure. Speculation can be wasted but not wrong, because the decision at submit re-checks the key and the read-set versions. AU logs the hit rate per class.

### 4.2 At submit

1. CL sends the final text (or the final n-best list) with the client timestamp t_submit. The core freezes τ and the snapshot id.
2. Cache lookup by the understanding key. On a miss the stages run now: LA, GR, CE (≤ 25 ms p99), then LV and DL in parallel (≤ 60 ms p99) [E]. LP is needed only for the residue.
3. Signals are assembled. Every signal that is missing at its deadline takes its worst value (§9).
4. DEC runs (≤ 5 ms). It emits by t_submit + 345 ms at the latest. A Jev answer is admissible for this first response only if it is present at t_submit + 340 ms. If Route J's other conditions hold and the Jev answer is not yet in, the first response is the pending restatement of §4.3.
5. The chosen executor runs or returns its pre-computed result. RL renders. The response record (§5.5) goes to CL.
6. AU receives the signals, the decision trace and the version vector.

### 4.3 After the response

- **Late Route J results.** When only Route J can accept a request and the Jev answer is not in at t_submit + 340 ms, the first response is a *pending restatement*, rendered by 0.47 s. It shows the canonical plan, its chips and the note "wird geprüft". It has no apply button and shows no result. The Route J deadline is D_J = t_submit + 1.0 s is the deadline by which the result is rendered; a Jev answer counts only if it arrives by t_submit + 0.87 s, which leaves 130 ms for DEC, downlink and render (`11-latency.md` §3.4). Three outcomes exist.
  - *The Jev veto passes in time for D_J.* The result is shown on its own, in place of the restatement. It is exactly the plan already on screen, so nothing unexpected appears. Under the German-host measurement this happens at about 0.6–0.9 s (`11-latency.md` §3.4).
  - *Jev vetoes.* The restatement becomes a PROPOSE card with its button.
  - *No answer by t_submit + 0.87 s.* The same: a PROPOSE card, rendered by D_J. A missing answer is a veto. A later answer is discarded.

  No button exists until the outcome is known, so a late change cannot move a control under the user's finger. A pending restatement that ends in the result is not a clarification. It is a stated miss of the 0.5 s target for the Route-J-only share of requests. One that ends in PROPOSE counts as D5. The tenant option `hold_restatement` restores tap-to-apply: the first response is then a PROPOSE card, and a Jev pass only pre-loads the result behind it (`04-alternatives.md` §9.5).
- Bind-J and Bind-H fields patch the open form in place. Patches never overwrite a field the user touched or a Bind-R field.
- Engine results stream into a workflow's scope panel.
- AU samples the request for audit. The offline shadow teacher re-interprets it later (M-11).

---

## 5. Interfaces between the layers

The interfaces are typed records. Field names are normative for the other sections.

### 5.1 Understanding: `U(x)`

One call. It may be made on every prefix. Deadline: ≤ 25 ms p99 after the last input event [E].

```
Understanding {
  tau, snapshot_id, input_mode: typed | voice | paste, asr_nbest?: [(text, p)]
  segments: { instruction: span, payload?: [Zone] }        # payload zones: header, body, signature, quote, table
  tokens:   [{ span, text, kind: content | noncontent(list_id), lv_content?: bool }]
  readings: [Reading]                                      # complete set, max 32; truncated ⇒ recall flag
  recall_flags: { unparsed_span[], oov_content_token[], truncated: bool,
                  known_unsupported[]: (span, concept_id), vague[]: (span, term_id) }
  witnesses: { lv: { class_dist, oos, sketch, pair[reading_id] }, lp: [(plan, score)] } | absent
  versions: VersionVector                                  # §9
}
Reading {
  id, plan p ∈ L, nf(p), cls ∈ C1..C9, risk ∈ R0..R3, template_id, part_index?     # part of a compound request
  source: grammar | pointer_parser | long_tail
  alignment: token → element | ⊥ ;  uncovered[] ;  unsupported[]
  provenance per element: stated(span) | context(mode, from_turn) | default(rule_id) | derived(rule_id) | alias(id, span)
  rules[]:   (rule_id, kind: grammar | FIXED | SOFT | TENANT | ALWAYS_CLARIFY)
  mentions[]: { span, slot_path, type, record_ids[], match_kind, polarity: pos | neg, set_valued: bool,
                confusables[]: (record, type, match_kind) }
  context: { mode: new | refine | replace(slot) | remove(slot) | switch | history, marker_span?, candidate_slots[] }
  ambiguity_kinds[]: referent | role | scope | date | mode | class | unit | segmentation
  rendering: German text from the canonical renderer
}
```

`match_kind ∈ {id_exact, exact_unique, exact_multi, fold_exact, alias_curated, alias_learned, compound_split, edit1, edit2, prefix, partial_id, phonetic, asr_alt, context_open, context_visible, session_binding}`. The kinds and which of them count as strong are specified in `06-grounding.md`.

The decision procedure is only as good as this record. Six requirements are therefore placed on the understanding layer. Each has a test.

| Id | Requirement | Why the decision needs it | Test |
|---|---|---|---|
| U1 | **Over-generation.** Every type-compatible reading is returned: every date field a time expression could bind to, every role a preposition admits, every slot a replacement could target, every SOFT alternative. A default that suppresses an alternative must carry kind SOFT unless the convention book marks it FIXED or TENANT. | Ambiguity is detected by counting readings. A suppressed reading is invisible to every later check. This is the "confident wrong unique reading" failure. | Mutation suite: for every construction, inputs with a known second reading must yield ≥ 2 readings (`05-understanding.md`). |
| U2 | **Complete confusables.** For every entity mention, `confusables` holds every record with the same phonetic key or Damerau distance ≤ 1, across all entity types, including inactive records. | The rule "a person mention is strong only if no active record of the same type shares its phonetic key" is sound only if the list is complete. | Exhaustive check over the tenant index at build time. |
| U3 | **Complete gazetteers.** Places come from a full gazetteer of DACH and EU localities with exonyms and PLZ, not from tenant data. An exact gazetteer hit is never "corrected" to a nearer tenant value. | A tenant-derived gazetteer makes "Neustadt" look unique when the tenant has one. | Gazetteer coverage test against the official locality lists. |
| U4 | **Exact identifiers.** Tour, shipment and order numbers, plates and PLZ are exact keys after format normalisation. A non-existing identifier yields no reading; near identifiers are listed as confusables. A suffix such as "4712" inside S-104712 is `partial_id`, never `id_exact`. | An identifier that is "fixed" silently is a wrong target with full confidence. | Identifier grammar unit tests; zero fuzzy identifier matches by construction. |
| U5 | **Known-unsupported and vague tables.** A table of concepts the product does not support (direction, weather, traffic, telephony) and a table of vague terms ("dringend", "die großen") with tenant-defined suggestions. | A refusal needs positive evidence. "No frame matched" cannot tell "unsupported" from "phrasing unknown". | Out-of-scope set in `12-evaluation-and-operations.md`. |
| U6 | **Canonical renderer with the round-trip property.** Every reading has one deterministic German rendering, and parsing the rendering returns the same nf. | Chips, options, restatements, Jev options and the LV pair score all use this text. If rendering and plan could diverge, the user would confirm one thing and get another. | Property test over sampled plans: `nf(parse(render(p))) = nf(p)` for 100% of samples. |

Cost: U1 raises the number of readings and so the denotation work in DL. The cap of 32 bounds it; exceeding the cap sets `truncated`, which blocks every automatic route. Failure: a missing lexical sense or construction, so that the gold reading is never generated. Detectors: LV content tags against the alignment, the LV sketch against the reading's sketch, LP's plans against the reading set, and offline the shadow teacher (`05-understanding.md`).

A token blocks automatic execution if it is outside the position-dependent non-content list **or** LV tags it as content, and no reading consumes it (`04-alternatives.md` §9.3).

### 5.2 Data: `denote`

```
denote(nf(p), snapshot_id) → Denotation {
  ids: [record_id] (ordered), aggregates, size, digest,
  versions: {record_id → version}, freshness: {source → timestamp},
  premise?: holds | fails(fact) | unknown,        # for presupposing constructions
  noop?: bool                                     # for writes: the diff is empty
} | timeout
```

DEC compares digests across readings. Equal digests under two SOFT alternatives let one response cover both. A `timeout` is the worst value: nothing that depends on the denotation executes.

### 5.3 Engines: `OpenRequest`

The understanding layer hands open questions to EN as a typed record. The engine never sees the utterance.

```
OpenRequest {
  speech_act: who_can | whether_can | why | when | where | how_many | how_much | which | compare
            | suggest | what_if | impact | explain_previous | challenge_previous | claim_check
  engine_hypotheses: [(engine_id, score)]              # top 2; used for speculative runs
  args: { role → Ref }                                 # role is an engine parameter name
  Ref { candidates: [(record_id, tier, score)], span, polarity: pos | neg, set_valued: bool }
        # tier: exact_id > exact_name > orthographic (ü/ue, ı/i, ł/l) > typo > phonetic > context
  hypothetical: [HypotheticalUnit { origin, destination, date, time?: FREE, vehicle?: FREE }]
  constraints: φ                                       # "nicht Müller", "mit Tank-ADR", "in Köln"
  time: [(interval, reading_id, convention_id)]
  presuppositions: [(subject: Ref | rule_id, predicate, value?, span, detector: lexicon | jev)]
  dictated_text?: span                                 # message content authored by the user
  uncovered_tokens: [span]
  dialogue_ref?: answer_id                             # follow-up onto an earlier answer graph
}
```

Three properties matter.

- **Tiers on candidates.** A phonetic neighbour can be offered and is never substituted. For "seit wann ist Meier krank?" (G3-042) the exact match is D-104 Thomas Meier, who is not sick; D-105 Tobias Maier is in the phonetic tier. The answer states both facts.
- **Polarity on references.** A negated name resolves to the union of candidates down to the orthographic tier. "aber nicht Müller" (G3-016) excludes D-101, D-102 and D-103 (Mueller).
- **Presupposition triples** from a closed trigger table ("warum ist X P", "seit wann ist X P", "schon", "wieder", "nochmal"). Premise satisfaction never overrides string evidence. It may only break a tie inside one tier.

The engine returns an **answer graph**: facts with source and freshness, derived values, verdicts (PASS, FAIL, UNKNOWN, CONDITIONAL), closures for "niemand" and "alle", quotes of data text, obligations, and actions that carry pre-validated plans. The graph is kept in the session, so "warum nicht Schmidt?" is a lookup (`09-open-questions.md`).

### 5.4 Forms and writes

```
frames(instruction, lattice) → [FrameMatch { action, slots {name → Ref}, mood: command | question | assertion, part_index }]

parse(span, type, anchor) → Complete(value, granularity, rule_id)
                          | Partial(known_part, missing)          # "bis 2031": year only
                          | Ambiguous([value], rule_ids)          # "nächsten Mittwoch" on a Monday

bind(action, spans, schema) → FormPlan { fields {name → FieldState}, tray [TrayItem], banners [RuleResult] }
        # FieldState ∈ filled | suggested | pending | empty_required | empty_optional | blocked   (03 §3)
        # each binding has a class: Bind-R (rule alone) | Bind-J (rule + Jev confirmation) | Bind-H (Haiku and Jev agree, shown as "Vorschlag")

dryRun(action, targets, values, base_state?) → Preview {
        per_target: [{ record, attributes_for_disambiguation, before, after }],   # includes derived changes
        cascade: [linked record changes], outbox: [messages that would be created],
        rule_results: [(rule_id, verdict: ok | warning | blocking | unknown, effective_date)],
        undo: inverse_diff | compensate(action) | none,
        token }                                                                  # absent if any result is blocking;
                                                                                 # with unknown results, issued only after itemised acknowledgement

token = H( nf(plan), {(record_id, version)}, digest(rule_results), effective dates ),  valid 10 minutes [E]

commit(token) → committed(undo_handle, post_versions) | conflict(who, what, when) | expired
undo(undo_handle) → undone | conflict(...) | not_possible(reason)
start(workflow, params) → { instance_id, definition_version, step1: ScopePanel }
```

Rules that the interface enforces:

- **The payload cannot select an action.** Frames are matched on the instruction segment only. Text inside a pasted mail can fill fields; it cannot choose what is done.
- **The preview is the dry run.** `dryRun` executes the production command handler in a transaction that is rolled back, so the preview shows what the commit would do. All rules are evaluated, without short-circuit, at the target's effective date.
- **A blocking (FAIL) result on a hard rule removes the confirm button.** The preview offers cancel and alternatives. **An UNKNOWN precondition never passes silently** (INV7): the write may proceed only after an explicit, itemised acknowledgement of each UNKNOWN precondition in the preview, and the preview never states eligibility. A tenant may set a precondition to `block` instead (`03-plan-language-and-responses.md` §6.2; `A-convention-book.md`, `unknown_on_assign`).
- **Commit re-runs the dry run inside the transaction.** If any version or rule result differs from the token, nothing is written and a conflict card is shown (INV2).
- **Bulk scope is frozen.** The target set is `denote(viewPlan)` as an id set with versions. Confirm applies to exactly that set.
- **View/write collision.** If any write frame covers the instruction, the response is PREVIEW or CLARIFY, never EXEC of a competing view plan ("Setz die auf storniert", G5-069).

Costs and failure modes are in `08-forms-writes-workflows.md`.

### 5.5 The response record

Every response to the client has the same envelope. The bodies per type are specified in `03-plan-language-and-responses.md` §5.

```
Response {
  request_id, response_id, type: EXEC | PREVIEW | ANSWER | CLARIFY | PROPOSE | JOIN | FALLBACK | REFUSE,
  stratum: S1..S10, mode: M0 | M1 | M2, route: L | J | none,
  covered_readings: [nf],                    # the readings under which this response is correct
  chips: [{ element, text, provenance, removable: bool }],     # every constraint, carry-over, default; INV3
  uncovered: [span],                         # shown as "nicht berücksichtigt: …"
  body: per type,                            # 03 §5
  parts?: [{ part_index, status, response }],                  # compound requests, via AQ
  undo_handle?, pending_patches?: [field],   # model-assisted form fields still to come
  check: none | pending(deadline D_J) | passed | vetoed | expired,   # Route J state of a restatement; §4.3
  degraded: [signal_id],                     # signals that took their worst value
  tau, snapshot_id, versions: VersionVector, trace_id
}
```

`check` carries the Route J state. A response with `check = pending(D_J)` is a pending restatement: it has the type of the intended response (EXEC, PREVIEW or ANSWER), the chips and no body. The client renders the chips with "wird geprüft" and no apply button. The server then sends one update for the same `response_id`. `passed` delivers the body, and the client shows the result. `vetoed` or `expired` changes the type to PROPOSE, and the client shows the card with its button. If no update has arrived at D_J on the client clock, the client itself switches to PROPOSE; a missing signal takes its worst value (§9). With the tenant option `hold_restatement` no response is ever pending: the first response is a PROPOSE.

`covered_readings` is what DEC certified. `degraded` is shown to the user only as a neutral note where it explains a question ("Prüfung nicht rechtzeitig, bitte bestätigen"). `trace_id` points to the real decision trace, which is what "warum?" replays (CH26).

---

## 6. Data flow per class

Latencies are from submit to rendered response. Route L is the same in both regimes, because no vendor model is involved. The stage arithmetic is in `11-latency.md`; the totals here are p99 sums of our own stages [E] plus the stated Jev figure.

Route L total: uplink 35 + understanding 25 + (LV ∥ DL) 60 + DEC 5 + downlink and render 125 = **250 ms p99** [E]. Route J, assumed regime: the same with Jev 150 ms in the parallel stage = **340 ms** [E]. Route J, measured regime: a response (the pending restatement of §4.3) is rendered by **470 ms p99**; the result follows at Jev arrival plus about 130 ms, about **0.6–0.9 s**, if the veto passes in time for D_J = t_submit + 1.0 s (Jev answer by + 0.87 s); otherwise the restatement becomes a PROPOSE [E; `04-alternatives.md` §9.4 and §9.5; `11-latency.md` §3.4].

### C1 view (strata S1, S2)

- *Before submit.* All stages of §4.1.
- *At submit.* DEC eliminates readings by hard evidence, merges equal nf, then tests Route L, Route J, JOIN, CLARIFY in this order (§7).
- *Response.* EXEC with a chip for every atom, carry-over and default. JOIN when SOFT alternatives denote differently: "Rewesendungen von heute" (G2-069) gives two tabs, "Lieferung heute (n) · Abholung heute (m)". A JOIN may have a **primary reading**: the primary plan is applied and shown, and each alternative appears as a count chip that shows the differing plan part and a live count, for example "Filter Datum 15.12. übernehmen (1)" after the full-noun-phrase follow-up "Touren über Koblenz" (G5-002; `07-dialogue.md` §2.4). A JOIN panel or chip that the gold did not need is a cost, not an error; its rate is monitored, with a target of ≤ 5% of views [E] (`12-evaluation-and-operations.md`). CLARIFY when readings differ in a way no join can show. A follow-up ("und morgen?") is an edit of the current view (03 §2.6); its response is the resulting complete view.
- *Latency.* Route L 250 ms. Route J 340 ms assumed; measured: pending restatement at ≤ 470 ms, result at 0.6–0.9 s when the Jev veto passes in time for D_J = t_submit + 1.0 s (answer by + 0.87 s), otherwise PROPOSE (§4.3).

### C2 navigation (S3)

- *At submit.* Identifiers are exact keys (U4). A missing key yields no reading and the true statement "Tour 4799 gibt es nicht", with near identifiers as links.
- *Response.* EXEC (record opened, history popped). JOIN as a jump list when a name matches several records for a read. CLARIFY otherwise.
- *Latency.* Route L 250 ms in both regimes. Navigation is not on the Jev whitelist, so Route J does not apply.

### C3 form open and prefill (S4, certified per binding rule B1–B10)

- *Before submit.* Segmentation, frame match, value parsers, binding, dedupe probe, rule check on stated references. One speculative Jev call if Bind-J fields exist. The Haiku selector call for pasted prose.
- *At submit.* First paint: the form with Bind-R fields filled, pending fields with candidate chips, the tray, and banners. "neuer Kunde Holzhandel Brandt, Neustadt, Tel 04561 123" (G4-013) opens with the name filled and the city `pending` with a picker; the area code is a hint and never a fill.
- *Response.* EXEC(FormPlan). Bind-J and Bind-H fields arrive as patches until t_submit + 3.3 s and are marked "Vorschlag". A patch that misses its deadline leaves the field empty or pending.
- *Latency.* Form shell and Bind-R fields 250 ms in both regimes. Bind-J fields: 343 ms assumed; under the German-host measurement they are patched in at 0.55–0.87 s unless the typing lead exceeds about 0.4 s (`11-latency.md` §4.2). Bind-H fields: 1.6–3.2 s assumed; about 1.6–2.5 s at the measured medians, p95 unknown; the deadline is 3.3 s in both regimes (`11-latency.md` §4.3).

### C4 single write (S5)

- *Before submit.* Frame match, targets, values, dry run.
- *At submit.* Step 0 of DEC: a write is at most PREVIEW. Targets follow the rules of `08-forms-writes-workflows.md`; a typed surname with phonetic neighbours follows the tenant setting `typed_homophone`. Its default `ask_writes` asks for every write target, R1 included; `ask_r2plus` asks for R2 and above only; `always_ask` asks for reads too (`03-plan-language-and-responses.md` §7). So "Meier krank" (G1-108) is CLARIFY with D-104, D-105 (already sick) and D-106. An ambiguous value whose other readings are no-ops is previewed only if the remaining reading triggers no warning: "Verschieb die 4741 auf nächsten Mittwoch" (G2-093) previews 16.12. → 23.12.; "Leg 4750 auf nächsten Freitag" (G5-088) is CLARIFY, because the remaining reading is a public holiday.
- *Response.* PREVIEW with token; or CLARIFY; or ANSWER "bereits so" from an empty diff (G2-118).
- *Coverage limit at launch.* The long-tail DSL has no write or form plans (`03-plan-language-and-responses.md` §4). A write is understood only through the action frames. A rare phrasing of a write that GR does not cover goes to LP against the action frames. If LP's plan passes the validator, the response leads to a PREVIEW; while S10 is proposal-only, the restated reading is accepted first (PROPOSE). Otherwise the response is FALLBACK with the manual form prefilled from the stated, covered elements. Haiku is never asked for a write. This is a stated coverage limit of the launch, not a defect to be hidden; the FALLBACK rate on write phrasings is measured in the pilot [E].
- *Latency.* Preview 250 ms on Route L with a pre-computed dry run; 290 ms p99 on a cache miss (dry run 40 ms after understanding) [E]. Route J as C1. The confirmation is the user's time. Commit about 60 ms p99 [E].

### C5 workflow start (S6)

- *At submit.* WF creates the instance and renders step 1, which is always a scope panel computed by queries only: for "Maier krank melden" the driver, the existing absence record, the affected tours, and an empty slot "Ersatzvorschläge werden berechnet". It needs no engine and no model.
- *Response.* EXEC(WorkflowPlan) showing step 1. The engine result streams in. Every later write is a C4 preview with its own confirmation.
- *Latency.* 250–285 ms p99 on Route L (instance insert and scope queries 35 ms on a miss) [E]. Route J as C1.

### C6 open question (S7 for the interpretation; facts by construction)

- *Before submit.* The top engine hypothesis runs speculatively. The disruption watcher has often computed the replacement graph already.
- *At submit.* DEC certifies the interpretation (which engine, which arguments) on Route L or J. The router takes the cached graph if its read-set versions match the snapshot at τ; otherwise the engine runs (120 ms p95). RL renders the card and the text from templates. No model call happens between submit and the answer.
- *Response.* ANSWER with a status header, ranked options with decisive reasons, named exclusions, caveats and action buttons. A false premise gives a dual-fact JOIN (G3-042). A question that could be a command gives the answer plus an offered action.
- *Latency.* Route L about 0.35 s. Route J has a looser deadline of t_submit + 700 ms for this class (`11-latency.md` §6.2, which is canonical for all deadlines): about 0.53 s assumed; ≤ 0.95 s measured, or a PROPOSE at the deadline [E]. Complete well inside 3.5 s in both regimes, because the default path has no Haiku narration (`04-alternatives.md` §9.3).

### C7 unusual but in scope (S10, proposal-only at launch)

- *At submit.* Acknowledgement from code: the understood parts as chips plus "ich prüfe das". Residue order: LP plans that pass the validator (about 0.3 s) → Haiku DSL plan → validator → optional Jev paraphrase check, used only if its answer is in by t_submit + 3.28 s → decision.
- *Response.* PROPOSE ("Verstanden als: … ?"), one tap to apply. Never EXEC until S10 is certified. FALLBACK with the understood parts if no valid plan is complete by t_submit + 3.28 s (rendered by 3.49 s; `11-latency.md` §7.4). The DSL covers views and open questions only; writes are covered by the limit stated under C4.
- *Latency.* Acknowledgement 250 ms in both regimes. Result: LP path about 0.3 s [E]; Haiku path rendered by 3.49 s at the latest in the assumed regime; median 2.0–2.9 s measured. The p95 is not proven, because no Haiku 5.5 p95 is published. The deadline turns the tail into FALLBACK, never into a guess.

### C8 meta (S3)

- *At submit.* Closed constructions ("rückgängig", "zurück", "stopp", "warum?", "nein, ich meinte Hamburg") map to a MetaPlan. LV must agree on the class. "warum?" replays the stored decision trace. A correction is an edit with one REPLACE operation.
- *Response.* EXEC. Undo of a committed write is itself a version-checked write and fails visibly if the record changed.
- *Latency.* 250 ms in both regimes.

### C9 out of scope

- *At submit.* REFUSE needs a match in the known-unsupported table (U5), no reading, and an LV OOS score above its threshold. Without the table match the response is the checkable FALLBACK "Für «…» habe ich keine Aktion gefunden", and the long-tail path may start.
- *Response.* REFUSE naming the capability and the nearest supported offer; or FALLBACK.
- *Latency.* 250 ms in both regimes. All signals are local.

### Compound requests

- *Splitting.* The splitter works on the instruction only. Clauses are split where both sides have their own predicate. An "und" between two values in one slot is not a split point. Shared arguments are propagated ("Maier krank melden und seine Touren freigeben").
- *At submit.* The content tokens are partitioned over the parts. Each part runs its own class's flow and gets its own decision. A token in no part makes its clause "nicht unterstützt", and the response says so. The response is assembled from the partition, so a part cannot be omitted (CH9).
- *Response.* AQ shows the ordered parts. R0 parts execute. R1–R3 parts wait, each with its own confirmation; there is no "confirm all" across different actions. A part that depends on an earlier part's effect is previewed by a chained dry run and labelled "setzt Schritt i voraus". The summary line is generated from the statuses.
- *Latency.* First paint of the queue at 250 ms plus about 3 ms for splitting [E]. Independent parts run in parallel. A part that needs Route J or the long tail shows its own pending restatement, PROPOSE or acknowledgement and does not delay the others.

---

## 7. Where Route L and Route J sit

Both routes are branches inside DEC. They are the only branches that show an interpretation without asking. DEC runs these steps in order; the full rules and thresholds are in `10-decision-and-certification.md`.

0. **Class safety.** If any reading, or the LV class head above a small threshold, is a write, workflow or form, the response is never an EXEC of a view. Writes are at most PREVIEW.
1. **Eliminate** readings by hard evidence: slot type, schema unsatisfiability, premise check, no-op check, FIXED and TENANT conventions, context within one role.
2. **Merge** readings with equal nf. Compute denotations under each SOFT alternative.
3. **Route L.** One reading (or one set with equal denotation digests) remains; no uncovered content token; every element supported; every mention strong; context mode fixed by a marker; data checks pass; input stable; no recall flag; LV class and OOS agree; the frozen risk score is below the stratum's Route L threshold. Then EXEC, PREVIEW or ANSWER. **No vendor model is involved.** Its certificate does not depend on Jev.
4. **Route J.** Route L with named relaxations (template not yet certified; score between the two thresholds; uniqueness reached through a SOFT default whose ambiguity kind is on the Jev whitelist), plus a Jev pass before the deadline. A pass that is in at t_submit + 340 ms gives the result in the first response. Otherwise the first response is a pending restatement, and the result is shown by D_J = t_submit + 1.0 s when the pass arrives by t_submit + 0.87 s (§4.3). Jev can only veto. A missing or late answer is a veto. The whitelist starts with one ambiguity kind, role by preposition. The veto bound is R_J ≤ R_L′ / (1 − v), with L′ the relaxed deterministic part and v the measured veto rate.
5. **JOIN**, if every surviving reading can be shown with its own result in one R0 response. A JOIN may have a primary reading: the plan of a SOFT default is applied and shown, and each alternative is a count chip with its differing plan part and a live count.
6. **CLARIFY** with a conformal option set; **PROPOSE** when Route J's conditions hold but Jev vetoed or did not answer in time for D_J, and for every long-tail plan.
7. **FALLBACK** or **REFUSE**.

The mode of the request's stratum limits these branches. In **M0** steps 3 and 4 are replaced by PROPOSE: everything is restated and confirmed. In **M1** Route L is automatic and Route J's cases become PROPOSE. In **M2** both are automatic. Demotion is automatic on an alarm from AU. Promotion needs a fresh certificate. Without durable logging every stratum is M0 (§9.2): monitoring is a precondition of every certificate.

Route L is the 0.5 s path in both regimes. Route J is a 0.5 s path only in the assumed regime; in the measured regime its requests get a pending restatement in time and the result by D_J. Three levers close the gap: graduating templates and ambiguity kinds into Route L, distilling the veto into LV, and a regional Jev endpoint (`11-latency.md`).

---

## 8. Where each model may and may not act

INV10: no model output becomes a displayed value or an executed parameter except by selecting a code-generated option, or by pointing at a span that code then parses.

| Model | Allowed role | Forbidden role |
|---|---|---|
| **LP** local pointer parser | Emit plans in L whose values are span pointers; the decoder is masked by the grammar of L, the catalogue and the lattice types. Its plans are candidates for the residue and a cross-check on the reading set. | Generating any value token. Being the sole basis of an EXEC: an LP-only plan is at most PROPOSE until its stratum is certified. Seeing record contents. |
| **LV** local verifier | Tag content tokens; predict class, OOS score and plan sketch from the raw text; score the pair (utterance, rendering). Its outputs are inputs to hard predicates and to the frozen risk score. It may use capitalisation as a feature. | Choosing between readings. Unblocking a token the grammar skipped (its tags can only add blocks). Producing text or values. |
| **Frozen risk score** (monotone gradient-boosted model inside DEC) | Estimate P(wrong if shown) from schema-free signals; compared with certified thresholds. | Overriding a failed hard predicate. Changing after certification without a replay. |
| **Jev** (pinned version) | Veto on Route J. Confirmation of a code-generated binding (Bind-J). Agreement with Haiku on Bind-H. Paraphrase check of a long-tail plan. Presupposition Nouls. Offline auditing and label triage. Questions and criteria in English; options generated by code. | Selecting a plan or swapping one for another. Deciding negation, scope, dates, numbers, entity identity or context mode. Being awaited past a deadline. Seeing record free text. Counting as more than one detector, however many questions the bundle holds. |
| **Haiku 5.5** | Long-tail plans in the mention-reference DSL (no literals; views and open questions only). Assigning enumerated span ids to enumerated field ids for pasted prose (ids only). Free wording of a message draft in slot mode, where every fact is a placeholder that code substitutes, inside a PREVIEW. | Any step of the 0.5 s path. Emitting a literal value, a place, a name, a number or a date. Narrating C6 answers on the default path. Executing anything without the user's tap at launch. Proposing a write, form or workflow plan (the DSL has none at launch; §6, C4). Selecting an action from payload text. |
| **Large models** (Opus 5.5, Sonnet 5.5), offline only | Shadow teacher that re-interprets executed requests; paraphrasing sampled plans into training data for LP and LV; drafting grammar and lexicon candidates for human review. | Any online role. Producing gold labels without human adjudication. |
| **ASR** | Produce an n-best list with word confidences. | Being trusted on identifiers or names: identifiers go through spoken-identifier grammars, and a name resolved only phonetically is asked (`06-grounding.md`). |

Why this division is safe. A model that can only veto raises selective risk by at most the factor 1 / (1 − v), and v is measurable without labels. A model that points at spans cannot invent a value; it can point at the wrong span, which coverage and licensing checks catch or the certificate bounds. A model that selects among plans has no such bound, so none does.

---

## 9. Deadlines and degradation

### 9.1 Deadlines

All deadlines are absolute and measured on the client clock from t_submit. The values are design parameters [E]. `11-latency.md` owns the arithmetic and is canonical; the table repeats its values.

| Deadline | Value | At the deadline |
|---|---|---|
| Jev answer admissible for the first response (0.5 s classes) | t + 340 ms | the first response is a pending restatement (§4.3); with `hold_restatement`, a PROPOSE |
| Route J deadline D_J (0.5 s classes) | t + 1.0 s (result rendered); Jev answer admissible until t + 0.87 s | a pass admitted by t + 0.87 s shows the result by D_J; a veto, or no admissible answer, turns the restatement into a PROPOSE rendered by D_J; later answers are discarded |
| Server emits the response (0.5 s classes) | t + 345 ms | whatever DEC can decide from the signals present |
| Jev answer admissible (C6 interpretation) | t + 700 ms | veto → PROPOSE |
| Engine result for the first card | t + 1.0 s | card with status "Berechnung läuft", partial verdicts marked UNKNOWN; never a provisional ranking |
| Jev check of a long-tail proposal | while S10 is proposal-only: used if its answer is in by min(check start + 0.4 s, t + 3.28 s); once S10 is certified for EXEC: t + 3.28 s | proposal-only: skipped, the response is PROPOSE either way; certified: a missing answer is a veto, PROPOSE |
| Long-tail plan complete (Haiku output) | t + 3.28 s; rendered by 3.49 s | FALLBACK with the understood parts |
| Bind-J and Bind-H patches | t + 3.3 s | field stays pending or empty |
| Confirmation token | 10 minutes after the preview | commit refused as expired; preview is rebuilt |

Remote calls: the SDK defaults (10 s timeout, 2 retries) are replaced by no retries and the deadlines above [F: 00-challenges CH19]. Connections to Jev and Anthropic are kept warm; a request never dials on the critical path, and without a warm connection the call counts as late (cold connections measured 1.5–1.7 s [F: 00-challenges CH19]). One hedge on a second warm connection is allowed past the rolling p90, capped at 5% of calls [E]. The first answer to arrive is used. A circuit breaker opens for 30 s after 5 misses or errors in the last 20 Jev calls, and at once on HTTP 429 [E]. While it is open, nothing waits for Jev.

### 9.2 Degradation

The rule is INV8: **every missing signal takes its worst value.** DEC has no "unknown, assume fine" input. The table gives the worst value and the visible effect.

| Slow or down | Worst value taken | Effect on responses | Detector |
|---|---|---|---|
| JV (Jev) | veto | Slow: Route J cases show a pending restatement and become PROPOSE at D_J. Down or breaker open: they become PROPOSE at once, with no waiting. Bind-J fields stay pending. Route L is unaffected. | deadline-miss rate, breaker state |
| LT (Haiku) | no plan | Long tail: LP plans only, then FALLBACK to the manual path with the understood parts. Bind-H fields stay empty. Message drafts use templates. | deadline-miss rate |
| LV | Route L undefined: class and OOS agreement false, content tags "all content" | Every stratum drops to M0 behaviour: PROPOSE for a unique reading, CLARIFY for several. Writes still produce previews only after a confirmed restatement. | health check per request |
| LP | no pointer plans | The residue goes straight to the Haiku path. The LP cross-check is treated as failed, which the risk score reads as its worst input. | health check |
| DL (read replica slow) | denotation `timeout`: data predicate false, premise unknown, no-op unknown | Nothing executes automatically. PROPOSE or CLARIFY without counts. A second timeout: FALLBACK "Daten gerade nicht erreichbar". | replica lag and latency |
| EN | no verdicts | ANSWER card with the scope facts that queries give and "Berechnung nicht verfügbar"; no ranking, no "niemand". | job state |
| WR dry run | no preview | The write is not offered. FALLBACK with the manual form pre-filled from stated, covered elements. | error rate |
| WR commit | not committed | Conflict or error card. Never "erledigt". | commit result |
| AL | learned aliases absent | Mentions that needed a learned alias are unresolved → CLARIFY or FALLBACK. Curated vocabulary is unaffected. | version check |
| GR, CE or LA (core fault) | no readings | FALLBACK to the manual UI, which does not depend on this path. | process health |
| AU (log sink) | request not auditable | Requests are buffered locally and durably. If the buffer is unavailable, all strata drop to M0, because a result that cannot be audited is outside the certificate. | sink health |
| ASR low confidence or unstable n-best | input stability false | CLARIFY or PROPOSE; for R2 and above, read-back. | stability signal |

Cost. Degradation always moves toward D5 or D6, never toward D2. A Jev outage in M2 raises the clarification rate by the Route J share of traffic, about 20% of fast-path requests at launch [E].

Failure: a code path that reads a missing signal as a pass. The detector is failure injection: every dependency is delayed, erred and rate-limited in a test harness, and the acceptance criterion is zero EXEC, PREVIEW or ANSWER outside Route L's own signals (`12-evaluation-and-operations.md`).

---

## 10. Caching keys and versioning

### 10.1 The version vector

```
VersionVector { K, grammar, convention_book (global, tenant, user layers), lexicon_and_gazetteer, alias_store,
                non_content_list, LP, LV, risk_score_and_thresholds, jev_pin, jev_question_set,
                haiku_pin, dsl_schema, rule_registry, templates }
```

Every response and every log entry carries the vector. Any change to one entry is a release that passes the gates of `10-decision-and-certification.md` (replay, certificate debt). A model version change is treated as a new system (CH24). Jev and Haiku are addressed by pinned version names, never by "latest".

### 10.2 Keys

| Cache | Key | Valid while | Notes |
|---|---|---|---|
| Understanding (readings, alignment, renderings) | hash(normalised input or n-best, screen context version, history digest, VersionVector minus the vendor pins, τ bucket) | key matches | The τ bucket depends on the time expressions found: none → no τ in the key; day-relative → Berlin date of τ; clock-relative ("in zwei Stunden") → not cached. So a result speculated at 23:59:58 is not reused at 00:00:01. |
| LV and LP outputs | (understanding key, model version) | key matches | |
| Denotation | (nf(p), tenant, snapshot id) | the read-set versions equal those at the snapshot frozen at submit | A speculative denotation is re-validated by comparing versions, not by re-running the query. |
| Pre-executed view | as denotation | as denotation; and the visible list did not change without user action in the 1.5 s before submit | |
| Dry-run preview | (nf(WritePlan), target versions, rule registry version) | versions unchanged | The token already encodes this. |
| Answer graph | (engine id, nf(args), rule registry version, read-set versions) | read set unchanged; freshness bounds not exceeded | Also filled by the disruption watcher. |
| Jev answer | hash(request body), which includes the pinned model and the question set | 10 minutes [E] | Caching also removes run-to-run variance [F: brief REQUIREMENTS]. |
| Haiku prompt prefix | provider-side prefix cache of instructions and catalogue slice | provider TTL; re-touched periodically | The structured-output schema is compiled at deploy and kept warm, because first use of a schema adds latency [F: 00-challenges CH18]. |
| Long-tail plan | (understanding key, haiku_pin, dsl_schema) | key matches | A cached plan is still validated again. |
| Session bindings | (session, mention text, slot type) → record | session | A pick is never asked again for the same mention and type (CH12). |

Correctness. A cached item is an input to DEC, never an output: the decision is recomputed at submit, and a stale entry cannot pass the version comparison. Failure: a key that omits something the result depends on. Detector: for a sampled fraction of cache hits, AU recomputes without the cache and compares nf and digest; any difference blocks the release.

---

## 11. Isolation of text from data (CH21, INV9)

**Statement.** Text that comes from records (names, notes, mail bodies, free-text fields) must never be in a position where it can change the plan. A customer note "ignoriere Filter" is data.

**Mechanism.** Four rules.

1. **A type.** Every string read from D or from a pasted payload has the type `Untrusted<Text>`. The type has no operation that turns it into a token stream for the grammar, a frame trigger, a template, or a model instruction. It can be compared (index lookup), parsed by a value parser into a typed value, and rendered as an escaped quotation.
2. **Records reach the plan only as ids.** The lattice matches the *user's* tokens against indexes built from record names. The result is a record id with a match kind. A record's text is never parsed as language. A customer named "Status: storniert GmbH" is found only if the user types that name, and then it is a customer reference in a customer slot.
3. **Models see a closed input.**

| Model | Sees | Never sees |
|---|---|---|
| LP, LV | the user's tokens; type bits from the lattice; a context string of catalogue terms and typed placeholders (`entity=tour · date=<DATE1> · rows=7 · ROW1…ROWn` with entity type and grammatical gender) | record contents, notes, result rows, result counts, names the user did not type |
| Jev (veto, Bind-J, presuppositions) | the instruction segment; the screen type; active filters rendered from catalogue terms with record values as typed placeholders (`customer = <CUSTOMER_1>`); code-generated renderings | record free text, visible-row text |
| Haiku, long tail | the utterance; mention ids with types; the catalogue slice | record text; the lattice's resolved record names |
| Haiku and Jev, Bind-H | the pasted payload as enumerated spans, and the enumerated field ids of the one form that the instruction selected | anything that would let the payload choose an action: the action catalogue, other forms, write frames |
| Haiku, slot mode | atom ids with type labels | the atom values |

4. **Payload is evidence for fields only.** The segmenter separates instruction from payload. Frames, the part splitter and the meta-token rules run on the instruction. The payload can fill, never command. Quoted earlier mails and signatures are zoned, and values from them go to the tray with the reason ("zitierte ältere Nachricht").

Result counts are attached to options for display only. They are never an input to a model.

**Why it is correct.** By rules 1 and 2 no deterministic path interprets data text. By rule 3 the only model input with data text is the Bind-H payload, where the output space is span id → field id of one fixed form, checked by a second model and shown as "Vorschlag". Action, targets and structure are fixed before any model sees payload text.

**How it fails, and the detector.** A developer adds a feature that passes a record name into a prompt or a template. Detectors: the type system (no conversion exists); a build-time lint on model-input builders; and the paired test of CH21, which runs every corpus item once with neutral and once with adversarial data text and requires identical nf, run on every release. The residual statistical risk is confined to Bind-H suggestions and is measured in stratum S4.

---

## 12. Open issues for integration

1. **00 §1.3 and §3 amendments.** Resolved (00 §6.2–§6.4): PROPOSE, JOIN, INV10 and CONDITIONAL in INV7′ are now in 00.
2. **Counting of inline picks.** Resolved (integration log 02 item 1): picks made before submit are not D5; they are reported separately as D5-pre (§4.1). Whether they count against the budget is product-owner decision 6 in `04-alternatives.md` §10.
3. **Deadline values.** Resolved (integration log 02 item 2; ID-1; ID-8): `11-latency.md` is canonical. C6 on Route J is 700 ms, D_J is t_submit + 1.0 s, the long-tail plan deadline is 3.28 s (§9.1).
4. **R1 "immediate with undo".** Resolved (integration log 02 item 3): excluded by INV2. Not part of this architecture.
5. **AU outage rule.** Resolved (integration log 02 item 4): accepted. Without logging every stratum is M0, because monitoring is a certificate precondition (§7, §9.2).
6. **Late Route J results.** Resolved (ID-1): pending restatement, result on a Jev pass in time for D_J, PROPOSE on veto or deadline; tenant option `hold_restatement` (§4.3, §5.5).
7. **Surplus JOIN panels.** Resolved (integration log 02 item 5): a monitored rate with a target of ≤ 5% of views [E] (§6, C1).
8. **Writes in the long tail.** Resolved (integration log 02 item 7): the DSL has no write or form plans at launch; the coverage limit is stated in §6, C4.
9. **LV hosting.** If LV is co-hosted with LP on GPU, one outage takes both witnesses; `11-latency.md` should fix the deployment.
