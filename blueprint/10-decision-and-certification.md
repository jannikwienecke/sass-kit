# 10 — Decision and certification

This file specifies the decision function DEC, the two acceptance routes, the Jev bundle, the modes and strata, the certification statistics, monitoring, change management, and the correctness theorem of the blueprint. It answers CH1 (decision side), CH11, CH12 (option sets), CH22 and CH24 of `00-challenges.md`, and it discharges proof obligations PO-S, PO-R and PO-C as far as a written design can.

Marking: **[F: source]** is a fact from a named file. **[E]** is an estimate that a measurement must replace. **[C]** is a number computed for this file from a stated formula; every [C] number was recomputed with an exact binomial routine and can be checked by hand.

The central position of this file is plain. "Never wrong" in the sense of `00-challenges.md` §1.6 has three parts. Part one is proven by construction and needs no statistics. Part two is a measured bound of 0.1% per stratum, valid under three named assumptions. Part three is a cost that is measured and may exceed its budget. No mechanism below is allowed to blur these parts.

---

## 1. Principles

1. **DEC decides over responses, not over plans.** For every candidate response, DEC knows the set of readings under which that response is correct. A CLARIFY covers every reading it lists. An EXEC covers one. A JOIN covers several and shows each. DEC picks the cheapest response whose covered set contains every reading that survived elimination.
2. **Two acceptance routes.** Route L uses deterministic gates and the local witnesses LV and LP. It involves no vendor model, so its latency and its certificate do not depend on one. Route J relaxes three named gates of Route L and adds a Jev veto. Jev never selects a plan and never replaces one. A missing or late Jev answer is a veto.
3. **Detectors are assigned to failure modes, not counted as votes** (§9).
4. **The certificate is black-box and end-to-end**, per stratum, on labelled real traffic (§6). The rules of §2 make the measured risk small at useful coverage. They are not the proof.
5. **Every stratum starts in confirm mode** and graduates only with a certificate (§4).
6. **ε has priority over the budgets.** No threshold is ever loosened to save a question (`04-alternatives.md` §9.4 item 5).

Alternatives for this layer (a threshold on Jev confidence, vote counting, a single learned score, permanent confirmation, optimistic execution) are compared and rejected in `04-alternatives.md` §4. The two facts that decide it: Jev returned probability exactly 1.0 on 56.4% of answers in one study, 9 of them wrong [F: research note `jev_quantitative_limits`]; and at an error correlation of 0.5, two signals with 7% error are jointly wrong on 3.75% of items against 0.49% under independence [F: research note `selective_prediction_guarantees`].

---

## 2. DEC step by step

### 2.1 Inputs

DEC is a pure function of a signal record Σ(x). It runs in ≤ 5 ms [F: `00-challenges.md` CH11] after submit, over signals that were mostly computed before submit (`02-architecture.md`). Every missing signal takes its worst value (INV8).

| Family | Signal | Producer | Latency [E unless marked] |
|---|---|---|---|
| F1 structure | Complete reading set (at most 32; truncation raises a recall flag). Per reading: plan p, nf(p), class, risk class R0–R3, template id (plan shape with values abstracted), token alignment, uncovered and unsupported lists, provenance per element, rule list with entry kinds FIXED / SOFT / TENANT / ALWAYS-CLARIFY, mentions with match kind and confusables, context mode and candidate slots, ambiguity kinds | LA, GR, CE (`05-understanding.md`, `06-grounding.md`) | ≤ 25 ms p99 |
| F2 data | Denotation digest and size per reading, premise check, no-op check, record versions against the screen | DL | 25 ms p50, 60 ms p99 |
| F3 local witnesses | LV content-token tags, class distribution, OOS score, plan sketch, pair score P(u ≡ rendering) per reading; LP's own plan | LV, LP | 6 ms p50 for LV; 2.76 ms per sample at sequence length 32 [F: prior-art report] |
| F4 Jev | One bundled call (§3) | JV | 0.15 s assumed; p50 0.26–0.65 s measured [F: brief] |
| F5 input stability | nf identical across ASR n-best mass ≥ 0.95; identical under re-segmentation that preserves token order | code | 2 ms |
| F6 session | Bindings from earlier picks; user-scope conventions | session store | 0 |

DEC places six requirements on the understanding layer, because the argument below depends on them. They are test obligations of `05-understanding.md` and `06-grounding.md`.

| Id | Requirement |
|---|---|
| U1 | **Over-generation.** Every type-compatible reading is returned: every date field a time expression could bind to, every role a preposition admits, every slot a replacement could target. A default that suppresses alternatives is tagged SOFT unless the convention book marks it FIXED or TENANT. |
| U2 | Confusables are complete for the phonetic key and for Damerau distance ≤ 1, across all entity types, including inactive records. |
| U3 | Gazetteers are complete and not derived from tenant data (DACH and EU localities, exonyms such as Posen, postcodes). An exact gazetteer hit is never "corrected". |
| U4 | Identifiers are exact keys. A non-existing identifier yields no reading, plus near identifiers as confusables. |
| U5 | A table of known-unsupported concepts (direction, urgency on tours, traffic) and of vague terms with tenant suggestions. |
| U6 | Canonical German rendering of every reading is deterministic and round-trips: parsing the rendering returns the same nf. |

### 2.2 Step 0 — one-sided class safety

**What it does.** Two rules that hold before any other step.

- *Write ceiling.* A plan of risk class R1–R3 (write, workflow step) has no EXEC branch in DEC. Its strongest response is PREVIEW. The response type of DEC for these classes has no EXEC constructor, and WR accepts a commit only with a confirmation token issued for a rendered preview (`08-forms-writes-workflows.md`). Opening a form is R0, because nothing is saved until the user submits it. A write whose precondition check returns FAIL gets no confirmable preview. A write whose precondition check returns UNKNOWN (stale or missing data) gets a preview only with an explicit, itemised acknowledgement of each unknown check; the preview never states that the write is eligible. The tenant may set `block` instead (`unknown_on_assign`, `A-convention-book.md`).
- *One-sided class doubt.* If any reading is a write or workflow while another is a read or question, or if LV's class head puts ≥ 0.02 [E; fitted on calibration to LV's class miss rate] on a class of a different side than the chosen reading, then the response must not act for one side silently. Allowed responses are a read ANSWER or view with the write as an offered button, or CLARIFY.

**Why it is correct.** The rule is one-sided: every class error is pushed to the side that changes nothing. G5-044 "Kann Becker 4741 übernehmen?" with LV at question 0.93 and write 0.06 [E] becomes an ANSWER for driver D-110 with a "Zuweisen?" button, never a write preview. G5-070 "Tour 4730 ist storniert" on a planned tour keeps both a write and a question reading, so it becomes CLARIFY: "4730 ist geplant. [Stornieren (Vorschau)] [Nur nachgefragt]".

**Cost.** None. **Failure and detector.** A read shown where a write was meant costs one tap; it is counted in the offered-button click rate per template. The reverse error, a write preview for a question, is inside ε for S5 and is a mutation operator of §9.

### 2.3 Step 1 — eliminations by hard evidence

DEC removes readings only on evidence that is not a matter of likelihood. The order is fixed, and each elimination is written to the decision trace.

| # | Evidence | Example |
|---|---|---|
| 1 | Type constraint of the slot | G5-044: "übernehmen" needs a driver, so customer K-2004 Becker is removed. |
| 2 | Schema unsatisfiability | G2-015 "Touren nach Berlin und Hamburg": `destination = Berlin ∧ destination = Hamburg` on a single-valued field is removed; the ∈ reading stays. |
| 3 | Premise check against D for presupposing constructions | G3-001 "Maier ist krank, wer übernimmt …": D-104 and D-106 share the phonetic key but are not sick. |
| 4 | No-op check for writes: the diff is empty | G2-093 "Verschieb die 4741 auf nächsten Mittwoch": the 16.12. reading is the tour's current date and is removed; 23.12. remains. |
| 5 | FIXED and TENANT entries of the convention book | A-convention-book. |
| 6 | Context within one role and type | A session binding, the open record, a record shown in the open record in the slot's role (the driver of the open tour), or, for reads only, exactly one visible row decides **only among candidates of the same slot and the same entity type**. G2-063 "Müller ist krank" with tour 4711 open: D-101, the driver of that tour, is taken over D-102, with a chip naming the context. |

Rule 6 has three hard limits. Context never decides between roles: in G5-041 "Zeig die Touren von Müller" with customer K-2001 open, the three drivers and the customer are different roles, so all four stay. For voice, visible rows never decide between homophones (G5-040). And context does not decide when the diff of the context candidate is empty (a no-op, G4-066): that candidate is removed by rule 4, and the remaining readings are decided as they would be without context (`08-forms-writes-workflows.md` §9 row (d); C-REF-CONTEXT in `A-convention-book.md`).

**Why it is correct.** Rules 1 and 2 remove readings that cannot be executed in L. Rules 3 and 4 remove readings that contradict D at τ. This is safe only as far as D is right (Assumption A10 of `00-challenges.md`), and it is the one place where a data error can remove the gold. Rule 5 is exactly as right as the convention entry; §2.4 states what a FIXED entry must have behind it. Rule 6 is a certified mode rule, measured inside the stratum certificate like everything else.

**Cost.** Rules 3 and 4 need F2: 25 ms p50. **Failure and detector.** A premise or no-op elimination against stale data: DEN (Step 3) requires record versions on screen to equal D. A wrong FIXED convention: §9 and §10.4.

### 2.4 Step 2 — merge and JOIN

1. Readings with equal nf are one reading.
2. **SOFT alternatives.** For every SOFT convention used, CE has enumerated the alternatives (U1). DL computes the denotation under each. If all denotations are equal at τ, the response is one view with a chip that names the alternatives ("Lieferung oder Abholung heute: gleiche 12 Sendungen"). This is a JOIN, not an EXEC of the default, because the judge compares nf and the gold may be the other alternative.
3. **Referent JOIN.** Readings that differ only in the referent of one slot merge when exactly one referent has rows under the rest of the plan. The view names every referent with its count. G2-052 "nur die nach Halle": "Halle (Saale) 2 · Halle (Westf.) 0". G5-017 "Touren nach Neustadt": "Neustadt in Holstein 1 · 16 weitere Neustadt: 0". The rule also holds across roles: when the readings differ in the role of one mention and exactly one reading is non-empty, the response is a JOIN, and each empty reading is shown as 0 with its plan. G2-064 "die von Müller" on today's tours: tour 4711 of Stefan Müller, and "Sven Müller: 0 · Jan Mueller: 0 · Kunde Müller Logistik: 0" (`07-dialogue.md`). This does not contradict rule 6 of Step 1: no reading is eliminated by context, and every reading is displayed.
4. **Two-tab JOIN** for a SOFT binding with different, non-empty denotations, where the convention book allows it: "Lieferung heute (n) · Abholung heute (m)" (`04-alternatives.md` §9.3).
5. **Dual-fact ANSWER**: an exact match fails its premise and a neighbour satisfies it. G3-042 "seit wann ist Meier krank?": "Thomas Meier (D-104) ist nicht krank. Tobias Maier (D-105) ist seit 12.12. krank."
6. **Answer plus offered action** (Step 0).

JOIN is limited to R0 reads and answers. Two write readings merge only if targets and diff are identical.

**Why it is correct.** A JOIN is correct under every surviving reading and displays each one, which is the amended judge rule (`03-plan-language-and-responses.md`). **Cost.** One denotation per alternative, run in parallel inside the F2 stage; at most 8 per request [E]. **Failure and detector.** A JOIN is wrong if the gold reading was never enumerated. That is the missing-reading failure mode of §9. Whether a union with a breakdown is an acceptable answer when two referents both have rows is open decision 1 of `04-alternatives.md` §10; until it is decided, that case is a CLARIFY.

### 2.5 Step 3 — hard predicates

Let r\* be the single reading or JOIN that remains. If more than one remains, UNIQ is false.

| Predicate | True when |
|---|---|
| UNIQ | Exactly one reading or JOIN remains. |
| COV | No uncovered content token. A token is content if it is outside the position-dependent non-content list **or** LV tags it as content. In particular, no uncovered negation, exclusion or quantity token. |
| SUP | Every plan element is stated (with span), carried by a certified context rule, derived, or a FIXED or TENANT default. No SOFT default that changed the denotation, no ALWAYS-CLARIFY entry. |
| RES | Every mention is strong (table below). Read exception: a read whose typed surname matches one record exactly, while other records share its phonetic key, is strong and proceeds with a "klingt ähnlich" chip. Writes follow the tenant setting `typed_homophone`. A unique correction of a token that is not an entity does not make RES false (see below). |
| CTX | The follow-up mode is fixed by a marker rule ("nur", "und", "ohne", "davon", full noun phrase) and exactly one slot is a candidate. |
| DEN | Not (empty denotation while a weak or eliminated reading is non-empty). Record versions on screen equal D. For bulk writes, the target count is within the tenant limit. |
| STAB | F5 holds. |
| RECALL | No recall flag (unparsed span, unknown content token, truncation, known-unsupported concept). LV's top class is the class of r\*. LV's OOS score is below its threshold. LP's plan, if it produced one, has the same nf as r\* or is among the eliminated readings. |

Strong resolution:

| Mention | Typed | Voice |
|---|---|---|
| Identifier | Exact key, record exists | Digit grouping unique, record exists, all n-best hypotheses agree. R2–R3 writes add a read-back. |
| Place, customer | Exact unique, case- and umlaut-folded exact, or curated alias. Edit-distance neighbours do not block an exact hit (G2-054 "Touren nach Hamm" is Hamm, not Hamburg). | The same, and no homophone in the gazetteer subset the tenant uses. |
| Person, reads | Exact decides. Records with the same phonetic key are shown in a "klingt ähnlich" chip (corrected gold of G1-036). Under `always_ask` a read with such neighbours is a CLARIFY. | No homophone neighbour, or neighbours removed in Step 1. |
| Person, writes (R1–R3 under the default `ask_writes`; R2–R3 under `ask_r2plus`) | Exact **and** no active record of the same type with the same phonetic key, unless Step 1 removed the neighbours. Otherwise CLARIFY (G1-065, G1-108). | As for voice reads, plus read-back. |
| Any | Edit distance 1 or 2, prefix, phonetic, ASR alternative, learned alias on probation: never strong. | Same. |

The split between reads and writes for typed surnames is the tenant setting `typed_homophone` (`00-challenges.md` §6.6 CH4; C-REF-HOMOPHONE in `A-convention-book.md`). It has three values:

| Value | Reads | R1 writes | R2–R3 writes |
|---|---|---|---|
| `ask_writes` (default) | exact match plus "klingt ähnlich" chip | ask | ask |
| `ask_r2plus` | exact match plus chip | exact match, with the chip in the preview | ask |
| `always_ask` | ask | ask | ask |

No value lets the exact match alone decide a write of R2 or above.

**Corrected tokens that are not entities.** RES is about mentions of entities and values. A misspelt noun or function word ("Tuoren" for "Touren") is a different case. If the correction is unique in the sense of `06-grounding.md` §5.5 (the corrected reading is the only complete reading at the minimum edit cost), the token counts as covered and known: COV, RES and RECALL stay true, and the correction does not block EXEC. The correction is displayed with the result (INV3). A corrected *entity* token stays under the last row of the table and is never strong.

**Why it is correct.** Each predicate is the complete deterministic detector of one failure mode in §9, under U1–U6. **Cost.** All predicates are table lookups on Σ. **Failure.** A predicate is only as complete as its input. COV misses a token that both the non-content list and LV call non-content. RES misses a user who typed a wrong but existing name (§6.6).

### 2.6 Step 4 — the risk score

**What it does.** A frozen, monotone gradient-boosted model ŝ(x) estimates P(wrong | shown). There are two versions: ŝ_L for Route L, and ŝ_J, which also sees the Jev detector of §3.

**Features are schema-free.** No feature names a field, an action or a tenant. The features are: reading counts before and after each elimination rule; the weakest match kind; confusable counts; token and atom counts; presence of negation, coordination, quantifier, relative clause; context mode and the number of carried constraints; the number of calibration examples of the template; the minimum support among the rules used; LV margins (class, pair score, minimum content-tag confidence); OOS score; agreement of LP; input mode; ASR confidence; denotation size.

**Why this form.** Monotone constraints (for example, more confusables never lower the score) make the accepted set nested in the threshold, which the fixed-sequence procedure of §6.2 needs. Schema-free features are what lets a certificate say something about a new field (§11.2). The score carries no guarantee by itself. Its only job is to order requests so that a threshold has good coverage. A badly fitted score loses coverage, not validity.

**Cost.** Below 1 ms. **Failure and detector.** Covariate drift of the feature vector (§10).

### 2.7 Step 5 — the decision table

The first matching row wins.

| # | Condition | Response |
|---|---|---|
| 1 | Meta command matched exactly | EXEC meta |
| 2 | Positive out-of-scope category match ∧ no reading ∧ LV OOS score ≥ θ_oos | REFUSE with the category |
| 3 | Known-unsupported concept or vague term present | CLARIFY: "kein Feld für …", the table's suggestions, and the covered rest as a non-executed option (G5-008 "Richtung Osten", G5-023 "dringende Touren") |
| 4 | Stratum mode ≥ M1 ∧ all hard predicates ∧ template certified ∧ ŝ_L ≤ λ_L[stratum] | **Route L**: EXEC or JOIN (R0), PREVIEW (writes, workflow first step), ANSWER through an engine (C6) |
| 5 | Stratum mode = M2 ∧ the hard predicates with the Route J relaxations ∧ ŝ_J ≤ λ_J[stratum] ∧ the Jev detector passes before its deadline (§3.3) | **Route J**: the same responses |
| 6 | Exactly one reading, and row 4 or 5 failed (mode, a predicate, the score, a Jev veto, no Jev answer in time for the Route J deadline D_J of §3.3) | PROPOSE: "Verstanden als: … [Anwenden]" |
| 7 | ≥ 2 readings ∧ no recall flag ∧ the option set passes the conformal rule (§7) | CLARIFY with options |
| 8 | A question whose exact-match reading fails its premise while a neighbour satisfies it | Dual-fact ANSWER |
| 9 | Recall flag or no reading, in scope by LV class | Acknowledge within 0.5 s; LP's plan if it validates, else LT. The result returns as PROPOSE, never EXEC, while S10 is uncertified. |
| 10 | Otherwise | FALLBACK with the manual path pre-filled with the stated, covered elements |

The **Route J relaxations** are exactly three: (a) the template is not yet certified for Route L; (b) λ_L < ŝ ≤ λ_J; (c) UNIQ was reached through a SOFT default whose ambiguity kind is on the Jev whitelist (§3.4). Every other predicate is unchanged.

**Late Jev answers: the pending restatement.** Row 5 can be undecided when the response is due, because all its conditions hold except that the Jev answer is still outstanding. In that case the server emits a *pending restatement* at t_submit + 345 ms, rendered by 0.47 s: the canonical plan, its chips and "wird geprüft", with no apply button. It is a progress state, not a response, and it is not judged. Then exactly one of two things happens. If the Jev detector passes in time for the result to be rendered by D_J = t_submit + 1.0 s, row 5 applies and the result replaces the restatement automatically; it is exactly the restated plan. On a veto, or with no answer in time, row 6 applies and the restatement becomes a PROPOSE card with its button. No button exists before the outcome is known, so a late change cannot move a button under the user's finger. With the circuit breaker open, DEC does not wait and row 6 applies at once.

The tenant option `hold_restatement` restores tap-to-apply: the PROPOSE card is shown at 0.47 s, and a later Jev pass only pre-loads the result (`04-alternatives.md` §9.5, `11-latency.md` §3.4).

A PROPOSE stays on screen until the user acts. A Jev answer that arrives after t_submit + 0.87 s changes nothing on screen. At most two consecutive clarifications are asked per request; then FALLBACK.

**Why it is correct.** Rows 4 and 5 are the only rows that show an interpretation without asking. Their risk is measured end to end (§6). Rows 3 and 6–10 cannot be judged wrong: under `00-challenges.md` §1.4 a clarification or fallback is correct or safe-cost. Rows 1, 2 and 8 show facts from code only. **Cost.** ≤ 5 ms. **Failure.** A row-2 REFUSE of an in-scope request is wrong only if it claims "not possible"; the wording for an uncertain case is "nicht verstanden", which is a FALLBACK.

Two corpus items show the table at work.

- G5-019 "Zeig Kühltouren, die verspätet sind, aber nicht die von Yılmaz". One reading: `reefer ∧ delayed ∧ driver ≠ D-107`. The plan without the exclusion is not a reading, because it leaves "nicht die von Yılmaz" uncovered. Row 4 shows the list with all three chips. If Jev were asked and preferred the plan without the exclusion, that would be a veto and would produce a PROPOSE of the same plan, never the other plan.
- G5-016 "Stornierte Sendungen von REWE von gestern". Under U1 the date binds to `delivery_date`, `pickup_date` or `cancelled_at`. The binding is SOFT, the denotations differ, and the response is a CLARIFY or a tabbed JOIN. If the binding were a FIXED default to `delivery_date`, there would be one covered, supported, strong reading with a low score, and DEC would show a wrong result with full confidence. No signal would fire. This is the worst failure of the whole design, and it is why U1 and the FIXED-evidence rule exist: a FIXED entry needs pick statistics whose Clopper–Pearson upper bound on the minority reading is ≤ ε, or an explicit tenant decision (`04-alternatives.md` M-5).

---

## 3. The Jev bundle for Route J

### 3.1 What is sent

One request per decision, with English instructions and criteria [F: brief; English is Jev's primary language]. The state holds the German instruction segment of the utterance, the screen type, and the active filters rendered in English from catalogue terms. It holds no record free text and no visible-row text (INV9). All questions of one request are answered in parallel and independently [F: brief]; bundling 16 questions moved answers on 0.4% of items [F: research note `jev_quantitative_limits`].

| Q | Type | Question | Options, built by code |
|---|---|---|---|
| Q1 | Choice | "Which description states exactly what the user asks for?" | The canonical rendering of r\*, plus a **contrast set**: up to three drop-one-constraint variants, one role-swap variant, one class-swap variant (question against command, view against write), one carry against no-carry variant for follow-ups |
| Q2 | Noul | `any_fits`: "Does at least one description state exactly what the user asks for?" | — |
| Q3 | Noul, one per plan atom | "Does the user state ⟨atom rendered⟩?" (per-atom "stated?") | — |
| Q4 | Noul | "Does the request contain a condition, object or instruction that description A does not mention?" | — |
| Q5 | Choice | Class: view, navigation, form, change, question, small talk, out of scope | Fixed |

**Why contrast sets.** Jev always picks an option [F: research note]. Asked about one rendering alone, it has nothing to reject. The contrast options are the specific wrong plans the design fears: a dropped constraint, a swapped role, a wrong class, a wrong carry-over. They are generated by code from r\* with the mutation operators of §9, so they are valid plans in L and their renderings are produced by RL. Contrast options never differ from r\* only in polarity, a date or a number, because those are documented Jev weaknesses [F: brief]; those differences are covered by grammar test suites and by Step 1.

**Why the companion Noul.** Removing the abstention path took accuracy on unanswerable items from 0.95 to 0.00 at mean confidence 0.79 in one audit, and the vendor's guidance for version 1.14 prefers a companion Noul over a "none of the above" option [F: brief]. No published comparison of the two exists [F: research note, marked as a gap]; the bundle's own calibration data measure it.

### 3.2 When the detector passes

The Jev detector passes if and only if all of the following hold before the deadline: Q1's top option is r\* with probability ≥ θ₁[shape, n]; Q2 ≥ θ₂; the minimum over Q3 ≥ θ₃; Q4 ≤ θ₄; Q5 is consistent with the class of r\*.

- **Thresholds are probabilities per question shape and option count n**, not "confidence". Jev's confidence is (n·p − 1)/(n − 1), so p = 0.66 is 0.31 over two options and 0.60 over seven [F: research note]. A single threshold across option counts is wrong by construction.
- **The family counts as one detector**, combined by minimum. All five questions go to the same weights about the same state. Complementary phrasings of one judgement summed to between 0.71 and 1.42 [F: research note], so the answers are neither independent nor coherent. They are used as one conservative signal.
- The thresholds are fitted with the rest of the policy in §6.2. They have no meaning outside the pinned version.

### 3.3 Operating rules

| Rule | Reason |
|---|---|
| Version pinned (`jev-1.14.0`, never `jev-latest`) | The alias moved from 1.13.0 to 1.14.0 without notice [F: prior-art report]. |
| No retries; SDK default timeout replaced | A retry returns a different sample: 50 identical requests gave 15 distinct answer sets [F: research note]. A retry would also let the system choose between two answers. |
| Answers cached by request-body hash for 10 minutes | Removes run-to-run variance for repeated requests. |
| Two absolute deadlines on the request clock for the fast classes. An answer present at t_submit + 340 ms goes into the first response. If it is not present, the pending restatement of §2.7 is emitted, and the answer stays admissible until t_submit + 870 ms, so that the result is rendered by D_J = t_submit + 1.0 s (DEC 5 ms, downlink 35 ms, render 90 ms). | The 0.5 s response never waits for a remote model (`11-latency.md`). |
| For open questions (C6) the single Jev deadline is t_submit + 700 ms (`11-latency.md` §6.2). | The C6 target is 1.0 s. |
| A missing, malformed or rate-limited answer, or an answer after its last deadline, is a **veto** | INV8. The response is then row 6, PROPOSE. |
| Circuit breaker: 5 misses in the last 20 calls open it for 30 s; HTTP 429 opens it at once | With the breaker open DEC does not wait at all. |

**Latency in both regimes.** Assumed (Jev 0.15 s): a Route J result renders at about 340 ms p99. Measured (German host p50 0.65 s, p95 0.72 s [F: brief]): the answer reaches the 340 ms deadline for almost no request at the estimated typing lead of 250 ms, and only with a speculation lead of 370 ms or more at the median [E: log-normal fit, `11-latency.md` §3.3]. The request then shows the pending restatement by 0.47 s and its result at about 0.6–0.9 s. The answer arrives before the 870 ms limit with probability ≈ 0.9998 even without speculation [E: same fit; window 0.81 s, z ≈ 3.55]. So under the measured regime almost every Route-J-only request that Jev does not veto still gets its result without a tap, but later than 0.5 s. Route L is unaffected in both regimes. Details are in `11-latency.md` §3.4.

### 3.4 The whitelist

Relaxation (c) of §2.7 lets a SOFT default stand if Jev does not veto it. It applies only to ambiguity kinds on a whitelist. **The whitelist starts with one kind: role by preposition.** Example: G2-040 "Touren mit Becker morgen". "mit" plus a person on tours prefers the driver reading (D-110) over the customer reading (K-2004); the preference is SOFT. Jev is asked with the role-swap variant as contrast.

Scope, negation, dates, numbers, entity identity and context mode are never on the whitelist. Double negation, date comparison and counting are listed weaknesses of Jev [F: brief]. A kind enters the whitelist only when the mutation suite shows, for its operator, that the upper bound of the co-miss correlation between Jev and LV is ≤ 0.3 (§9), and the stratum is then re-certified.

### 3.5 The veto bound

Let B′ be the event that the deterministic and local part of Route J accepts (row 5 without the Jev condition), and let J ⊆ B′ be the event that Jev also passes in time. Let v = P(not J | B′) be the veto rate, which includes late answers. Let R_L′ = P(wrong | B′) and R_J = P(wrong | J).

**Claim.** For any behaviour of Jev whatsoever, R_J ≤ R_L′ / (1 − v).

**Proof.** J ⊆ B′, so P(wrong ∧ J) ≤ P(wrong ∧ B′) = R_L′ · P(B′). Also P(J) = (1 − v) · P(B′). Dividing, R_J = P(wrong ∧ J) / P(J) ≤ R_L′ · P(B′) / ((1 − v) · P(B′)) = R_L′ / (1 − v). ∎

**What the bound gives.** It holds without any assumption on Jev: not on its German accuracy, its calibration or its version. v needs no labels. R_L′ is the risk of a hypothetical policy and can be bounded from the labelled calibration data, because gold is authored independently of the system (§6.1). So if Jev degrades silently, the damage is capped by a number that is known in advance and a rate that is visible within minutes. A model that selects among plans has no such bound: its error is not confined to the errors of a fixed deterministic set.

**What the bound does not give.** It is not the certificate. With an upper bound on R_L′ of 0.4% [E] and v = 30% [E], the cap is 0.57%, far above ε. The certificate of Route J is the direct measurement of §6. The bound is the worst case behind it, and it is the reason Route J can be switched back on quickly after a version change (§11.3).

---

## 4. Modes and graduation

| Mode | Rows 4 and 5 of the table | Use |
|---|---|---|
| M0 | Both closed. Every interpretation is a PROPOSE or CLARIFY. | Launch of every stratum; degraded mode when LV or DL is unavailable |
| M1 | Row 4 open (Route L) | After the Route L certificate of the stratum |
| M2 | Rows 4 and 5 open | After the certificate of the union of Routes L and J |

The mode is held per stratum and per tenant.

**Demotion is automatic.** M2 → M1 on: a Jev canary alarm, detector collapse, breaker-open time above its limit, or a new Jev version. One mode down on: an e-process alarm, a failed importance-weighted bound, or exhausted certificate debt. Straight to M0 on: LV or LP version mismatch, DL unavailable, or request logging or audit sampling switched off (§10). No person is needed for a demotion.

**Promotion is gated by a certificate** on labels that were not used for any earlier decision about that stratum (§6). M0 is also where the labels come from: the pilot runs in M0, and the logged requests, authored blind, become the calibration and test splits.

**Cost.** In M0 the clarification rate is 100% by design. The 10% budget applies only after graduation. This is open decision 5 of `04-alternatives.md` §10.

---

## 5. Strata

Certificates are issued per stratum, at ε = 0.1% and δ = 5% each.

| Stratum | Content | Unit that is judged |
|---|---|---|
| S1 | Fresh view, typed | Shown view |
| S2 | Follow-up view, typed | Shown view |
| S3 | Navigation and meta | Executed navigation |
| S4 | Form prefill, certified per binding rule B1–B10, not per form | One bound field value |
| S5 | Single-write preview | One preview |
| S6 | Workflow start | First step shown |
| S7 | Open-question interpretation (engine and parameters) | One QueryPlan |
| S8 | Voice reads | Shown view or answer |
| S9 | Voice writes and forms | One preview or bound field |
| S10 | Long-tail plans | Proposal-only at launch; no certificate |

Value parsers and the legal rule model are not strata. They are verified by exhaustive tests and casebooks, with a target of zero defects (`06-grounding.md`, `09-open-questions.md`).

**Tag groups are diagnostic slices.** Negation, coordination, homonym, date, ellipsis, typo and the other tag groups each get a Clopper–Pearson bound at whatever n they reach, an alarm when the upper bound exceeds 0.5%, and a deterministic unit suite. They carry no certificate.

**The class × tag certificate is withdrawn.** `00-challenges.md` CH11 asks for a certificate per class × tag group at 0.1%. With 9 classes and about 15 tag groups that is 135 cells. Each cell needs 2,995 accepted items with zero errors, so about 404,000 accepted labels [C] in the test split alone, with rare cells that real traffic fills only over years. This blueprint does not claim it. The consequence is stated in §13: a stratum can pass while one slice inside it is worse than 0.1%.

---

## 6. Certification

### 6.1 Gold

**What is done.** Each labelled item stores the full request (u, s, h, a reference to the D snapshot, the K version, τ) and gold in the plan language L.

1. **Blind authoring.** Two annotators independently build the gold in a structured plan builder that emits nf and an acceptable set, or MUST_CLARIFY with required readings, or OUT_OF_SCOPE. Neither sees the system's output.
2. **Automatic judging.** The judge of `03-plan-language-and-responses.md` compares.
3. **Adjudication.** Every mismatch between the two annotators, and every mismatch between gold and system, goes to an adjudicator. The outcomes are: system wrong; gold wrong; both acceptable (the acceptable set and the convention book grow); must-clarify.
4. **Shared error η_U.** The error that survives is the one where both annotators and the system share the same mistake, so that nothing mismatches. A **targeted full third pass** bounds this rate: a third annotator, from a separately trained team, authors blind every accepted item of the sealed test split that the judge called correct (about 9,000 per stratum). A third gold that contradicts the agreed gold goes to adjudication. An upheld contradiction is a found gold error: the gold is corrected **before** the Clopper–Pearson test of §6.3, so the item counts as a system error there. η_U is the one-sided 95% Clopper–Pearson upper bound on the found rate. A 10% third pass pooled over strata is kept as a diagnostic only.
5. **Dispatcher validation.** A sample of gold is checked by dispatchers of the tenant, because annotators who share one convention book share its errors (`12-evaluation-and-operations.md`).

**Why blind and in L.** Gold that is independent of the system can be replayed against any later grammar, threshold or model version without re-labelling (§11). Gold written by correcting the system's output anchors on that output and hides exactly the errors the certificate is meant to find.

**What η_U costs.** The certificate reads R ≤ U = CP(k, n; δ) + η_U (§6.4). A third pass over 900 items of a 9,000-item split that finds no shared error gives η_U = 0.33% [C], more than three times ε; a 10% third pass therefore cannot support a 0.1% claim per stratum. The full pass over 9,000 items gives **η_U = 0.033% per stratum when no gold error is found** [C: 1 − 0.05^(1/9000)]. With one found error the bound is 0.053% [C]. The pass costs about 72,900 authoring passes over the nine strata, about 1,420 annotator hours [F: `12-evaluation-and-operations.md` §3.3].

Two limits of η_U, stated plainly. First, the third pass finds only errors that the third annotator does not share. An error shared by all three annotators and the system is found by nothing here; dispatcher validation (item 5) is the only check on it. Second, because the pass is a census of the accepted test items and its findings are corrected before the test, CP(k, n) already bounds the rate of errors that three passes can see. Adding η_U on top is therefore conservative. It is kept as the allowance for the unseen remainder, on the assumption that this remainder is no larger than the bound on what the third pass could have found.

### 6.2 Thresholds by Learn-then-Test

**Splits.** By session and by week: train (score model, LV, LP), calibration, sealed test. No session spans two splits. Synthetic, adversarial and mutant items never enter calibration or test.

**Procedure on the calibration split, per stratum.**

1. Fix a grid Λ = {λ₁ < … < λ₂₀} from strict to permissive. Because the score is frozen and monotone, the accepted sets are nested.
2. For each λ_j, count accepted items n_j and wrong items k_j. Compute the exact binomial p-value p_j = P(Bin(n_j, ε_int) ≤ k_j) for the null hypothesis H_j: R(λ_j) > ε_int.
   ε_int = 0.07% is the planning target (§6.4). Fitting the thresholds to it leaves room for η_U in the sealed test.
3. **Fixed-sequence testing.** Walk from λ₁ upwards. Reject H_j while p_j ≤ δ. Stop at the first p_j > δ. Choose the last rejected λ.
4. Do this for Route L alone. Then fix λ_L and repeat for the union of Routes L and J over the Jev thresholds and λ_J, along one pre-registered path through the grid.

**Why it is valid.** Each p_j is a valid p-value for its null, because the binomial tail is monotone in the true risk. Fixed-sequence testing controls the family-wise error at δ with no Bonferroni penalty, because a later hypothesis is tested only if all earlier ones were rejected [F: research note `selective_prediction_guarantees`, Learn-then-Test; the constants there are marked as recalled, and the exact-binomial form used here does not depend on them]. So P(R(λ̂) ≤ ε_int) ≥ 1 − δ over the draw of the calibration split, under exchangeability. Learn-then-Test is chosen over conformal risk control here because selective risk is not a monotone loss.

### 6.3 The sealed test

The frozen policy (grammar, conventions, models, thresholds) runs **once** on the sealed test split. The report is U = CP_upper(k, n; δ_k) + η_U: the one-sided Clopper–Pearson upper bound on wrong among shown, at the level δ_k of the spending schedule of §11.3 (δ₁ = 3.04% for the first use of a split), computed after the gold corrections of the third pass, plus the shared-error bound of §6.1. Release requires **U ≤ ε = 0.1%**. The sealed test alone carries the claim. Step 6.2 only makes passing likely and keeps the threshold choice from contaminating the test.

The Route L claim and the union claim are separate tests on the same split. Under the schedule, all Clopper–Pearson bounds ever issued for one claim from one split hold together at 95%; the two claims together, by the union bound, at 90%. η_U is a separate 95% statement. The sum CP + η_U therefore bounds the true rate with confidence at least 90% by the union bound (about 92% for a first use alone: 3.04% + 5%), not 95%; the 95% applies to the judged rate under A-LABEL (§12.2).

### 6.4 The pass rule, ε_int and the change budget

**Pass rule.** A stratum passes when U = CP_upper(k, n; δ_k) + η_U ≤ ε, with ε = 0.1%. δ_k = δ · 6/(π²k²) is the level for the k-th use of the sealed split, with δ = 5% (§11.3). The first use runs at δ₁ = 3.04%. η_U is always taken at 95%.

**ε_int = 0.07% is a planning target, not the pass rule.** It sets the sample sizes of §6.5 and the calibration thresholds of §6.2. It was chosen so that a Clopper–Pearson bound near 0.07% leaves room for an η_U of about 0.03%.

**Change budget.** The change budget of §11 is ε − U. It is variable: it is whatever the sealed test leaves. A stratum whose accumulated certificate debt reaches ε − U is re-certified on a fresh window.

At n = 9,000 accepted items, with no gold error found in the third pass (η_U = 0.033%) [C: exact Clopper–Pearson]:

| System errors | U, first use under the schedule (δ₁ = 3.04%) | Result | Change budget ε − U | U, single use at δ = 5%, for comparison |
|---|---|---|---|---|
| 0 | 0.039% + 0.033% = 0.072% | pass | 0.028% | 0.033% + 0.033% = 0.066% |
| 1 | 0.059% + 0.033% = 0.093% | pass | 0.007% | 0.053% + 0.033% = 0.086% |
| 2 | 0.077% + 0.033% = 0.111% | **fail** | — | 0.070% + 0.033% = 0.103%, fail |

The operative figures are those of the schedule. The single-use figures apply only to a split that is declared non-reusable.

If the third pass finds a gold error, the item is corrected and counts in k, so k ≥ 1 and CP_upper ≥ 0.053% even at δ = 5%; η_U is then also at least 0.053%, and U ≥ 0.105%. So at 9,000 items **any found shared error fails the stratum** [C].

### 6.5 Sample sizes

Smallest number n of accepted test items for which the one-sided 95% Clopper–Pearson bound with k errors is at most the target [C: exact binomial]. The table gives the Clopper–Pearson term alone, without η_U. The 0.07% row is the planning row.

| Target | k = 0 | k = 1 | k = 2 | k = 3 | k = 5 |
|---|---|---|---|---|---|
| 0.1% | 2,995 | 4,742 | 6,294 | 7,752 | 10,511 |
| 0.07% | 4,279 | 6,776 | 8,992 | 11,075 | 15,016 |
| 0.5% | 598 | 947 | 1,258 | 1,549 | 2,100 |

`00-challenges.md` §1.6 and the prior-art report give 4,744 and about 6,300 for one and two errors; those are the Poisson approximations, and the exact values are 4,742 and 6,294.

The plan is 9,000 accepted items per stratum per split, which is the ε_int size for 2 errors (8,992). That reading held for the Clopper–Pearson term alone: at 9,000 it is 0.070% with 2 errors. It does not hold for the pass rule. With η_U = 0.033% the first-use certificate is 0.072% with 0 errors, 0.093% with 1 and 0.111% with 2 (§6.4). So **the test passes with at most 1 error in 9,000, and only if the third pass finds no gold error.** Tolerating 2 errors on the first use needs 9,960 accepted items, with a third pass of the same size (9,290 for a single use at δ = 5%) [C].

**What true risk this needs.** The probability of at most 1 error in 9,000 [C: exact binomial], given a clean third pass:

| True risk | 0.005% | 0.01% | 0.02% | 0.03% | 0.04% | 0.05% | 0.08% |
|---|---|---|---|---|---|---|---|
| P(pass) | 92% | 77% | 46% | 25% | 13% | 6% | ≈ 0.6% |

A system whose true risk is just under 0.1% will almost always fail its own certificate. To pass reliably, the true risk must be near 0.005–0.01%, ten to twenty times better than the claim. A model-centric factor estimate for S1 gives about 0.08% [E: base parser error 5% × pass deterministic checks given wrong 0.5 × second reader consistent 0.25 × verifier accepts 0.15 × in support 0.7 = 0.066% of traffic, at 80–85% coverage]. If that estimate is right, the first certification run fails, the thresholds tighten, coverage falls and clarifications rise. This is the most likely first outcome and is planned for (§12.3).

### 6.6 What the certificate claims, and what it does not

**Claim.** "On requests drawn like the calibration and test window, among the results that stratum S shows without asking, the fraction the judge calls wrong is at most 0.1%. The bound U includes the shared-label allowance η_U. The Clopper–Pearson term holds at 95%, and the sum at 90% or better (§6.3)."

It does **not** claim:

1. **Anything per slice, per tenant or per user.** The bound is marginal over the stratum.
2. **Anything about later traffic** unless §10 shows no drift and §11 accounts for every change.
3. **That the user got what they meant.** Gold follows the utterance. A dispatcher who types "Meier" and means Maier, where both exist, gets Meier, and the judge calls it correct. The certificate excludes the user's own wrong input. The design shows the similarity chip and the full restatement (INV3, INV6) and measures the rate (§13).
4. **That D is right.** Every result is conditional on D (Assumption A10). A premise elimination against a wrong status is correct by the judge and wrong in the world.
5. **Anything about PROPOSE, CLARIFY or FALLBACK**, which cannot be wrong under the judge but have costs.

---

## 7. Conformal option sets for clarification

**What it does.** When DEC clarifies (row 7), the options are the surviving readings ordered by LV's pair score. A reading enters the option set O_t if its score passes a threshold t. The threshold is fitted by conformal risk control with loss ℓ(t) = 1{gold ∉ O_t} at α = 0.5%, which is the option-recall target of `00-challenges.md` CH12 (≥ 99.5%). For a MUST_CLARIFY item, "gold ∈ O_t" means that every required reading is in the set.

**Why it is correct.** Lowering t only adds options, so the loss is monotone and bounded by 1. This is the one place in the design where conformal risk control fits exactly. On n calibration clarifications, choose the strictest t with (n/(n+1)) · L̂_n(t) + 1/(n+1) ≤ α; then the expected loss on a new exchangeable item is ≤ α [F: research note `selective_prediction_guarantees`, recalled there, to be checked against the paper]. The guarantee is on the expectation, not with high probability, and it is marginal. The rule is feasible only for n ≥ 199; at an empirical miss rate of 0.3% it needs n ≥ 498 [C].

**Presentation.** At most 4 options plus "etwas anderes". If more than 4 readings pass t, the card must not cut the set, because that would break the guarantee. It asks the most informative dimension first (role before referent; region before one of 17 Neustadts), or it narrows to referents that have rows and adds "alle (17)". Each option is a full canonical plan with the differing part in bold, the disambiguating attributes of INV6 and the live count from DL.

**Cost.** No model call; the options come from readings that already exist. **Failure and detector.** A gold reading that was never enumerated is outside every O_t. The proxy is the share of "etwas anderes" picks, with an alarm at 1.5% [E], and the audited option recall.

---

## 8. Corpus size

| Part | Items | Labelling |
|---|---|---|
| Test: 9 strata × 12,000 (9,000 accepted at 75% coverage [E]) | 108,000 | 2 blind authors, adjudication, targeted full third pass on the accepted, judged-correct items (§6.1); 10% pooled third pass as a diagnostic |
| Calibration: 9 × 12,000 | 108,000 | 1 blind author, adjudication of system mismatches, 20% second author |
| Train for the score, LV and LP: 9 × 6,000 | 54,000 | 1 author |
| Adversarial and error-enriched | 15,000 | 2 authors |
| Out-of-scope and near-out-of-scope from real chatter | 6,000 | 2 authors |
| Mutation suite | 100,000+ | none (generated) |

That is **291,000 labelled requests** [C]. The authoring passes sum to about 452,000 [C]. At 70 s per pass [E] and adjudication of 12% of items at 4 minutes [E], the computed effort is 11,100–11,700 annotator hours, depending on the pass count used (452,000 counted here; 480,000 as the planning figure of `12-evaluation-and-operations.md`) [C]. **The planned figure is 11,700 hours.** The targeted third pass of §6.1 adds about 1,420 hours, so the total is about **13,100 annotator hours**. The 11,700 hours mean roughly 65 trained annotators for six weeks; the third pass adds about 8 annotators over the same six weeks, or about one more week [C]. If coverage is 60% instead of 75%, 9,000 accepted items need 15,000 labelled items per stratum and split, and the total rises to about 345,000 [C].

Rare strata set the calendar, not the head count. If workflow starts are 2% of traffic [E], a pilot of 18,000 requests per day [E] yields 360 per day, and S6 needs 24,000 items for its two splits: 67 days of traffic [C]. S6, S8 and S9 therefore stay in M0 or M1 for months after S1–S3 and S7 graduate.

---

## 9. Independence

Agreement is not evidence unless the errors of the agreeing parties are separate. The design therefore lists the error sources and maps each failure mode to its detectors.

**Error sources.** (a) Lexicon and grammar authoring, which affects the readings and the round-trip rendering together. (b) The convention book, which is shared by the grammar, by the training labels of LV and LP, and by the annotators. (c) Tenant data. (d) Jev's weights and the wording of the bundle, common to all Jev questions. (e) The local models' weights and training corpus. (f) The input itself, typos and ASR errors, common to **all** signals that read the text. (g) Candidate recall, common to **all** rankers.

| Failure mode | Deterministic detector | Model detectors | Are they independent? |
|---|---|---|---|
| Wrong referent | RES; confusables complete by U2 | Jev Q1, LV pair score | Yes: data against text. |
| Dropped token | COV, complete over content tokens | LV content tags (inside COV), Jev Q4 | COV by the list and LV's tags are two families. Jev is surplus. |
| Invented element | SUP | Jev Q3 | SUP is complete; INV10 removes invented values at the source. |
| Wrong scope or negation | GR enumerates; UNIQ | None trusted | **Single family.** Accepted only when GR yields one reading and the template is certified. |
| Wrong role | U1 enumeration; UNIQ | Jev (whitelisted), LV | Partly: two models read the same text. The correlation must be measured. |
| Wrong date binding | U1; SOFT enumeration and denotation comparison | None trusted | **Single family.** Residual risk; see G5-016 in §2.7. |
| Wrong context mode | CTX marker rules | LV | Weak: the rule and the model read the same marker. |
| Missing reading | Recall flags, unknown tokens | LP's plan, LV class against reading classes, Jev Q2 | Yes for a miss of class or shape. No for a missing reading of the right class. |
| Wrong class | Step 0 | LV class, Jev Q5 | Yes. |
| Input error (typo to a valid name, dropped "nicht" in ASR) | Premise, no-op, existence and empty-result checks; STAB for voice | None | Only data can catch it. |
| Wrong convention | None at request time | None: all learned signals share source (b) | **Not detectable at request time.** Offline only (§10.4). |

**How correlation is measured.** Joint misses at the 10⁻³ level are too rare to estimate on natural traffic. They are measured per failure mode on **mutants**. Take a labelled item. Apply a mutation operator to its gold plan: swap an entity for a confusable, drop a constraint, flip a negation, change a role, shift a date by a week, change the context mode, swap the class. Confirm that the mutant is outside the acceptable set. Present (utterance, mutant) to each model detector as if the mutant were r\*. For each operator the report gives each detector's miss rate, the co-miss rate, the phi coefficient ρ and its upper confidence bound.

**How the result is used.**

1. A detector pair counts as two only if the upper bound of ρ is ≤ 0.3 for that operator. Otherwise it counts as one.
2. A design-time fault tree multiplies the prevalence of each mode by the measured co-miss rate. The sum must be below ε before a certification run is worth its labels.
3. The nightly co-miss rate is a drift alarm (§10.3).

**Mutants never enter the certificate.** A mutant is a plausible wrong plan, not a draw from the distribution of the system's real errors. A detector can catch every mutant and still miss the real error. The certificate of §6 rests only on natural traffic with blind gold.

**Cost.** Offline only. **Failure.** An operator set that lacks the real failure mode. The detector for that is adjudication: every accepted error found in audits is classified, and an error that no operator generates adds an operator.

---

## 10. Monitoring and drift

A certificate describes the window it was measured on. Monitoring decides whether it still describes today. Monitoring is a precondition of every certificate: where requests are not logged and audited, every stratum is in M0.

### 10.1 The e-process on accepted risk

**What it does.** For each stratum, AU keeps a running product E over audited accepted items. Under uniform audit sampling, a wrong item multiplies E by 3 and a correct item multiplies it by (1 − 3ε)/(1 − ε) = 0.997998 at ε = 0.1% [C]. This is the likelihood ratio of a risk of 3ε against ε. The alarm fires when E ≥ 20.

**Why it is valid.** If the true risk is at most ε at every step, each factor has conditional expectation at most 1, so E is a non-negative supermartingale that starts at 1. By Ville's inequality the probability that it ever reaches 20 is at most 1/20 = 5%. The test may be checked after every item, for ever, with no correction for repeated looks. A fixed-sample test repeated weekly has no such property.

**Numbers [C].** Three wrong items give 27, and the decay through correct items brings that below 20 after 150 items. So three wrong items within about 150 audited items fire the alarm. At a true risk of 0.5% the expected time to alarm is about 860 audited items; at 1% about 330; at 0.3% about 2,300. At a true risk of 0.2% the test takes about 15,000 items, which is useless. Below a true risk of 0.18% the product shrinks on average, so this test never fires except by chance [C: the expected log factor is zero at 0.182%]. Production therefore uses a mixture of alternatives from 2ε to 10ε. The mixture does not change the order of magnitude: the 2ε component alone needs about 7,700 audited items at a true risk of 0.2% and about 2,800 at 0.3%, and it has no power below 0.144% [C]. At the planned 1,000 audited items per stratum per week, a risk of 3ε is found in two to three weeks, a risk of 2ε in two to four months, and a risk below about 1.5ε not at all.

**What the e-process guarantees.** It guarantees one thing: while the true risk is at most ε, a false alarm has probability at most 5%, for ever. It gives no guarantee of detection. In practice **it is blind below about 3ε**: risks between ε and 3ε are not found at an affordable audit volume in useful time. They are the province of re-certification (`12-evaluation-and-operations.md`).

**Weighted form.** For an item audited under non-uniform sampling with relative weight w (§10.2), the factor is 1 + γ·(w·1{wrong} − ε) with γ = 2/(1 − ε). With w = 1 this is exactly the rule above. The expectation of w·1{wrong} under the sampling design equals the true risk, and w ≤ 2 keeps the factor positive, so the supermartingale property holds. This construction is standard betting, but the blueprint's use of it with these weights must be reviewed by an independent statistician before it gates anything (§14, item 8).

**Action on alarm.** Demote the stratum one mode; open an incident; adjudicate the wrong items.

### 10.2 Audit sampling

Half of the audited items are drawn uniformly from accepted results. Half are drawn in proportion to a proxy risk: undo within 10 s, rephrase within 30 s, an explicit "falsch", removal of a chip, a late Jev veto, a disagreement of the shadow teacher. Every audited item is authored blind like test gold. Each carries its Horvitz–Thompson weight, the inverse of its inclusion probability, so that rates estimated from the sample are unbiased for the stratum. With the 50/50 mixture the relative weight is at most 2. The uniform half also becomes the next test split. Planned volume: 1,000 audited accepted items per stratum per week [E].

### 10.3 Other monitors

| Monitor | Statistic | Alarm | Action |
|---|---|---|---|
| Covariate drift | Weekly classifier two-sample test, calibration window against live, on the signal vector Σ | AUC > 0.60 [E] | Importance-weighted re-estimate of risk on the labelled data; if the weighted upper bound exceeds ε, demote |
| Mix drift | χ² on stratum mix, template mix, match-kind mix, unknown-token rate, reading-count histogram | p < 0.001 two weeks running | Targeted labelling of the new mass |
| Detector collapse | Pairwise co-miss rate of Jev and LV on the nightly mutation suite | ρ above its calibration upper bound | Freeze Route J (M1) |
| Model canaries | 500 fixed items per model per day against the pinned versions; flip rate against the run-to-run noise floor | Flip rate > floor + 3σ | Route J off for that model |
| Veto rate | v per stratum, hourly | Outside its calibration band | Route J off; the veto bound of §3.5 is recomputed |
| Behaviour | Pick shares per ambiguity kind; share of "etwas anderes" | "etwas anderes" > 1.5% [E] | Refit the option threshold |
| Unseen mass | Share of accepted requests whose template or rule has fewer than 30 calibration examples | > 2% [E] | Those requests are forced to PROPOSE (probation, §11.2) |

Covariate weighting corrects a shift in the inputs only. If the meaning of the same words shifts, for instance a tenant starts to use "offen" differently, weighting does not help and only fresh labels do. A prevalence shift of 3.6× broke a certified bound in one study [F: research note], so the drift monitors are conditions of the claim, not decoration.

### 10.4 The offline shadow teacher

**What it does.** A large model (Opus 5.5 or Sonnet 5.5), with no latency limit, re-interprets 100% of executed requests offline from the utterance and context, without seeing the system's plan. Code compares its plan with the shown one. Disagreements go to the human audit queue with high sampling weight.

**Why it exists.** It is the only detector for the last row of the table in §9. It learned German from other text than the convention book, so it can disagree with a wrong FIXED convention where GR, LV, LP and the annotators all agree. **What it does not do.** It never changes a response, never produces a label, and is not part of any bound. It only decides where humans look. **Failure.** It can share a blind spot with everything else; nothing detects that except dispatcher validation of gold.

---

## 11. Change management

### 11.1 Deterministic changes: replay and certificate debt

Grammar, lexicon, catalogue, convention and threshold changes are deterministic. Replay the labelled corpus and the last 1,000,000 logged requests through the old and the new system. Let Δ be the set of requests whose response type or nf differs. Outside Δ the two systems show the same thing, so they are wrong on the same items. Hence, **exactly**,

`R_new · Φ_new = R_old · Φ_old − P(Δ ∧ shown_old ∧ wrong_old) + P(Δ ∧ shown_new ∧ wrong_new)`

where Φ is coverage. Dropping the negative term and writing d = P(Δ ∧ shown_new),

`R_new ≤ (U_old · Φ_old + d · U_Δ) / Φ_new`

with U_old the old certified bound and U_Δ a Clopper–Pearson bound from labelling a sample of Δ ∩ shown_new.

**Example [C].** d = 1%; 300 labelled Δ items with no error give U_Δ = 0.99%; the change adds 0.0099 percentage points of wrong-and-shown mass. The budget is ε − U (§6.4). A stratum certified on the first use of a 9,000-item split with no error has 0.028% and can carry two such changes. A stratum certified with one error has 0.007% and can carry none of that size.

The additions accumulate as the stratum's **certificate debt**. When the debt reaches ε − U, the stratum is re-certified on a fresh window. A change with d = 0 on the replay ships without labels. Two cautions. First, the bound divides by Φ_new, so a change that lowers coverage inflates the bound by Φ_old/Φ_new and may need labels although it shows nothing new. Second, the replay proves d = 0 only for requests like the logged ones; that is the same exchangeability assumption as the certificate's.

### 11.2 New catalogue elements: probation

A plan that uses a field, action, enum value, rule or alias with fewer than 30 calibration examples [E] is on probation: it can only be a PROPOSE. An element leaves probation by a template-level argument. The score uses schema-free features, so a new boolean field is treated like the certified boolean fields. That a new element behaves like the old ones is an **assumption**. It is tested by leave-one-field-out and leave-one-action-out validation, and the worst held-out bound is published with the certificate. If that worst bound is above ε, probation ends only with examples of the element itself.

### 11.3 Model versions

| Change | Affects | Procedure |
|---|---|---|
| New Jev version | Route J only | M2 → M1 at once. Refit the Jev thresholds on the existing calibration split, rerun on the existing test split, return to M2 when the bound holds. No new labels; elapsed time is a replay. Meanwhile the veto bound of §3.5 caps the damage of a version nobody announced. |
| New LV or LP version | Routes L and J | The same replay for both routes; stratum in M0 until it passes. |
| New Haiku version | S10 proposals only | Deterministic validator suite; no certificate is touched. |

**δ spending.** Re-using a sealed split is paid for. The k-th test on one split is run at δ_k = δ · 6/(π²k²), which sums to δ over all k, so all certificates ever issued from the split hold together with probability ≥ 95%. The first test then runs at δ₁ = 3.04%, not 5%; uses 2, 3 and 4 run at 0.76%, 0.34% and 0.19%. With 9,000 accepted items and η_U = 0.033% [C]: the first use tolerates 1 error (U = 0.072% with none, 0.093% with one); uses 2 and 3 tolerate none (U = 0.087% and 0.096%); the fourth use cannot pass at all (U = 0.103% with zero errors). **A sealed split is used at most three times, and only the first use tolerates an error.** Then it is replaced (`12-evaluation-and-operations.md` §7.3 plans the refresh). Before η_U was added to the pass rule the count was four. A stratum that needs a fourth use before its refresh must enlarge its split: the fourth use passes with zero errors from 9,260 accepted items, so the plan is about 9,400 (U = 0.099%) [C], with a third pass of the same size. The rolling uniform audit stream of §10.2 must deliver a fresh split of 9,000 accepted items per stratum before the fourth version; at 1,000 audits per week, half of them uniform, that takes 18 weeks [C]. Each fresh split needs its own third pass. Jev and local-model updates are batched to that rhythm.

### 11.4 Tenant on-boarding

Certificates are pooled over tenants. A tenant's data enter the risk through confusable sets, which the signals measure relative to that tenant's D. On-boarding runs an offline collision audit (names, places and identifiers across types), settles the TENANT convention entries, and then runs two weeks of M1 with 600 audited accepted items. Zero errors in 600 give an upper bound of 0.50% for that tenant [C]. A per-tenant 0.1% certificate is not affordable for a small tenant. The claim for it is the pooled bound plus leave-one-tenant-out evidence, and it is weaker than the claim for the pilot tenants.

Product changes (new screens, new default filters) change s. The replay catches them, because s is part of the stored request, and so does the covariate monitor.

---

## 12. The correctness theorem

### 12.1 Part one: what holds by construction

These properties hold for every request, in every mode, with no statistical assumption. Each is enforced by a mechanism that can be tested exhaustively or checked by type.

| Invariant | Mechanism that enforces it |
|---|---|
| INV1 facts from code | Every displayed number, name, status, date and reason is produced by DL or EN from D at snapshot τ and rendered by RL from typed atoms. No model has a channel into a displayed value. |
| INV2 no write without confirmation | DEC has no EXEC branch for R1–R3 (Step 0). WR commits only with a confirmation token bound to the hash of the rendered preview, and re-checks record versions at commit. |
| INV3 complete display, undo | The view shown is rendered from the executed plan itself, atom by atom, including carried context and defaults. U6 makes rendering total. Every EXEC stores its inverse. |
| INV4 no direct execution of model output | LP and LT emit plans that pass the grammar mask and the validator; Jev selects or vetoes; only DEC emits a response. |
| INV5 time | LA resolves every relative expression against the frozen τ; L holds absolute intervals only. |
| INV6 disambiguating attributes | RL renders an entity reference only through a template that includes ID and distinguishing attributes. |
| INV7′ three-valued | The kernel and DEC treat unknown and stale as neither true nor false. A plan parameter that is not determined gives CONDITIONAL, with one answer per value. DEN is false when versions differ. A write on an UNKNOWN precondition is previewed only with an itemised acknowledgement, or blocked by tenant setting; FAIL blocks (§2.2). |
| INV8 safe on failure | Every missing signal takes its worst value in DEC. A late Jev answer is a veto. The table's default rows are PROPOSE, CLARIFY, FALLBACK. |
| INV9 data text cannot change the plan | Model inputs hold the utterance and catalogue terms only. Record text is typed as untrusted and never enters a model state or the grammar. |
| INV10 no model value | A model can select a code-generated option or point at a span that code parses. No model token is copied into a value or parameter. |

**Theorem, part one.** Under INV1–INV6, INV7′ and INV8–INV10:

- **D1 (false fact)** cannot be produced by the system's own reasoning. A false displayed fact requires a false record in D or a defect in deterministic code. The first is Assumption A10. The second is bounded by tests and casebooks, not by statistics.
- **D3 (unconfirmed wrong write)** cannot occur. A write needs a token, a token needs a rendered preview, and the commit re-checks versions (INV2). A *confirmed* wrong write is possible if the preview was wrong; that is D2 in strata S5, S6 and S9.
- **D4 (overclaiming)**: "gibt es nicht", "bereits krank", "0 Touren" and "niemand" are emitted only by code paths that computed them over complete indexes (INV1, INV7).
- Within D2, five sub-modes are excluded by complete detectors: an uncovered content token that the list or LV recognises (COV); a weak resolution (RES); a non-existing identifier (U4); context deciding across roles (Step 1, rule 6); a stale screen (DEN). "Excluded" is conditional on U1–U6 holding, which is a test obligation.

### 12.2 Part two: what is statistically bounded

**Theorem, part two.** For a stratum S in mode M1 or M2, the rate of D2 among results shown without asking satisfies

`R_S ≤ U_S + debt_S ≤ ε = 0.1%`,  where  `U_S = CP_upper(k, n; δ) + η_U`  and  `debt_S ≤ ε − U_S`

The Clopper–Pearson term holds with confidence 1 − δ_k for the k-th use of a split; all uses of one split hold together at 1 − δ = 95%. η_U is a separate 95% bound, so the sum holds with confidence at least 1 − δ_k − 5%, about 92% at a first use and at least 90% over all uses (§6.3). δ is spent over the uses of a split as in §11.3. The statement holds **if**:

| Assumption | Meaning | What checks it |
|---|---|---|
| A-EXCH | Current requests are exchangeable with the calibration and test window | Covariate, mix and unseen-mass monitors (§10.3); the e-process (§10.1). They can refute the assumption; they cannot prove it. |
| A-LABEL | The rate at which gold is wrong in a way that hides a system error is ≤ η_U | Targeted full third pass; dispatcher validation of gold (§6.1) |
| A-DATA | D is correct (A10) | Outside the system |
| A-CHANGE | Every change since the test went through §11, with debt_S ≤ ε − U_S | Release gate |

The proof is §6.2–6.3 for the sealed bound and the identity of §11.1 for the debt. The veto bound of §3.5 is a backstop for Route J and is not used in the proof. Nothing in the proof uses independence of signals, the rules of §2 or any property of Jev. **If any assumption fails, part two gives nothing, and part one still holds.**

### 12.3 Part three: what is cost, and the budget theorem

D5 and D6 are costs. They are measured, and they are the price of part two.

**Accounting.** Take in-scope requests after graduation. Each falls into exactly one group:

| Symbol | Group | Outcome |
|---|---|---|
| q_L | Accepted by Route L | shown |
| q_J | Eligible for Route J only | shown with probability (1 − v)·π; otherwise PROPOSE. π is the probability that Jev's answer arrives in time for the Route J deadline D_J = t_submit + 1.0 s, that is by t_submit + 0.87 s (§2.7, §3.3). Under `hold_restatement` the deadline is t_submit + 340 ms. |
| a | Two or more readings after elimination and JOIN, or an unsupported or vague term | CLARIFY. A share m is settled by the inline picker before submit (`07-dialogue.md`). Those picks are D5-pre. |
| p | One reading that fails a gate, not eligible for Route J | PROPOSE |
| t | Recall flag or no reading | Long tail: PROPOSE with probability s, else FALLBACK |
| f₀ | Direct FALLBACK | FALLBACK |

q_L + q_J + a + p + t + f₀ = 1. Define the coverage q = q_L + q_J·(1 − v)·π.

**Budget theorem.** With ε fixed, the clarification budget (≤ 10%) and the fallback budget (≤ 5%) of `00-challenges.md` §1.6 hold if and only if

`(B1)  a·(1 − m) + p + q_J·(1 − (1 − v)·π) + t·s ≤ 0.10`
`(B2)  t·(1 − s) + f₀ ≤ 0.05`

Proof: (B1) and (B2) are the sums of the groups that end in a question and in a fallback. ∎

**What counts.** Every PROPOSE counts against the 10% budget as a D5 clarification, including S10 proposals and Route J vetoes. This is the conservative accounting. Picks made in an inline picker before submit do not count. They are reported separately as **D5-pre**, next to D5 in the same certificate, and are not part of the 10% budget (`00-challenges.md` §6.3).

Corollaries. (i) Since shown + asked + fallen back = 1, the budgets require **q + a·m ≥ 0.85**, and q ≥ 0.90 − f when the fallback rate is f. (ii) Genuine ambiguity alone must satisfy a·(1 − m) ≤ 0.10. (iii) With the pending restatement of §2.7, π is close to 1 in both regimes, so q_J costs only its veto share q_J·v. Under `hold_restatement` and the measured Jev latency, π is near zero; almost all of q_J then counts as questions, and (B1) becomes a condition on Route L alone.

**q is unmeasured.** No number for q_L, q_J, a, t, v, π, s or m exists for German dispatcher traffic. The table uses the estimates of `04-alternatives.md` §8.2 (tractable share 0.8; residue split 50% resolvable, 30% ambiguous, 20% long tail; 70% of long-tail requests end in a valid proposal) with v = 0.2 [E]. The values of π are: 1 in the assumed regime; 0.9998, written ≈ 1, in the measured regime with the default pending restatement (German-host log-normal fit, window 0.81 s without speculation, z ≈ 3.55 [E: `11-latency.md` §3.4]); and 0.08 [E] in the measured regime for a tenant that sets `hold_restatement`. All rows are [E] inputs and [C] outputs.

| Scenario | q_L | q_J | a | p | t | f₀ | Regime | π | m | Shown, or settled before submit | Asked (B1) | Fallback (B2) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Launch | 0.58 | 0.20 | 0.08 | 0.04 | 0.08 | 0.02 | assumed | 1 | 0 | 74.0% | 21.6% | 4.4% |
| Launch | 0.58 | 0.20 | 0.08 | 0.04 | 0.08 | 0.02 | measured | ≈ 1 | 0 | 74.0% | 21.6% | 4.4% |
| Six months | 0.80 | 0.10 | 0.05 | 0.01 | 0.04 | 0 | assumed | 1 | 0 | 88.0% | 10.8% | 1.2% |
| Six months | 0.80 | 0.10 | 0.05 | 0.01 | 0.04 | 0 | measured | ≈ 1 | 0 | 88.0% | 10.8% | 1.2% |
| Six months, pickers | 0.80 | 0.10 | 0.05 | 0.01 | 0.04 | 0 | measured | ≈ 1 | 0.5 | 90.5% | 8.3% | 1.2% |
| Launch, `hold_restatement` | 0.58 | 0.20 | 0.08 | 0.04 | 0.08 | 0.02 | measured | 0.08 | 0 | 59.3% | 36.3% | 4.4% |
| Six months, `hold_restatement` | 0.80 | 0.10 | 0.05 | 0.01 | 0.04 | 0 | measured | 0.08 | 0 | 80.6% | 18.2% | 1.2% |
| Six months, pickers, `hold_restatement` | 0.80 | 0.10 | 0.05 | 0.01 | 0.04 | 0 | measured | 0.08 | 0.5 | 83.1% | 15.7% | 1.2% |
| What (B1) needs under `hold_restatement` | 0.88 | 0.03 | 0.04 | 0.01 | 0.04 | 0 | measured | 0.08 | 0.5 | 90.2% | 8.6% | 1.2% |

The arithmetic of the measured launch row, as a check: asked = a·(1 − m) + p + q_J·(1 − (1 − v)·π) + t·s = 0.08 + 0.04 + 0.20·(1 − 0.8·0.9998) + 0.08·0.7 = 0.08 + 0.04 + 0.040 + 0.056 = 0.216. Shown = 0.58 + 0.20·0.8·0.9998 = 0.740. Fallback = 0.08·0.3 + 0.02 = 0.044. The six-month row: 0.05 + 0.01 + 0.10·0.2 + 0.04·0.7 = 0.108; with m = 0.5 the first term is 0.025 and the sum is 0.083.

Reading of the table. The fallback budget holds in every scenario. With the default pending restatement, the measured-regime rows equal the assumed-regime rows, because a Jev answer that is late for the first response is almost never late for D_J. The clarification budget fails at launch in both regimes (21.6%). After six months it is just missed without pickers (10.8%) and met with pickers at m = 0.5 (8.3%). `04-alternatives.md` §8.2 arrived at 8.4% asked for the six-month case; the present figure is higher because long-tail results are proposals, which count as questions, and because a Jev veto is a question too. If S10 proposals were not counted, the six-month row would read 8.0%.

**The cost of the default is latency, not questions.** The Route-J-only share (q_J: about 20% of in-scope requests at launch and 10% after six months [E]) gets its *result* at about 0.6–0.9 s under the measured Jev latency, after a pending restatement at ≤ 0.47 s (`11-latency.md` §3.4). For that share this is a miss of the 0.5 s requirement R1 of `01-overview-and-claims.md`. It is reported as a latency miss per stratum. It is not a D5 cost.

**A tenant that sets `hold_restatement`** keeps tap-to-apply and falls back to π = 0.08. Its clarification rate at six months is 18.2%, or 15.7% with pickers, and (B1) then holds only when Route L alone covers about 88% of in-scope traffic.

The levers on (B1), in the order of their effect: move templates and ambiguity kinds from Route J to Route L as calibration evidence accumulates (this also removes the latency miss); inline pickers before submit (m); JOIN responses and eliminations (lower a); session bindings and user-scope conventions offered on the card ("immer so"), so that a pick is not asked twice; new FIXED conventions where pick statistics bound the minority reading at ≤ ε; a lower veto rate v. A Jev endpoint near the assumed 0.15 s no longer changes (B1) under the default; it removes the latency miss. No lever touches ε.

**Statement.** The blueprint proves part one, gives the method and the conditions for part two, and for part three proves only the inequalities. Whether (B1) holds is an empirical question that the M0 pilot answers first.

### 12.4 Summary per error class

| Class | By construction | Statistically bounded | Cost, measured |
|---|---|---|---|
| D1 false fact | INV1, INV5, INV7, INV9, INV10 | — | — |
| D2 silent misinterpretation | Five sub-modes (§12.1); INV3 and INV6 make every interpretation visible | U + debt ≤ 0.1% per stratum S1–S9, with η_U inside U, under A-EXCH, A-LABEL, A-DATA, A-CHANGE | Coverage lost to thresholds |
| D3 unconfirmed wrong write | INV2, Step 0 | Wrong preview: inside ε for S5, S6, S9 | — |
| D4 overclaiming | INV1, INV7 | — | — |
| D5 clarification | Option recall ≥ 99.5% in expectation (§7) | — | (B1); unmeasured. D5-pre is reported next to it and is outside the budget. |
| D6 coverage gap | INV8 | — | (B2); unmeasured |

---

## 13. Honest limits

1. **291,000 labels.** The certificate costs about 291,000 labelled requests and about 13,100 annotator hours (11,700 planned plus about 1,420 for the third pass) before all strata graduate, and more if coverage is below 75%. Rare strata wait for traffic, not for annotators.
2. **The gold conflicts are already ten times ε.** The 583-item corpus contains conflicting conventions in at least six items [F: counted in the corpus traces; e.g. G2-093 against G2-094 on "nächsten ⟨Wochentag⟩", G1-036 against its own acceptable set, G5-028 against the bare-place convention of G2]. Six in 583 is about 1%. The audits flag 110 of 583 items and 13 convention conflicts [F: `04-alternatives.md` §9.1]. With gold of that quality 0.1% cannot be certified at all. The convention book (A-convention-book) must be settled first, and agreement per convention class is a release condition.
3. **η_U takes a third of ε, and one found gold error fails a stratum.** The targeted full third pass gives η_U = 0.033% per stratum when it finds nothing (§6.1). That leaves 0.067% for the Clopper–Pearson term, so the test tolerates one system error in 9,000, not two. A single shared error found by the third pass fails the stratum at this size (§6.4). An error that three annotators and the system all share is not bounded by anything measured. The stated confidence of the sum is 90%, not 95% (§6.3).
4. **Certificates are marginal.** A stratum can pass at 0.1% while double negation, or follow-ups after five turns, sits at 2%. Slices are monitored and alarmed at 0.5%, not certified. The same holds per tenant and per user.
5. **"Wrong among shown" excludes the user's own wrong input.** A wrong but existing name, a slip of the tongue that ASR transcribes faithfully, and a wrong record in D all produce results that the judge calls correct. The share of accepted requests in which the user typed a wrong but existing name or identifier is unmeasured; the rate the dispatcher experiences is the certified rate plus that share.
6. **The true risk must be far below the claim.** Passing at 9,000 items needs a true risk near 0.005–0.01% (§6.5). The only available estimate is 0.08% [E].
7. **The clarification budget probably fails at launch** in both regimes (21.6% [E]) and is near the limit after six months (10.8%; 8.3% with pickers) (§12.3). Under the measured Jev latency the Route-J-only share, about 20% of requests at launch and 10% after six months [E], gets its result at 0.6–0.9 s: a miss of the 0.5 s requirement for that share. A tenant that sets `hold_restatement` trades that miss for about 7 more points of clarifications at six months and about 15 at launch [E].
8. **A wrong FIXED convention is invisible at request time.** Only U1 conformance tests, the shadow teacher, pick statistics and dispatcher validation find it, all after the fact.
9. **The e-process is blind below about 3ε.** Risks between ε and 3ε are not found in production at an affordable audit volume in useful time, and below about 1.5ε not at all (§10.1). Between certifications the claim rests on A-EXCH.
10. **No German measurement of Jev exists** [F: brief]. Route J may add nothing over Route L. The design is correct without it and only slower to graduate.

---

## 14. Open issues for integration

1. **`00-challenges.md` CH11** still asks for class × tag certificates; §5 withdraws them as `04-alternatives.md` §9.4 item 4 directs. The specification text must be amended. The same holds for the JOIN and PROPOSE judge rules and for S7, which has no ε row in `00` §1.6.
2. **Resolved (ID-1, ID-2).** PROPOSE counts against the 10% budget, S10 proposals included; picks before submit are reported as D5-pre outside the budget. Late Route J results: the pending restatement shows the result on its own when the Jev veto passes in time for D_J = t_submit + 1.0 s (Jev answer by + 0.87 s), so the measured-regime budget rows equal the assumed ones (§12.3). The cost is a reported latency miss for the Route-J-only share. `hold_restatement` restores tap-to-apply.
3. **Resolved (ID-4).** `typed_homophone` ∈ {`ask_writes` (default), `ask_r2plus`, `always_ask`}; §2.5 carries the table and the read exception.
4. **Resolved (ID-5).** Hours: 11,100–11,700 computed depending on pass count, 11,700 planned, plus about 1,420 for the third pass: about 13,100 (§8).
5. **Resolved (ID-3).** η_U comes from a targeted full third pass on the accepted, judged-correct sealed-test items; the pass rule is U = CP_upper + η_U ≤ ε; the change budget is ε − U; ε_int is a planning target only (§6.1, §6.4, §6.5). Two consequences stay open for the integrator: the sum holds at about 92% on a first use and at 90% over all uses, not 95%, unless η_U is given a share of δ (§6.3); and η_U added after a corrected census is conservative (§6.1).
6. **Resolved (ID-6, revised).** δ spending: δ_k = 5% · 6/(π²k²), first use at 3.04%. A sealed split of 9,000 is used at most three times; uses 2 and 3 pass only with zero errors; a fourth use needs about 9,400 accepted items (§6.4, §11.3). `12-evaluation-and-operations.md` §7.3 plans the refresh.
7. **Two-tab JOIN with both tabs non-empty** depends on open decision 1 of `04-alternatives.md` §10; §2.4 defaults to CLARIFY where the convention book does not allow it.
8. **The weighted e-process** (§10.1) is this file's construction. It is kept as written and needs an independent statistical review before it gates a demotion on the enriched audit half (ID-7). Open.
9. The 0.02 class-doubt threshold, the 1.5% "etwas anderes" alarm, the AUC 0.60 alarm and the 30-example probation limit are estimates to be fitted in the pilot.
10. **Resolved.** A unique correction of a non-entity token does not block EXEC (§2.5). A JOIN across roles with one non-empty reading is allowed (§2.4). Without logging every stratum is M0 (§4, §10). Writes on UNKNOWN preconditions need an itemised acknowledgement; FAIL blocks (ID-10; §2.2, §12.1).
