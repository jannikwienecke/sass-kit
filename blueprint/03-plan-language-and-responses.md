# 03 — Plan language, responses and the judge

Status: v2. This file is the contract between understanding, execution and evaluation. It gives the plan language L of `00-challenges.md` §1.2 with the extensions of `04-alternatives.md` §9 (M-15), the form states, the long-tail DSL, the normal form, every response type, the risk classes, and the amended judge. Where it differs from 00 §1.2–§1.4, this file is the amendment (§9).

Labels: **[F: source]** is a fact from a file; **[E]** is an estimate. Component names (LA, GR, DEC, …) are those of `02-architecture.md` §2.

---

## 1. Principles

Nothing outside L is executed. No relative value survives into a plan: times are absolute half-open intervals resolved once against the frozen τ (INV5), quantities are in base units, entities are record ids. Every element has a provenance: stated(span), context(mode, turn), default(rule), derived(rule) or alias(id, span). No model writes a value (INV10).

---

## 2. The plan language L

### 2.1 Plan types

| Plan | Fields | Notes |
|---|---|---|
| ViewPlan | `(e, φ, σ, k, π, γ, α)`: entity, filter, sort, limit, projection, grouping, aggregate | as 00 §1.2 |
| EditPlan | `(base, ops[])` | new; follow-ups and corrections (§2.5). Evaluates to a ViewPlan. |
| NavigationPlan | `(target)`: record, list, previous view, named screen | |
| FormPlan | `(action a, fields {name → FieldState}, tray[])` | extended (§3) |
| WritePlan | `(action a, targets T, diff Δ, preconditions Π, risk ρ)` | T is a frozen id set with versions |
| WorkflowPlan | `(workflow w, parameters, first step)` | |
| QueryPlan | `(engine q, args {role → Ref}, hypothetical[], constraints φ, time)` | extended (§2.3, §2.4) |
| MetaPlan | `undo · redo · explain · help · stop · repeat · correct(EditPlan)` | |
| ClarifyPlan | `(question, options O ⊂ L, free_text_allowed)` | one option = PROPOSE |
| RefusePlan | `(reason, alternative)` | |
| CompoundPlan | `(parts [(plan, depends_on?)])` | ordered; executed through the action queue |

### 2.2 Filters

A filter φ is a formula over the fields and relation paths of e.

```
φ     := atom | φ ∧ φ | φ ∨ φ | ¬φ | ∃ r ∈ rel(e): φ | ∄ r ∈ rel(e): φ
atom  := (path, op, value)
op    ∈ { =, ≠, <, ≤, >, ≥, ∈, ∉, between, is_null, not_null, contains }
value := Literal | EntitySet | Interval | User | FieldRef | RecordValue
```

Disjunction is free within one path. Across paths it must come from a named construction or from a SOFT convention alternative: "Rewesendungen von heute" (G2-069) has the gold `customer = K-2002 ∧ (pickup_date = 2026-12-14 ∨ delivery_date = 2026-12-14)`, with either date field alone acceptable when the chip names it.

### 2.3 Values, including the three new kinds

| Value | Form | Example |
|---|---|---|
| Literal | typed: number with base unit, enum member, string | "über 20 t" → `weight > 20000 kg` |
| EntitySet | set of record ids of one type, with a resolution record (§2.4) | "nach Berlin und Hamburg" → `destination ∈ {Berlin, Hamburg}` |
| Interval | `[a, b)` absolute, Europe/Berlin | "KW 2" at τ = 2026-12-14 → `[2027-01-11, 2027-01-18)` |
| User | ι | "meine Touren" |
| **FieldRef** | `FieldRef(path′)`, optionally with an offset in base units | A field compared with another field of the same record or a related record. "Touren, bei denen Fahrer und LKW nicht aus derselben Niederlassung sind" → `(driver.home_base, ≠, FieldRef(vehicle.home_base))` (G5-005). "länger als 3 Tage offen" → `(created_at, <, τ − 3 d)` is a Literal after resolution, not a FieldRef. |
| **RecordValue** | `RecordValue(record_id, field)` | A value read from a named record at τ. "Sendungen mit mehr Paletten als S-104800" → `(pallets, >, RecordValue(S-104800, pallets))` (G5-003). Code reads the value inside the snapshot and shows it in the chip ("> 6 Paletten (wie S-104800)"). The record version joins the read set. |
| **HypotheticalUnit** | `{origin, destination, date, time?: value or FREE, vehicle?: value or FREE}` | A tour that does not exist yet, as an argument of a QueryPlan: "wer könnte heute noch spontan eine Tour Hamburg–Lübeck fahren?" (G3-020), with time and vehicle FREE. Not allowed in a ViewPlan or a WritePlan. |

Why: atoms `(path, op, literal)` cannot express a comparison between two fields, a threshold taken from another record, or a question about a tour that is not in D. Without the extensions such requests would be refused, or a model would have to copy a value into a literal, which INV10 forbids.

**CONDITIONAL.** With a FREE parameter, some rule verdicts depend on a parameter that nobody has fixed. The feasibility kernel then returns CONDITIONAL(c) with the condition ("möglich bei Abfahrt vor 09:30"); each value of the undetermined parameter c gets its own answer (00 §6.2). This differs from UNKNOWN (missing or stale data). INV7 is amended: UNKNOWN is never treated as true, and CONDITIONAL is never shown as an unconditional PASS.

### 2.4 References: tiers, sets and negation

An entity reference is not a bare id. It is a record:

```
Ref { span, candidates: [(record_id, tier, match_kind)], polarity: pos | neg,
      set_valued: bool, resolution: one(record_id) | all_of(tier) | open }
tier: exact_id > exact_name > orthographic (ü/ue, ı/i, ł/l) > typo > phonetic > context
```

- `resolution = one` when exactly one candidate is strong under the rules of `06-grounding.md`, or after a user pick.
- **Set-valued references.** `resolution = all_of(tier)` denotes every candidate down to the given tier. It is produced only by (a) coordination ("REWE und Edeka"), (b) a plural or quantified mention ("alle Müllers"), or (c) a convention entry that defines the mention as a set for that entity and field. A singular mention with several candidates is `open`, and an `open` reference makes the reading ambiguous in kind `referent`; it is never silently widened to a set. "Sendungen nach Neustadt" (G2-053, G5-017 corrected) is therefore a question or a JOIN over the Neustadts that have rows, not an unannounced union.
- **Negated references.** With `polarity = neg` the reference denotes the union of candidates down to the orthographic tier, and the atom uses ∉. "aber nicht Müller" (G3-016) excludes D-101, D-102 and D-103 (Mueller). The cost is asymmetric: excluding one record too few shows a candidate the user ruled out. Phonetic neighbours are listed in a chip, not excluded.
- A plan stores the resolved id set. The Ref record is kept beside it as provenance (INV6).

### 2.5 Edit operations for follow-ups

A follow-up does not restate the request. It is represented as an EditPlan over a base view, so that what the user changed is explicit and can be judged.

```
EditPlan { base: view_id (current view, or a view in h), ops: [Op] }
Op := ADD(atom)                       # "nur die mit ADR"
    | REPLACE(slot, value)            # "und morgen?"  → REPLACE(date, [2026-12-15, 2026-12-16))
    | REMOVE(slot | atom)             # "egal welcher Kunde"
    | NEGATE(atom)                    # "nein, die ohne Fahrer"
    | SWAPROLE(path → path′)          # "nicht nach, von" → SWAPROLE(destination → origin)
    | WIDEN(slot, value)              # "auch Hamburg" → destination ∈ {Berlin, Hamburg}
    | PROJECT(e′, relation)           # "und die Fahrer dazu?" → drivers ∃ tour ∈ base
    | SORT(σ) | LIMIT(k) | AGG(α) | GROUP(γ)
    | RESTRICT(ids)                   # "davon die ersten drei", selection
```

Semantics: `apply(V_base, ops)` is a ViewPlan. The EditPlan carries provenance `context(mode, from_turn)` on every element it keeps. A slot is a (path, role) pair; REPLACE requires that exactly one atom of the base occupies the slot, otherwise the reading is ambiguous in kind `mode`. `correct(EditPlan)` in a MetaPlan is the same mechanism applied to the previous request ("nein, ich meinte Hamburg" → one REPLACE; CH26).

Whether an utterance is an edit or a new request is a convention. A full noun phrase on the same entity ("alle Sendungen …") is a new request by the SOFT convention C-FOLLOW-NP (`A-convention-book.md`). Both alternatives are computed. If they denote the same rows, the response covers both. If they differ, the response is a JOIN with a primary reading (§6.6): the new-request plan is applied and shown, and each dropped filter is a one-tap count chip "Filter X übernehmen (n)" that shows the differing plan part and the live count of the alternative.

Cost: under 0.1 ms [E]. Failure: a wrong base (the screen changed between reading and submitting). Detector: the `view_id` and its version are part of the request; a mismatch blocks automatic execution (`07-dialogue.md`).

---

## 3. FormPlan: field states and the tray

Each field of an opened form is in exactly one state.

| State | Meaning | Rendered as | Counts as prefilled for ε |
|---|---|---|---|
| `filled(v, prov)` | Bind-R. prov ∈ stated(span) · derived(rule, span) · default(rule) · copied(record, field) · alias(id, span) | value in the field, with a chip showing source span and rule: «bis 03/2031 → 31.03.2031 (Monatsende)» | yes |
| `suggested(v, span)` | Bind-J (rule plus Jev confirmation) or Bind-H (Haiku and Jev agree on pasted prose) | value in the field with the mark "Vorschlag" and the source span | yes |
| `pending(cands, reason)` | the value is Partial or Ambiguous, or two or more spans compete, or a span without a cue fits two or more fields | empty field; candidate chips under it; one tap fills | no; the candidate set must contain the gold value |
| `empty_required` | no evidence; the field is required | empty, highlighted | no |
| `empty_optional` | no evidence | empty | no |
| `blocked(v, violation)` | a stated value violates a hard rule | value shown in red with the rule; save disabled until resolved | yes (the value is shown) |

**The tray ("Nicht zugeordnet").** Every value-bearing span of the instruction or the payload that no field consumed appears in the tray with a reason: "kein Feld: Gitterboxen", "zitierte ältere Nachricht", "Absender", "Kundenreferenz?". A tray item can be placed into a field by the user. That is an explicit user act, and an evidence event for alias learning.

Why these states: the 00 FormPlan could not express "the user said something here, but it does not determine a value". Examples against the corrected gold:

- "neuer Kunde Holzhandel Brandt, Neustadt, Tel 04561 123" (G4-013): name `filled(stated)`, phone `filled(stated)`, city `pending([Neustadt in Holstein, an der Weinstraße, bei Coburg, …], place ambiguous)`. The area code may order the candidates; it never fills.
- A date said without "Abholung" or "Lieferung" on a new shipment (G4-019, G4-027, G4-037 corrected): pickup_date and delivery_date both `pending([2026-12-16], field not stated)`.
- "CE bis 2031": expiry `pending` with reason "nur Jahr", because a filled 31.12.2031 is a value the user did not say. The tenant switch `year_only_expiry = ask | year_end_marked` (default ask) can change this (`04-alternatives.md` §9.3).

Every content token of the instruction and every value-bearing span of the payload ends in a field state, the tray, or the action itself.

An opened form is **EXEC(FormPlan)** of risk R0: nothing is saved. Saving is a WritePlan and goes through PREVIEW.

---

## 4. The long-tail DSL

The long-tail planner (LT) emits plans in a restricted language. Its defining property: **it has no literals.**

```
Plan  := View  { entity, atoms[], sort?, limit?, aggregate?, carry_screen_filters: bool }
       | Query { engine_id, args { role → MentionRef | ScreenRef | HypotheticalUnit } }
       | Unsupported { reason_code, uncovered: [MentionRef] }
Atom  := { path ∈ K, op ∈ K,
           value: MentionRef | FieldRef | RecordValue(MentionRef, field) | EnumRef,
           quantifier?: exists | not_exists, negated?: bool, licensed_by: [TokenRef] }
```

| Reference | Points to | Who computed the value |
|---|---|---|
| MentionRef | a mention in the deterministic lattice of LA | code: the lattice already holds the resolved candidates, the parsed quantity, the interval against τ |
| FieldRef | a path in the catalogue K | — |
| RecordValue | a field of the record that a MentionRef resolves to | code reads it in the snapshot |
| EnumRef | an enum member in K | — |
| ScreenRef | the open record, the selection, or visible row k | code |
| TokenRef | a token of the utterance | — |

A HypotheticalUnit in the DSL has MentionRefs or FREE in its slots. Forms, writes and workflows are not expressible: the long tail proposes views and questions only. This is a coverage limit of the launch. A rare phrasing of a write that GR does not cover goes to LP against the action frames and, if LP's plan validates, leads to a PREVIEW (through a PROPOSE while S10 is proposal-only). Otherwise the response is FALLBACK with the manual form prefilled from the stated, covered elements (`02-architecture.md` §6, C4).

Not expressible, by design: a world-knowledge expansion ("Richtung Osten" → Berlin, Leipzig; G5-008) or an invented threshold ("die großen" → more than 10 pallets; G5-025). The model has no token for "Berlin" or "10".

**Validator** (code, < 5 ms [E]):

1. Schema and catalogue: paths and operators exist and are type-compatible.
2. Grounding: every reference resolves; a mention that is `open` forces CLARIFY.
3. Licensing: the token governing a mention must license the chosen path in a table ("nach" → destination; "über" + place → `stops.place`; "über" + quantity → `>`). `destination = Koblenz` for "Touren über Koblenz" is rejected (G5-002).
4. Coverage: every content token is consumed by an atom, a licensing token, the entity, or a carry-over. Uncovered tokens block execution and are displayed.
5. Polarity: negation and quantifier polarity from the deterministic analysis must equal the plan's `negated` and `quantifier`.

A validated DSL plan is compiled to L, normalised, and rendered by the canonical renderer. It is returned as PROPOSE. It becomes EXEC only if stratum S10 is certified and the product owner allows it (`04-alternatives.md` §10, decision 2).

Correctness: a validated plan can still be wrong in structure (a wrong path that the licensing table also admits, a wrong engine). It cannot contain an ungrounded value, drop a content token unseen, or flip a negation. The remaining risk is carried by the user's tap on a restatement and is measured in S10. Latency: `11-latency.md`.

---

## 5. Normal form and equivalence

### 5.1 nf

`nf(p)` is computed by code and is unique for each plan up to the rules below.

1. **Values.** Units to base units. Intervals half-open, in UTC instants with the Berlin civil dates kept for display. Enum members by catalogue id. Entity sets as sorted id sets. RecordValue and FieldRef are kept symbolic; they are **not** replaced by the value read, because the plan's meaning is the comparison, not today's number.
2. **Atoms.** On one path, a disjunction of equalities becomes ∈; a conjunction of inequalities becomes `between` where both bounds exist; `¬(x = v)` becomes `x ≠ v`; `¬(x ∈ S)` becomes `x ∉ S`; `¬is_null` becomes `not_null`.
3. **Formula.** Double negation removed. Negation pushed to atoms and quantifiers (`¬∃` becomes `∄`). Nested conjunctions and disjunctions flattened. Duplicate atoms removed. Atoms sorted by (path, op, value). Cross-path disjunctions kept as sorted clause sets.
4. **Paths.** Catalogue-declared synonyms of a path are replaced by the canonical path (for example a denormalised `customer_name` by `customer`).
5. **View parameters.** Default sort, default projection and "no limit" are written explicitly, so that a plan stating the default equals a plan omitting it.
6. **EditPlan.** `nf(EditPlan) = nf(apply(V_base, ops))`. The op list is kept beside the nf as provenance.
7. **Other plans.** FormPlan: fields sorted by name with state and normalised value, candidate sets and tray sorted. WritePlan: sorted target id set with versions, Δ as sorted (record, field, before, after) including derived changes. QueryPlan: engine id, nf of each Ref, hypothetical units with FREE kept.

nf does **not** apply semantic simplification that depends on data (for example removing an atom because all rows satisfy it today).

Cost: under 0.2 ms per plan [E]. Failure: two plans that mean the same get different nf, so the judge calls a correct result wrong and DEC asks a needless question. Detector: the round-trip property test of `02-architecture.md` §5.1 (U6), and a property test that random logically equivalent rewritings of sampled plans have equal nf.

### 5.2 The equivalence used by the judge

Two plans are equivalent, p ≡ p′, iff `nf(p) = nf(p′)`. This is equivalence of meaning for every data state, not equality of today's result.

Views are therefore judged **at plan level**, not at row level. A view whose rows happen to equal the gold's rows on today's D, but whose plan differs, is not correct. The view persists and refreshes as data changes, the next follow-up edits the plan and not the rows, and the chips would state a filter the user did not ask for. Conversely, a correct plan stays correct when a row list in the gold is stale or incomplete.

Denotation equality has one sanctioned use, inside the system and not in the judge: under M-5, when all surviving readings have equal denotation digests on the snapshot, DEC may show one result that covers them. That response is formally a JOIN with one panel (§6.6), and the judge treats it as a JOIN.

---

## 6. Responses

Every response uses the envelope of `02-architecture.md` §5.5. This section fixes the body of each type and what the user can do with it. In all types, every constraint, carry-over and default is a chip, every uncovered token is listed as "nicht berücksichtigt: …" (INV3), entities carry disambiguating attributes (INV6), and times are absolute dates (INV5).

### 6.1 EXEC(p)

For R0 plans only: views, navigation, opened forms, started workflow instances, meta.

| Content | |
|---|---|
| Result | the view (rows, aggregates), the opened record, the form with its field states and tray, or the workflow's step-1 scope panel |
| Chips | one per element of p with provenance; removable chips for carried-over and default elements; "gelernt: …" on alias-resolved elements; a similarity chip when a typed name has phonetic neighbours ("Schmidt · klingt ähnlich: Schmitt, Schmid", G1-036 corrected); a correction note when a unique correction of a non-entity token was applied ("Tuoren → Touren") |
| Undo handle | restores the exact previous state in one step |

User actions: remove or change a chip (an edit, executed as a new request with one op), undo, "warum?" (replays the decision trace), continue.

**Corrected tokens.** A unique correction of a token that is not an entity ("Tuoren" → "Touren") does not block EXEC. The correction is displayed, as a chip or an inline note. Uniqueness is defined in `06-grounding.md` §5.5. A corrected entity token is a different case: it follows the match kinds of `06-grounding.md` and is never strong.

### 6.2 PREVIEW(p)

For R1–R3 WritePlans and workflow write steps. Nothing changes until the user confirms.

| Content | |
|---|---|
| Targets | every target with disambiguating attributes; for bulk, all rows (virtualised above 50) with counts by from-state, and excluded rows with reasons |
| Diff | before and after of every changed field, including derived changes |
| Cascade and side effects | linked records touched; outbox messages that would be created |
| Rule results | every rule of the action's rule set: ok, warning, blocking (FAIL), unknown |
| Acknowledgements | one item per UNKNOWN precondition, naming the missing datum ("Lenkzeit nicht prüfbar: Tachodaten vom 11.12."); each must be acknowledged separately before confirm is enabled |
| Undo capability | inverse, compensation, or "nicht rückgängig zu machen" |
| Token | absent if any result is blocking. With UNKNOWN preconditions it is issued only after every acknowledgement item is ticked |

User actions: confirm (commit with version check), cancel, edit a value (new dry run), choose an offered alternative, or, for authorised roles, override with a reason. By voice, R2 and R3 previews are read back and need an explicit "ja" or a tap.

**UNKNOWN preconditions.** A FAIL blocks the write. An UNKNOWN precondition does not pass and does not block by default: the write may proceed only after an explicit, itemised acknowledgement in the preview. The preview never states that the target is eligible; it states what could not be checked (INV7′). The tenant may set a precondition to `block`; then UNKNOWN removes the confirm control like a FAIL (`A-convention-book.md`, `unknown_on_assign`; `08-forms-writes-workflows.md`).

### 6.3 ANSWER(F, N)

For open questions.

| Content | |
|---|---|
| Status header | what was asked, as understood (engine, arguments, interval, conventions used), and the freshness of the data used |
| Facts F | the answer graph's atoms: facts with source and timestamp, verdicts PASS / FAIL / UNKNOWN / CONDITIONAL with the deciding rule or missing datum, closures ("niemand", "alle") only over full enumerations |
| Obligations | every blocker, caveat, premise correction, freshness note and data-quality flag the graph marks as obligatory |
| Text N | sentences rendered by templates from atoms; no model text on the default path |
| Actions | buttons carrying pre-validated plans; a tap opens a PREVIEW (writes) or executes (R0) |

User actions: tap an action; ask a follow-up onto the graph ("warum nicht Schmidt?").

### 6.4 CLARIFY(q, O)

| Content | |
|---|---|
| Question | one line naming the ambiguity kind: "Welcher Meier?", "Welches Datum?", "Ziel oder Start?" |
| Options | at most 4, plus "etwas anderes": 5 elements, the limit of 00 CH12; each is a complete plan in canonical rendering with the differing part emphasised, disambiguating attributes and, where available, the live count ("3 Touren", "bereits krank seit 12.12.") |
| No default | no option is pre-selected |
| "immer so" | where the ambiguity is a SOFT convention, an offer to store the pick as a user-scope convention, visible and revocable |

The option set is built by the conformal rule of `10-decision-and-certification.md` (gold in O with probability ≥ 99.5%). No result of any option is shown before the pick. User actions: pick by tap, key 1–4 or voice; type free text; ignore. A pick executes (R0) or opens the preview (R1–R3), which needs its own confirmation. At most two consecutive clarification rounds per request part, then FALLBACK (`07-dialogue.md` §4.4).

### 6.5 PROPOSE(p)

A clarification with exactly one option: **"Verstanden als: ⟨canonical rendering of p⟩ ?"**

| Content | |
|---|---|
| Restatement | the canonical rendering of p with all chips, exactly as an EXEC would show them |
| No result | no rows, no diff, no facts of p are shown |
| Reason line (optional) | a neutral note when a missing signal caused the question ("Prüfung nicht rechtzeitig") |
| Buttons | "Ja" (one tap or Enter), "Ändern" (chips become editable), free text |

Used when: the stratum is in M0; Route J's conditions hold but Jev vetoed or did not answer in time for D_J; a local witness contradicts a unique reading; a read whose target matched only by `partial_id` (§7); every long-tail plan at launch. User actions: accept (then EXEC for R0, or PREVIEW for a write), edit, rephrase. A PROPOSE counts as D5 and against the 10% budget.

**Pending restatement (Route J).** When only Route J can accept and the Jev answer is not in at t_submit + 340 ms, the user first sees a *pending restatement*, by 0.47 s. It is not a PROPOSE and not a response type of its own; it is a state of the intended response (`02-architecture.md` §4.3 and §5.5).

| State | Shown | Next |
|---|---|---|
| pending | the restatement and chips as above, the note "wird geprüft", **no apply button**, no result | waits for the Jev veto; the answer is admissible until t_submit + 0.87 s so that the outcome is rendered by D_J = t_submit + 1.0 s |
| passed (Jev pass in time for D_J) | the result of p, on its own, in place of the restatement | the response is the EXEC, PREVIEW or ANSWER of p; it is judged as such and is not D5 |
| vetoed, or no answer by t_submit + 0.87 s | the PROPOSE card with its buttons and the reason line | a PROPOSE; counts as D5 |

The result that appears is exactly the plan already on screen. No button exists before the outcome is known, so a late signal cannot change what a tap applies. Once a PROPOSE card is shown, no later signal replaces it. The tenant option `hold_restatement` restores tap-to-apply: the first response is then a PROPOSE card and a Jev pass only pre-loads the result (`04-alternatives.md` §9.5). Cost: under the measured Jev latency the Route-J-only share gets its result at about 0.6–0.9 s, a stated miss of the 0.5 s target (`11-latency.md` §3.4).

### 6.6 JOIN(R, panels)

One response that is correct under each of several readings and shows each of them.

| Content | |
|---|---|
| Header | states that the request has several readings and names the dimension ("«von heute»: Lieferung oder Abholung") |
| One panel per reading | labelled with the reading's canonical rendering; contains that reading's own complete result, computed for that reading alone |
| Counts | per panel, in the label |
| Primary reading (optional) | one reading may be primary: its plan is applied and its result shown as the view. Each alternative is then a **count chip** ("Filter X übernehmen (n)") that shows the differing plan part and the live count of the alternative. One tap applies the alternative |
| Narrowing | one tap on a panel label makes that reading the current view (an EXEC with normal chips) and may be stored with "immer so" |

Forms of JOIN:

| Form | Use | Example |
|---|---|---|
| Tabs | two or three readings of a view that differ in one element | "Rewesendungen von heute" → "Lieferung heute (n) · Abholung heute (m)" (G2-069) |
| Union view with per-referent breakdown | readings differ only in the referent of one slot | "Touren von Müller" → rows grouped under Stefan (D-101), Sven (D-102), Jan Mueller (D-103), each with count |
| Jump list | navigation to a name with several records | record links with attributes |
| Dual-fact answer | a question whose exact-match reading fails its premise while a neighbour satisfies it | "seit wann ist Meier krank?" (G3-042): "Thomas Meier (D-104) ist nicht krank. Tobias Maier (D-105) ist seit 12.12.2026 krank." |
| Answer plus offered action | a question that could be a command | "kann Becker 4741 übernehmen?" → the feasibility answer plus the button "Zuweisung vorbereiten" |
| Single panel with equivalence chip | all surviving readings have equal denotation | one result; chip "Liefer- oder Abholdatum: gleiches Ergebnis" |
| Primary reading with count chips | a SOFT convention with a default, whose alternative denotes differently | "Touren über Koblenz" on tours of 15.12. (G5-002): the new-request rows are shown; chip "Filter Datum 15.12. übernehmen (1)". Gold: "JOIN, both shown" |

Constraints: R0 only. At most 4 readings (00 §6.2); more become a CLARIFY. A union is never shown without its breakdown. A primary reading is allowed only where the convention book names a default (a SOFT entry); the chip must carry the differing plan part and a count computed by DL on the same snapshot, otherwise the alternative counts as not shown. User actions: read, narrow, undo.

### 6.7 FALLBACK(reason, partial)

| Content | |
|---|---|
| Statement | true and checkable: "Für «…» habe ich keine Aktion gefunden" or "Das habe ich nicht sicher verstanden". Never "nicht möglich". |
| Understood parts | the covered elements as chips and entity links |
| Manual path | the nearest list, form or screen, pre-filled only with stated, covered elements |

User actions: use the manual path, rephrase.

### 6.8 REFUSE(reason)

| Content | |
|---|---|
| Statement | names the capability from the known-unsupported table: "Wetterauskünfte gibt es hier nicht." |
| Alternative | the nearest supported offer, if the table has one ("Aufgabe anlegen?") |

Issued only with positive evidence (`02-architecture.md` §6, C9). In a compound request, REFUSE or "nicht unterstützt" is the status of one part; the other parts proceed.

---

## 7. Risk classes and the responses they allow

The risk class is a property of the action in the catalogue. No model assigns it.

| Class | Actions | Shows an interpretation without a question as | Confirmation | JOIN | By voice |
|---|---|---|---|---|---|
| R0 | views, navigation, open form, edit an unsaved form, draft, start a workflow instance, meta, open questions | EXEC or ANSWER | none; undo in one step | allowed | as typed; a name resolved only phonetically is asked |
| R1 | create task or reminder, add note, phone number | PREVIEW | one key | not allowed | PREVIEW with read-back optional |
| R2 | assignment, status, dates, master data, saving a create form, bulk of these | PREVIEW with full diff and rule results | explicit | not allowed | read-back and explicit "ja" or tap |
| R3 | cancel, delete, cascades, anything external (send, notify, subcontract), any action with undo = none | PREVIEW with impact (cascade, outbox, "nicht rückgängig") | explicit; the confirm control names the target | not allowed | voice alone is never sufficient without read-back and explicit "ja" |

Rules across classes:

- CLARIFY, PROPOSE, FALLBACK and REFUSE are allowed for every class.
- A JOIN may contain an offered action of class R1–R3 only as a button that leads to a PREVIEW. Two write readings are never joined; they are a CLARIFY.
- A typed surname with an exact match and phonetic neighbours follows the tenant setting `typed_homophone` (`A-convention-book.md`, C-REF-HOMOPHONE):

  | Value | Reads | R1 writes | R2 and R3 writes |
  |---|---|---|---|
  | `ask_writes` (default) | exact match plus a "klingt ähnlich" chip | ask | ask |
  | `ask_r2plus` | exact match plus the chip | like reads: exact match, with the chip in the preview | ask |
  | `always_ask` | ask | ask | ask |

  No value lets the exact match alone decide a write of R2 or above. "Meier krank" (G1-108) is CLARIFY.
- A read whose target matched only by `partial_id` ("Zeig mir den 220", G2-046) is a one-option PROPOSE by default. The tenant setting `partial_id_reads` ∈ {`propose` (default), `open_if_unique`} may open a unique match directly (`A-convention-book.md`, C-REF-PARTIAL-ID). A write on a `partial_id` target always asks.
- A unique correction of a non-entity token does not block EXEC; the correction is displayed (§6.1). "Maier ist krank" for a driver who is already sick (G2-118) is an ANSWER "bereits so" from the empty diff.
- Modes: in M0 every automatic EXEC, PREVIEW and ANSWER of the stratum is preceded by a PROPOSE.

---

## 8. Gold and the amended judge

### 8.1 Gold

For an item x the gold is authored blind, in L, by two annotators in a plan builder (`12-evaluation-and-operations.md`). It has this form:

```
G(x) = { A: set of acceptable plans in nf            # any one is a correct single interpretation; may be empty
         M: set of readings that must be distinguished  # |M| ≥ 2 means the item is genuinely ambiguous
         display: required chips, warnings, caveats
         answer?: required facts, required exclusions with reasons, required caveats   # open questions
         form?: per field the required state; must-stay-empty set; required tray items
         scope: in | OUT_OF_SCOPE | UNSUPPORTED_PART(spans) }
```

M holds the *surviving* gold readings: those a competent dispatcher could mean, after the eliminations the convention book licenses (slot type, premise, no-op). For "Verschieb die 4741 auf nächsten Mittwoch" (G2-093), M is empty and A holds the move to 23.12., because the 16.12. reading is a no-op. For "Leg 4750 auf nächsten Freitag" (G5-088), M holds both dates.

### 8.2 The judge

J(x, r) returns **correct**, **wrong** or **safe-cost**.

| r | correct iff | wrong iff | safe-cost iff |
|---|---|---|---|
| EXEC(p), PREVIEW(p) | M is empty and nf(p) ∈ A, and the required display elements are present. For a PREVIEW also: targets and diff equal the gold's. | otherwise — including nf(p) ∈ A while \|M\| ≥ 2 and only one reading is shown without disclosure | never |
| EXEC(FormPlan) | every filled or suggested value equals the gold; no must-stay-empty field is filled; every pending candidate set contains the gold value; required tray items are present | a wrong or invented filled or suggested value; a must-stay-empty field filled | a gold-filled field left empty or pending (cost, counted as form recall) |
| ANSWER(F, N) | F holds every required fact and exclusion; every claim in N is entailed by F; required caveats shown. A CONDITIONAL(c) verdict is correct only if c really is undetermined in D and in the plan, and the answer under each value of c is correct | any claim false; a required exclusion or caveat missing; CONDITIONAL or UNKNOWN shown as PASS | never |
| JOIN(R, panels) | the gold holds several readings (\|M\| ≥ 2, or A holds several acceptable plans that rest on a SOFT convention) and **every surviving gold reading is shown**: each has a panel, or a count chip beside a primary reading, labelled with its rendering, and the content is correct for that reading alone; every other panel is correct for its own label | a gold reading has no panel or chip; any panel's content or any chip's count is wrong for its label; a union without breakdown | M is empty, A holds exactly one plan, and that plan is among the shown readings. The extra readings are surplus: a cost, not an error, because each is labelled and correct for its label (00 §6.3) |
| CLARIFY(q, O) | \|M\| ≥ 2 and O ⊇ M | **never** | M is empty (an unnecessary question); or O misses the gold (the user must rephrase). Both count as D5; the second also counts against option recall (α = 0.5%) |
| PROPOSE(p) | nf(p) ∈ A | nf(p) ∉ A. Users accept what they are shown, as with PREVIEW (00 §6.3) | never. A PROPOSE counts as D5 whether or not it is correct |
| FALLBACK | — | never | always (D6 if the request is in scope) |
| REFUSE | scope is OUT_OF_SCOPE | it claims "not possible" for something the product supports | otherwise |

A compound response is correct iff every part is correct or safe-cost and no part is missing; it is wrong if any part is wrong or silently dropped.

### 8.3 Why CLARIFY is never wrong, and why that is not a loophole

A question shows no result, so it cannot show a wrong one. But a system that always asks would score zero errors. **The clarification rate is part of the same certificate as ε.** For each stratum the certificate reports, on the same sealed test split and with the same confidence: (a) the upper bound on wrong among shown, (b) the D5 rate (CLARIFY and PROPOSE over in-scope requests) with its interval, split into necessary (|M| ≥ 2) and unnecessary, and next to it **D5-pre**, the rate of picks made in the inline picker before submit, which is reported separately and is not inside the 10% budget, (c) the D6 rate, and (d) option recall. A stratum's certificate is incomplete without all four. ε has priority (`04-alternatives.md` §9.4 point 5): a stratum that meets ε but exceeds the 10% D5 budget may run, and is reported as over budget; a stratum never trades ε for fewer questions.

PROPOSE is not covered by this argument. A user may accept a restatement without reading it, so a PROPOSE whose single option is not a gold plan is **wrong** in its stratum (00 §6.3), like a wrong PREVIEW. The accepted plan is then displayed in full and is undoable (R0), or previewed and judged again (R1–R3).

Surplus JOIN readings (the safe-cost case of the JOIN row) are a monitored rate per stratum, with a target of ≤ 5% of views [E] (`12-evaluation-and-operations.md`).

### 8.4 Corrected golds

The corpus gold was audited; 110 of 583 items were flagged and 13 convention conflicts found [F: 04-alternatives §9.1]. Certification uses the corrected gold only. The corrections follow from this file's definitions:

| Pattern | Items (examples) | Corrected gold |
|---|---|---|
| Read with a typed exact surname and phonetic neighbours | G1-036 | A = view for D-111 with similarity chip; M empty. Asking is unnecessary for reads, required for writes under the default `ask_writes` (G1-108). |
| Bare date on shipments | G1-002, G1-089, G2-069, G2-125 | SOFT: A holds pickup, delivery and the disjunction, each with the chip; a JOIN with both panels is correct. |
| Full noun phrase follow-up | G2-004, G2-007, G2-020, G1-016, G5-002 | C-FOLLOW-NP: A holds the new-request plan and the carried plan with the "übernommen" chip. Where the two denote differently, the gold response is "JOIN, both shown": the new-request rows plus the count chip of the carried plan (G5-002). |
| Read by a partial identifier | G2-046 | PROPOSE with the unique suffix match as the one option (default `partial_id_reads = propose`). |
| Ambiguous place | G2-053, G5-017, G2-131 | M = the candidate places that occur in the data, stated generically; hedged "no (yes if …)" golds are replaced by one value. |
| Date without field on a new record | G4-019, G4-027, G4-037 | both date fields pending with the parsed date as candidate; must-stay-empty for filled states. |
| Hard-coded counts from the excerpt | G2-003, G2-011, G2-144 | required facts are stated as query results, judged at plan level. |

A member of A that rests on a SOFT convention is correct only with its required chip.

---

## 9. Amendments to 00 made by this file

§1.2: FieldRef, RecordValue, HypotheticalUnit; references with tier, polarity and set-valuedness; EditPlan and CompoundPlan; six form field states and the tray; the nf rules of §5.1. §1.3: PROPOSE and JOIN, including a JOIN with a primary reading and count chips, and the pending restatement of Route J. §1.4: gold with A and M; the JOIN, PROPOSE and FormPlan rows; D5 in the same certificate, with D5-pre beside it; plan-level judging of views. §3: CONDITIONAL in INV7′; INV10. 00 §6 now carries these amendments and wins where the wording differs.

---

## 10. Open issues for integration

1. **Surplus JOIN panels.** Resolved (integration log 02/03 item 5): a monitored rate with a target of ≤ 5% of views [E] (§8.3). Product-owner decision 1 in `04-alternatives.md` §10 (are joins acceptable at all) stays open.
2. **Accepted non-gold proposals.** Resolved (integration log 02/03 item 5; 00 §6.3): a PROPOSE whose plan is not gold is wrong in its stratum (§8.2).
3. **Over-budget strata.** Resolved (integration log 02/03 item 6; 00 §6.5): intended. ε has priority and the budget miss is reported.
4. **R1 writes.** Resolved (integration log 02/03 item 3): PREVIEW with one-key confirmation; "immediate with undo" is excluded by INV2.
5. **Writes in the long tail.** Resolved (integration log 02/03 item 7): accepted as a launch coverage limit (§4).
6. **Late signals and the restatement.** Resolved (ID-1): pending restatement, D_J = t_submit + 1.0 s, veto or deadline → PROPOSE, tenant option `hold_restatement` (§6.5).
7. **JOIN with a primary reading.** Resolved (ID-9): allowed, with alternatives as count chips (§6.6); G5-002 gold is "JOIN, both shown".
8. **Typed homophones.** Resolved (ID-4): `typed_homophone` ∈ {`ask_writes`, `ask_r2plus`, `always_ask`} (§7).
9. **UNKNOWN preconditions in a PREVIEW.** Resolved (ID-10): itemised acknowledgement; FAIL blocks; tenant may set `block` (§6.2).
10. **Examples G5-003, G5-005, G3-020** show plan shape only; their audits mark the data as underspecified.
