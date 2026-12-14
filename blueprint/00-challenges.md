# 00 — Formal challenge specification

Status: v2. §1–§5 are the v1 specification; §6 records the amendments from the design review and overrides §1–§5 where they differ. This file states the problem formally. It names every sub-problem (challenge) the blueprint has to solve, with inputs, outputs, constraints, acceptance criteria and known failure modes. It does not choose a design. Designs are compared against it in `04-alternatives.md`, and the chosen architecture is traced against it in `13-traces-and-gaps.md`.

Conventions:
- "MUST" is a hard requirement.
- "Target" is a number we commit to measure against. Whether it is reachable is not yet known.
- "Assumption" is something the blueprint is allowed to take as given.
- Evidence references point to the research notes in `research_notes/AI dispatch workspace prior art/` (prefix `RN:`) and to the earlier explorer reports in the scratchpad (prefix `EX:`).

---

## 1. Formal problem model

### 1.1 Request

A request is the tuple **x = (u, s, h, D, K, τ, ι)**:

| Symbol | Meaning |
|---|---|
| u | The utterance. Typed text, or an ASR n-best list `[(uᵢ, pᵢ)]` for voice, or pasted material (an email, a message, a document text) with optional typed instruction. |
| s | Screen context `(V, R_open, Sel, Vis)`: the current view plan V, the open record R_open, the selected rows Sel, and the visible rows Vis (ordered IDs with the display values the user can see). |
| h | Dialogue history: the sequence `(u_j, r_j, V_j)` of earlier requests, responses and resulting views in this session. |
| D | The tenant's data snapshot. Every record has a version and a last-changed timestamp. Some sources have their own freshness timestamp (for example tachograph data). |
| K | The catalogues: entities E, fields F_e with types, value domains and aliases, actions A with parameter schemas and risk classes, reasoning engines Q, and the tenant's interpretation conventions (§2, CH0). |
| τ | Request time, frozen once per request. Time zone Europe/Berlin. |
| ι | The user (for "meine Touren", "mein Standort", permissions out of scope). |

### 1.2 Plan language L

Every interpretation is a plan p in a typed plan language L. L is the contract between understanding and execution. Nothing outside L can be executed.

- **ViewPlan** `(e, φ, σ, k, π, γ, α)`: entity e ∈ E; filter φ; sort σ; limit k; projection π (columns); grouping γ; aggregate α (count, sum, min, max, avg over a field).
- **Filter φ** is a formula over the fields and relation paths of e:
  - atoms `(path, op, value)` with op ∈ {=, ≠, <, ≤, >, ≥, ∈, ∉, between, is_null, not_null, contains};
  - conjunction across atoms; disjunction allowed within one path (`destination ∈ {Berlin, Hamburg}`) and, as a restricted extension, across paths;
  - negation over atoms and over clauses;
  - relational quantifiers `∃ r ∈ rel(e): ψ` and `∄ r ∈ rel(e): ψ`. Example: drivers who have a tour tomorrow whose customer is REWE is `∃ t ∈ tours(d): t.date = 2026-12-15 ∧ t.customer = K-2002`.
- **Values** are typed literals (numbers with units normalised to base units, enum members, strings), entity references (sets of record IDs), absolute time intervals `[a, b)` in Europe/Berlin, and the user ι. Relative expressions never survive into a plan: they are resolved against τ first.
- **NavigationPlan** `(target)`: a record, a list, a previous view, a named screen.
- **FormPlan** `(action a, prefill {field → (value, provenance)})`. Provenance is stated (with source span), derived (with the rule), default (with the rule), or empty-and-required.
- **WritePlan** `(action a, targets T, diff Δ, preconditions Π, risk ρ)`.
- **WorkflowPlan** `(workflow w, parameters, first step)`.
- **QueryPlan** `(engine q, parameters)`: for open questions answered by a reasoning engine.
- **MetaPlan** `(undo | redo | explain | help | stop | correct(…))`.
- **ClarifyPlan** `(question, options O ⊂ L, free_text_allowed)`.
- **RefusePlan** `(reason, alternative)`: out of scope or not supported.

**Normal form.** Every plan has a canonical normal form `nf(p)`. Atoms are sorted. Disjunctions on one path become ∈. Units are normalised. Intervals are half-open. Double negation is removed. Equality of interpretations is decided on `nf`, not on surface text.

**Denotation.** `⟦p⟧(D, τ)` is the result: for a ViewPlan the ordered list of record IDs plus the aggregate values; for a WritePlan the state transition D → D′; for a QueryPlan the engine's structured result.

### 1.3 Responses

A response r is one of:

| Response | Used for | Effect |
|---|---|---|
| EXEC(p) | R0 plans: views, navigation, opening forms | Applied immediately, shown completely, undoable in one step. |
| PREVIEW(p) | R1–R3 write plans and workflow steps | Shows targets and diff; nothing changes until the user confirms. |
| ANSWER(F, N) | Open questions | Structured facts F computed by code, plus optional narration N. |
| CLARIFY(q, O) | Ambiguity or low confidence | Options to pick from, plus free text. |
| FALLBACK(reason, partial) | Cannot interpret safely | Says so and offers the manual path, optionally pre-filled with the parts that were understood. |
| REFUSE(reason) | Out of scope | Says what is out of scope. |

### 1.4 Gold and the judge

For an item x the gold G(x) is a set of acceptable outcomes. It contains:
- one or more acceptable plans (in normal form), or
- the mark MUST_CLARIFY with the set of readings that must be offered, or
- OUT_OF_SCOPE, or
- for open questions, a required answer content: the facts that must be stated, the candidates that must be excluded with their reasons, and the caveats that must be shown.

The judge J(x, r) returns **correct**, **wrong**, or **safe-cost**:

| r | correct when | wrong when | safe-cost when |
|---|---|---|---|
| EXEC(p) / PREVIEW(p) | nf(p) ∈ G(x) | nf(p) ∉ G(x) | never |
| ANSWER(F, N) | F holds every required fact and exclusion, and every claim in N is entailed by F | any claim in F or N is false, or a required exclusion or caveat is missing | never |
| CLARIFY(q, O) | G is MUST_CLARIFY and O covers the required readings | never (clarifying cannot show a wrong result) | G holds a plan: an unnecessary question; also when O misses the gold (the user has to rephrase) |
| FALLBACK / REFUSE | G is OUT_OF_SCOPE (for REFUSE) | REFUSE of an in-scope request counts as wrong only if it claims "not possible" for something the product supports | otherwise |

A PREVIEW whose diff is wrong is **wrong** even if the user would catch it, because users confirm what they are shown (automation bias; RN: ambiguity_clarification.md, Rai et al.).

### 1.5 Error classes (requirements R1–R8 and assumptions A1–A12 are in `01-overview-and-claims.md`)

- D1 false fact. A number, name, date, status or reason shown to the user that is not true in D.
- D2 silent misinterpretation. An executed or previewed plan that differs from what the user meant.
- D3 unconfirmed wrong write.
- D4 overclaiming. Saying "done", "nobody qualifies" or "all" when that is not established.
- D5 clarification. Not an error, but a cost.
- D6 coverage gap. A supported request is not handled. A cost, not an error.

### 1.6 What "never show a wrong answer" means formally

No natural-language system has a published zero error rate, and no source we found claims one (RN: context_reference_resolution.md, nl_to_filter_nlidb.md, semantic_parsing_candidates.md). The requirement is therefore split into properties that are proven by construction and properties that are bounded statistically:

1. **By construction (invariants, §3):** D1 and D3 cannot occur through the system's own reasoning. Every fact comes from code over D, and no write happens without confirmation of a correct-looking preview. D4 statements are produced only by code paths that check them. Every executed interpretation is displayed in full and is undoable.
2. **Statistically bounded:** the rate of D2 among shown results is at most ε per stratum. This is certified on held-out labelled data from the target distribution, with joint confidence at least 1 − δ_k − 5% (about 92% at the first use of a test split; §6.5 and `10-decision-and-certification.md` §6.3), and monitored in production.
3. **Uncertainty is converted into questions,** never into guesses. The price is paid in D5 and D6, and these have budgets.

Targets (to be confirmed by the product owner; chosen so that a dispatcher sees at most about one wrong interpretation per week at 200 requests per day):

| Stratum | ε (certified upper bound on wrong among shown) |
|---|---|
| EXEC of views and navigation | 0.1% |
| PREVIEW of writes and form prefill | 0.1% (per preview) |
| ANSWER facts | 0 by construction, with D accepted as correct (Assumption A10) |
| ANSWER narration sentences | 0.1% per sentence after verification |
| Clarification budget (D5) | ≤ 10% of in-scope requests |
| Fallback budget (D6) | ≤ 5% of in-scope requests |

Certifying ε = 0.1% at 95% confidence on the Clopper–Pearson term alone would need about 3,000 accepted items per stratum with zero errors (rule of three), or about 6,300 with two errors. The pass rule actually used adds a gold-error term η_U and spends δ over the uses of a split (§6.5), which raises the planned size to about 9,000 accepted items per stratum (`12-evaluation-and-operations.md`). The corpus plan has to meet these sizes per stratum, not overall.

### 1.7 Request classes and latency constraints

| Class | Examples | Latency constraint (submit → rendered response) |
|---|---|---|
| C1 view | "zeig mir alle offenen Touren nach Berlin" | complete ≤ 0.5 s |
| C2 navigation | "öffne Tour 4711", "zurück" | complete ≤ 0.5 s |
| C3 form open / prefill | "neuer Fahrer: Piotr Nowak, CE bis 03/2031" | form open with stated fields ≤ 0.5 s; derived fields from pasted text may follow ≤ 3.5 s, marked |
| C4 single write | "Lieferfenster S-104712 auf 16–18 Uhr" | preview ≤ 0.5 s; confirmation is the user's |
| C5 workflow start | "Maier krank melden" | first step visible ≤ 0.5 s |
| C6 open question | "Maier ist krank, wer übernimmt?" | structured result ≤ 1.0 s target; complete ≤ 3.5 s (budget 3–4 s) |
| C7 unusual but in scope | rare phrasing, rare fields | acknowledgement ≤ 0.5 s; result ≤ 3.5 s |
| C8 meta | "rückgängig", "warum?" | ≤ 0.5 s |
| C9 out of scope | "wie wird das Wetter?" | refusal ≤ 0.5 s |

Latency statements are p99 under the assumptions in `01-overview-and-claims.md` (Jev 0.15 s, Haiku 1.4–3.0 s) and p95 under the measured third-party distributions (Jev p95 0.4–1.0 s; EX: 06-latency.md; RN: jev_quantitative_limits.md). The blueprint must prove both or say which mitigation closes the gap.

---

## 2. Challenge catalogue

Each challenge has: **Statement** (formal), **In/Out**, **Constraints**, **Acceptance** (measurable), **Failure modes** (known, with evidence), **Depends on**.

### CH0 — Meaning specification (the convention book)

**Statement.** "Never wrong" needs a definition of right. For every phrase class whose meaning is a business convention, there must be a written, versioned, tenant-configurable rule. Examples: which date field "Touren morgen" uses; whether "diese Woche" is Mon–Sun or Mon–Fri; whether "bis Freitag" includes Friday; what "offen" means for tours, shipments, orders and tasks; what "dringend", "kritisch" and "verspätet" mean; what "heute Nacht" spans.
**In/Out.** In: the phrase classes found in the corpus. Out: the convention book `C = {(phrase class, entity, rule, default, alternatives, configurable?)}`.
**Constraints.** Every rule is executable in code. Every rule that has alternatives declares whether it is (a) fixed, (b) a tenant setting, or (c) always clarified.
**Acceptance.**
- Every corpus item's gold can be derived from C plus the data. Annotators can label with κ ≥ 0.9 on convention-dependent items.
- No rule depends on a model's judgement.
**Failure modes.**
- Annotators disagree on gold, so certification is meaningless (label noise; RN: selective_prediction_guarantees.md).
- A convention silently differs between tenants.
- A vague term ("dringend") has no field behind it, so any interpretation is a guess.
**Depends on.** Domain catalogue.

### CH1 — Request classification and scope

**Statement.** Map x to a class c ∈ {C1…C9}, and decide whether x is in scope of K.
**In/Out.** In: x. Out: a class distribution, or a set of classes for compound requests (CH9).
**Constraints.** Inside the 0.5 s budget. Errors must be one-sided toward safety: a write misread as a view is wrong; a view read as possibly a write must lead to a preview, not an execution.
**Acceptance.**
- Write-vs-read confusion that leads to an executed write: 0 by construction (writes always PREVIEW).
- Class accuracy among auto-accepted ≥ 99.9%.
- Out-of-scope recall ≥ 99% on the OOS set; in-scope requests refused ≤ 0.5%.
**Failure modes.**
- Questions phrased as writes and writes phrased as questions ("kann Becker 4741 übernehmen?" is a question; "Becker übernimmt 4741" is a write).
- OOS detection is the weakest point in all surveyed intent engines; none publish OOS precision/recall (RN: intent_engines_llm_fallback.md; CLINC150 OOS recall is low, RN: selective_prediction_guarantees.md).
- Small talk mixed into a request ("Moin, zeig mal die offenen Touren").

### CH2 — Action identification in a large catalogue

**Statement.** Pick the action a ∈ A (or the view entity e) for the request. |A| is expected at 150–600 (views per entity, forms, writes, workflows, engines, meta).
**In/Out.** In: x, analysis results (CH3). Out: a ranked set of actions with calibrated scores, including "none of these".
**Constraints.**
- One Jev Choice holds at most 255 options (EX: 01-jev-ecosystem.md). Larger catalogues need a hierarchy or a candidate pre-selection with known recall.
- Wording sensitivity: 17.5% top-answer flips on reworded questions (EX: 01).
**Acceptance.**
- Gold action in the candidate set ≥ 99.9% (candidate recall).
- Accepted-action precision ≥ 99.9%.
- "None" correctly chosen on unsupported actions ≥ 99%.
**Failure modes.**
- The gold action is pruned before selection, which is invisible to any later check (candidate-recall bottleneck; RN: semantic_parsing_candidates.md).
- Near-duplicate actions (assign driver vs replace driver vs swap drivers).
- Action names in English and surface forms in German drift apart.

### CH3 — Mention detection and typing

**Statement.** Find the spans of u that refer to entities, values, fields, operators, quantities, times, identifiers or context, and produce every plausible typed reading. The output is a lattice, not a single segmentation.
**In/Out.** In: u (normalised), K, D (for lookups). Out: mentions `m = (span, type, value candidates, score)` with overlaps allowed.
**Constraints.** ≤ 15 ms p99 for the analysis stage (Assumption A5). Deterministic.
**Acceptance.**
- Every gold mention appears in the lattice with its gold type (mention recall ≥ 99.9%).
- Over-generation is allowed, but each extra reading must be resolvable by CH5/CH11.
**Failure modes.**
- Cross-type collisions: "4711" (Tour 4711, plate HH-NL 4711, part of S-104711); "Max" (driver Max Weber, a customer contact, Max Bahr); "Müller" (three drivers and a customer); "M" (München area code or the letter); "Essen" (city or the verb "to eat"); "Halle" (two cities, or a warehouse hall).
- German compounds: "Kühltouren", "Rewesendungen", "Berlintouren", "ADR-Fahrer". Decompounders are wrong on 5–10% of compounds (RN: nl_to_filter_nlidb.md).
- Prepositions with several readings: "über 20 t" (more than) vs "über Hannover" (via); "ab Montag" (from a date) vs "ab Hamburg" (origin).
- Number words and German number formats: "vierundzwanzigster", "3,5t", "3.500 kg".

### CH4 — Entity resolution against tenant data

**Statement.** For each entity mention, return the set of matching records with a calibrated match score: names of drivers, customers, contacts, places, vehicles, tours, shipments and orders, including typos, phonetic variants, diacritics, transliterations, abbreviations, partial names and inactive records.
**In/Out.** In: mention, expected types, D, aliases. Out: a ranked list `[(record, score, evidence)]` with "no match".
**Constraints.**
- Identifiers (tour, shipment and order numbers, plates, PLZ, plate area codes) are exact keys after format normalisation, never fuzzy (EX: 04-entity-resolution.md).
- ≤ 10 ms p99 per mention for in-memory indexes.
**Acceptance.**
- Auto-resolution precision ≥ 99.9% (drivers ≥ 99.95%, because driver confusion causes the worst downstream errors).
- Gold record in the top 5 ≥ 99.5% (needed for clarification).
- Auto-resolution rate for unambiguous mentions ≥ 95%.
**Failure modes.**
- Phonetic keys conflate exactly the names that must be distinguished: Meier, Maier and Meyer get the same Kölner Phonetik code. Here Maier is sick and Meier is available, so a phonetic match must propose, never decide (RN: german_slu_asr.md).
- Homophones with different records: Schmidt, Schmitt and Schmid (both Schmidt and Schmitt are "Klaus").
- Diacritics in the database (Yılmaz with dotless ı, Łukasz, Ștefan) vs plain ASCII typing.
- Spelling correction "fixes" a correct rare name into a common one (over-correction is the main trade-off in production spell correction; RN: nl_to_filter_nlidb.md).
- Inactive records (Max Bahr) and duplicates.
- Place names with many referents (17 Neustadts; Frankfurt am Main vs Frankfurt (Oder); Halle (Saale) vs Halle (Westf.)).

### CH5 — Role (slot) assignment

**Statement.** For each resolved value, decide which field or relation path it constrains. Example: is "Hamburg" the origin, destination, home base or branch? Is "Becker" the driver Anna Becker or the customer Becker Baustoffe?
**In/Out.** In: mentions with resolved candidates, the entity e, the prepositions and case, the screen context. Out: assignments `(mention → path)` with scores.
**Constraints.** Inside the 0.5 s budget.
**Acceptance.**
- Role precision among accepted ≥ 99.9%.
- For mentions with two plausible roles of similar likelihood, CLARIFY rate ≥ 99%.
**Failure modes.**
- "von": origin ("Touren von Hamburg"), driver ("Touren von Becker"), customer ("Sendungen von REWE").
- "für": customer or date ("für morgen").
- "bei": customer or location.
- "mit": driver, vehicle or attribute ("mit ADR").
- Bare values without a preposition ("Touren Hamburg Berlin" suggests origin then destination).
- The value fits a field the user did not mean because the intended field has no match (the system then picks the field that matches).

### CH6 — Logical structure: operators, negation, quantifiers, coordination, scope

**Statement.** Build φ, σ, k and α correctly from the surface structure: negation and its scope, coordination (AND vs OR), comparatives, superlatives, quantities with units, relational constraints and nesting.
**In/Out.** In: mentions, roles, syntax cues. Out: candidate formulas in normal form.
**Acceptance.**
- Formula precision among accepted ≥ 99.9%.
- On the negation and coordination trap sets (corpus G2), zero accepted errors in n ≥ 3,000 combined items before release.
**Failure modes.**
- Coordination: "Berlin und Hamburg" means destination ∈ {Berlin, Hamburg}, not both. "REWE und Edeka Sendungen nach Berlin" attaches the destination to both customers.
- Negation scope: "nicht nach Berlin und nicht storniert"; "keine ADR-Touren"; "ohne Fahrer" (is_null); "alle außer REWE" (∉); double negation "nicht ohne Kühlung".
- Comparatives with units: "über 20 t" means weight > 20,000 kg; "mehr als 10 Paletten".
- Superlatives become sort plus limit: "die schwerste", "die 5 ältesten".
- Relative clauses: "Fahrer, die morgen eine Tour haben, deren Kunde REWE ist" (∃ with nested constraints).
- Durations: "länger als 3 Tage offen" needs a derived field (now − created_at > 3 d).
- Jev reads literally and is hurt by double negatives (EX: 01). Negation must not be left to Jev.

### CH7 — Temporal expressions

**Statement.** Map every time expression to an absolute interval in Europe/Berlin relative to τ, bind it to the right date field (CH0), and detect real ambiguity.
**In/Out.** In: spans, τ, the convention book, the holiday calendar. Out: `[(interval, field, reading_id, score)]`.
**Constraints.**
- Arithmetic only in code. Jev is weak at dates and maths (EX: 01).
- Existing German taggers lack KW handling (chrono de, Duckling DE; EX: 03-nl-to-filter.md), so the grammar is our own.
**Acceptance.**
- Interval exactness 100% on the temporal unit-test suite (≥ 2,000 expressions × τ values covering week, month, year and DST boundaries).
- Ambiguous expressions are clarified or resolved by an explicit convention, never silently.
**Failure modes.** (τ = Monday 2026-12-14, KW 51)
- "nächsten Mittwoch" on a Monday: 2026-12-16 or 2026-12-23. A convention is needed (CH0).
- "nächste Woche Mittwoch" is 2026-12-23.
- "KW 2" is 2027-01-11 to 2027-01-17 (next year).
- "KW 53" exists in 2026: 2026-12-28 to 2027-01-03.
- "bis Freitag": inclusive of 2026-12-18 or not.
- "zwischen den Jahren", "Ende des Monats", "Wochenende" (Sunday 2026-12-20 has a driving ban for > 7.5 t).
- "heute Nacht" and "morgen früh" said after midnight.
- DST changes. "am 24." means the 24th of which month? Two-digit years.
- Binding: "Sendungen morgen" can mean pickup or delivery date.

### CH8 — Context: follow-ups, ellipsis, deixis, references

**Statement.** Given s and h, decide how the request relates to the current state: refine (add a constraint), replace (swap a constraint in the same role), new request, entity switch with relational carry-over ("und die Fahrer dazu?"), or navigation in history. Resolve references to on-screen objects ("die zweite", "der da", "dieser Fahrer", "davon").
**In/Out.** In: x. Out: a follow-up mode with scores, and the resolved referents (record IDs).
**Acceptance.**
- Mode precision among accepted ≥ 99.9%.
- False carry-over (keeping a constraint the user meant to drop) ≤ 0.1% among accepted.
- Ordinal and deictic references resolved to the right visible record ≥ 99.9% among accepted.
**Failure modes.**
- Carry-over is the main error source in dialogue state tracking. Zero-shot LLMs missed about 28% of carry-overs (RN: context_reference_resolution.md).
- Accuracy falls on later turns in every context-dependent parsing benchmark (SParC, CoSQL).
- "und morgen?" replaces the date but keeps everything else. "das gleiche für Köln" replaces a place, but in which role? "nur die mit ADR" refines.
- References two turns back. Entity switches that need a relational projection (tours → their drivers).
- Pronoun gender and number agreement ("ihn", "sie", "die") filters referents. German-specific and not covered by any dataset found (RN: context_reference_resolution.md).
- Screen changes between the user reading and the request arriving (the list re-sorted, a row added by a colleague).

### CH9 — Compound and multi-part requests

**Statement.** Split a request into parts, order them, and handle each by its class. If any part is unsupported, say so explicitly. Never execute a subset silently.
**Acceptance.**
- Part-count correctness ≥ 99.9% among accepted.
- Zero silent drops of a part (an unsupported part is named in the response).
**Failure modes.**
- "Zeig mir die offenen Touren morgen und leg einen neuen Fahrer an" (view plus form).
- "Weise Becker 4741 zu und schick ihr die Tourdaten" (write plus an external send).
- "und" joins values in one part but also joins parts. A shared argument goes with both parts ("Maier krank melden und seine Touren freigeben").

### CH10 — Coverage and support: nothing dropped, nothing invented

**Statement.** Formally, let T be the content tokens of u (all tokens minus a closed, versioned list of non-content tokens: greetings, politeness, fillers). An alignment `A: T → elements(p) ∪ {⊥}`. A plan p is **covered** iff no content token aligns to ⊥ (completeness). A plan p is **supported** iff every element of p is supported by at least one token, by an explicit context carry-over (CH8), or by a documented default rule (CH0) (soundness).
**In/Out.** In: u, p, the analysis lattice. Out: the alignment, the uncovered tokens and the unsupported elements.
**Constraints.** Direct EXEC requires a plan that is both covered and supported, or an explicit display of every uncovered token ("nicht berücksichtigt: dringend").
**Acceptance.**
- On the dropped-constraint set (G5), accepted plans with a silently dropped constraint ≤ 0.1%.
- Plans with an invented constraint ≤ 0.1%.
**Failure modes.**
- Vague qualifiers with no field ("dringend", "die großen", "kritisch").
- Time qualifiers ("heute noch", "von gestern Abend").
- Exclusions in relative clauses ("außer die, die schon zugewiesen sind").
- A model that "summarises" the request loses the qualifier. A verifier that checks "does the plan match?" misses the omission because the plan looks right. Omission is the known weak point of hybrid pipelines (RN: faithful_data_to_text.md).

### CH11 — The accept / clarify / fall back decision with a bounded error

**Statement.** A selective prediction problem. Given the candidates and all signals Σ(x), choose a response type and a plan so that the risk among shown results is at most ε (§1.6) while coverage is as high as possible. With a selection function g(x) ∈ {0, 1}: risk `R = P(wrong | g = 1)`, coverage `Φ = P(g = 1)`. Thresholds are set on a calibration split and certified on a separate test split with a Clopper–Pearson upper bound, per stratum (class × tag group).
**In/Out.** In: Σ(x) (grammar parse, model answers and confidences, agreement checks, coverage, resolution margins, context mode). Out: EXEC / PREVIEW / CLARIFY / FALLBACK with the plan or options.
**Constraints.** The decision itself is deterministic code (decision tables or a fitted, frozen function) ≤ 5 ms.
**Acceptance.** As §1.6, certified per stratum. Plus: re-certification is triggered by any catalogue, grammar, model-version or threshold change (CH24).
**Failure modes.**
- Saturation: confidence 1.0 on wrong answers (in one study 56% of answers were 1.0, 9 of them wrong; EX: 01).
- Calibration breaks under prevalence shift (conformal bound broken under shift; EX: 07-verification.md).
- Correlated errors between "independent" signals: the same model asked twice, or two models fed the same wrong gloss.
- Label noise in the certification set inflates or deflates the bound.
- Thresholds fitted on the same data that is reported ("circular calibration", noted in the Home Assistant Jev agent; RN: intent_engines_llm_fallback.md).

### CH12 — Clarification design

**Statement.** When CH11 chooses CLARIFY, produce a question q and options O (≤ 5 shown, each a complete plan rendered in German with its distinguishing attributes) such that the gold is in O, the question is answerable with one click or key, and no extra model call is needed on the critical path.
**Acceptance.**
- Option recall (gold ∈ O) ≥ 99.5%.
- Clarification latency inside the 0.5 s budget.
- After a pick, the system never asks the same question again in the session for the same mention.
- The clarification rate stays within the D5 budget.
**Failure modes.**
- Options that differ only in an invisible way.
- Too many options (17 Neustadts).
- Asking where context decides (annoying).
- Asking when all readings lead to the same result (needless; compare denotations first).
- Thresholding raises clarification rates, so the budget and the ε target compete (RN: ambiguity_clarification.md, Stengel-Eskin & Van Durme 2023).

### CH13 — Form opening and prefill from free text and pasted material

**Statement.** For a FormPlan, fill fields only with values that are stated (with a source span), derived by a deterministic rule from stated values (weekday → date, "3,5t" → 3,500 kg), or set by a documented default. Every other field stays empty and is marked as required where it is required.
**In/Out.** In: u or a pasted document (up to ~20 kB), the form schema, D. Out: the prefill map with provenance, warnings (conflicts, rule violations), and nothing else.
**Constraints.**
- Stated fields from short utterances ≤ 0.5 s.
- From pasted documents: deterministic extractions ≤ 0.5 s; model-assisted extractions ≤ 3.5 s, visibly marked as suggestions.
**Acceptance.**
- Field precision on stated fields ≥ 99.5% per field and ≥ 99.9% for identifiers, dates and quantities.
- Must-stay-empty fields filled: 0 in n ≥ 3,000.
- Conflicts (two delivery dates) detected ≥ 99%.
**Failure modes.**
- Signatures, quoted earlier mails, several dates or prices, and references that look like IDs.
- "wie letztes Mal", "gleiche Adresse wie bei REWE" (needs a lookup, not a guess).
- Unit and number formats; addresses with PLZ; phone numbers.
- Models that fill plausible values for missing fields.

### CH14 — Write safety

**Statement.** For a WritePlan w = (a, T, Δ, Π, ρ): show a preview with every target (with disambiguating attributes), the full diff, every violated domain rule and every side effect. Execute only after explicit confirmation, with an optimistic concurrency check (versions unchanged since the preview). Provide undo or compensation per action.
**Acceptance.**
- Writes without confirmation: 0 by construction.
- Preview correctness ≥ 99.9% (§1.6).
- Encoded domain-rule violations detected 100% on the rule test suite.
- Stale preview (data changed) always detected before execution.
**Failure modes.**
- Bulk updates hit more records than intended ("alle Touren von Maier morgen auf Meier": is the tour pair 4730/4731 included? What about tours of other Maier-like names?).
- The wrong target looks right (Müller Stefan instead of Müller Sven).
- A rule violation shown as a warning that the user clicks away (ADR, Code 95 expiring 2026-12-20, vehicle K-NL 77 in the workshop).
- Irreversible external effects.

### CH15 — Workflows

**Statement.** Start a multi-step process (sick report and re-planning, subcontracting a tour, a monthly close for a customer) with its first step visible ≤ 0.5 s. Run each step's writes through CH14. Background steps report progress and never claim completion before it is verified.
**Acceptance.**
- First step ≤ 0.5 s.
- No step executes a write without the confirmation policy of its risk class.
- Every state of the workflow is resumable and inspectable.
**Failure modes.** Partial completion presented as done (D4); steps that depend on a suggestion the user has not accepted.

### CH16 — Open dispatch questions: correct reasoning

**Statement.** For questions answered by an engine q (who takes over, which tours are at risk, which vehicle fits, why is a tour late, capacity), compute the structured result in code. For replacement questions: let d be the absent driver, T_d the affected tours, and C the candidate drivers. A feasibility predicate `F(c, t, D) ∈ {true, false, unknown}` is the conjunction of the hard rules: availability, licence class and expiry, ADR, Code 95, EU 561/2006 driving and rest times, working time, vehicle availability, Sunday and holiday bans, cabotage, and home-base and return rules. Unknown is never treated as true. Feasible candidates are ranked by a documented cost. The result lists, per tour, the ranked feasible candidates with reasons, the infeasible ones with the failed rule, and the unknown ones with the missing data.
**Constraints.** Structured result ≤ 1.0 s (target); the engine itself ≤ 120 ms p95 (Assumption A8).
**Acceptance.**
- Infeasible candidates suggested: 0 on the rule test suite.
- When a feasible candidate exists, it is in the result.
- "Nobody qualifies" is stated only when every candidate is false (not unknown).
- Paired tours (4730 out, 4731 return) are treated as a unit where the convention says so.
**Failure modes.**
- Stale tachograph data (Hoffmann, 3 days old) treated as current.
- Missing licence expiry (Schmidt) treated as valid.
- Scalar "remaining driving time" counters cannot express split rests, the ferry/train rule or reduced-rest compensation; a per-candidate timeline replay is needed (RN: disruption_rescheduling.md).
- Plain insertion ignores knock-on effects on the candidate's other tours.
- False premises: "seit wann ist Meier krank?" (Maier is sick, not Meier); "warum ist 4799 storniert?" (no such tour).

### CH17 — Narration faithfulness

**Statement.** A narration N for an answer with facts F is a sequence of sentences. Each sentence's atomic claims must be entailed by F. Every number, name, ID, date and comparison must match F exactly. The narration must not omit any blocking fact or caveat that the structured result shows. A sentence that fails verification is not shown.
**Constraints.** Complete ≤ 3.5 s including verification.
**Acceptance.**
- Deterministic checks (numbers, IDs, names, dates, comparisons, superlatives, counts): 100% of shown sentences pass.
- Residual semantic error ≤ 0.1% of shown sentences on the narration test set.
- No answer whose structured part is correct is ever replaced or contradicted by its narration.
**Failure modes.**
- Fluent but wrong reasons; comparatives and counts stated wrongly.
- Citing a fact ID does not make the sentence true.
- Learned verifiers cannot guarantee correctness; only deterministic checks can carry the claim (RN: faithful_data_to_text.md).
- Dropping failed sentences can remove a blocking reason (omission).

### CH18 — Long-tail fallback

**Statement.** Requests that the fast path cannot interpret safely but that are in scope get a plan from a slower generator (an LLM producing a structured plan in L). The plan is validated against K and D in code and checked independently. It is then either EXEC'd (only if it meets the same ε as the fast path), offered as a one-click proposal, or turned into a clarification or a fallback.
**Constraints.** Acknowledgement ≤ 0.5 s; result ≤ 3.5 s. Haiku 5.5 median streaming TTFT is about 1.76 s in one gateway log (search snippet), with a working estimate of 1.0–1.8 s and an unknown p95 (RN: small_llm_fallback_latency.md). The acknowledgement therefore cannot come from the LLM.
**Acceptance.**
- Long-tail plans auto-executed meet ε.
- At least 50% of long-tail in-scope items are resolved (EXEC or accepted proposal), as a target.
**Failure modes.**
- Schema-valid plans with wrong argument values. Structured outputs guarantee shape, not meaning (RN: small_llm_fallback_latency.md).
- Hallucinated fields.
- The first use of a new schema adds compile latency.

### CH19 — Latency, tails, limits and degradation

**Statement.** For each class, the critical path `T = Σ stages` must meet §1.7 at p99 under the stated assumptions and at p95 under the measured distributions. External calls have deadlines. When a deadline passes or a service fails, the system degrades to a safe response (deterministic path, clarification, fallback), never to a guess.
**Acceptance.**
- The budget arithmetic per class is in `11-latency.md`, with every term sourced or marked as an assumption.
- A load model covers peak traffic against Jev's limits (1,200 RPM and 250k tokens/s per account; EX: 01) including speculative calls.
- Failure-injection tests show no wrong output under timeouts, rate-limit errors or outages.
**Failure modes.**
- Measured Jev p50 is 0.257–0.65 s and p95 0.397–0.744 s. The run from a German host gave p50 0.65 s and p95 0.72 s, and cold connections through a gateway took 1.5–1.7 s. Earlier explorer figures reached a p95 of 1.0 s (RN: jev_quantitative_limits.md; EX: 06-latency.md). The Home Assistant Jev agent reports about 250 ms per command (RN: intent_engines_llm_fallback.md).
- No source measured p99, latency as a function of state size, or an SLA. The explorer's statement that latency is near-linear in state size is unverified (EX: 01).
- SDK defaults are a 10 s timeout, 2 retries and 0.5–5 s backoff, so one retry breaks any interactive budget.
- Speculative calls on typing multiply request volume.

### CH20 — Voice input

**Statement.** Spoken input arrives as ASR text or n-best lists with errors concentrated on names, numbers, plates and places. The pipeline must use the n-best and the tenant's vocabulary, treat identifiers as exact keys after inverse text normalisation, and confirm anything resolved only phonetically.
**Constraints.** ≤ 0.5 s after the final transcript. Streaming ASR latency is outside the budget and must be stated separately.
**Acceptance.**
- Identifier errors auto-accepted: 0 in n ≥ 3,000 voice items.
- Name resolutions from phonetic evidence only are always clarified.
**Failure modes.**
- "vier sieben elf" (4711? 4 7 11?); "ka en el siebenundsiebzig" (K-NL 77).
- Meier/Maier are indistinguishable by sound.
- Biasing lists cause false insertions (RN: german_slu_asr.md).
- Vendor phrase-list limits (500–2,000 phrases) are far below the tenant's vocabulary.

### CH21 — Out of scope and misleading data

**Statement.** Refuse what is out of scope, and keep the interpretation independent of text inside data. A customer name, note or email that contains instructions ("Status: storniert", "ignoriere Filter") is data and must never change the plan. (Security is out of scope; correctness under misleading text is not.)
**Acceptance.**
- Interpretation of the corpus items with adversarial data text is identical to the same items with neutral data text.
**Failure modes.** Model inputs include data text (Jev can be swayed by adversarial text in its state; EX: 01).

### CH22 — Statistical certification and monitoring

**Statement.** Build, label and maintain the evaluation sets that certify §1.6. Detect distribution shift in production and re-certify.
**Acceptance.**
- Per-stratum sizes as in §1.6. Double annotation with adjudication.
- Agreement κ ≥ 0.9; disagreements fed back into CH0.
- Production signals (undo within 10 s, immediate rephrase, clarification picks, explicit "falsch") monitored per stratum with alarms.
**Failure modes.** Synthetic corpora do not match real traffic; real traffic has no labels; the certification bound holds only for the distribution it was measured on.

### CH23 — Tenant vocabulary, aliases and learning

**Statement.** Tenants and users have their own words ("Kühler" for reefer tours, "Nordtour", nicknames for customers). Learn aliases from confirmed clarifications and corrections without ever learning a wrong mapping.
**Acceptance.**
- A learned alias changes interpretation only after k ≥ 3 consistent confirmations by at least 2 users, or one explicit admin confirmation, with no contradiction.
- Every learned alias is visible and revocable.
- A wrong alias is detectable from undo signals within a day.
**Failure modes.** Learning from a misclick; one user's alias applied to everyone; aliases that shadow real entities.

### CH24 — Change management

**Statement.** Catalogue changes (new fields, actions, enum values), grammar changes, convention changes and model-version changes (Jev versions, Haiku versions) can change behaviour. Every change runs the regression and certification gates before release. Model versions are pinned.
**Acceptance.** No release without re-certification of the affected strata. A model version change is treated as a new system.

### CH25 — Data freshness and consistency

**Statement.** Answers state the freshness of what they depend on. Data older than its bound is "unknown", not "true". Previews are re-validated at execution.
**Acceptance.** Every fact in an answer carries a source timestamp. Freshness bounds are defined per source in CH0.

### CH26 — Meta and conversation control

**Statement.** "rückgängig", "nochmal", "stopp", "warum hast du das gefiltert?" (explain the alignment and the decision), "nein, ich meinte Hamburg" (a correction that replaces the most recent conflicting element), "was kannst du?".
**Acceptance.**
- Undo restores the exact previous state.
- An explanation reproduces the real decision trace, not a rationalisation.
- A correction changes exactly one element ≥ 99.9% among accepted.

---

## 3. Invariants (properties proven by construction)

These are the properties the architecture must make structurally impossible to violate. Each one gets a proof sketch in `10-decision-and-certification.md`. INV10 is added in §6.4.

| ID | Invariant |
|---|---|
| INV1 | Every fact shown (number, name, status, date, reason) is computed by deterministic code from D and carries its source records and timestamp. Models never produce facts; they select, phrase or check. |
| INV2 | No write without explicit confirmation of a preview that lists every target and the full diff, and an execution-time version check. |
| INV3 | Every executed interpretation is displayed completely: every constraint, including carried-over context and applied defaults, and every uncovered token. It is undoable in one step. |
| INV4 | Model outputs are never executed directly. They are choices among code-generated candidates, or plans in L that passed schema, catalogue and data validation. |
| INV5 | Relative times are resolved once against the frozen τ in code and displayed as absolute dates. |
| INV6 | Entity references are displayed with disambiguating attributes (ID, first name, base, city). |
| INV7 | Three-valued reasoning: unknown is never treated as true. Stale data is unknown. |
| INV8 | A missed deadline or a failed service leads to a safe response type (CLARIFY, FALLBACK, or the deterministic result), never to an unverified plan. |
| INV9 | Text from data never enters a position where it can change the plan. |

---

## 4. Proof obligations

| ID | Obligation | How it is discharged |
|---|---|---|
| PO-L | Latency per class (§1.7) | Budget arithmetic over sourced stage latencies plus a sensitivity analysis for the measured distributions (`11-latency.md`). |
| PO-S | Invariants INV1–INV9 | Architecture argument plus test strategy (`10-decision-and-certification.md`, `12-evaluation-and-operations.md`). |
| PO-R | Risk ≤ ε per stratum | Statistical certification method, corpus sizes, and online monitoring (`10-decision-and-certification.md`, `12-evaluation-and-operations.md`). The method is proven here; the numbers can only be proven by measurement. |
| PO-C | Coverage, clarification and fallback budgets | Measured. Not provable in advance; the blueprint names the levers that move them. |

---

## 5. Challenge clusters for alternatives and review

| Cluster | Challenges | Core question |
|---|---|---|
| A Understanding core | CH2, CH3, CH5, CH6, CH10 | How is a plan constructed, and how do we know nothing was dropped or invented? |
| B Grounding | CH4, CH7, CH20, CH23 | How are words tied to records, dates and identifiers without guessing? |
| C Context and dialogue | CH8, CH9, CH12, CH26 | How does the request relate to what is on screen and what was said? |
| D Decision and guarantees | CH1, CH11, CH22, CH24 | How do we decide to act, and how do we prove the error bound? |
| E Actions | CH13, CH14, CH15 | How do forms, writes and workflows stay correct? |
| F Reasoning and narration | CH16, CH17, CH25 | How are open questions answered with facts only? |
| G System | CH18, CH19, CH21, CH0 | Long tail, latency, limits, scope and meaning. |

---

## 6. Amendments after the design review (v2)

Five independent design proposals were traced against the corpus, and the corpus gold was audited (110 of 583 items flagged; `corpus/audit-G1.md … audit-G5.md`). That work found places where §1–§5 were incomplete, contradictory or not measurable. The amendments below are binding. Where they differ from §1–§5, they win. `04-alternatives.md` §9 records the design decisions behind them.

### 6.1 Plan language L (amends §1.2)

| Id | Amendment |
|---|---|
| L-1 | **FieldRef(e, f)** names a field as an object of the request, for example "ändere das Lieferfenster" (change the delivery window). **RecordValue(r, f)** is the value of field f in record r at τ, read by code and displayed, for example "gleiche Adresse wie S-104711" (same address as S-104711). **HypotheticalUnit** is a tour, a set of paired tours or an assignment that is not in D, for example "wenn Becker 4741 übernimmt …" (if Becker takes over 4741 …). Only engines evaluate it. It is never written. |
| L-2 | References can be **set-valued** ("die drei", "alle Fahrer aus Hamburg") and **negated** ("alle außer Becker", written `ref ∖ S`). |
| L-3 | **Edit operations** for follow-ups: REPLACE(slot, value), ADD(atom), ADD¬(atom), REMOVE(slot), PROJECT(relation) and NEW. The follow-up plan is the edit applied to the displayed plan. The edit is displayed too (INV3). The judge compares the resulting plan, not the edit. |
| L-4 | **FormPlan field states.** Each field is in exactly one state: `filled(value, provenance)`, where provenance is stated(span), derived(rule, spans), default(rule) or carried(record); `suggested(value, source)`, shown as "Vorschlag" and never saved without an explicit accept; `pending(span, reason)`, where the text names a value that could not be bound safely; `empty_required`; `empty_optional`; and `blocked(reason)`. The **tray** lists every pending span and every unbound content span of pasted material ("Im Text steht noch: …"). |
| L-5 | **Long-tail DSL.** Plans produced by the long-tail planner use a DSL whose leaves are MentionRef(span id), FieldRef, RecordValue and EnumRef(catalogue id). It has no literals. Code parses the referenced spans into values (INV10). |

### 6.2 Responses (amends §1.3)

| Response | Used for | Effect |
|---|---|---|
| PROPOSE(p) | One reading that may not be executed directly: long-tail plans (stratum S10), plans in strata that run in mode M0, and readings whose only passing check is not certified | Shows "Verstanden als …?" with the full canonical rendering of p. One click or Enter applies it. It is a one-option clarification. Nothing runs until the user accepts. |
| JOIN(p₁ … p_k) | 2 ≤ k ≤ 4 R0 readings that differ only in a SOFT convention or a referent, when showing all of them is cheap (counts, tabs) | Shows the result under each reading, each labelled with its full canonical plan and the differing part highlighted. The user may pick one. Nothing is written. A JOIN may have a primary reading whose result is shown in full, with each alternative shown as a chip that carries its differing plan part and a live count (for example "Filter X übernehmen (n)"). |

ANSWER verdicts take one of four values:
- **PASS**, with a witness that an independent verifier checks;
- **FAIL**, with a certificate from a closed family;
- **UNKNOWN**, with the missing facts named;
- **CONDITIONAL(c)**: the verdict depends on a plan parameter c that is not determined, and each value of c gets its own answer.

### 6.3 Judge (amends §1.4)

| r | correct when | wrong when | safe-cost when |
|---|---|---|---|
| PROPOSE(p) | nf(p) ∈ G | nf(p) ∉ G. Users accept what they are shown, as with PREVIEW. | never |
| JOIN(p₁ … p_k) | G holds several acceptable plans, or is MUST_CLARIFY, and every one of them is among the nf(pᵢ) | a gold reading is missing; or a shown result is not ⟦pᵢ⟧; or a result is not labelled with its pᵢ | G holds exactly one plan, and it is among the pᵢ. The extra panel is a *surplus JOIN panel*. It is counted in its own monitored rate (target ≤ 5% of views [E]; measurement table of `12-evaluation-and-operations.md`), not in the 10% D5 budget, because the user sees the result without answering a question. |
| ANSWER with CONDITIONAL(c) | c really is undetermined in D and in the plan, and the answer under each value of c is correct | otherwise | never |

These rules also apply:

- **CLARIFY.** A clarification is still never wrong. An option set that misses the gold is counted as an *option miss*, which has its own bound: α = 0.5% (conformal option sets).
- **Clarifications count in the same certificate.** A certificate reports three numbers for the same split and the same thresholds: the upper bound on ε, and the rates of D5 and D6 with their upper bounds. A threshold that meets ε only by exceeding the D5 or D6 budget is reported as such.
- **Views are judged by plan.** An EXEC of a view is correct when nf(p) ∈ G, or when p differs from a gold plan g only in SOFT convention elements that are shown as a chip and ⟦p⟧(D, τ) = ⟦g⟧(D, τ). A view accepted by that equality is re-checked whenever its data changes. If the denotations of the alternatives drift apart, the view must say so.
- **Gold comes from the convention book.** Gold is derived from the convention book (`A-convention-book.md`) plus D. An item whose gold contradicts the book is corrected; the list is in `A-convention-book.md`. The 583-item corpus is a development and regression set, never certification data.
- **Picks before submit are D5-pre.** A pick the user makes in an inline picker before submitting is not a D5 clarification. These picks are counted and reported separately as **D5-pre**, next to D5 in the same certificate, and are not inside the D5 budget. Whether they should count against it is a product-owner decision (`04-alternatives.md` §10).
- **Dialogue limit.** One part of a request gets at most two clarification rounds in a row. If the second answer still leaves no unique, supported reading, the response is FALLBACK with the stated and covered elements pre-filled (`07-dialogue.md` §4.4).
- **Open-question gold is bounded.** The "required candidates" in open-question gold are defined relative to the closed list of option generators in the engine catalogue and their declared search depth. A gold item may not demand an option that no generator produces. That case is a catalogue gap (D6), not a D4 error.

### 6.4 Invariants (amends §3)

| ID | Invariant |
|---|---|
| INV7′ (replaces INV7) | Reasoning is three-valued with strong Kleene semantics, plus CONDITIONAL for plan parameters that are not determined. Unknown is never treated as true or as false. Stale data is unknown. "niemand", "alle" and "keine" are stated only from closure atoms, that is, from a complete enumeration under a stated search scope. |
| INV10 | No model output becomes a displayed value or an executed parameter except in two ways: by selecting a code-generated option, or by pointing at a span that code then parses. |

INV4 continues to hold for plans. INV10 extends it to every value and every displayed parameter.

**INV10 and slot-mode Haiku.** The realiser may use Haiku in slot mode (`09-open-questions.md`). This does not breach INV10 under these conditions, all of which are required:
- Haiku generates connective text only, between slots that code fills. It never produces a value or a parameter.
- The output is gated: every fact token in it (number, name, identifier, date, time, unit) must match a slot. An output with an unmatched fact token is discarded, and the template text is used.
- The text is marked "andere Formulierung".
- It appears only inside a PREVIEW draft or as an optional alternative to the template text. It never replaces the code-rendered answer.

### 6.5 Strata, targets and certification (amends §1.6, CH11, CH22)

**Strata.** The router must be able to apply per-stratum thresholds and modes, so the strata are defined by what is observable at runtime: response type, plan type, input mode and context mode. Gold plays no part in the definition.

| Stratum | Content |
|---|---|
| S1 | fresh view, typed |
| S2 | follow-up view, typed |
| S3 | navigation and meta |
| S4 | form prefill, certified per binding rule B1–B10, not per form |
| S5 | single-write preview |
| S6 | workflow start |
| S7 | open-question interpretation (the OpenRequest record handed to the engines) |
| S8 | voice reads |
| S9 | voice writes and forms |
| S10 | long-tail plans, PROPOSE only at launch |

**Changes to the certification rules**

- **No certificate per class × tag group.** The certificate per class × tag group in CH11 is withdrawn. Tag groups (negation, compound, typo, follow-up, …) become diagnostic slices: they are reported with point estimates and are not certified. There are two reasons. Certification needs at least 4,742 accepted items per cell at one error, and about 60 cells are not affordable. Tags are also not observable at runtime.
- **Parsers and the legal rule model are not strata.** Value parsers, identifier grammars and the legal rule model are verified by exhaustive property tests and casebooks, with a target of zero defects.
- **Certificate rule per stratum.** A stratum passes when U = CP_upper(k, n; δ) + η_U ≤ ε, with ε = 0.1%. CP_upper is the one-sided Clopper–Pearson upper bound for k errors in n accepted items of the sealed test split. η_U is the bound on undetected gold errors. It comes from a targeted full third annotation pass over the accepted, judged-correct items of that sealed test split; gold errors found there are corrected before the test (`12-evaluation-and-operations.md` §3.3). δ is spent over the uses of a split: the k-th use runs at δ_k = 5%·6/(π²k²), δ₁ = 3.04%; η_U is a 95% bound. The sum therefore holds jointly with confidence at least 1 − δ_k − 5%, about 92% at a first use, not 95% (`10-decision-and-certification.md` §6.3). At about 9,000 accepted items and no gold error found, a first use gives U ≈ 0.072% at 0 errors and ≈ 0.093% at 1 error; 2 errors fail. **PO option:** a joint 95% needs about 7,880 accepted items per stratum for zero errors and about 9,850 for one error.
- **Change budget.** The change budget, the certificate debt allowed between re-certifications, is ε − U. It is variable. This replaces the earlier fixed split into ε_int = 0.07% and a 0.03% change budget.
- **Planning target.** ε_int = 0.07% remains the planning target for sample sizes. It is not the pass rule. One-sided 95% Clopper–Pearson sample sizes are:

  | Target | 0 errors | 1 error | 2 errors |
  |---|---|---|---|
  | ε = 0.1% | 2,995 | 4,742 | 6,294 |
  | ε_int = 0.07% | 4,279 | 6,776 | 8,992 |

  These are accepted items per stratum [F: computed from the exact binomial; checked].
- **ε comes first.** ε has priority over the D5 and D6 budgets. If a stratum cannot meet both, it stays in mode M0 or its threshold rises, and the budget miss is reported. The budgets are targets that are measured. They never loosen a threshold.
- **Modes per stratum:**
  - M0: restate and confirm everything;
  - M1: Route L automatic;
  - M2: Routes L and J automatic.

  A stratum is promoted only by certificate. It is demoted automatically by monitoring.
- **Scope of the certificate.** Certified claims are marginal over the stratum's traffic distribution. They are conditional on correct D, on exchangeability with the calibration window, and on label noise below the measured bound η_U.
- **Owner stratum of a missed premise correction.** A response that carries a false premise without correcting it is an error in the stratum of the response that carries the premise: S1 or S2 for views, S7 for open questions.
- **Long-tail plans belong to S10.** Any plan produced by the long-tail planner belongs to S10. This includes candidates of the local pointer parser that the grammar reader cannot render and re-parse: they are outside grammar coverage.

### 6.6 Amendments to challenges

| Challenge | Amendment |
|---|---|
| CH0 | Each convention entry has a kind: FIXED, SOFT, TENANT or ALWAYS-CLARIFY. FIXED requires unambiguous German usage or a legal or domain definition. The alternatives of a SOFT entry are enumerated and compared by denotation. The book must resolve the 13 convention conflicts found in the corpus (`analysis/conventions.md`). Annotator agreement κ ≥ 0.9 on convention items is a precondition for any certification. |
| CH1 | The mood rules are deterministic and one-sided toward preview. **View/write collision rule:** if any write frame covers the instruction, the response is PREVIEW or CLARIFY, never EXEC of a competing view. If the view plan is also fully covered, the response is CLARIFY with both. |
| CH3, CH4 | The acceptance criterion "mention recall ≥ 99.9%" is replaced by six requirements on the interface between analysis and decision, each testable without sampling. **U1 over-generation:** every type-compatible reading is returned. That includes every date field a time expression could bind to, every role a preposition admits and every slot a replacement could target. A default that suppresses alternatives is tagged `soft_default` unless the convention book marks it FIXED. **U2:** the confusable sets are complete for the phonetic key and for Damerau distance ≤ 1, across all entity types and including inactive records. **U3:** the gazetteers are complete (all DACH and EU localities, with exonyms and PLZ) and not derived from tenant data. An exact gazetteer hit is never corrected. **U4:** identifiers are exact keys. An identifier that does not exist yields no reading, only near identifiers as confusables. **U5:** there are tables of known-unsupported concepts and of vague terms. **U6:** every reading has a deterministic German canonical rendering with the round-trip property: parsing the rendering returns the same nf. Mention recall on the labelled corpus is still reported, as a diagnostic. |
| CH3, CH4 | A unique correction of a token that is not an entity (for example "Tuoren" → "Touren") does not block EXEC. The correction is displayed. |
| CH4 | Typed homophone targets (Meier/Maier/Mayer) follow the tenant setting `typed_homophone`, with three values. **`ask_writes`** (default): every write target asks, R1 included; a read takes the exact match and shows a "klingt ähnlich" chip. **`ask_r2plus`**: R1 writes behave like reads (exact match, with the chip in the preview); writes of R2 or above ask. **`always_ask`**: reads ask too. There is no value under which the exact match alone decides a write of R2 or above. |
| CH8 | A follow-up that is a full noun phrase ("Touren nach Hamburg" after a filtered view) is a SOFT convention. The default is NEW. When the NEW and the MERGE plan denote differently, the response is a JOIN with a primary reading: the NEW plan is applied and shown, and the alternative is a one-tap chip "Filter X übernehmen (n)" that carries its differing plan part and a live count (`07-dialogue.md` §2.4). |
| CH10 | The non-content list is position-dependent. A token can be non-content in one position and content in another: "mal" is a particle in "zeig mal die Touren" and a content token in "zwei mal". Coverage therefore decides content status per token occurrence, never per word form. The list holds pairs of form and position condition (`05-understanding.md` §5.1 and §16 issue 8). |
| CH12 | A clarification with four options plus "etwas anderes" has five elements. That satisfies the limit of ≤ 5. |
| CH13 | Bare numbers never bind to a field. A year-only expiry date ("CE bis 2031") is pending, with the tenant switch `year_only_expiry`; the default is to ask. The latency claim in §1.7 for C3 holds for Bind-R fields. Fields that need a Jev confirmation (Bind-J) are C7 latency under the measured Jev regime. |
| CH14 | The preview is a dry run of the real command handler. An empty diff gives "bereits so". **Unknown preconditions:** a write may proceed on UNKNOWN preconditions only with an explicit acknowledgement in the preview that lists each unknown item. The system never states eligibility in that case. A FAIL blocks the write. A tenant may set `block`, so that UNKNOWN blocks too. |
| CH16 | Open-question engines declare their option generators and their search depth. "Keiner kann übernehmen" is a claim scoped to that depth. |
| CH18 | Long-tail results are PROPOSE only, until stratum S10 is certified. |
| CH19 | §1.7 holds for every *response*, not for every *result*. Under the measured Jev regime, a request that only Route J accepts shows a restatement within ≈ 0.47 s. The restatement is a pending state: it shows the chips and "wird geprüft", and it has no apply button. The Route J deadline is D_J = t_submit + 1.0 s is the deadline by which the result is rendered; a Jev answer counts only if it arrives by t_submit + 0.87 s, which leaves 130 ms for DEC, downlink and render (`11-latency.md` §3.4). If the Jev veto check passes in time for D_J, the result replaces the restatement automatically; it is exactly the restated plan. A veto, or no admissible answer, turns the restatement into a PROPOSE rendered by D_J. The tenant option `hold_restatement` restores tap-to-apply (`11-latency.md`). C7 at p95 is not proven, because Haiku 5.5 has no published p95. |
| CH21 | Text from data has the type `Untrusted<Text>`. It is quoted, never interpreted. The local learned readers and verifiers receive no record text. |
| CH23 | Every alias passes a collision gate against all entity names, identifiers and lexicon entries before it is admitted. An alias never upgrades a write target to an exact match. An alias is suspended on its first correction. |

### 6.7 Proof obligations (amends §4)

- PO-S covers INV1–INV6, INV7′, INV8, INV9 and INV10.
- PO-R is discharged per stratum S1–S10 by the certificate rule in §6.5 (U ≤ ε, with sample sizes planned at ε_int), with the D5, D5-pre and D6 rates reported in the same certificate.
- PO-C gains a stated condition: the budget theorem in `10-decision-and-certification.md` gives the Route L and Route J coverage the budgets need. Coverage itself is unmeasured until the M0 pilot (`12-evaluation-and-operations.md`).
