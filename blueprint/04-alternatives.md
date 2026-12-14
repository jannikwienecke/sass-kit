# 04 — Alternatives per challenge cluster

Status: v1 (in-house analysis). It was written before the independent proposals P1–P5 were read, so they could not anchor it. §9 compares the two.

This file compares at least three approaches for each challenge cluster in `00-challenges.md` §5 and recommends one per cluster. It also states the measurement that would reverse each recommendation. Evidence references use `RN:` for the research notes in `research_notes/AI dispatch workspace prior art/` and `R:` for the report `reports/AI dispatch workspace prior art.md`. Numbers without a source are labelled *estimate*.

---

## 0. What the evidence changed

The v1 drafts (`01`–`03`) made one bundled Jev call on every request and accepted a plan when several Jev questions agreed. The research contradicts four assumptions behind that design:

1. **Latency.** Measured Jev round trips are p50 0.257–0.65 s and p95 0.397–0.744 s; the run from a German host gave p50 0.65 s (RN: jev_quantitative_limits.md). A design that needs Jev on the critical path of every filter meets 0.5 s only under the client's 0.15 s assumption, not under any measured distribution.
2. **Independence.** The signals were the same model asked several ways. Reversing option order flipped 0 of 400 answers. The yes/no and Choice phrasings of one judgement sum to anything from 0.71 to 1.42. About half the answers saturate at 1.0 (RN: jev_quantitative_limits.md). Agreement among them does not multiply error rates down.
3. **Where the errors are.** Choosing among candidates is not the main error source. Slot values (41.1% of errors in one MTOP analysis) and missing candidates are (RN: semantic_parsing_candidates.md). Selection cannot repair a candidate set that lacks the right reading.
4. **"Shown and undoable" is not "never wrong".** A rendered wrong table is a wrong answer. Transparency also increases reliance (RN: ambiguity_clarification.md).

What survives from v1: typed plans in a closed language, code-only facts, preview and confirm for writes, deterministic engines for open questions, and Jev as a cheap, parallel selector over enumerated options.

The design question in every cluster is therefore: **which mechanism can carry the correctness claim, and how is the latency of everything else hidden?**

---

## 1. Cluster A — Understanding core (CH2, CH3, CH5, CH6, CH10)

*How is a plan constructed, and how do we know nothing was dropped or invented?*

### A1 — LLM-first generation

Haiku 5.5, or any hosted LLM, generates the plan in L as structured output. Code validates the schema and grounds values.

- **Latency:** 1.4–3 s under the assumption. Even the fastest hosted small model found has a TTFT of about 0.37 s, plus about 0.3 s to generate a 100-token plan (RN: small_llm_fallback_latency.md). **It fails C1–C5 outright.**
- **Precision:** structured outputs guarantee shape, not values. There is no coverage check unless one is added, and LLMs are insensitive to negation, more so in German (RN: german_syntax_scope.md).
- **Verdict:** usable only for the long tail (cluster G).

### A2 — Enumerate and select with Jev (the v1 design)

Code enumerates candidate plans from the mention lattice and plan templates, renders them, and asks Jev to choose, with yes/no checks alongside.

- **Latency:** about 0.31 s under the assumption. Under the measured p95 it is 0.9 s or more.
- **Precision:** bounded above by candidate recall. Jev's German accuracy is unmeasured, and the check signals are correlated.
- **Strength:** soft choices that code cannot make, such as unseen paraphrases of known predicates, the mode of a follow-up without cue words, and whether a request is in scope at all.
- **Verdict:** right for the residue, wrong as the primary path.

### A3 — Deterministic compositional parser with a tractability certificate (PRECISE-style)

A typed grammar runs over a mention lattice and produces every parse in L. Parses are deduplicated on their normal form. A plan is **tractable** when all four of these hold:

1. **(T1)** Exactly one normal form remains after deduplication and after the pragmatic filters in §2.4.
2. **(T2)** Every token of u is consumed by a plan element or is in the meaning-neutral list of the convention book.
3. **(T3)** Every mention resolves under the strict accept rule of cluster B.
4. **(T4)** No correction or resolution below "strict" strictness was used.

Tractable plans are correct whenever the lexicon and grammar are correct. This is the PRECISE guarantee: more than 80% of user-study questions were tractable, and the rest were refused (RN: nl_to_filter_nlidb.md).

- **Latency:** milliseconds for parsing. About 0.1–0.25 s end to end with query and render (*estimate*, §8).
- **Failure mode:** an unknown word or construction makes the request non-tractable. That is a **coverage loss, not a wrong answer**.
- **Wrong answers come only from errors in the lexicon or grammar.** These are systematic and reproducible: each one found becomes a regression test and is fixed once for all users. Model errors are neither.

### A4 — Local learned parser

A German encoder-tagger or a small seq2seq model with decoding constrained to L. It is distilled from data generated by an LLM and by the grammar, plus labelled logs.

- **Latency:** about 3 ms per int8 encoder pass on CPU (RN: local_low_latency_nlu.md). A small seq2seq model needs about 20–80 ms on GPU (*estimate*).
- **Precision:** the only multilingual figure is XLM-R on MASSIVE, at 38.7% exact match (RN: local_low_latency_nlu.md). In-domain distillation would do much better, but its errors share the blind spots of whatever generated the training data. Posterior probability is a poor confidence signal (RN: semantic_parsing_candidates.md, Dong & Lapata).
- **Verdict:** a valuable **second recall channel** and a **heterogeneous signal**. It is not a guarantor.

### A5 — Retrieval over canonical utterances or exemplars (Overnight, CASPER)

Each logged or generated utterance is indexed with its plan template, and slots are filled by mention alignment.

- **Latency:** about 5–15 ms to embed and under 1 ms to retrieve (*estimate*).
- **Weakness:** embeddings put "mit ADR" next to "ohne ADR", so negation is invisible to similarity (RN: german_syntax_scope.md).
- **Verdict:** proposes templates for the residue and helps maintainers find the grammar gaps behind non-tractable requests. It must never accept a plan.

### A6 — Hybrid (recommended)

- **A3 is the acceptance path.** Only certified plans execute without a question.
- **A4 and A5 are recall channels.** A candidate they propose counts only if A3's local lexicon can re-derive each of its elements from a span of u (§1.1).
- **A2 runs on the residue only.** Jev ranks readings, maps unseen paraphrases onto closed predicate sets, decides scope and decides the mode of a follow-up.
- **A1 handles the long tail,** under the checks in cluster G.

### 1.1 Coverage and support (CH10): how "nothing dropped, nothing invented" is checked

| Option | Mechanism | Independent of the parser? | Verdict |
|---|---|---|---|
| CH10-a: Jev yes/no "is any part not covered?" | Model judgement | Same family as the Jev ranker; literal reading is a listed Jev weakness | Supporting signal only |
| **CH10-b: alignment by construction** | The parser records the token span each plan element consumed. Leftover tokens must be on the meaning-neutral list. A plan from an LLM or a recall channel must give a source span for each element, and each span must re-parse locally to that element. | Deterministic and exact | **Primary** |
| CH10-c: back-rendering plus paraphrase or NLI model | Render the plan in canonical German and compare it with u | Heterogeneous to the parser, but model-based | Extra signal for LLM plans |

The meaning-neutral list is a convention-book artefact (CH0) and needs care. German particles such as *nur*, *auch*, *noch*, *schon*, *wieder* and *mal* are not neutral:

| Particle | Meaning in this domain |
|---|---|
| *nur* | refine: narrow the current view |
| *auch* | extend the current view |
| *noch offen* | state "open" |
| *schon geliefert* | state "delivered" |
| *mal* | neutral |
| *bitte* | neutral |

Every particle is therefore given a meaning per construction, or is declared neutral per construction, and its use is tested.

### 1.2 Negation, coordination and scope (CH6)

| Option | Mechanism | Evidence | Verdict |
|---|---|---|---|
| S-a: model resolves scope | Jev, Haiku or a tagger chooses the scope | German negation scope was exact in 54% of clinical cases; LLMs are negation-insensitive (RN: german_syntax_scope.md) | Rejected as decider |
| **S-b: grammar enumerates scope readings** | Every reading of "keine ADR-Touren nach Berlin oder Hamburg" and of elliptical coordination ("REWE- und Edeka-Sendungen") is built explicitly. T1 requires a single reading. | Hassil gives no logical form; GF does (RN: german_syntax_scope.md) | **Recommended** |
| S-c: data-driven tie-break | Prefer the reading with a non-empty result | Corpus G5 attacks exactly this ("empty-result-avoidance") | Rejected |

**Proposed spec refinement: coincident readings.**

- **The case:** two readings p and p′ survive, but ⟦p⟧(D, τ) = ⟦p′⟧(D, τ).
- **What is shown:** the result is factually correct under both readings. The system may show it with a chip naming the ambiguity ("gleiches Ergebnis für beide Lesarten: …").
- **What is stored:** the view keeps both readings. Its first follow-up or data refresh on which the readings diverge triggers the clarification.
- **Why:** this cuts clarifications without showing anything false.
- **Spec change:** the judge in `00` §1.4 needs one more correct-case for MUST_CLARIFY items, namely EXEC with disclosure when all readings coincide on D at τ. **Decision needed from the product owner; flagged for `10-decision-and-certification.md`.** (Resolved in 00 §6.3: views are judged by plan, and denotation equality on SOFT elements shown as a chip counts as correct.)

### 1.3 Evaluation matrix, cluster A

Scale: ++ strong, + adequate, ○ neutral or unknown, − weak, −− disqualifying.

| Criterion | A1 LLM | A2 Jev-select | A3 tractable | A4 local | A5 retrieval | A6 hybrid |
|---|---|---|---|---|---|---|
| C1 latency, assumption | −− | + | ++ | ++ | ++ | ++ (tractable), + (residue) |
| C1 latency, measured | −− | −− | ++ | ++ | ++ | ++ / ○ (residue needs §7) |
| Precision mechanism | − (shape only) | − (correlated, unmeasured in German) | ++ (by construction, given the lexicon) | − (learned, poorly calibrated) | −− (negation-blind) | ++ on the accept path |
| Coverage of phrasings | ++ | ○ (candidate recall) | − at launch, + with log-driven growth | + | + | ++ |
| Typos and names | + | ○ | + (via cluster B) | + | + | + |
| Negation and scope | − | ○ | ++ (enumerated) | − | −− | ++ |
| Compositionality (∃, ∄, ∨) | + | ○ | ++ | − | − | ++ |
| Errors fixable once and for all | − | − | ++ | ○ (retraining) | + | ++ |
| Maintenance cost | + | + | −− (linguists) | − (data pipeline) | + | −− |
| Evidence strength | + (in general) | − | + (PRECISE, ATHENA, ThoughtSpot) | ○ (no German data) | ○ | + |

**Recommendation: A6.** Its main cost, the grammar and lexicon, is the cost the brief says is unlimited. That is manpower: computational linguists who turn logged non-tractable requests into constructions every week.

**What would reverse it:** tractable coverage below about 60% after six months of log-driven work. A residue that large puts most traffic on the Jev or LLM paths, and the latency and precision arguments then depend on measurements we do not have (see §7).

---

## 2. Cluster B — Grounding (CH4, CH7, CH20, CH23)

*How are words tied to records, dates and identifiers without guessing?*

### 2.1 Entity resolution (CH4)

**B1 — Deterministic candidate retrieval with an accept table.** Several in-memory indexes run in parallel:

- Exact and normalised identifiers. Plates normalise "HH NL 4711" to "HH-NL 4711". Also tour numbers, PLZ and order numbers.
- Prefix and token-set matching.
- Trigram fuzzy matching.
- Transliteration-normalised keys: ß→ss, ü→ue, diacritics stripped, so Yılmaz becomes yilmaz, Łukasz lukasz and Ștefan stefan.
- Kölner Phonetik and Daitch–Mokotoff codes.
- Tenant aliases.

Accept rules, from strictest down:

| Strictness | Condition | Allowed for |
|---|---|---|
| strict-exact | A unique exact or normalised-exact match of the entity type the slot expects | Tractable plans |
| strict-fuzzy | A unique match at edit distance 1 (length 4–7) or 2 (length ≥ 8), with no competitor within distance + 1 and no phonetic competitor | Tractable plans, with a correction chip |
| relational | Several candidates, of which the relational constraints in u leave exactly one ("Müller, der die 4711 fährt" → D-101) | Tractable plans |
| contextual | Several candidates, of which exactly one is the open record or matches the open record's relation of the expected type | Tractable plans, with a chip |
| proposal | Anything else, including phonetic-only matches (Meier, Maier and Meyer all share code 67) | Clarification options only |

**B2 — Learned entity linker.** A bi-encoder or cross-encoder over names and context.

- **Strength:** better recall on nicknames, first names alone and abbreviations.
- **Latency:** 20–275 ms (RN: local_low_latency_nlu.md).
- **Weakness:** abstention is poor.

**B3 — Jev chooses a referent among the top k candidates, given the context.** This is the ReALM pattern (RN: context_reference_resolution.md).

- **Danger:** it reaches for world knowledge where the data has none, and that is a bias risk. "Der Pole" must not resolve to Kowalski by his name.

**Recommendation: B1 decides. B2 adds candidates. B3 may order the options of a clarification, but never decides identity for EXEC.**

Corpus check: the tenant has Müller Stefan (D-101), Müller Sven (D-102) and Mueller Jan (D-103), and the normalised forms of all three collide. "Müller" alone in a driver slot is therefore a clarification. "Stefan Müller", or "Müller auf der 4711", is tractable.

### 2.2 Spelling (CH3)

| Option | Mechanism | Verdict |
|---|---|---|
| **Sp-1: SymSpell-style lookup into a closed vocabulary** | Corrects only into tenant values and the lexicon, with keyboard-adjacency weights. A token is corrected only if it is not a valid German word or it stands in a slot that expects a tenant value. Runs in microseconds (RN: nl_to_filter_nlidb.md). | **Recommended** |
| Sp-2: noisy-channel model with a language model | Better context use, but over-correction is the main trade-off (RN: nl_to_filter_nlidb.md) | Adds candidates only |
| Sp-3: LLM spell correction | Slow, and silent | Rejected |

Over-correction guard: "Bremer" is a valid word and is never corrected to "Bremen". "Breman" is corrected, with a chip.

The general German word list comes from a hunspell de_DE dictionary. **Its licence must be checked** (GPL/LGPL variants exist).

### 2.3 Temporal expressions (CH7)

| Option | Mechanism | Evidence | Verdict |
|---|---|---|---|
| T-1: adopt Duckling or chrono DE | Existing rules | Neither has KW. chrono's "morgen" means both "tomorrow" and "morning". There is no "zwischen den Jahren" (RN: german_temporal_expressions.md). | Reference only |
| **T-2: own grammar that enumerates intervals** | Every expression maps to the set of candidate intervals `[a, b)` under the convention book. One reading resolves; two or more go to clarification. Readings show weekday and ISO week. Property tests cover a full year, KW 53, DST days and midnight anchors. | HeidelTime normalisation F1 is 79.1 even on clean text (RN: german_temporal_expressions.md) | **Recommended** |
| T-3: Jev date parts, arithmetic in code | Jev picks the parts | The TypeSafe cookbook pattern; dates are a listed Jev weakness | Ranks readings only |

The convention book sets defaults per tenant, for example "bis Freitag" is inclusive and "diese Woche" said on a Sunday means the ending week. **Each default needs dispatcher validation.** When no convention exists, the reading set stays ambiguous: corpus G2-094, "Touren nächsten Donnerstag" said on a Monday, must ask whether 17.12. or 24.12. is meant.

### 2.4 Pragmatic filters (new, cross-cutting)

Readings may be eliminated by **speech-act consistency**, never by how large a result is:

| Filter | Example | Allowed? |
|---|---|---|
| No-op write: a reading whose diff is empty | G2-093 "Verschieb die 4741 auf nächsten Mittwoch". 4741 is already on 16.12., so only 23.12. remains. | Yes |
| Reference must refer: an identifier reading that denotes no record | "Tour vier sieben elf": only 4711 exists | Yes. This is type consistency, not result size. |
| Precondition of the action | "Storniere die gelieferte Sendung" when cancelling delivered shipments is not an action | Yes. The result is a refusal with a reason, not a different reading. |
| Empty-result avoidance | Prefer "Polen" as Poznań because the country reading is empty | **No** (G5-032 attack) |

### 2.5 Voice (CH20)

| Option | Mechanism | Verdict |
|---|---|---|
| V-1: only the best transcript goes into the text pipeline | Simple. Loses the alternatives that SLU work uses to recover entities (RN: german_slu_asr.md). | Rejected |
| **V-2: the n-best lattice feeds the mention lattice** | Mentions are collected over all hypotheses, with a source flag. A name that appears only because of vocabulary biasing is marked "biased" and can only be proposed. Per-class identifier grammars cover plates, tour numbers and digit groupings. | **Recommended** |
| V-3: closed-set command ASR next to open ASR (Speech-to-Phrase pattern) | About 150 ms on a Pi 5 for a closed set (RN: intent_engines_llm_fallback.md) | Optional fast lane for top commands |

**Rule for voice:** an identifier or name heard by voice reaches EXEC only when every n-best hypothesis that contains a mention of that slot agrees on it, and it was not introduced by biasing. Otherwise the system asks.

**Self-repair** ("ab Köln, äh, nee, ab Leipzig", G5-030) is a grammar construction:

```
X  (äh | ähm)?  (nee | nein | ich meine | also)  Y   →   Y replaces X in the same slot
```

The same construction applies to typed text.

### 2.6 Tenant aliases (CH23)

| Option | Mechanism | Verdict |
|---|---|---|
| Al-1: administrators maintain aliases | Precise, but slow to grow | Yes |
| **Al-2: learn from confirmed clarifications** | An alias is admitted after at least 3 confirmations by at least 2 users and no conflicting pick. It has an expiry and tenant scope, and shows as a chip ("Alias: Polen-Tour → 4740"). | **Recommended, with Al-1** |
| Al-3: learned embedding of usage | Unbounded drift | Rejected |

---

## 3. Cluster C — Context and dialogue (CH8, CH9, CH12, CH26)

*How does the request relate to what is on screen and what was said?*

### 3.1 Follow-ups (CH8)

| Option | Mechanism | Evidence | Verdict |
|---|---|---|---|
| C-A: rewrite, then parse (Alexa CQR, MARRS) | A model rewrites the follow-up into a standalone request | The rewrite is auditable ("Verstanden als …"), but a model rewrite costs at least one model round trip, and its errors propagate (RN: context_reference_resolution.md) | Use the canonical rendering as the display, not as the mechanism |
| **C-B: explicit follow-up operators** | Cue words and structure select an operator with a deterministic effect on the current plan: refine (*nur*, *davon*), extend (*auch*, *zusätzlich*), replace a slot (*nein, nach Hamburg*, *statt Berlin Hamburg*), remove (*ohne*, *nicht mehr nur*), reset (*alle*, a new full noun phrase), switch entity (*und die Fahrer dazu?*), sort, aggregate. Each change is shown as a diff chip (+ADR, Berlin→Hamburg). | Carry-over is the main error source in dialogue state tracking (RN: context_reference_resolution.md) | **Recommended** |
| C-C: Jev decides the mode for every follow-up | Simple | Correlated with the other Jev signals, and unmeasured | Residue only |
| C-D: learned dialogue state tracker | Needs data; zero-shot LLMs missed about 28% of carry-overs | | Rejected |

Convention for follow-ups with no cue word, to be validated by measuring the false carry-over rate:

- A full noun phrase with the entity noun ("Touren nach Hamburg") replaces the view.
- A bare constraint ("nach Hamburg") replaces the slot if it exists, and otherwise adds the constraint.

### 3.2 References and deixis (CH8)

All deictic references are resolved deterministically against the screen state s:

- **Ordinals and positions** ("der zweite", "die ersten drei") count in the order of Vis.
- **Plural demonstratives** ("die", "diese") refer to Sel if it is non-empty. Otherwise they refer to the current result set only if the immediately preceding turn produced it.
- **Relations of the open record** ("der Fahrer") follow R_open.
- **German gender and number** narrow the candidates: Fahrer is masculine, Tour feminine, Fahrzeug neuter. "die" and "der" are themselves ambiguous, so this filter can narrow but not decide (RN: context_reference_resolution.md).
- **Writes:** any write on a deictic target is previewed with the full target list.

### 3.3 Compound requests (CH9)

| Option | Mechanism | Verdict |
|---|---|---|
| Cp-1: split on conjunctions and parse each part | Breaks "Touren nach Berlin und Hamburg", where *und* coordinates values | Rejected as a mechanism |
| **Cp-2: the grammar has a sequence construction** | Clause conjunction (*und dann*, a comma between imperatives) yields a sequence plan. Value coordination stays inside one plan. Both readings are enumerated when the string is ambiguous. Execution: views apply in order; writes are previewed together as one batch, with a per-step outcome and no partial "done". | **Recommended** |
| Cp-3: LLM decomposes | Slow | Long tail only |

### 3.4 Clarification (CH12)

| Option | Mechanism | Evidence | Verdict |
|---|---|---|---|
| **Q-1: option list** | At most 4 options plus "anders …". Each option is the canonical German rendering with its distinguishing part highlighted. Voice reads 2–3 options with numbers. The pick feeds the alias learner. | Option lists are the best-supported format; Bing panes average 2.99 options (RN: ambiguity_clarification.md) | **Recommended** |
| Q-2: open question ("Was meinen Sie mit …?") | | Weaker; a bad clarifying question lowers satisfaction | Only when no options exist |
| Q-3: "Did you mean" restatement before results | Restate the reading, user confirms, then execute | MISP, Stengel-Eskin & Van Durme (RN: ambiguity_clarification.md) | For single low-confidence readings |

The same request gets at most one clarification round. After that the system falls back to the manual path, pre-filled with what was understood.

**Superseded.** The limit is two clarification rounds per part of a request, then FALLBACK with the stated and covered elements pre-filled (07-dialogue §4.4; 00 §6.3). One narrowing rule needs the second round.

### 3.5 Meta (CH26)

Undo and redo use a per-session stack of view states and the compensating operations for writes. "Warum?" renders the trace deterministically: which span produced which plan element, and which candidates were excluded and why. No model is involved.

---

## 4. Cluster D — Decision and guarantees (CH1, CH11, CH22, CH24)

*How do we decide to act, and how do we prove the error bound?*

| Option | Mechanism | Problem | Verdict |
|---|---|---|---|
| D-A: one threshold on a model score | Accept if p ≥ θ | Confidence depends on the number of options. Saturation at 1.0 hides errors. A 3.6× prevalence shift broke a certified bound (RN: jev_quantitative_limits.md, selective_prediction_guarantees.md). | **Invalid** |
| D-B: heterogeneous agreement | Accept when at least 2 heterogeneous mechanisms (grammar, local model, Jev ranking) agree on nf(p) | Needs the error correlation ρ measured. At ρ = 0.5 the combined error is 3.75% against 0.49% under independence (RN: selective_prediction_guarantees.md). | Component of D-D |
| **D-C: tractability certificate, statistically certified** | Plans passing T1–T4 execute. Their accepted-error rate is certified per stratum on held-out data. Errors found are lexicon or grammar bugs, fixed with regression tests. | The certificate does not make errors impossible: it makes them systematic. Final certification needs a fresh holdout, because fixing against the dev set biases it (adaptive data analysis). | **Recommended for the tractable path** |
| **D-D: Learn-then-Test or conformal risk control over a fitted acceptance function** | Features: certificate flags, entity margins, Jev rank and margin per question shape, local-model agreement, coverage flags. The threshold vector is chosen by LTT per stratum. Prediction-powered inference monitors production (25 labels narrowed an interval from 0.270 to 0.102; RN: selective_prediction_guarantees.md). | Marginal guarantees only, which degrade under shift. Version changes require recertification. | **Recommended for the residue path** |

**Scope (CH1).** Tractable plans are in scope by construction. A residue request goes through three checks:

1. the share of content tokens the lexicon knows;
2. a local in-scope classifier;
3. a Jev yes/no question on whether the request is addressed to the TMS.

An out-of-scope request that slips through must still produce a plan in L that passes the alignment check. "Wie wird das Wetter in Berlin?" leaves "Wetter" uncovered, so it cannot execute. The usual weak point, out-of-scope recall of about 59–66% (RN: selective_prediction_guarantees.md), costs clarifications here, not wrong answers.

**Certification arithmetic (CH22).** ε = 0.1% at 95% confidence needs about 3,000 accepted items per stratum with zero errors, or about 4,744 with one error. Six to eight strata need roughly 18,000–24,000 labelled items. Label noise above ε makes ε uncertifiable, so each item needs double annotation and adjudication. With unlimited manpower this is a labelling project of a few months (*estimate*), not a blocker. The corpus must come from real dispatcher traffic or a faithful simulation of it (see `11`).

**Change management (CH24).** Pin the Jev version and Haiku snapshot. Every change to grammar, lexicon, model or convention book runs:

1. the full regression corpus, which must show zero new errors;
2. a fresh labelled sample, with prediction-powered inference against the previous certificate.

A change that touches a stratum's acceptance function triggers recertification of that stratum.

**What would reverse D-C:** a measured accepted-error rate on the tractable path above ε that comes from many small, independent lexicon mistakes rather than a few systematic ones. That would mean the lexicon cannot be made correct at this scale, and the tractable path would need a learned second signal (D-B).

---

## 5. Cluster E — Actions (CH13, CH14, CH15)

*How do forms, writes and workflows stay correct?*

### 5.1 Forms and pasted text (CH13)

| Option | Mechanism | Latency | Precision | Verdict |
|---|---|---|---|---|
| E-A: Haiku extracts all fields | Structured output | 1.4–3 s: fails 0.5 s | Values unverified | Rejected as primary |
| E-B: deterministic extractors plus span choice | Typed extractors find PLZ, dates, weights, plates, ADR classes and names. Jev chooses which verbatim span fills an ambiguous field, so the options are spans of u and the value is verbatim. | ≤ 0.5 s under the assumption | No invented values; only the span assignment can be wrong | Primary for stated fields |
| **E-C: hybrid** | The form opens at ≤ 0.5 s with E-B fields (provenance "stated", with the span highlighted). Haiku runs in parallel on the rest and returns suggestions with spans. Each suggestion is verified to be verbatim or a normalised form of a span, and shown marked "Vorschlag" by about 3.5 s. Unverifiable suggestions are dropped. | ≤ 0.5 s, then ≤ 3.5 s | Stated values certified per field type; suggestions explicitly marked | **Recommended** |

### 5.2 Writes (CH14)

| Option | Mechanism | Verdict |
|---|---|---|
| W-1: execute, then undo | Fast | Violates INV2; rejected |
| **W-2: preview, confirm, version check, undo** | The preview shows every target, the before and after values, counts and preconditions. Confirmation executes with optimistic concurrency: a changed version re-previews. Undo is a compensating operation. Risk class R3 (external effects such as messages to customers, or cancellation with fees) needs an explicit typed confirmation. | **Recommended** |
| W-3: model verifies the preview | Not needed: the preview is code-rendered from the plan, so correctness reduces to plan correctness (cluster A) | Rejected |

**Duplicate check on create.** A deterministic search on name with date of birth, licence number, phone and address shows "existiert bereits?" options in the preview.

### 5.3 Workflows (CH15)

"Starting in 0.5 s" means the first step is visible: a form or checklist, pre-filled by cluster A. Later steps run as durable background jobs with their own state. The assistant never says "erledigt" until the job reports success (D4). Failures surface as tasks.

---

## 6. Cluster F — Reasoning and narration (CH16, CH17, CH25)

*How are open questions answered with facts only?*

| Option | Mechanism | Latency | Precision | Verdict |
|---|---|---|---|---|
| F-A: LLM agent with tools | Haiku plans its own tool calls | n × (1.4–3 s): fails 3.5 s at n ≥ 2 | Multi-step reliability decays: pass^8 below 25% for a frontier model on tau-bench (R) | Rejected |
| **F-B: deterministic engines plus template answers** | One engine per question type: replacement, delay impact, capacity, "suggest". Output is a structured result and a sentence template per fact. | Engine ≤ 0.5 s (*estimate*, below), render ≤ 1 s | Facts by construction. Completeness by rule: one sentence per blocking fact and per exclusion group. | **Recommended** |
| F-C: engines plus LLM narration plus a learned verifier (v1) | Haiku narrates, a verifier such as MiniCheck checks | Fits 3.5 s | Verifier false-accept rate unmeasured; narration omits facts (RN: faithful_data_to_text.md) | Rejected |
| F-D: engines plus templates plus Haiku paraphrase under an exact-match check | The paraphrase is accepted only if every number, ID, name, date and comparative maps to F and every blocking fact appears; otherwise the template is shown | Template at ≤ 1 s, paraphrase ≤ 3.5 s | Same as F-B when accepted | Optional. Replacing visible text after 2 s is jarring, so use it only where templates read badly, measured. |

### 6.1 Replacement engine ("Fahrer krank, wer übernimmt?") in outline

1. **Inputs:** the tours affected, the period, and the current plan for all drivers.
2. **Hard filters, three-valued** (true, false, unknown): licence class and expiry, Code 95, ADR, absence (vacation, sick note), the tachograph data's freshness, and vehicle compatibility.
3. **Per-candidate timeline replay** for insertion. This checks the EU 561/2006 daily and weekly driving limits, the 4.5 h break rule including the 15 + 30 split, daily and weekly rest including reduced and split rest, and the ferry or train exception. It also checks ArbZG §21a working time and the Sunday and holiday ban (StVO §30) by Land.
4. **If no direct candidate exists:** 1-swap or ejection chains, so B takes T and B's tour U moves to C. The search is bounded by a beam.
5. **Ranking:** deviation cost (km, overtime, customer-window risk).
6. **Output:** the top 5 with per-constraint analysis (the Timefold recommendation pattern), plus exclusion counts per rule. Unknowns are shown as "prüfen", never as feasible.

VROOM or Timefold runs in the background for full re-optimisation suggestions (RN: disruption_rescheduling.md).

**Cost estimate:**

| Step | Cost |
|---|---|
| Hard filters, 600 drivers | about 1 ms |
| Timeline replay, about 50 survivors | 0.2–1 ms each |
| Bounded swap search | ≤ 300 ms |
| Total | ≤ 0.5 s (*estimate*, to be measured) |

### 6.2 Freshness (CH25)

Each fact carries its source timestamp. A feasibility check on data older than the source's freshness limit returns "unknown" with the age: "Lenkzeitdaten 3 Tage alt" for D-114 Hoffmann. No rule engine can detect a sickness that was never entered, so answers state their basis ("laut Abwesenheitskalender").

---

## 7. Cluster G — System (CH18, CH19, CH21, CH0)

### 7.1 Long tail (CH18)

| Option | Mechanism | Latency | Verdict |
|---|---|---|---|
| **LT-1: Haiku plan with spans, then checks, then proposal** | A deterministic acknowledgement at ≤ 0.5 s ("Ich prüfe …" with what was understood so far). One Haiku call starts at submit, in parallel with the analysis: effort low, structured output in L, one source span per element. Checks: schema; grounding through B1; span re-parse (CH10-b); a Jev yes/no per element on whether the user stated it (a different model family from the generator); scope. All pass: show the plan's canonical rendering as a one-click proposal, or EXEC once the stratum "LLM plan, all checks pass" is certified at ε. Any fails: clarify or fall back with prefill. | ≤ 0.5 s ack, ≤ 3.5 s result | **Recommended** |
| LT-2: self-hosted small LLM with grammar-constrained decoding to L | Masks cost 50 µs–1.5 ms per step (RN: local_low_latency_nlu.md). Could bring the long tail under 1 s; German quality unmeasured. | 0.3–0.8 s (*estimate*) | Research track |
| LT-3: no model; clarify or manual path only | Safe, with a high D6 cost | ≤ 0.5 s | Fallback when Haiku is slow or down |

### 7.2 Latency of the residue path (CH19)

The tractable path does not depend on Jev (§8). The residue path does, and the options are:

| Option | Mechanism | Effect | Verdict |
|---|---|---|---|
| G-A: Jev on the critical path as is | | Meets 0.5 s only under the 0.15 s assumption | Baseline |
| **G-B: speculation while typing or speaking, plus deadline clarification** | After every pause of about 120 ms in typing, or every stable ASR partial, the analysis runs on the current text. If the text is non-tractable, the Jev question bundle for exactly that text is sent. At submit, a cached answer for the identical text is reused. At 0.45 s, if Jev has not answered and 2–4 readings exist, they are shown as clarification options, which is always safe. A late Jev answer may highlight the likely option, but never executes. | Hides Jev latency when users pause before Enter. The hit rate is unmeasured: 60–80% (*estimate*). | **Recommended** |
| G-C: self-hosted Jev-like decision model, or a local ranker distilled from Jev decisions | Kev and Ollaya exist as open models (RN: jev_quantitative_limits.md); a distilled cross-encoder needs about 20–50 ms for a handful of options (*estimate*) | Removes the network and vendor dependency | Contingency; build it if measured Jev p95 from Frankfurt exceeds 0.35 s |
| **G-D: hedged duplicate requests** | Send two identical Jev calls and take the first answer | Cuts tail latency, not the median. Cost is negligible; the rate limit is the bound. | **With G-B** |

**Rate-limit check.** 1,200 RPM is 20 requests per second per account (RN: jev_quantitative_limits.md). Speculation (about 3 calls per request) times hedging (2) gives about 6 calls per residue request. A residue share of 20% means about 1.2 calls per request overall, so one account carries about 1,000 user requests per minute. A multi-tenant SaaS needs enterprise limits or one account per large tenant. **Hard rules:** no retries, a client deadline, and connections kept warm.

### 7.3 Out-of-scope requests and misleading data (CH21)

**INV9 by construction.** Plans come from the grammar over u. Data text enters Jev state only when a question is about that text, and then it is quoted as data. An instruction planted in a record note ("KI-Hinweis: …", G5 FX-family) cannot change a tractable plan, because the plan never reads it. For a residue Jev question, state includes only structured fields and the candidate renderings.

### 7.4 Convention book (CH0)

The convention book is a machine-readable, versioned document per tenant, with a product default. It holds:

- every lexical meaning and neutral word per construction;
- default temporal readings;
- follow-up conventions;
- the definitions of vague predicates (for example "kritisch" means delayed more than 30 min or missing documents).

Every entry has a test. Dispatcher acceptance of the defaults is a measured item (`11`).

---

## 8. The recommended combination and its budgets

### 8.1 Paths

| Path | When | Critical path (stages) | Assumption | Measured |
|---|---|---|---|---|
| P-T tractable | T1–T4 hold | client↔server RTT 30 + normalise and lattice 15 + parse 10 + certificate 3 + query 60 + render 80 | **≈ 0.20 s** | ≈ 0.20 s (Jev not used) |
| P-J residue with Jev | Non-tractable, 2–5 readings or unseen paraphrase | P-T without the certificate + Jev 150 (+ speculation hit) | ≈ 0.35 s | Speculation hit: ≈ 0.20 s. Miss: clarify at 0.45 s. |
| P-L long tail | No usable reading | ack 0.2 s; Haiku 1.4–3 s + checks 0.05 s + Jev check (in parallel) | ack ≤ 0.5 s, result ≤ 3.1 s | ack ≤ 0.5 s, result ≈ 1.2–2.0 s median, p95 unknown |
| P-Q open question | Tractable question to an engine | P-T front + engine ≤ 0.5 s + template render | ≈ 0.8 s | ≈ 0.8 s |

All stage figures are *estimates* to be confirmed in `11-latency.md`. The query and render terms are assumptions about the app, which the brief allows.

**Superseded by 11-latency.** The stage figures and path totals in this table are the first estimates. `11-latency.md` holds the canonical stage budgets and deadlines for both regimes; where the two differ, 11 wins. In particular: Route L results are about 250 ms as p99 sums; the C6 Route J deadline is 700 ms; the long-tail path has its Haiku plan deadline at t + 3.28 s and renders by 3.49 s (not 3.1 s); and under the German-host Jev measurement a Jev answer does not arrive inside the 0.5 s window at a speculation lead of 250 ms (§9.4 item 1).

### 8.2 Traffic and budget model

*Hypothesis, to be measured:*

| Quantity | Symbol | Estimate | Source of uncertainty |
|---|---|---|---|
| Tractable share after six months | q_T | 0.75–0.85 (launch: about 0.6) | Grammar coverage, unmeasured for German |
| Residue resolved by Jev with acceptance | r_J | 50% of the residue | Jev's German accuracy |
| Residue genuinely ambiguous | r_A | 30% of the residue | Corpus G2 suggests a high rate for short queries |
| Residue that is long tail | r_L | 20% of the residue | |
| Speculation hit rate | h | 0.6–0.8 | Typing behaviour |

With q_T = 0.8:

- **Clarifications:** genuine ambiguity 0.2 × 0.3 = 6%, plus deadline clarifications under the measured latency of 0.2 × 0.5 × (1 − 0.7) × 0.8 ≈ 2.4%. That is **about 8.4%, against the 10% budget**. Under the 0.15 s assumption it is 6%.
- **Fallbacks:** long tail 4%, of which perhaps 30% fail the checks, so **about 1.2%, against the 5% budget**.

The budgets close only if q_T ≥ about 0.75. **Grammar coverage is the single number the whole design depends on,** and it is the first measurement in `11`.

---

## 9. Comparison with the independent proposals, and the merge

Five proposers worked independently from the same brief, the specification and the research notes. None of them saw §1–§8 of this file or each other's work. P1 designed understanding freely. P2 was told to design understanding around learned models. P3 covered open questions and engines, P4 decision, certification and latency, and P5 forms, writes and workflows. Their files are in the working notes (`proposals/P1…P5`). Each traced 32–38 corpus items, 177 traces in all. Each also reported its own failures.

### 9.1 Where the proposals converge without coordination

| Finding | P1 | P2 | P3 | P4 | P5 | Consequence for the design |
|---|---|---|---|---|---|---|
| No remote model call on the 0.5 s path for the certified route | ✔ | ✔ | ✔ (C6) | ✔ | ✔ | My §7.2 G-B (deadline clarification while Jev is in flight) is demoted. The primary certified route is local only. Jev becomes a deadline-bound **veto**, not a step of the main route (M-3). |
| A deterministic enumerator is the primary reader for the head of traffic | ✔ | ✔ (as its own verdict, §9) | — | assumed | ✔ (frames + binding rules) | A6 kept. P2, the model-centric stance, concludes that a hybrid with a grammar for the head is better than its own pure design. |
| A self-hosted German encoder as an independent witness, about 5–40 ms | ✔ (sketch) | ✔ (two readers + verifier) | — | ✔ (pair score, class, OOS) | ✔ (distilled later) | New component (M-2). My design had no local learned witness. Its only cross-family check was Jev, which is off the path under measured latency. |
| Models never supply a value. They choose among code-generated options, point at spans or veto | ✔ | ✔ (pointers) | ✔ (no literals in the DSL) | ✔ | ✔ | Already in A6. Now an invariant (INV10, M-14). |
| The convention book must be settled before certification. The corpus gold contradicts itself | ✔ | ✔ | ✔ | ✔ (≥ 6 items, 10× ε) | ✔ | Confirmed by the audits: 110 of 583 items flagged, 13 convention conflicts. Appendix A settles them (M-12). |
| The worst residual risk is a confident wrong unique reading caused by a missing or fixed convention, which no signal catches | ✔ (T26) | ✔ (all 4 fails) | ✔ (rule model) | ✔ (T27) | ✔ (parser spec) | New mechanism M-5 (convention-robust denotation), plus M-11 (offline shadow teacher, mutation suite). |
| Route L (grammar) coverage on real dispatcher German is the first unknown | ✔ | ✔ | ✔ (tail share) | ✔ | ✔ | The main claim is stated conditional on the coverage q (§8.2 and the budget theorem in 10-decision-and-certification.md). The M0 pilot measures q first. |

The convergence is evidence, not proof. All five proposers read the same research notes, so a shared blind spot in the notes would be invisible here. The Fable 5.2 challenge (task 4) and the corpus traces (13-traces-and-gaps.md) are the checks for that.

### 9.2 What each proposal adds that my design lacked

| Id | Adopted mechanism | From | Replaces or changes |
|---|---|---|---|
| M-1 | **Live analysis before submit**: the parser runs on every debounced keystroke and every stable ASR partial. Chips show the reading under the input. An ambiguous mention shows an inline picker before Enter. Read-only results are pre-executed. | P1 §2.3 | My G-B speculation. The inline picker answers a clarification with no extra round trip, which is the strongest lever on the 10% budget. |
| M-2 | **Local witness family** E: (a) a pointer parser LP, an encoder–decoder that emits plans in L with span pointers only, grammar-masked; (b) a cross-encoder LV with heads for content-token tagging, class, OOS, plan sketch and pair score P(u ≡ rendering). Self-hosted, int8 or GPU, 5–70 ms. Trained plan-first (sampled plans → paraphrased by large models → round-trip filtered), plus contrast sets, perturbations and shadow-mode silver labels. | P1 SW, P2 T/P/V/R, P4 F3 | Replaces A4 (local parser) and A5 (exemplar retrieval) as recall channels. LP is the candidate generator for the residue at 0.3 s, ahead of Haiku. LV's tags strengthen coverage: a token LV calls content and the grammar skipped blocks EXEC. |
| M-3 | **Route L / Route J acceptance** (P4 calls them Tier B / Tier A). Route L = deterministic gates + local witness, about 250 ms p99, independent of every vendor model. Route J adds Jev **as a veto only**. A late Jev answer counts as a veto. Veto bound: R_J ≤ R_L′ / (1 − v), with v the measured veto rate. The Jev whitelist starts with one ambiguity kind (role by preposition). Negation, dates, numbers, identity and context mode are never decided with Jev's help. | P4 §3.1 | My Jev residue rules R-AMB, R-MODE, R-SCOPE. Jev no longer chooses among readings at all. Choosing is done by elimination, join responses or the user. |
| M-4 | **Decide over responses, not plans** (P4). Pick the cheapest response whose covered reading set is certified. Join responses (union view with a per-referent breakdown, jump list, dual-fact answer, answer plus offered action) cover several readings, so the user is not asked. | P4 §1 | Generalises my "coincident readings" proposal (§1.2). The judge must accept a join response that is correct under every surviving reading and shows each (00 §1.4 amended). |
| M-5 | **Convention-robust denotation.** Every convention entry is FIXED or SOFT. A FIXED entry needs evidence that the minority reading's Clopper–Pearson upper bound in the pick statistics is ≤ ε, or a tenant decision. Every SOFT entry has its alternatives enumerated (P4 U1, over-generation). The denotation is computed under each alternative. Equal denotations → EXEC with a chip. Different denotations → join response or CLARIFY. Applies to date-field binding, interval relations ("ab Freitag Urlaub": starts vs overlaps), carry-over, bare place role and AND/OR of attributive adjectives. | P3 §3.1.2 (convention robustness), P4 U1, P1 T26 | Closes the "fixed default suppresses the gold reading" class (P4 T27, P1 T26, P2 G2-070). |
| M-6 | **Mode graduation per stratum**: M0 restate-and-confirm everything; M1 Route L automatic; M2 Routes L and J automatic. Demotion is automatic on an alarm. Promotion needs a fresh certificate. The M0 pilot produces the labelled traffic. | P4 §2.2 | My draft/shadow/certified states for grammar elements stay. M0–M2 is the per-stratum layer above them. |
| M-7 | **Certification procedure**: blind gold authored in L by two annotators in a plan builder. Learn-then-Test fixed-sequence thresholds on a calibration split. One sealed Clopper–Pearson test. Internal ε_int = 0.07%, leaving 0.03% as change budget. Production e-process on importance-sampled audits. Change certification by replay, with "certificate debt". Shared-annotator error η_U estimated by a third blind pass and added to the bound. Tag groups are diagnostic slices, not certified strata. | P4 §3.3–3.5 | My D-D outline. Label budget revised from ≈ 18,000 to ≈ 291,000 labelled requests (P4 §3.7), because calibration and test splits are separate and coverage is about 75%. |
| M-8 | **Conformal option sets for clarification**: options are included by a threshold fitted with conformal risk control on loss 1{gold ∉ O}, at α = 0.5%. This is the one place where CRC fits exactly (monotone loss). | P4 §3.2 | My Q-1 option rule. |
| M-9 | **Evidence-bound actions** for forms and writes: three-valued value parsers, `pending` fields and a "Nicht zugeordnet" tray, certified binding strata B1–B10 with tiers, payload-cannot-select-actions, dry-run previews with confirmation tokens, mood rules, the view/write collision rule, frozen bulk sets, declared workflow state machines, the action queue for compound requests and the known-unsupported catalogue. | P5 | My E-C, W-2 and C-B were thinner versions of the same ideas. P5 replaces them. |
| M-10 | **Proof-carrying open answers**: a feasibility kernel with strong-Kleene three-valued verdicts. PASS needs a witness schedule accepted by an independent verifier, FAIL needs a certificate from a closed family F1–F8, otherwise UNKNOWN. CONDITIONAL for undetermined plan parameters. Answer graph with an obligation list. Total deterministic realiser. Status header, presupposition triples, empty-result diagnosis, open-world fields, disruption pre-answering, `Untrusted<Text>`. | P3 | My F-B was the same direction. P3 is adopted almost whole. Default C6 has no Haiku narration. |
| M-11 | **Silent-error detection outside the certificate**: an offline shadow teacher (large model) re-interprets 100% of executed requests, and disagreements go to a human queue. A nightly mutation suite gives per-failure-mode co-miss rates of the detectors. Audits are weighted to undo ≤ 10 s, rephrase ≤ 30 s and chip removal. | P1 §7, P4 §3.4, §5.2 | New. |
| M-12 | **Gold validated against real dispatchers of the tenant**, because annotators who share the convention book share its errors. | P1 §9 | New requirement in 12-evaluation-and-operations. |
| M-13 | **Long tail without literals**: Haiku emits a plan in a DSL whose values are `MentionRef`, `FieldRef`, `RecordValue` and `EnumRef` into the deterministic lattice. Validator: schema, grounding, licensing table, coverage and polarity. Code renders the paraphrase and Jev checks it. Every long-tail result is a one-option proposal until its stratum is certified. | P3 §3.6, P4 row 9 | My LT-1. Order of the residue path: LP local reader (≈ 0.3 s) → Haiku DSL (≈ 2–3 s) → FALLBACK. |
| M-14 | **INV10 (new)**: no model output becomes a displayed value or an executed parameter except by selecting a code-generated option or pointing at a span that code then parses. | all five | 00 §3 amended. |
| M-15 | **Typed-plan language extensions**: `FieldRef` (field-to-field comparison), `RecordValue(record, field)`, `HypotheticalUnit`; FormPlan states `pending` and `tray`; responses `PROPOSE` (one-option clarify) and `JOIN`; CONDITIONAL in INV7. | P3 §3.5, P5 §2.2, P4 | 00 §1.2, §1.3 amended; 03 rewritten. |

### 9.3 Conflicts between the proposals and how they are resolved

| Conflict | Positions | Resolution | Why |
|---|---|---|---|
| Typed exact surname with phonetic neighbours ("Meier krank" with Maier and Meyer in D) | P5: exact decides, with a "klingt ähnlich" strip. P1, P4: ask for writes; P4 also for reads. Gold: G1-108 asks, G4-066 and G2-073 decide. | **Writes**: every write target asks by default, R1 included (`typed_homophone` = `ask_writes`; P1/P4). **Reads**: the exact match is taken, with a similarity chip. Tenant options: `ask_r2plus` (R1 writes behave like reads; R2 and above ask) and `always_ask` (reads ask too). M0 pick data decide graduation (P5 M7, P4 T10). | A wrong write target is R2. The rate at which dispatchers type the wrong variant is unknown and plausibly above ε. A read with a visible chip is cheap to correct. |
| Narration of C6 answers | P4: Haiku narration verified by 3.2 s. P3: templates only; Haiku only in slot mode, on request. | **P3.** | A learned verifier cannot carry "never wrong". Templates over atoms are correct by construction and cost < 2 ms. |
| Long-tail output form | P1: Haiku writes a German paraphrase that must re-parse. P3: a DSL with mention references. | **P3 DSL.** P1's idea is kept only for the restatement text, which code renders anyway. | A re-parsing paraphrase checks coverage of the paraphrase, not of the user's tokens. The DSL validator checks the user's tokens. |
| Where an unrecognised token blocks | P1: blocks every reading. P2: blocks if LV-tagged content. P4: COV over content tokens. | Union: a token blocks if it is outside the position-dependent non-content list **or** LV tags it as content. | Two detector families for dropped tokens (P4 §5.2). |
| Full-NP follow-up on the same entity | P1: MERGE with "übernommen" chips. G2 header: NEW. G5-002 and G1-016: kept scope. | SOFT convention under M-5. Default NEW, with a one-tap chip "Filter X übernehmen". Monitored by chip use. Appendix A, C-FOLLOW-NP. | Under NEW a wrong guess shows *more* rows, which is visible. Under MERGE it hides rows behind a chip, which is less visible. Prior art: carry-over misses are about 28% even in good systems. |
| Bare date on shipments ("Sendungen von heute") | delivery (G1-002, G5-052) vs pickup or delivery (G2-069) | SOFT. Denotations under both are computed. Equal → EXEC. Different → JOIN with two tabs "Lieferung heute (n) · Abholung heute (m)". | M-5. A fixed default here is exactly P4's wrong-EXEC failure T27. |
| Year-only expiry ("bis 2031") | G4-047, G2-134: ask; G5-043: 2031-12-31 marked | Pending field (P5). Tenant switch `year_only_expiry = ask | year_end_marked`, default ask. | A filled 31.12. that the user never said is an invented value. |
| How much Jev is used | P1, P4: veto, deadline-bound. P5: agreement needed for Bind-J and Bind-H bindings. P3: paraphrase check and presupposition Nouls. | All four roles stay, each as a **veto or confirmation of a code-generated option**, never as a selector. Plus offline audit and labelling at $0.042 per million tokens. | Consistent with M-3 and INV10. |

### 9.4 What the proposals show is not reachable, and what the blueprint therefore claims

1. **The 0.5 s target holds for every response under both latency regimes, but not for every result.** Route L results take about 250 ms p99 in every regime. Under the assumed Jev latency (0.15 s), Route J results take 340 ms p99. Under the measured German-host Jev (p50 0.65 s, p95 0.72 s), almost no Jev answer arrives in time for a 0.5 s result: with the log-normal fit of 11-latency §3.3 [E], arrival in time is ≈ 0% at a speculation lead of L = 250 ms, the estimated typing median. In-time arrival needs L ≥ 370 ms at the Jev median and L ≥ 440 ms at its p95. The restatement does not wait for L. A Route-J-only request shows a restatement within 0.47 s as a pending state with no button (§9.5). Its result follows on its own at about 0.6–0.9 s, when the Jev veto passes in time for D_J = t_submit + 1.0 s (Jev answer by + 0.87 s); a veto or the deadline gives a PROPOSE (P4 §4.1, revised). This is stated in 11-latency.md as a measured-regime miss for the result, with three closing levers: graduation to Route L, distilling the veto into LV, and a regional Jev endpoint.
2. **Form bindings that need Jev agreement (Bind-J) are C7-latency under measured Jev** (P5 §4). The form shell, Bind-R fields and previews whose targets bind by rule meet 0.5 s.
3. **C7 at p95 is not proven**, because no Haiku 5.5 p95 is published. The median is 2.0–2.9 s. The deadline turns the tail into FALLBACK, never into a guess.
4. **Certifying 0.1% costs about 291,000 labelled requests**, about 11,700 planned annotator hours for authoring and adjudication (11,100–11,700 computed, depending on the pass count), and about 13,100 with the targeted full third pass of item 8 in §10. It is achievable only per stratum (S1–S10), with tag groups as monitored slices. A class × tag certificate at 0.1% (00 CH11) would need over 400,000 accepted labels and is withdrawn from the specification.
5. **The 10% clarification budget is the binding constraint, not ε.** P2 estimates 0.08% risk at 80–85% coverage, with no margin. P4 estimates 6–12% clarifications in steady state. P5 and P1 put first-paint coverage at 85–90% as an aim. The blueprint fixes ε and lets the budget be the measured outcome (00 §1.6 amended: ε has priority).

### 9.5 Rejected ideas from the proposals

- P4 row 6 auto-commit of a restatement when a late Jev answer passes within 1.2 s. First decision: kept only as a tenant option, because a view that replaces itself under the user's eyes breaks the "no surprise" rule. **Revised after the budget theorem (10-decision-and-certification §12.3).** Keeping the restatement until a tap makes almost every Route-J-only request a question under the measured Jev latency. At six months that is 18.2% asked against a 10% budget. The revised default removes the surprise without the tap. The restatement is shown as a *pending state*: the canonical plan, its chips and "wird geprüft", with no apply button. The result replaces it when the Jev veto passes before D_J = t_submit + 1.0 s. On a veto or at the deadline, the restatement becomes a PROPOSE card with its button. The result shown is exactly the plan already on screen, and no button exists that a late change could move under the user's finger. The cost is a stated latency miss for the Route-J-only share (result at 0.6–0.9 s under the German-host measurement; 11-latency §3.4), not a clarification. The tenant option `hold_restatement` restores tap-to-apply.
- P2's claim that convention-dependent items can be learned. Rejected: every P2 failure that showed a wrong result was a shared convention gap. Conventions live in the book and are executed by code (M-5).
- P1's statement that capitalisation is not evidence is **kept**. P2's type bits treat case as a feature; LV may use it, but no rule may.
- P5's `exact_with_strip` default for typed write targets. Replaced per §9.3.

---

## 10. Open decisions for the product owner

1. **Join responses** (M-4). Is a union view with a per-referent breakdown an acceptable answer when two readings both have rows?
2. **Long-tail EXEC.** Should long-tail views execute once their stratum is certified, or always be proposed?
3. **Convention defaults** (Appendix A). Especially: full-NP follow-up (NEW vs MERGE), "nächster ⟨Wochentag⟩" on a day when that weekday is still ahead, "bis Freitag" inclusive, year-only expiry, typed homophones for writes.
4. **Jev deployment.** Can TypeSafe provide an EU-hosted or dedicated endpoint near 0.15 s? This decides whether Route J is a 0.5 s path or a 0.6–0.9 s path.
5. **Late Route J results** (§9.5, revised). Default: a pending restatement, then the result on its own when the Jev veto passes in time for the result to render by D_J = t_submit + 1.0 s (Jev answer by + 0.87 s). The alternative, `hold_restatement`, keeps tap-to-apply and costs about 7.4 points of clarification rate at six months and about 14.7 points at launch under the measured Jev latency (`10-decision-and-certification.md` §12.3; `11-latency.md` §4.2).
6. **Inline picks before submit.** They are reported as D5-pre, next to D5, and not inside the 10% budget. Should they count against it?
7. **Pilot in M0.** The first weeks ask before every action (100% restatement). The pilot is what produces the labels that make the product fast later.
8. **Label budget.** About 291,000 labelled requests and about 13,100 annotator hours before all strata graduate (11,700 planned for authoring and adjudication, plus about 1,420 for a full third pass on the accepted, judged-correct items of every sealed test split, about 72,900 passes; 12-evaluation-and-operations). The four high-volume strata graduate after about 14–16 weeks.
9. **Joint confidence of the certificate** (ID-3). The default pass rule holds jointly with confidence at least 1 − δ_k − 5%, about 92% at the first use of a sealed split. A joint 95% (Clopper–Pearson at 2.5%, η_U at 97.5%) needs about 7,880 accepted items per stratum for zero errors and about 9,850 for one error, against about 9,000 planned. Is 92% acceptable, or should the splits grow by about 10%?

## 11. Integration decisions (v2)

The v2 sections were written in parallel. Where they disagreed, the integrator decided as follows. Sections cite these decisions as ID-n. Decisions that need a product-owner confirmation are also listed in §10.

| Id | Decision | Governs |
|---|---|---|
| ID-1 | **Late Route J results.** Under the measured regime the restatement shown at ≤ 0.47 s is a pending state (chips and "wird geprüft", no apply button). D_J = t_submit + 1.0 s is the deadline by which the result is rendered; the Jev answer is admissible until t_submit + 0.87 s. The result replaces the restatement automatically when the Jev veto passes in time. A veto, or no admissible answer, turns it into a PROPOSE rendered by D_J. The tenant option `hold_restatement` keeps tap-to-apply. Supersedes the `late_commit` option and the first bullet of §9.5 in its earlier form. | 02, 03, 07, 10 §12.3, 11 §3.4 |
| ID-2 | PROPOSE counts against the 10% clarification budget. | 10 §12.3 |
| ID-3 | **Certificate rule.** U = CP_upper(k, n; δ) + η_U ≤ ε = 0.1% per stratum. η_U comes from a full third pass over the accepted, judged-correct items of the sealed test split (about 72,900 passes, about 1,420 h); gold errors found there are corrected before the test. The change budget is ε − U. ε_int = 0.07% is the planning target for sample sizes. The Clopper–Pearson term holds at 1 − δ_k and η_U at 95%, so U holds jointly with confidence at least 1 − δ_k − 5%, about 92% at a first use; a joint 95% would need about 7,880 (zero errors) or 9,850 (one error) accepted items per stratum, a product-owner option (§10). At about 9,000 accepted items and a first use, 0 errors give U ≈ 0.072% and 1 error ≈ 0.093%. | 00 §6.5, 01 §5.2, 10 §6, 12 §2.2, §3.3 |
| ID-4 | **Typed homophones.** `typed_homophone` ∈ {`ask_writes` (default: every write target asks, R1 included; reads take the exact match with a "klingt ähnlich" chip), `ask_r2plus` (R1 writes behave like reads), `always_ask`}. Exact-decides variants for writes are removed. | 00 CH4, 03, 06, 08, 10, A, 12 |
| ID-5 | **Label hours.** 11,700 planned for authoring and adjudication (11,100–11,700 computed, depending on the pass count), plus about 1,420 for the third pass: about 13,100 h. | 04, 10, 12, 01 |
| ID-6 | **δ spending, revised.** δ_k = 5%·6/(π²k²), so the first use runs at δ₁ = 3.04%. A sealed test split is used at most three times, then refreshed (about 740 h per stratum); a fourth use would need about 9,400 accepted items. | 10 §6.3, §11.3, 12 §7.3 |
| ID-7 | The weighted e-process needs an independent statistical review before it is relied on. | 10 §10.1 |
| ID-8 | **C7 deadlines.** 11 is canonical: Haiku plan complete by t_submit + 3.28 s, rendered by 3.49 s; while S10 is proposal-only, the Jev paraphrase check is optional with deadline min(check start + 0.4 s, t_submit + 3.28 s); once S10 is certified for EXEC, the deadline is t_submit + 3.28 s and a missing answer is a veto. Plans are typically ≤ 120 tokens, max_tokens 250. | 09, 11 |
| ID-9 | **Full-noun-phrase follow-ups.** The chip "Filter X übernehmen (n)" makes the response a JOIN with a primary reading. | 03, 05, 07, A |
| ID-10 | **UNKNOWN preconditions.** A write may proceed on UNKNOWN preconditions only after an explicit, itemised acknowledgement in the preview; FAIL blocks; a tenant may set `block`. | 00 CH14, 08, 09, A |
| ID-11 | The evaluation assets of 12 are named EA1–EA13, so that A1–A16 stay the assumptions of 01. | 12 |
| ID-12 | The non-content list of CH10 is position-dependent. | 00 §6.6, 05 |
| ID-13 | The understanding stages are named UP0–UP6, so that U1–U6 stay the interface requirements of 00 §6.6. | 05 |

Further integration rulings, without their own id: the C6 Route J deadline is 700 ms; Bind-H takes 1.6–2.5 s under the measured regime; form certification needs about 43,000 field instances at ε_int; a unique correction of a non-entity token does not block EXEC and is displayed; `partial_id` reads default to a one-option PROPOSE (C-REF-PARTIAL-ID); at most two clarification rounds per part; undo of a write is a preview of the inverse; without durable logging every stratum is in M0; picks made before submit are reported as D5-pre; JOIN responses beyond the genuinely ambiguous share are tracked as their own rate (≤ 5%); S4 is certified per binding rule, and request-level form correctness is a monitored slice; a TENANT convention whose alternatives include a safe one may ship with that safe default, and only the week definition needs an explicit on-boarding choice.
