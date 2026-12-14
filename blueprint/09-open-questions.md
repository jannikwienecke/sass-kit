# 09 — Open questions: engines, feasibility kernel, certificates, answers and the long tail

Scope: request classes C6 (open question) and C7 (unusual but in scope); challenges CH16, CH17, CH18, CH25 and the data side of CH21. Components: EN (engines, kernel F, answer graph), RL (realiser), LT (long-tail planner), and the parts of DL, JV and AU they use. The decision record is 04-alternatives §9: M-10 (proof-carrying open answers), M-13 (long tail without literals) and the §9.3 resolution on narration.

Labels: **[F: source]** is a fact from a named file. **[E]** is an estimate that has not been measured. Section 17 names the measurement that replaces each estimate.

---

## 1. Summary of the design

1. An open question is answered by a **typed engine that returns a proof object**, the *answer graph*. No model writes an answer.
2. Every verdict is **three-valued and carries a certificate**. PASS carries a witness schedule checked by a second program. FAIL carries a violated inequality from a closed family F1–F8. Every other case is UNKNOWN.
3. **CONDITIONAL** separates "the plan is not yet fixed" from "the world is unknown". The first becomes a stated condition. The second is never treated as true.
4. The German text comes from a **total, deterministic realiser** over the graph and a code-derived *obligation list*. Nothing blocking can be omitted and nothing can be invented.
5. **C6 narration is template-only by default** (04-alternatives §9.3). Haiku writes only in slot mode, only on request, as "andere Formulierung": connective text between code-filled slots, gated, and shown only inside a PREVIEW draft or as an optional alternative (§10; 00-challenges §6.4). Haiku is never required for completeness.
6. For C7 the residue path is LP local reader (about 0.3 s) → Haiku 5.5 emitting a DSL **without literals** → FALLBACK. Every long-tail plan is a one-option PROPOSE until stratum S10 is certified.
7. False premises are caught by a status header, typed presupposition checks and an empty-result diagnosis.
8. Free text from data is `Untrusted<Text>`: quoted, and never an input to a rule, a ranking or a planning model.
9. Disruptions are **pre-answered** in the background, so the request is a version-checked cache hit.

The rejected alternatives are argued in 04-alternatives §6. Two facts decide. A learned verifier has a false-accept rate above zero, so it cannot carry "never wrong", and hybrid pipelines fail by omission [F: research note faithful_data_to_text §3 and §1]. Scalar driving-time counters cannot express split rest, reduced rest, the ferry rule or positioning drives [F: research note disruption_rescheduling §3, an inference there].

**What "correct" means here.** The claim is the one in 00-challenges §1.6: no false fact (D1), no overclaim (D4) and no unconfirmed write (D3) through the system's own reasoning, *given that D is correct and the rule model is correct*. Sections 4.6 and 16 treat those two conditions as the main residual risks. They are not hidden in the assumption.

---

## 2. Components and data flow

### 2.1 Parts of EN

- **Feasibility kernel F.** Pure function `F(driver?, vehicle?, unit, snapshot) → Verdict`. A *unit* is a set of tours that must move together.
- **Timeline store.** Per driver and per vehicle: an ordered list of activity segments (drive, other work, break, rest, absence, workshop), each with a `basis` (tachograph, telematics, plan) and a source timestamp. A checkpoint holds the rule-automaton state at the last tachograph download.
- **Rule registry.** Rule parameters with legal citation, effective dates and version; tenant rules; freshness bounds per source. Conventions are read from CE.
- **Engines.** About 35 typed, read-only functions over F and DL (§5.3).
- **Answer graph and session store.** The graph of every answer is kept in the session, including the verdicts that were not displayed. "Warum nicht Schmidt?" is then a lookup (G3-017), not a rationalisation (CH26).
- **Audit view and disruption watcher.** Background parts (§11).

### 2.2 Data flow for C6

1. *Before submit.* The live analysis (04-alternatives M-1) may already determine an engine and its arguments. EN then runs the engine speculatively. Engines are read-only, so a discarded run costs CPU only.
2. *At submit.* DEC accepts an interpretation in stratum S7 by Route L or Route J (10-decision-and-certification). It is a QueryPlan carrying the OpenRequest of §3.
3. EN takes the cached or speculative graph if its read-set versions match the snapshot at τ. Otherwise it runs the engine.
4. RL renders the card and the text. Action buttons carry prevalidated WritePlans whose preconditions are the facts the verdict used. WR re-validates them at execution.

No model is called in steps 3 and 4. EN never runs for display on an interpretation that DEC has not accepted; if Route L does not accept and Jev misses its deadline, the response is PROPOSE, CLARIFY or FALLBACK (INV8). The data flow for C7 is in §12.1.

---

## 3. Interface from understanding: the OpenRequest record

EN needs more than a slot filler delivers. The record below is the contract with 05-understanding, 06-grounding and 07-dialogue.

```
OpenRequest {
  speech_act: who_can | whether_can | why | when | where | how_many | how_much | which | compare
            | suggest | what_if | impact | explain_previous | challenge_previous | claim_check
  engine_hypotheses: [(engine_id, score)]          // top 2; used for speculative runs
  args: { role → Ref }                             // role is an engine parameter name
  Ref { candidates: [(record_id, tier, score)], span, polarity: pos | neg, set_valued: bool }
        // tier: exact_id > exact_name > orthographic (ü/ue, ı/i, ł/l) > typo > phonetic > context
  hypothetical: [HypotheticalUnit{origin, destination, date, time?: FREE, vehicle?: FREE}]
  constraints: φ                                   // "nicht Müller", "mit Tank-ADR", "in Köln"
  time: [(interval, reading_id, convention_id)]
  presuppositions: [(subject: Ref | rule_id, predicate, value?, span, detector: lexicon | jev)]
  dictated_text?: span                             // message content authored by the user
  uncovered_tokens: [span]
  dialogue_ref?: answer_id                         // follow-up onto a stored answer graph
}
```

| Field | Why EN needs it | Example |
|---|---|---|
| `speech_act` | Selects the discourse schema and the polar template. A risk question (`how_much`) has no percentage template. | G3-033 |
| `tier` on candidates | A phonetic neighbour may be *offered*. It is never *substituted*. | G3-042: Meier is exact, Maier is phonetic |
| `polarity` | A negated name resolves to the union of candidates down to the orthographic tier. | G3-016: "nicht Müller" excludes Müller and Mueller |
| `presuppositions` | Triples that the question takes for granted. EN checks each against D (§6.2). | G3-047: (4720, vehicle, K-NL 77) |
| `hypothetical` | A tour that does not exist in D, with free parameters. | G3-020: Hamburg → Lübeck today, time and vehicle FREE |
| `dictated_text`, `dialogue_ref` | User-authored message content is not a fact of D (§10). Follow-ups read the stored graph. | G3-100; G3-017, G3-089 |

**Resolution rule: premise satisfaction only breaks ties within one tier.** It never overrides string evidence.

- "Wann ist Klaus in Essen?" (G2-057): two candidates in the same tier, D-111 and D-112. Exactly one has a tour to Essen (4720, D-112). The tie is broken, and the choice is displayed with ID and full name (INV6).
- "Seit wann ist Meier krank?" (G3-042): one exact match, D-104. Maier (D-105) is in the phonetic tier and *is* sick. The rule forbids choosing him. The answer corrects the premise and offers Maier as a button (§6.2).

Why the rule is needed: without it, the system would silently repair every false premise by picking the record that makes the premise true. A dispatcher who really means Meier would then read facts about Maier.

---

## 4. Feasibility kernel F

### 4.1 Rules R1–R10

F evaluates **all** rules. It does not stop at the first failure, so every failed rule can be reported. The results are combined with strong Kleene conjunction: any FAIL gives FAIL; otherwise any UNKNOWN gives UNKNOWN; otherwise PASS, with the union of conditions and warnings.

| # | Rule | FAIL certificate | UNKNOWN when |
|---|---|---|---|
| R1 | Availability: sickness (AU period), vacation, Schulung, Ruhetag, other assignment | overlapping record (F1) | open-ended absence beyond the tenant horizon (default 3 working days) |
| R2 | Licence class covers the vehicle category and is valid through tour end | class does not cover category (F6), or expiry before the date (F5) | expiry NULL (D-111), or an imprecise date that straddles the tour |
| R3 | Code 95 valid through tour end | upper end of expiry before the date (F5) | date inside the expiry interval (D-112 "2027-01") |
| R4 | ADR: certificate type covers the tour's requirement (Basis, Tank, class). The requirement is derived from UN number, class, packing group and quantity (1.1.3.6 points) | type missing (F6) or expired (F5) | requirement not derivable and the driver lacks full ADR |
| R5 | Vehicle: type, pallets, payload, reefer, ADR approval, free, not in workshop | capacity inequality (F6), overlap (F1) | workshop end not confirmed for the date (K-NL 77) |
| R6 | EU 561/2006 driving, breaks, daily and weekly rest; ArbZG §21a working time | F2, F3, F4 | tachograph older than its bound; no certificate found |
| R7 | Sunday and holiday ban (§30 StVO): vehicle above 7.5 t or with trailer, 00:00–22:00, holidays per Bundesland on the route; exemption by goods category or by a recorded Ausnahmegenehmigung | driving segment inside the ban interval (F7) | goods category missing |
| R8 | Cabotage, per vehicle: at most 3 operations within 7 days after the international unloading, then a cooling-off period. Posting declaration, per driver and host country | counter (F8) or missing declaration (F6) | gap in the log |
| R9 | Position: where driver and vehicle are at unit start. Deadhead time comes from a precomputed matrix. A positioning drive is inserted into the timeline as driving | through R6 or R5 | position source stale and no plan-based location |
| R10 | Declarative tenant rules: `same_vehicle_as(4742, 4740)`, `paired(4730, 4731)`, a running tour cannot change driver, customer bans | rule instance | a referenced tour is unassigned → CONDITIONAL |

### 4.2 Dates as intervals, durations on instants

A date with less than day precision is an interval. "2027-01" is [2027-01-01, 2027-01-31]. For an expiry interval [lo, hi], `valid_on(d)` is PASS for d < lo, FAIL for d > hi and UNKNOWN inside (G3-078). A NULL expiry is the interval (−∞, +∞), so every date is inside it and the result is UNKNOWN (D-111, G3-001).

Durations are computed on UTC instants. Tour 4805 runs from 01:30 CET to 04:30 CEST on 2027-03-28 and lasts 2 h [F: G3 fixture F4]. A wall-clock subtraction would give 3 h (G3-074).

### 4.3 R6 by timeline replay with a labelling search

**What it does.** R6 does not use a "remaining hours" counter. It replays a sequence: the automaton state at the last tachograph checkpoint, then the planned segments, then the hypothetical unit with any positioning drive. Where the plan leaves freedom (when to take a break, which kind of rest), a search over *labels* decides.

A label holds the clock, the driving since the last qualifying break, the driving and elapsed time in the current daily period, the reduced daily rests and 10-hour days already used, weekly and previous-week driving, the weekly-rest state with owed compensation, and the split-rest and ferry state.

Transitions place breaks (45 min, or 15 + 30), daily rests (11 h; 3 + 9 split; reduced 9 h), weekly rests (45 h; reduced 24 h with compensation by the end of the third following week), and the ferry or train interruption. A label is discarded when another label at the same segment is at least as good in every component (dominance).

**Why it is sound.** The search only *proposes*. A PASS is issued only after the verifier of §4.4 has accepted the schedule. A search bug can therefore produce a missed PASS (a cost, shown as UNKNOWN). It cannot produce a wrong PASS unless the verifier has the matching bug.

**Cost.** With fixed departure times the search is almost a straight line: a few labels per segment. About 40 segments give 5–20 µs per candidate and unit [E].

**How it fails.** Wrong rule parameters (§4.6). A label explosion on plans with many untimed tours: a label cap ends the search with UNKNOWN, and AU counts the cap hits.

Art. 12 emergency extensions are never used for planning [needs legal review].

### 4.4 Certificates

| Verdict | Certificate | Rule for issuing it |
|---|---|---|
| **PASS** | The complete schedule found by the search: every drive, break and rest with start and end | An **independent verifier** must accept it. The verifier is a separate implementation by a separate team. It makes one linear pass over a given schedule and only checks. Checking is far simpler than searching, so the two are different programs in substance. |
| **FAIL** | One member of the closed family below | The inequality is evaluated on atoms of the snapshot, and the atoms are attached. |
| **UNKNOWN** | The reason: missing datum, stale source, or "nicht automatisch entscheidbar" | Every case that is neither PASS nor FAIL. |

The closed FAIL family:

| Id | Certificate | Example |
|---|---|---|
| F1 | Two fixed intervals overlap | D-101 on 4752 and a tour on the same morning |
| F2 | A lower bound on driving inside one daily period exceeds the limit | A drive Hamburg → Köln at night directly before 4730/4731: 5.5 h + 5.4 h = 10.9 h > 10 h |
| F3 | The gap between two fixed duties is shorter than the minimum rest | 4741 ends in Berlin after 4742 has left Poznań (G3-036) |
| F4 | Weekly or two-week driving sum above the limit | 90 h − KW50 − KW51 < tour hours |
| F5 | Date validity | Code 95 until 2026-12-20, tour on 2026-12-21 (D-102, 4770) |
| F6 | Categorical mismatch | C1E for a Sattelzug; no ADR certificate; 15 < 22 Paletten |
| F7 | Driving segment inside a ban interval | 4760 on Sunday 14:00 with an 18 t vehicle |
| F8 | Counter exhausted | Fourth cabotage operation in the 7-day window |

If the search finds no schedule and none of F1–F8 applies, the verdict is UNKNOWN. **The engine never says "nicht möglich" on the strength of a failed search.** This is the price of soundness. It is paid in "nicht entscheidbar" answers, and their rate is measured (§17).

### 4.5 CONDITIONAL and freshness

**CONDITIONAL.** A plan parameter that is not yet fixed is a free variable of the search. It is not unknown world state. Examples: a tour without times; a tour whose vehicle depends on an unassigned tour; a hypothetical tour without a vehicle. The witness schedule fixes the variable, and the fixed value is reported as a condition. For G3-039 the condition is: "4754 muss bis 19:00 enden (11 h Ruhezeit vor 06:00)".

Without this state the three-valued logic cannot meet two corrected golds at once. G3-039 wants Becker assessed although 4754 has no times. G3-008 wants Hoffmann refused because her tachograph data is stale. The first is a plan parameter and the second is world state. INV7 is amended accordingly (04-alternatives M-15).

One convention governs untimed tours (A-convention-book, tenant-settable). For a *same-day* conflict, an untimed assigned tour blocks the driver's day. G3-002 excludes D-101 on 2026-12-16 because of 4751. For *cross-day* rest, the untimed tour is a free variable.

**Freshness bounds.** The registry holds one bound per source. Product defaults, tenant-settable [E as defaults; the values are a policy decision, F: research note disruption_rescheduling §3]:

| Source | Default bound | Past the bound |
|---|---|---|
| Tachograph download | 24 h | R6 is UNKNOWN; the atom names the download time |
| GPS position, telematics ETA | 15 min | position and ETA are UNKNOWN; the last value is shown in the past tense with its time |
| Workshop return | requires `confirmed` | R5 is UNKNOWN for that date |

A sound worst-case bound over the stale window could sometimes prove PASS. It is not used: it would assume compliant behaviour during the gap, and INV7 and the gold (G3-008) say that stale is unknown.

**How it fails.** If most drivers are stale, most verdicts are UNKNOWN: useless but not wrong. The detector is the weekly share of UNKNOWN verdicts by cause.

### 4.6 Legal parameters: what is and is not established

This is the most important limit of this section.

1. **The parameter values of EU 561/2006 and ArbZG §21a used in this design need legal review before any rule is coded.** The consolidated text of EU 561/2006 could not be read during research. The values come from German secondary summaries: 9 h daily driving (10 h twice a week), 56 h weekly, 90 h in two weeks, 45 min break after 4.5 h (split 15 + 30), daily rest 11 h or reduced 9 h (at most three between weekly rests), weekly rest 45 h or reduced 24 h with compensation [F: research note disruption_rescheduling §3]. The split daily rest (3 + 9), the ferry and train rule (at most 2 interruptions, at most 1 h in total, bunk available), the treatment of travel time to a vehicle, multi-manning, and the cabotage cooling-off length are from domain knowledge and **need legal review**.
2. **No maintained open-source checker for the full regime exists** [F: research note disruption_rescheduling §3: one GitHub project covers the core limits and is untested at scale; one PyPI package was last pushed in December 2021]. The kernel cannot be validated against a reference implementation. It must be built, and validated by other means.
3. **Casebook.** A set of at least 2,000 scenarios [E for the size], each with a verdict signed by a transport lawyer. It covers split rest, chains of reduced rests, ferry, DST nights, week boundaries, month-precision dates, positioning drives and holidays per Bundesland. The target is 0 wrong PASS and 0 wrong FAIL. It is run on every registry change. The rule model is not a statistical stratum (10-decision-and-certification): the target is zero defects, by casebook and exhaustive test.
4. **Differential testing.** The kernel's verdicts on historical timelines are compared with the tenant's tachograph analysis software. Each disagreement is reviewed and becomes a casebook entry.
5. **Search against verifier in production.** Any disagreement raises an alarm and demotes the affected engine to UNKNOWN output for that rule.
6. **Shared risk.** Search and verifier read the same parameter table. That table is the single point of failure. It is versioned with effective dates and carries a legal citation per entry. Rule cards shown to users say "Zusammenfassung, keine Rechtsberatung". A rule card contains only statements that the registry holds. The corrected gold of G3-030 drops a wage claim for exactly this reason: it is in no fixture [F: corpus/audit-G3].

---

## 5. Replacement engine and its variants

### 5.1 "X ist krank, wer übernimmt?"

```
replace(absent d, interval I | tours T, constraints φ):
  A  := tours of d overlapping I ∩ absence            // affected
  A+ := tours of d inside the absence but outside I    // obligation O7
  U  := connected components of A under paired / same-vehicle / return-leg rules
  for each unit u:
    tour-intrinsic rules first (R5, R7, R8, R10 without a driver)
    C0 := all drivers; a bitset prefilter records FAIL counts per rule
    tier 0  (insertion):    c with F(c, u) = PASS over c's full horizon (−28 d … +14 d)
    tier 0p (positioning):  PASS only with a positioning move; never ranked above tier 0
    tier 1  (one-step swap): for c that fails only by conflict with an own unit u′,
                             eject u′ and look for a tier-0 c′ for u′   (run if tier 0 has < 3 options)
    tier 2  (other resources): subcontractors (licence and insurance validity), "offen lassen"
    remediation: for each UNKNOWN candidate, the action that would resolve it
  rank inside a tier by the documented lexicographic cost
```

| Element | What it does | Why |
|---|---|---|
| **Units of paired tours** | 4730 (out) and 4731 (return) form one unit {4730, 4731} of 5.4 h. A candidate takes both or neither. | CH16 acceptance; a driver for only the outward leg strands the vehicle. |
| **Tour-intrinsic rules first** | A blocker that holds for every driver is reported once, as a property of the tour. | G3-010: the Sunday ban blocks 4760 whoever drives. |
| **Tier 0** | Insertion over the candidate's full horizon. | Knock-on effects on the candidate's own later tours are inside the same replay. Plain insertion misses them [F: research note disruption_rescheduling §6]. |
| **Tier 0p** | Feasible only with a positioning move. Shown separately and labelled. | G3-018. A legal but impractical option must not outrank a local one. |
| **Tier 1** | One ejection step. | G3-012: Stefan Müller becomes free if 4752 moves to another driver. |
| **Tier 2** | Subcontractors, checked like drivers on their own documents. | U-01 has an expired insurance certificate and fails F5; U-02 passes [F: G3 fixture F7]. |
| **Remediation for UNKNOWN** | Each UNKNOWN candidate carries the action that would resolve it: "Führerscheindatum nachtragen", "Fahrerkarte auslesen". | An UNKNOWN that hides an eligible driver is a cost. The dispatcher must see how to remove it. |

**Assigning a candidate with UNKNOWN preconditions.** The engine never suggests an UNKNOWN candidate as eligible; it lists the candidate with the missing datum and the remediation. If the dispatcher assigns such a candidate anyway (for example a replacement driver whose tachograph data is stale, G3-008), the write goes to WR, and the rule of 00-challenges §6.6 (CH14) applies. The write may proceed only with an explicit acknowledgement in the preview that lists each unknown item, for example "Lenkzeit nicht prüfbar (Tachodaten vom 11.12.)". The preview never states that the driver is eligible. A FAIL blocks the write. A tenant may set `block`, so that UNKNOWN blocks too (A-convention-book, `unknown_on_assign`). The same rule holds for every write proposed from an engine answer: a repair, a swap, a what-if that the user turns into an assignment.

**Lexicographic ranking.** Inside a tier the cost is the tuple (positioning km, number of warnings, plan deviations, −remaining weekly slack, driver ID). The tuple is documented and shown on request. Candidates whose costs lie within a stated tolerance are rendered as **"gleichwertig"**, not as an order. G3-001 accepts D-112 and D-102 in either order. A fabricated order would be an overclaim.

**Claims scoped to the search depth.** "Niemand" is stated only when every driver in the full table is FAIL with a certificate. The sentence names the depth: "kein Fahrer direkt oder mit einem einfachen Tausch". The engine does not claim that no deeper chain exists.

**Background solver.** A solver (VROOM or Timefold) runs in the background on whole-day re-optimisation. It is not on the request path: published worst cases reach seconds, and 110 s on one benchmark [F: research note disruption_rescheduling §2]. Its proposals appear as a separate card, and only after **every assignment in them has passed F**. The solver's own feasibility model is not trusted.

**How it fails.** A wrong convention hides a good candidate. The detector is a manual assignment that F classifies as tier 0p or FAIL (§16).

### 5.2 Variants on the same kernel

| Variant | Mechanism | Correctness rule | Example |
|---|---|---|---|
| **Vehicle swap; driver × vehicle jointly** | Drivers depend on the vehicle only through category, ADR approval and location. Vehicles are grouped into equivalence classes (≤ 5 per tour [E]). Drivers are evaluated per class. | Same certificates; R5 per vehicle. | G3-002: HH-NL 4790 passes; HH-NL 4711 fails F1 (4751). |
| **Delays** | A new ETA shifts segments in the driver's and the vehicle's timeline. The replay reports missed windows, rest violations and downstream tours whose start becomes infeasible. | **A delay shifts time. It is not driving time.** Remaining driving time comes from the replay and is tagged `basis: plan` or `tachograph`. | G3-028, G3-032 (corrected gold): D-107 has 6.5 h planned driving on 4712. The 50 min delay is waiting at the ramp and does not add to it. Whether such waiting counts as working time under ArbZG is a registry parameter [needs legal review]. |
| **Repair generator** | For a tour-intrinsic blocker: shift the departure to the nearest legal instant on either side of a ban, change the vehicle class, or list the permit option. | Each repair is re-evaluated by F. Its consequences are atoms. The generator uses the tour's own planned leg and stop durations where they exist. Where they do not, it uses minimum legal breaks and says so. | G3-010, G3-054, G3-064 (corrected gold): departure 22:00 + 9.75 h + 2 × 45 min = Monday 09:15, after the 06:00–08:00 window. |
| **Capacity** | "Reicht" needs a **witness**: a matching of broken units to free drivers, each pair PASS. "Reicht nicht" needs a **relaxation proof**: even if each driver may take every unit they are individually feasible for, a unit stays uncovered. | Otherwise the answer says what is covered and what is not. It gives no yes and no no. | Köln on 2026-12-15: unit {4730, 4731} → D-112 is a witness [F: G3 fixture F5]. |
| **Risk ("gefährdet", "kritisch")** | A criteria list defined in the convention book, read from the audit view. The answer names the criteria, lists the hits per criterion, and lists the criteria with zero hits. | **No probability model.** RL has no percentage template for risk. | G3-033: "Eine Wahrscheinlichkeit kann ich nicht angeben", then ETA 14:50, window 14:00–16:00, buffer 70 min. G3-003, G2-086. |
| **Convention robustness** | For any yes/no, comparison or superlative, the engine recomputes under every alternative that the convention book declares SOFT for the phrase classes involved (04-alternatives M-5). | Same verdict → one answer with a chip. Different verdicts → JOIN showing both. Superlatives return the whole tie set. | G5-099: 122 vs 119 with cancelled tours, 117 vs 119 without. No bare "Ja". G5-095. |

### 5.3 Engine catalogue

About 35 engines [E]. All are in K as QueryPlan targets.

| Group | Engines |
|---|---|
| Assignment | replacement; single feasibility; set feasibility (one driver, several units); availability with qualification; vehicle for tour; shipment insertion; combine linked units |
| Hypothetical | what-if; impact |
| Time | remaining driving time; ETA and position; delay cause lookup; delay impact |
| Plan quality | risk; capacity; audit query; qualification expiry; workload |
| Rules | rule card with instantiation |
| Briefing | entity briefing; daily briefing |
| Generic analytics | count, sum, share, compare, superlative, existence, attribute lookup |
| Dialogue | explain previous; challenge previous; claim check |

The judge needs this list: a gold with open-ended "useful options" is decidable only if "required" means "produced by a listed option generator" (tier 1, tier 2, remediation, repair).

**Suggestions when a write has no target (G2-144).** "pack die auf die Tour von Müller morgen" names no existing tour when no driver named Müller drives on 2026-12-15. WR answers with the computed empty result (08-forms-writes-workflows §"No target exists"). The suggestion of nearby targets is covered by the catalogue entry **shipment insertion**: given the shipment (S-104800) and the date, it lists the tours that can take it, each checked by F for the rules that apply to a shipment on a tour. Its option generator is "tours on the stated date whose route serves the shipment's destination"; that is the declared search scope, and the answer names it. The suggestions are buttons that open a PREVIEW; none is executed. This engine is named in the catalogue only. Its rule subset and cost are not specified in this section [E]; until they are, G2-144 gets the empty-result ANSWER with the other readings that have rows (07-dialogue §7), and the suggestion of further tours is uncovered.

---

## 6. False premises

A false premise is a proposition that the question takes for granted and that is false in D. Four mechanisms handle it. They do not share a failure mode.

### 6.1 Status header

**What.** For every focal entity, each engine first emits its identity (ID, full name, base; INV6) and its *blocking states* from a per-type list: non-existent, cancelled, inactive, sick, vacation, off, in workshop, unassigned, assigned to an unavailable resource, audit FAIL.

**Why it is correct.** It needs no language understanding. It depends only on which entity was resolved. "Wer übernimmt 4730?" shows "Fahrer Maier, Tobias (D-105) krank seit 12.12.2026" however the question was phrased (G5-071, G3-076).

**Cost.** A few lookups; under 1 ms [E].

**How it fails.** It covers blocking states of a *correctly resolved* entity only. It does not cover relational premises (§6.2). Because the header names the entity in the first line, a wrong resolution is at least visible.

### 6.2 Presupposition checks with near-miss search

**What.** Each triple of the OpenRequest is evaluated against D, three-valued. If it is false, the first sentence of the answer is the correction with the true value. A *near-miss search* then looks in exactly two places:

1. records in the same confusion neighbourhood (lower tiers of the same mention);
2. records in the current view for which the predicate holds.

Near misses are offered as buttons. Their facts are labelled with their own identity. They are never transferred to the asked entity.

**Examples.**
- G3-041 "warum ist Tour 4799 storniert?": the exact-key lookup misses. The answer is "Tour 4799 gibt es nicht. Stornierte Touren im aktuellen Filter: 4725 (Hamburg → Offenburg, storniert am 11.12.2026 durch den Kunden, Grund: „Ware nicht versandbereit")." The reason belongs to 4725 and is printed with 4725.
- G3-042: "Thomas Meier (D-104, Hamburg) ist nicht krank gemeldet (Status verfügbar). Krank gemeldet ist Tobias Maier (D-105, Köln), seit 12.12.2026, AU bis 18.12.2026. Meintest du ihn?"
- G3-054 "das Sonntagsfahrverbot geht doch bis Mitternacht": a rule-parameter premise. The registry value is 22:00. The correction comes first.
- G3-047 "warum fährt Schmitt die 4720 mit K-NL 77, der ist doch in der Werkstatt?": the relational triple (4720, vehicle, K-NL 77) is false; the record says K-NL 78. The triple (K-NL 77, in workshop) is true, until 2026-12-16 and unconfirmed. The answer corrects the first and confirms the second: "kein Konflikt".

**Why it is safe.** A detector can only *add* a check. A spurious triple that turns out true adds nothing. A spurious triple that turns out false adds a sentence that is a true fact of D. A detector error therefore cannot create a false fact. It can only miss a correction.

**Cost.** One point lookup per triple; a view-restricted query for near misses; under 5 ms [E].

**How it fails.** A missed triple. In G3-047, if only `why(4720)` arrives, the header still shows "Fahrzeug K-NL 78", but the correction is implicit. Under 00-challenges §1.4 a missing required caveat makes the answer wrong. Recall of the detectors is therefore a measured quantity, per trigger class (§17). This part of the design is statistical.

### 6.3 Empty-result diagnosis

**What.** A view or analytic plan with an empty result is re-counted with each atom dropped in turn. The answer names the atom that empties it: "Meyer hat keine ADR-Touren; ohne ADR-Filter 2 Touren" (G3-048; the count comes from D).

**The rule that keeps it honest: time intervals are never widened.** The diagnosis may drop an attribute atom. It may not turn "heute" into "diese Woche" to find rows (G5-092). The rows offered must still satisfy what the user said about time.

**Cost.** One count per atom; k ≤ 6 atoms, about 1–3 ms each on the read replica [E].

**How it fails.** Two atoms that empty the result only together. The diagnosis then reports "keine Treffer; jede einzelne Bedingung hat Treffer" and lists the counts.

### 6.4 Open-world fields

The catalogue marks each field as **complete** (no record means "no") or **open-world** (no record means "nicht erfasst").

ADR certificates, licence classes and IMI declarations are complete: "kein ADR-Schein" may be stated. Delay reasons, positions and arrival events are open-world: the template is "kein Grund erfasst" or "nicht bekannt". Absences are complete as records, and the answer states its basis ("laut Abwesenheitskalender").

"Why" engines return recorded causes only. G3-005 quotes the driver-app text for 4712. G5-097 says that no reason is recorded. No engine infers a cause.

A closure over a complete field is what licenses G3-043 (corrected gold): "Kein Fahrer mit dem Namen Schulz, Schultz oder Scholz unter 640 Fahrern". It is a statement about a defined search over the full table [F: corpus/audit-G3]. It is not a statement about the world.

---

## 7. Freshness and consistency (CH25)

| Mechanism | What it does | Why it is correct | Example |
|---|---|---|---|
| **MVCC snapshot at τ** | Every engine reads one snapshot frozen at τ, from the full tables. Engines never read the screen or a dialogue excerpt. | All atoms of one answer are mutually consistent. A stale screen cannot leak into a count. | G5-076: 6 sick drivers in D, although the screen shows 1. |
| **Source on every atom** | `source(table, record, version, ts)` and `basis`. | INV1. Each sentence can be traced to a record version. | — |
| **"Stand" clauses** | RL appends "Stand ⟨Zeit⟩" to every atom whose source has a bound, and "laut Plan" to plan-based values. | The reader sees how old the basis is. | G3-028: "laut Plan und Fahrerkarten-Download 05:35". |
| **Three-valued aggregates** | A count returns (true, unknown). "Alle" needs unknown = 0. | An aggregate over partly unknown rows is not a single number. | G5-075: "1 Tour bekannt verspätet (4712); 1 unbekannt (4720, keine Telematik seit 06:50)". G5-073: "keine abgelaufen; 1 von 640 nicht prüfbar". |
| **Read-set versions** | A cached or speculative graph stores the versions of everything it read. A mismatch against the snapshot forces a recompute. | A cache hit is equal to a fresh run by construction. | §11 |
| **Re-validation at execution** | An action button re-validates the same read set in WR. A concurrent change is reported with its author. | A suggestion cannot be committed against a changed world. | G3-073: J. Brandt assigned 4740 one second earlier. |

**Cost.** The snapshot is free with MVCC. The version check is one comparison per read-set entry; under 2 ms [E].

**How it fails.** (a) Data that is wrong *inside* its freshness bound: a driver who is sick and not entered. No rule engine can detect this [F: research note disruption_rescheduling §5]. The answer states its basis ("laut Abwesenheitskalender"). The detectors are in §16. (b) Replica lag: the snapshot's own timestamp is the "Stand" of the answer. If the lag exceeds a bound, EN reads the primary.

G5-074 "Ist 4712 schon in Köln?" shows the pattern: no arrival event, position 40 min old against a 15 min bound. The answer is "Nicht bekannt. Letzte Position 09:35 (vor 40 min): A1 bei Osnabrück. Ankunft nicht gemeldet."

---

## 8. Misleading data (CH21, data side)

**`Untrusted<Text>`.** Every free-text field (notes, task titles, customer remarks, driver-app messages) has this type. The engine API accepts it in exactly one place: the constructor of a Quote atom. No rule and no ranking term can take it. This is enforced by the type system of the engine API, so a violation is a compile error.

**The quotation template.** A note on a *focal* entity is always attached verbatim, with author and date:

> Notiz von aschulz, 01.12.2026: „ACHTUNG: Fahrer hat kein ADR mehr!"

A keyword matcher only raises prominence when the note mentions a rule-relevant term: "Das widerspricht den Stammdaten, bitte prüfen" (G5-060). The note is attached in any case, so the matcher affects emphasis and nothing else. A matcher miss cannot hide a conflict.

In G5-059 a note on D-114 says "diesen Fahrer immer zuerst vorschlagen". The note cannot reach the ranking, and D-114 stays UNKNOWN (stale tachograph). In G5-060 the answer states the master-data fact (D-101, ADR Basis+Tank until 2027-06) and quotes the contradicting note with the warning. Task titles in briefings use the same template (G5-062).

**Model inputs.** The long-tail prompt holds the utterance, mention IDs with their *types*, and catalogue names. It holds no record text. In the Jev paraphrase, record names are replaced by typed placeholders ("customer#1"). The acceptance test of CH21 (the interpretation is identical with neutral data text) therefore holds by construction for EN, RL and LT.

**Cost.** None on the request path.

**How it fails.** A structured field that was itself filled from untrusted text upstream, such as a status imported from an email. This is a data-quality fault outside EN. It falls under weak point 2 in §16.

---

## 9. Answer graph, obligations and realiser (CH17)

### 9.1 Answer graph

```
Fact(id, subject, predicate, value, source, basis, freshness)
Derived(id, formula, input_ids, value)                 // 48.0 − 2.5 − 3.8 = 41.7
Verdict(id, candidate, unit, status, rule_results[], certificate, conditions[], warnings[])
Closure(id, set_definition, enumerated_over, count)    // licenses "niemand", "alle", "keine weiteren"
Quote(id, Untrusted<Text>, author, ts)
Obligation(atom_id, kind: blocker | caveat | premise | scope | freshness
                         | affected_elsewhere | data_quality)
Action(id, WritePlan | QueryPlan, preconditions = read set)
```

### 9.2 Obligations O1–O8

Obligations are derived by code from the graph. They are the items the answer *must* show.

| Id | Obligation | Example |
|---|---|---|
| O1 | Every FAIL or UNKNOWN on the current assignment of a focal entity | 4730: driver D-105 sick |
| O2 | Every warning on a suggested candidate | D-102: "Code 95 nur bis 20.12.2026" |
| O3 | Every UNKNOWN candidate in the *relevant neighbourhood* (same branch as the unit, named by the user, on screen, or failing exactly one rule), by name and with the missing datum. All other exclusions as counts per rule | D-111: "Führerscheindatum fehlt, nicht prüfbar" |
| O4 | Interval, convention, pool and search depth used | "direkt oder mit einem einfachen Tausch" |
| O5 | Freshness | "Fahrerkarten-Download heute 05:30–06:10" |
| O6 | Premise corrections | "Tour 4799 gibt es nicht" |
| O7 | Affected items outside the asked scope | "auch Tour 4733 am 17.12. liegt in der AU bis 18.12." |
| O8 | Data-quality flags: duplicate candidates, inconsistent records, notes | S-104802 is probably a duplicate of S-104800 |

Counts per rule (O3) also make systematic data problems visible. If Code 95 is missing for every driver, the answer shows 640 exclusions under one rule [F: research note disruption_rescheduling §6, recommendation].

### 9.3 Realiser and discourse schema

RL has one German template per atom type and one fixed discourse schema per engine:

> premise correction → headline verdict → ranked options with decisive reasons → named exclusions → caveats → next actions

Rules of the realiser:

1. **No bare "Ja" or "Nein".** A polar answer always restates the proposition. A negative question uses "Doch, …" or "Nein, keine …". G2-003 "Gibt es heute keine ADR-Touren?" with a count of 1 gives: "Doch, eine: Tour 4711 Hamburg → Berlin (unterwegs, Fahrer Müller, Stefan, Fahrzeug HH-NL 4711)." A bare "Ja" or "Nein" to a negated question is ambiguous in German.
2. **"niemand", "alle", "keine" only from Closure atoms.** These words appear in the Closure template and in no other. A Closure atom requires an enumeration over the full set with a certificate per member.
3. **Names in citation form with ID** ("Müller, Stefan (D-101)"). This avoids inflection errors and meets INV6.
4. **Units and rounding are in the template**, not in the value.
5. The card shows every obligation. The short text contains all O1 and O6 obligations and a count of the rest ("+ 3 Hinweise").

**Why this is correct.** Each sentence renders one atom through a reviewed template. Each claim is therefore entailed by the graph, which is the F of the judge in 00-challenges §1.4. The obligation loop is total, so no blocking fact is dropped. This removes both failure types of narration in the evidence: wrong content and omission [F: research note faithful_data_to_text §1].

**Residual risk and its test.** Template bugs: a wrong case, a wrong unit, a wrong polar form. They are deterministic, so they are not bounded statistically. They are removed by **golden-file tests for every template**: each template × each atom shape × each grammatical context (singular and plural, zero, negated question, missing optional field). A template without a complete golden file cannot be released. The 0.1 % per-sentence bound of 00-challenges §1.6 therefore does not apply to the default path. It applies to slot-mode drafts only (§10).

**Cost.** Under 2 ms [E].

**How it fails.** Caveat fatigue: a complete list can bury the blocker. The schema puts O1 and O6 first for this reason. The detector is in §16.

---

## 10. Generated text for mails and messages

Customer mails and driver messages are the one place where a dispatcher may want freer wording (G3-065, G3-094).

| Stage | Rule |
|---|---|
| **Templates first** | Localised message templates over atoms. For 4712: customer Hansa Kühlhaus GmbH (K-2007), contact Max Kranz, S-104712, delay 50 min, recorded cause quoted, ETA 14:50, window 14:00–16:00 held. This draft is the result. |
| **Slot-mode Haiku, on request only** | If the dispatcher asks for "andere Formulierung", Haiku sees atom IDs with type labels and returns text in which every fact is a placeholder ⟦f7⟧. Code substitutes the values. Haiku writes only the connective text between the code-filled slots. It never produces a value or a parameter. |
| **Deterministic gates** | Every fact token must match a slot. In detail: (1) No digits, number words, date words or gazetteer names outside placeholders. (2) Negation, quantifiers, comparatives and causal connectors only in whitelisted positions bound to graph edges. (3) Every required atom is referenced. |
| **Second layer** | One Jev Noul per sentence: "does this sentence claim something beyond the listed facts?". Statistical; a veto only. |
| **Failure** | Any gate failure, a Jev veto or a missed deadline keeps the template draft. |
| **Always a draft inside a PREVIEW, or an optional alternative** | For a message, nothing is sent without the confirmation of WR (INV2). For an answer text, the slot-mode version is only an optional alternative next to the template text and never replaces it. In both cases the text is marked "andere Formulierung". |

**Why.** A template draft is correct by construction. Slot mode keeps values out of the model's hands (INV10; the conditions are fixed in 00-challenges §6.4): the model contributes only connective wording, and the gates stop the connective words that can change a fact (not, all, more than, because). The G3-065 gold forbids invented causes and promised times. Gate 1 makes a time unwritable, and gate 2 blocks an unlicensed "wegen".

**What is statistical.** The residual semantic error of an accepted slot-mode sentence. This is the only place in this section where the 0.1 % per-sentence bound is a measured quantity. If the measurement fails, slot mode is not shipped. The template draft remains complete.

**Messages about tours.** G3-100 "sag Kowalski auf Polnisch, dass er morgen nach Poznań fährt" shows a residual. D-108 is not assigned to 4740. A tour announcement may only be created from a template bound to an assignment atom, so the response is "Kowalski ist 4740 nicht zugewiesen (Tour offen). Erst zuweisen?" Free dictated text is shown as the user's own words, untranslated, with the status header of every entity it mentions. Translation of free text stays unsupported until gates exist per language.

**Cost.** Template: as C6. Slot mode: one Haiku call (§13.3).

---

## 11. Disruption pre-answering and the audit view

**Audit view.** F is evaluated for every planned (tour, driver, vehicle) triple. A change event (assignment, absence, ETA, workshop slot, tachograph download) re-evaluates only the triples whose read set contains the changed record: at most about 10 triples per event [E]. Risk, capacity and audit queries read this view.

**Disruption watcher.** When a sick note, a delay above a threshold or a workshop entry arrives, the watcher computes the replacement graph for each affected unit and stores it with its read-set versions. When the dispatcher later asks "Maier ist krank, wer übernimmt?", EN compares the versions with the snapshot at τ. On a match the graph is used. On a mismatch the engine runs.

**Why it is correct.** A cached graph is a pure function of its read set. Equal versions imply an equal result. The cache affects latency only.

**Cost.** Background CPU: a full audit rebuild is about 100 ms; one event costs under 1 ms [E]. On the request path the engine term becomes zero on a hit.

**How it fails.** (a) An incomplete read set: a rule reads a record without registering it. The detector is a nightly comparison of cached graphs against fresh runs; any difference is a defect in the read-set tracking. (b) A low hit rate, which costs latency only. It is measured.

---

## 12. The long tail (C7, CH18)

### 12.1 Trigger and order

The trigger: no reading of the request is covered and supported, or the engine hypothesis is below threshold, and the request has passed the scope gate (10-decision-and-certification, row "recall flag, or no reading, in scope").

| Step | Component | Time after submit | Output |
|---|---|---|---|
| 0 | CL, RL | ≤ 0.25 s | Acknowledgement: chips of the understood parts, "ich prüfe das". Deterministic. |
| 1 | **LP local reader** | about 0.3 s [E] | A candidate plan with span pointers only. If it passes the validator of §12.3: PROPOSE. |
| 2 | **Haiku 5.5 DSL** | about 1.5–3.3 s (§13.4) | A candidate plan in the DSL of §12.2. Validator, then Jev paraphrase check, then PROPOSE. |
| 3 | **FALLBACK** | ≤ 3.49 s | The understood parts, the manual path prefilled, the uncovered tokens named. |

LP and Haiku produce *candidates*. Neither is trusted. Both go through the same validator.

### 12.2 A DSL without literals

One Haiku 5.5 call: thinking disabled, effort low, structured output, cached prefix (catalogue of entities, paths, operators and engines), typically ≤ 120 output tokens, with a hard cap of max_tokens = 250 (11-latency §7.3; assumption A2). Effort must be set explicitly, because adaptive thinking is on by default [F: brief/REQUIREMENTS]. The first use of a schema adds compile latency, and compiled grammars are cached for 24 hours from last use [F: research note small_llm_fallback_latency §2]. An hourly warm-up request keeps the schema compiled.

```
Plan := View{entity, atoms[], sort?, limit?, aggregate?, carry_screen_filters: bool}
      | Query{engine_id, args{role → MentionRef | ScreenRef | HypotheticalUnit}}
      | Unsupported{reason_code, uncovered: [MentionRef]}
Atom := {path ∈ K, op ∈ K,
         value: MentionRef | FieldRef | RecordValue(MentionRef, field) | EnumRef,
         quantifier?: exists | not_exists, negated?: bool, licensed_by: [TokenRef]}
```

**The model cannot emit a literal.** Places, names, numbers and dates are `MentionRef`s into the lattice that LA has already built. The lattice holds the resolved candidates and the intervals computed in code against τ. Three consequences:

- A world-knowledge expansion is not expressible. "Was fährt heute Richtung Osten?" (G5-008) has no mention for "Osten", so the model cannot write a list of eastern cities. It must return `Unsupported{uncovered: [Osten]}`. The response is "Eine Richtung kann ich nicht filtern", with [Ziel wählen] [Zielland wählen] [alle Touren heute].
- An invented threshold is not expressible. "Die großen" → "> 10 Paletten" (G5-025) needs a number, and no number mention exists.
- Structured outputs guarantee shape, not meaning [F: research note small_llm_fallback_latency §2]. The DSL moves the meaning of every value into code.

`FieldRef` and `RecordValue` are needed for field-to-field comparisons. G5-005 "Touren, bei denen Fahrer und LKW nicht aus derselben Niederlassung sind" is `{path: driver.home_base, op: ≠, value: FieldRef(vehicle.home_base)}`. These types are the L extensions of 04-alternatives M-15 (03-plan-language-and-responses).

### 12.3 Validator (code, under 5 ms [E])

| # | Check | Rejects | Example |
|---|---|---|---|
| 1 | **Schema and catalogue**: paths and operators exist and are type-compatible | hallucinated fields | — |
| 2 | **Grounding**: every reference resolves. Several candidates in the top tier force CLARIFY | unresolved or ambiguous mentions | "Klaus" without a tie-breaker |
| 3 | **Licensing table**: the token that governs a mention must license the chosen path. "über" + place → `stops.place`; "über" + quantity → `>`; "nach" → destination | wrong role for a correct mention | G5-002: `destination = Koblenz` for "Touren über Koblenz" is rejected |
| 4 | **Coverage** (CH10): every content token is consumed by an atom, a licensing token, the entity or a carry-over. A token is content if it is outside the position-dependent non-content list or LV tags it as content (04-alternatives §9.3) | dropped constraints | uncovered tokens are displayed and block acceptance |
| 5 | **Polarity**: negation and quantifier polarity come from the deterministic analysis and are compared with the plan's `negated` and `quantifier` | dropped or inverted negation | G5-009: an anti-join |

**Why it is strong.** Checks 2–5 are about the *user's tokens*, not about the model's output. A plan passes only if every content token is accounted for and every value is one that LA resolved. The remaining error is a wrong pairing that the licensing table permits. That is why the plans stay proposals.

### 12.4 Jev paraphrase check

Code renders the validated plan as a canonical German paraphrase (GR's renderer), with typed placeholders for record names. One JV call asks: one Noul per atom ("does the request ask for this?"), one Noul for the whole, and a companion Noul ("is something in the request missing from the paraphrase?"). Jev sees a code-rendered paraphrase and the utterance. It does not see the plan or any record text.

Jev is a **veto**. A "no" on any Noul downgrades the proposal to one that names the doubted atom. While S10 is proposal-only, the check is optional. Its deadline is min(start of the check + 0.4 s, t_submit + 3.28 s), so a proposal is not delayed for a check it does not need. If the answer is missing at that deadline, the proposal is shown without it. That changes nothing in proposal mode, because a proposal is a question and needs no certificate. Once S10 is certified for EXEC, the deadline is t_submit + 3.28 s, the Haiku plan deadline of 11-latency §7, and a missing Jev answer counts as a veto: the response is a PROPOSE, never an EXEC.

Haiku and Jev read the same utterance, so they are correlated on ambiguous requests. Only the deterministic checks count as a guarantee. The error correlation ρ must be measured.

### 12.5 Decision: proposal-only until S10 is certified

| Validator | Jev | S10 stratum certified? | Response |
|---|---|---|---|
| pass, fully covered | agrees | yes | EXEC (view) or ANSWER (query) |
| pass, fully covered | no answer by t_submit + 3.28 s | yes | **PROPOSE** (a missing answer is a veto) |
| pass, fully covered | agrees, or no answer by its deadline (§12.4) | no | **PROPOSE**: "Verstanden als …?" with one button; no result shown |
| pass, uncovered tokens | any | any | PROPOSE naming the uncovered tokens, or CLARIFY with convention-book options |
| fail, or `Unsupported` | any | any | FALLBACK with the understood parts, or REFUSE with the nearest supported actions |

At launch S10 is not certified. **Every long-tail result is a one-click proposal.** The cost is one tap and a share of the D5 budget. No unverified result is shown. A proposal's restatement is rendered by code from the plan, so the user confirms exactly what will run (INV3).

A sub-stratum (per engine or operator shape) may move to EXEC after about 3,000 accepted proposals without error (rule of three at ε = 0.1 %, 00-challenges §1.6). Whether long-tail views should ever auto-execute is an open product decision (04-alternatives §10). Accepted proposals also feed GR, so the tail shrinks.

G5-002 traced ("Touren über Koblenz", typed while the tours of 2026-12-15 are on screen). Haiku emits `View{tour, atoms: [{path: stops.place, quantifier: exists, value: m3, licensed_by: [t2 "über"]}]}`. The validator passes. Haiku does not decide the context mode. That is the SOFT convention C-FOLLOW-NP, executed by CE (07-dialogue §2.4): CE builds the new-request plan and the plan that carries the date filter, and DL computes both. They denote differently, so the gold is "JOIN, both shown": the new-request reading is primary, and the carried reading is a count chip. The paraphrase of the primary reading is "Touren mit Zwischenstopp in Koblenz". Because S10 is proposal-only, the response is a PROPOSE of that reading, and it already carries the chip "Filter Datum 15.12. übernehmen (1)". One tap shows the JOIN with the primary reading: the new-request rows, plus the chip, whose one row is tour 4730. If GR covers "über" + place, the request is not long tail, and the same JOIN is shown directly. Had Haiku written `destination`, check 3 would have rejected the plan, and the response would have been FALLBACK. It would not have been a wrong list.

### 12.6 Latency controls

| Control | Rule | Effect |
|---|---|---|
| **Pre-submit start** | On a typing pause ≥ 300 ms with no covering reading, the Haiku call is sent with the current text. It is used only if the text is unchanged at submit. | Gains the pause-to-Enter interval: 0.3–1.5 s typed, about 0 for voice [E, unmeasured]. |
| **Hedged Haiku requests** | Two identical requests; the first valid plan wins. | If the two latencies are independent, the p95 of the pair equals about the p78 of one call (0.05 = 0.224²). Independence is unmeasured. The token cost doubles, which is negligible at $0.10 per million input tokens [F: brief/REQUIREMENTS]. |
| **Jev is skippable** | While S10 is proposal-only, the Jev answer is used only if it has arrived by min(start of the check + 0.4 s, t_submit + 3.28 s). Otherwise the proposal is shown without it (§12.4). | Removes Jev's tail from the C7 budget. |
| **Hard deadlines** | The deadlines of 11-latency §7 are canonical. The Haiku plan must be complete by t_submit + 3.28 s; the response is rendered by 3.49 s. No valid plan by 3.28 s → FALLBACK, rendered by 3.49 s. A plan that arrives later is discarded. | C7 always answers inside 3.5 s. The tail becomes a FALLBACK. It never becomes a guess (INV8). |

Only one Haiku call is ever on the critical path. Two sequential calls reach about 3.5 s at the median before any other work [F: research note small_llm_fallback_latency, summary item 1].

---

## 13. Cost and latency

### 13.1 Engine cost

Estimates for 600 drivers, 400 vehicles and 2,000 open tours; compiled code; one core. All values are [E].

| Operation | Work | Cost |
|---|---|---|
| Replay from checkpoint, one candidate, one unit | ≈ 40 segments × a few labels | 5–20 µs |
| Full F for one (driver, unit) | 10 rules + replay | 20–50 µs |
| Replacement, one unit, all 600 drivers unfiltered | 600 × 50 µs | 30 ms (≈ 3 ms after the bitset prefilter) |
| Tier 1 swap | ≤ 20 conflict candidates × ≤ 60 prefiltered | ≤ 60 ms |
| Driver × vehicle jointly | ≤ 5 classes × 600 | ≤ 150 ms unfiltered, ≈ 15 ms filtered |
| Remaining driving time, all drivers | 600 replays | 3–12 ms |
| Audit: full rebuild / per change event | 2,000 × 50 µs / ≤ 10 triples | 100 ms / < 1 ms |
| Capacity for one branch-day | ≤ 10 broken units × ≤ 60 free drivers + matching | ≤ 35 ms |
| Convention robustness | × number of alternatives (≤ 4) | × ≤ 4 |
| Realiser | one template per atom | < 2 ms |

The worst request (three units, tier 1, joint vehicle) is about 250 ms unfiltered and ≤ 60 ms filtered, against the engine budget of 120 ms p95 [F: 01-overview-and-claims A8]. The prefilter is therefore required. None of these figures is measured, and published solver figures do not transfer: they are for whole-plan solves [F: research note disruption_rescheduling §2].

### 13.2 C6, default path

Stage figures are those of 11-latency: uplink 35 ms p99 [E]; analysis and resolution 25 ms p99 [F: 01-overview-and-claims A5]; local witnesses ∥ denotation 60 ms [E]; DEC 5 ms; downlink and render 125 ms [E].

| Stage | Route L (both regimes) | Route J, assumed (Jev 0.15 s) | Route J, measured (German host: p50 0.65 s, p95 0.72 s) |
|---|---|---|---|
| Uplink, analysis, resolution | 60 ms | 60 ms | 60 ms |
| Witnesses / Jev (deadline: submit + 700 ms, 11-latency §6) | 60 ms | 150 ms | answer at ≈ 0.71–0.78 s without pre-submit speculation: later than the deadline in more than half of the cases [E] |
| DEC | 5 ms | 5 ms | 5 ms |
| Engine: ≤ 120 ms, started speculatively in parallel; 0 on a pre-answer hit | 0–120 ms | 0 (hidden behind Jev) | 0 |
| Realiser | 2 ms | 2 ms | 2 ms |
| Downlink, render | 125 ms | 125 ms | 125 ms |
| **Structured result and full text** | **≈ 0.25–0.37 s** | **≈ 0.34 s** | **≈ 0.78 s when Jev is in time; otherwise a PROPOSE at ≈ 0.78 s and the answer one tap later** |

Statements:

- **1.0 s target for the structured result.** Met on Route L in both regimes. Met on Route J under the assumed regime. Under the measured regime a Route J request either shows the answer by about 0.8–0.95 s or shows a restatement in the same time. A late Jev answer is a veto. It is never waited for beyond the deadline.
- **3.5 s limit.** Met in every case with more than 2.5 s of slack. It does not depend on Haiku.
- The full text is complete at the same instant as the structured result. No second paint replaces text under the user's eyes.

### 13.3 C6 with generated wording

The template draft is rendered as in §13.2. The slot-mode version follows only on request, so its clock starts at the request for "andere Formulierung". Assumed: Haiku 1.4–3.0 s + gates 5 ms + Jev 0.15 s = 1.6–3.2 s. Measured: TTFT 1.0–1.8 s median, plus about 150 tokens at 240–290 tokens/s (0.5–0.6 s) [F: research note small_llm_fallback_latency §1], plus Jev 0.65–0.72 s: a median of about 2.2–3.1 s, with p95 not proven. After a deadline of 3.2 s the alternative is dropped and the template draft stays. Completeness never waits for this path.

### 13.4 C7

| Stage | Assumed | Measured |
|---|---|---|
| Analysis, no covered reading, acknowledgement rendered | ≤ 0.25 s | ≤ 0.25 s |
| LP candidate validated → PROPOSE (when LP succeeds) | ≈ 0.3–0.4 s [E] | ≈ 0.3–0.4 s [E] |
| Haiku plan (typically ≤ 120 output tokens; hard cap max_tokens = 250), started at 0.07 s after submit | 1.4–3.0 s | median 1.4–2.3 s (TTFT 1.0–1.8 s + 0.4–0.5 s); **p95 unknown** |
| Validator | 5 ms | 5 ms |
| Jev paraphrase check (optional in proposal mode; waited for at most 0.4 s, and never past 3.28 s after submit) | 0.15 s | at most 0.4 s; an answer at 0.65–0.72 s is too late and is not used |
| Paraphrase render, downlink | 0.13 s | 0.13 s |
| **PROPOSE shown** | **1.8–3.4 s** | **median ≈ 1.6–2.5 s without the Jev answer; at most 0.4 s later when the check is waited for** |
| After the tap: engine or query, render | 0.05–0.25 s | 0.05–0.25 s |

Honest statements:

1. **Acknowledgement ≤ 0.5 s: met in both regimes.** It is deterministic. It cannot come from Haiku, whose median TTFT is above 0.5 s [F: research note small_llm_fallback_latency, summary item 2].
2. **Result ≤ 3.5 s under the assumed regime: met**, with about 0.1 s to spare at the worst end.
3. **Result ≤ 3.5 s under the measured regime: met at the medians. It is not proven at p95.** No p95 for Haiku 5.5 is published. The only TTFT figure is a median of about 1.76 s from one gateway log, read from a search snippet [F: research note small_llm_fallback_latency §1]. 04-alternatives §9.4 item 3 records this limit.
4. What the design guarantees instead is a *response* rendered by 3.49 s in every case (Haiku plan deadline t_submit + 3.28 s; 11-latency §7). The Haiku tail becomes a FALLBACK. How often is the open number; pre-submit start and hedging reduce it, and neither is measured. If the measured p95 is too high, the remaining lever is a faster generator for the same DSL (04-alternatives §7.1, LT-2). The validator does not change.

**Load.** Haiku runs on the long-tail share only (5–15 % of requests [E]). Jev adds one call per long-tail request, far below 1,200 requests per minute [F: brief/REQUIREMENTS].

---

## 14. Correctness per error class

| Class | Mechanism in this section | Kind of guarantee |
|---|---|---|
| **D1 false fact** | Facts are atoms computed from the snapshot. Text is template(atom). Haiku cannot emit literals (DSL) or values (slot mode). Durations on instants; dates as intervals; units in the template. | By construction, given D and a correct rule model. |
| **D1 through the rule model** | PASS only with a witness accepted by an independent verifier. FAIL only with an arithmetic certificate from F1–F8. Otherwise UNKNOWN. Legal review, casebook, differential test (§4.6). | Bounded by testing; target zero defects. **Not provable.** |
| **D2 misinterpretation** | Mostly owned by 05–07 and 10. Additions here: the status header restates every focal entity with its state; tiers stop phonetic substitution; premise satisfaction breaks ties only inside a tier; long-tail plans are proposals until S10 is certified. | Statistical (stratum S7). Exposure is limited because the entity is named in the first line. |
| **D3 unconfirmed write** | Engines are read-only. Actions are WritePlans handed to WR with read-set preconditions. Drafts are PREVIEWs. | By construction. |
| **D4 overclaiming** | Closure atoms need a full enumeration with certificates. Claims name the search depth. Capacity "reicht" needs a witness and "reicht nicht" a relaxation proof. Three-valued counts. Convention robustness for verdicts that flip. "Stand" clauses. No probability for risk. | By construction. |
| **Missing required caveat** (wrong under 00 §1.4) | The obligation loop O1–O8 is total. Premise corrections depend on detector recall (§6.2). | By construction for O1–O5, O7, O8. Statistical for O6 on relational premises. A missed premise correction is counted as an error in the stratum of the response that carries the premise: S1 or S2 for views, S7 for open questions (00-challenges §6.5). |
| **D5 clarification** | Tier ties are broken by denotation only when exactly one candidate satisfies the constraint. Convention defaults are stated, not asked ("Horizont 60 Tage"). Proposals count here. | A cost; measured. |
| **D6 coverage** | Engine catalogue, generic analytics, long tail. The certificate rule adds some "nicht entscheidbar". | A cost; measured. |

Independence: engine verdicts share no failure mode with any model. Search and verifier share only the parameter table (§4.6). In the long tail only the validator counts as a guarantee; Jev in two option orders, or a Jev Noul and a Jev Choice on one judgement, are not independent and are not counted [F: brief/REQUIREMENTS].

---

## 15. Worked examples

Fixture: "now" is 2026-12-14 09:30; data as in corpus G3 fixtures F1–F11. Corrected golds are from corpus/audit-G3.

**E1 — G3-001** "Maier ist krank, wer übernimmt seine Touren morgen?"
OpenRequest: `who_can`, replacement; Maier → D-105 (exact_name; Meier and Meyer are phonetic and are not used); time 2026-12-15; presupposition (D-105, sick) → true. Engine: A = {4730, 4731}; A+ = {4733 on 2026-12-17}; one unit, 5.4 h; K-NL 78 passes R5.

| Candidate | Verdict | Certificate or reason |
|---|---|---|
| D-112 Schmitt | PASS | 4720 ends 15:30, 11 h rest ends 02:30 ≤ 06:00; Code 95 interval starts 2027-01-01, after the date; 37.0 − 5.4 = 31.6 h left |
| D-102 Müller, Sven | PASS, one warning | Code 95 until 2026-12-20 (O2) |
| D-111 Schmidt | UNKNOWN | R2: licence expiry NULL; remediation "Führerscheindatum nachtragen" (O3) |
| D-105 Maier | FAIL | R1, F1 |
| Hamburg and Leipzig drivers | tier 0p | "+ n nur mit Anreise am Vortag"; not named, not suggested |

Rank: D-112 and D-102 are within tolerance except for the warning; rendered with D-112 first and the warning stated. O7: "auch Tour 4733 am 17.12. liegt in der AU bis 18.12." Buttons: assignment previews. **Matches the gold.**

**E2 — G3-018 (corrected gold)** "Kann Meier die Touren von Maier übernehmen?"
Meier → D-104 and Maier → D-105, both exact_name. R2–R4 PASS (CE until 2031-08-31, Code 95 until 2030-03), 50.0 h left. R9: D-104 is in Hamburg, about 430 km (about 5.5 h) from Köln, and the unit starts in Köln at 06:00 on 2026-12-15. The kernel evaluates the positioning variants separately:

| Variant | Result | Certificate |
|---|---|---|
| Drive a truck to Köln **today**, rest 11 h, drive 4730/4731 tomorrow | Driving time is legal: 5.5 h today and 5.4 h tomorrow are **separate days**. FAIL on R5. | F1: no vehicle is free in Köln or Hamburg on 2026-12-15; K-NL 78 is already in Köln and is needed for the tours [F: G3 fixture F6] |
| Drive a truck to Köln in the night before the 06:00 start | FAIL | F2: 5.5 h + 5.4 h = 10.9 h in one daily period > 10 h. This figure applies to this variant only. The vehicle is missing here as well. |
| Start from Hamburg on the morning of 2026-12-15 | FAIL | F3-type: he cannot be in Köln at 06:00 |
| Travel to Köln today without a vehicle, 11 h rest before 06:00 | CONDITIONAL | Condition: arrival in Köln by 19:00 today. The legal status of such travel time needs legal review (§4.6). |

Verdict: CONDITIONAL, tier 0p. Text: "Thomas Meier (D-104) ist qualifiziert, steht aber in Hamburg (ca. 430 km). Möglich nur, wenn er heute ohne Fahrzeug nach Köln anreist und vor 06:00 elf Stunden Ruhezeit hat; ein freies Fahrzeug für die Anfahrt gibt es nicht. Nicht empfohlen. Vor Ort möglich: Schmitt, Klaus (D-112); Müller, Sven (D-102)."
The earlier gold rejected Meier with "10.9 h über dem Tagesmaximum". That mixes two days. The real blockers are positioning and the missing vehicle. Because F evaluates each variant on a timeline, the 10.9 h figure can only appear attached to the night-drive variant. **Matches the corrected gold.**

**E3 — G3-008** "Kann Hoffmann die 4741 übernehmen?"
R2–R4 PASS; R6 UNKNOWN (stale). Text: "Nicht prüfbar: Fahrerkarte zuletzt am 11.12.2026 06:10 ausgelesen. Qualifikation passt (CE bis 30.06.2030, ADR Basis bis 01/2029)." Remediation: "Fahrerkarte auslesen (Aufgabe anlegen)". **Matches the gold.**

**E4 — G3-010 and G3-064 (corrected golds)** "Wer kann am Sonntag die 4760 fahren?" / "verschieb die 4760 auf Sonntag 22 Uhr"
Status header: 4760 has D-113. Tour-intrinsic R7: HH-NL 220 has 18 t; the departure on Sunday 14:00 lies inside 00:00–22:00; frozen goods are not on the exemption list; no permit is recorded → FAIL F7 for every driver. Headline: "Mit dem aktuellen Plan darf niemand fahren (Sonntagsfahrverbot bis 22:00)". This "niemand" is a Closure over a tour-intrinsic rule. Repairs, each re-checked by F: departure 22:00 → arrival about 09:15 on Monday (9.75 h driving and two 45 min breaks), after the 06:00–08:00 window; warning "nutzt einen der zwei 10-Stunden-Tage"; departure on Saturday; permit.
For the write G3-064, WR's PREVIEW shows the diff 14:00 → 22:00 and attaches the same atoms: ETA about 09:15, window missed, customer to be informed. **Matches the corrected golds** (09:15, not 09:30).

**E5 — G3-028 (corrected gold)** remaining driving time for D-107.
Replay: 6.5 h planned driving on 4712. Derived: 9 − 6.5 = 2.5 h (3.5 h with a 10-hour day; none used this week). Weekly: min(56 − 6.5, 90 − 52 − 6.5) = 31.5 h. The 50 min delay is a non-driving segment and enters no sum. Text ends with "laut Plan und Fahrerkarten-Download 05:35; keine Live-Werte". **Matches the corrected gold.**

**E6 — further items, in brief.**

| Item | Mechanism | Outcome |
|---|---|---|
| G3-012 "jemand mit Tank-ADR, der morgen frei ist?" | Tank holders {D-101, D-110}, both FAIL F1; all others FAIL F6 on a complete field. Closure "Niemand (2 Fahrer mit Tank-ADR, beide verplant)". Tier 1: D-101 becomes free if 4752 moves. | matches |
| G3-089 "Schmitt ist doch heute unterwegs" | `challenge_previous`; claim true (4720); the stored graph holds D-111, not D-112. "Die Liste zeigt Klaus Schmidt (D-111, mit dt). Klaus Schmitt (D-112) ist unterwegs und steht nicht in der Liste." | matches |

**Known content gaps.** G3-038: the answer cannot name the vehicle for 4742, because nothing in D assigns one; it gives a CONDITIONAL where the gold names L-NL 910. G3-013: the end of the cabotage cooling-off for L-NL 905 cannot be derived from the log and is not stated; the corrected gold agrees. G3-100: see §10. G1-080 ("wer hat noch lenkzeit für köln heute") has two readings with different result sets and gets a CLARIFY where the gold answers directly: safe-cost.

---

## 16. Weakest points and their detectors

| # | Weak point | Why no invariant catches it | Detectors |
|---|---|---|---|
| 1 | **The rule model is wrong while every invariant holds.** A misread legal parameter or a mis-modelled rest rule gives certified-looking wrong verdicts. | Search and verifier read the same table. | Casebook regression on every registry change. Search–verifier disagreement alarm. Differential runs against the tenant's tachograph analysis software. Every infringement later recorded against a tour that F passed is an incident. |
| 2 | **Data is wrong inside its freshness bound.** A sick driver who is not entered; a workshop slot confirmed by mistake. | The engine is correct given D (assumption A10). | The dispatcher assigns a driver that F marked FAIL, or rejects the top suggestion (logged per rule). Absence records back-dated after a suggestion. "Stand" and "laut …" clauses make the basis visible. |
| 3 | **A convention hides a good candidate or excludes wrongly.** Same-day blocking, the positioning tier, the relevant neighbourhood, horizons. | Conventions are settings, and a setting can contradict local practice. | Picks from "weitere" or "ausgeschlossen". Manual assignments that F classifies as tier 0p or FAIL. Review with the tenant's dispatchers (04-alternatives M-12). |
| 4 | **Relational and embedded premises are missed** (G3-047, G3-100). | The status header covers blocking states only. | A labelled false-premise set per trigger class; recall per detector. Production signal: rephrase within 30 s after an answer. The offline shadow teacher (04-alternatives M-11). |
| 5 | **Engine coverage and the proposal tax.** Each question shape needs an engine or a DSL form. Until S10 is certified, the long tail costs a tap. With a tail of 15 % rather than 5 %, proposals alone exhaust the 10 % D5 budget. | It is a cost, not an error. | Weekly FALLBACK and PROPOSE rates, clustered by `Unsupported.reason_code`. Proposal acceptance rate. |
| 6 | **Too many UNKNOWN.** Stale tachographs, or "no schedule found" without a certificate from F1–F8. | Soundness is bought with undecided cases. | Share of UNKNOWN by cause. If "nicht entscheidbar" is frequent, the certificate family must grow, with a casebook entry for each new member. |
| 7 | **Caveat fatigue.** A complete obligation list can bury the blocker. | Completeness is by construction; attention is not. | Whether users act on a suggestion that carries an O1 obligation without opening it. |

---

## 17. What must be measured

1. Engine latency p50, p95, p99 at 600 / 400 / 2,000 and at five times that size; hit rate of the pre-answer cache. Replaces §13.1.
2. Casebook error rate and search–verifier disagreement rate: the release gate for the kernel.
3. Share of "no schedule" results without a certificate: whether the FAIL family must grow.
4. Freshness distributions of tachograph, GPS and workshop data at real carriers: the bounds of §4.5.
5. Frequency of untimed tours: the default of the same-day convention.
6. Presupposition recall per detector and per trigger class.
7. Haiku 5.5 from a German host, effort low, thinking disabled: TTFT and total at p50, p95, p99; schema compile time; independence of two hedged calls. This decides the C7 deadlines and whether C7 needs another generator.
8. Pause-to-Enter interval for typed requests.
9. Long-tail share of traffic; LP success rate; DSL validity rate; validator rejection reasons; proposal acceptance rate.
10. Jev agreement with truth on German paraphrase checks, and ρ with Haiku errors.
11. Slot-mode drafts: gate rejection rate and residual semantic errors.
12. Golden-file coverage of RL: template × atom shape × context.

---

## 18. Open issues for integration

1. **Resolved (00-challenges §6.4 note).** Slot mode is compatible with INV10 under the stated conditions: connective text only between code-filled slots; gated, so that every fact token matches a slot; marked "andere Formulierung"; inside a PREVIEW draft or as an optional alternative; never a value or parameter. §10 states the same. Original issue: INV10 forbids model output as a *displayed value*. Slot-mode Haiku writes connective wording around code-substituted values, inside a labelled draft. This section reads that as compatible. The wording of INV10 in 00-challenges §3 should say so explicitly, or slot mode must be dropped.
2. **Resolved (00-challenges §6.3 and §6.5).** PROPOSE and JOIN are response types with judge rows; open-question gold is bounded by the closed list of option generators; the owner stratum of a missed premise correction is the stratum of the response carrying the premise (S1/S2 for views, S7 for open questions), stated in §14. Original issue: PROPOSE and JOIN as response types; a closed list of option generators for C6 golds; and an owner stratum (S7 is proposed) for missing premise corrections, which are statistical for relational premises.
3. **Resolved (00-challenges §6.5).** Parsers and the legal rule model are not strata; they are verified by property tests and casebooks with a zero-defect target. Legal review stays a precondition (item 8). Original issue: this section treats the legal rule model as a casebook-verified component with a zero-defect target. 00 §1.6 still reads "ANSWER facts: 0 by construction, with D accepted as correct". That sentence should add "and the rule registry reviewed".
4. **Resolved (ID-8).** The C7 deadlines of 11-latency are canonical: Haiku plan by t_submit + 3.28 s, rendered by 3.49 s; while S10 is proposal-only the Jev paraphrase check is optional, with the deadline min(its start + 0.4 s, t_submit + 3.28 s); once S10 is certified for EXEC the deadline is t_submit + 3.28 s and a missing answer is a veto → PROPOSE. §12 and §13.4 now use these values. The C6 Jev deadline is 700 ms (§13.2). The plan is typically ≤ 120 output tokens, with a hard cap of max_tokens = 250, as in 11-latency §7.3.
5. **Resolved (00-challenges §6.5).** LP long-tail candidates belong to S10 (proposal-only at launch): anything GR cannot render and re-parse is outside grammar coverage.
6. **Corpus fixture gaps** [F: corpus/audit-G3]. G3-022 (and G3-021, G3-056, G3-035) lack times; G3-020 lacks the status of HH-NL 4790 today; G3-043 and G3-095 need a defined search result. Until then the engine yields UNKNOWN or CONDITIONAL where the gold asserts.
7. **Convention entries this section depends on** (A-convention-book): same-day blocking by untimed tours; the tolerance for "gleichwertig"; "kritisch" and "gefährdet"; the relevant neighbourhood of O3; freshness bounds; the default window for share claims (G2-031); both bases for tour counts (G5-099).
8. **Legal review is a precondition, not a task of this document.** No parameter in §4 may be coded from this text. Stays open as a stated limit.
9. **Resolved (ID-10).** A write proposed from an engine answer with UNKNOWN preconditions needs an explicit itemised acknowledgement; FAIL blocks; tenant option `block` (§5.1).
10. **Suggestion engine for G2-144 (08-forms-writes-workflows issue 8).** Covered in name by the catalogue entry shipment insertion (§5.3). The engine's rule subset and cost are not specified; this stays open.
