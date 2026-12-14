# 12 — Evaluation and operations

This section says how the claims of the blueprint are measured, how the system is brought into service, and how it is kept inside its bounds afterwards.

The blueprint proves a method. It cannot prove the numbers. Proof obligation PO-R (risk ≤ ε per stratum) and PO-C (clarification and fallback budgets) in `00-challenges.md` §4 are discharged only by measurement. This section therefore has one job: to make every unmeasured number in the other sections a named measurement with a sample size, a decision and an owner.

Labels used throughout: **[F: source]** is a fact from a named file. **[E]** is an estimate. **[C]** is a figure computed in this section from stated inputs; the computation can be repeated by the reader.

---

## 1. Principles

1. **A certificate is a statement about labelled, held-out, real requests.** Synthetic items, adversarial items and the existing G1–G5 corpus train and stress the system. They never enter a certificate.
2. **Labels are independent of the system.** Each labelled item stores the full request (utterance u, screen state s, history h, a reference to a snapshot of D, the catalogue version, and the clock τ) and gold in the plan language L. Any later system version can be replayed against it (`10-decision-and-certification.md`).
3. **Three kinds of verification are kept apart.** Strata S1–S9 and binding rules B1–B10 get a *statistical certificate*: U = CP_upper(k, n; δ) + η_U ≤ ε = 0.1% among shown results, on a sealed test split (§2.2, §3.3). Value parsers, grammars, the feasibility kernel F and the realiser RL get *zero-defect verification* by exhaustive tests, a casebook and golden files; a defect there is a specification bug, not a rate. Everything in production is *monitored*, to detect that a certificate no longer describes the traffic.
4. **Measure the design-deciding numbers first.** The blueprint's main claim is conditional on the tractable share q (`04-alternatives.md` §8.2). If q is too low, more labelling does not help. The measurement plan in §5 is ordered accordingly.

---

## 2. The evaluation assets

### 2.1 Overview

| # | Asset | Size | Source | Used for | Enters a certificate? |
|---|---|---|---|---|---|
| EA1 | Labelled request corpus, 9 strata × (test 12,000 + calibration 12,000 + train 6,000) | 270,000 | M0 pilot traffic | certification, thresholds, training of LV and LP | test split only |
| EA2 | Adversarial and error-enriched corpus (G1–G5 style, expanded) | 15,000 | authored | regression, stress, diagnostic slices | no |
| EA3 | Out-of-scope and near-miss sets | 6,000 | real chatter, authored near-misses | OOS head of LV, scope gates, known-unsupported catalogue | no |
| EA4 | Mutation suite | ≥ 100,000 mutants | generated from EA1 gold | detector co-miss rates, nightly detector-collapse alarm | no |
| EA5 | Labelled form-field instances over B1–B10 | about 43,000 fired instances (see §2.6) | forms and pastes from EA1 S4 and S9, plus real mails | certification of S4 per binding rule | held-out part only |
| EA6 | Must-stay-empty items | ≥ 3,000 | authored and harvested | "nothing invented" in forms | zero-fill gate |
| EA7 | Legal casebook for the kernel F | ≥ 2,000 scenarios | authored by legal reviewers | kernel release gate | zero-defect gate |
| EA8 | Golden files for RL | every template × atom shape × grammatical context | generated, reviewed | realiser release gate | zero-defect gate |
| EA9 | Property tests for parsers and grammars | exhaustive over stated domains | generated | LA and GR release gate | zero-defect gate |
| EA10 | Voice sets | 2,000,000 synthetic utterances; 50 h real speech [E] | TTS → production ASR; recorded dispatchers | voice lattice, S8, S9 | only real pilot voice traffic |
| EA11 | Shadow-mode logs | about 300,000 requests with silver labels [E] | passive input box | distribution checks, training, synthetic-data validity | no |
| EA12 | Canary set | 500 fixed items per pinned model | drawn from EA1 calibration | model drift alarm | no |
| EA13 | Existing G1–G5 corpus | 583 items [F: corpus files] | authored | development and regression only | never (§4) |

### 2.2 EA1: the labelled request corpus and its size

**What it is.** Real requests from the M0 pilot (§6), each with blind gold (§3). Items are assigned to a stratum S1–S9 by the gold, not by the system's own classification. S10 (long-tail plans) is proposal-only at launch and has no certificate, so it has no split; its requests are logged and labelled at a lower rate for later use.

**Splits.** Three splits per stratum: train, calibration and sealed test, divided by session and by week. No session spans two splits. Engineers cannot read the sealed test split. The certification harness returns only the counts n and k, and the wrong items after the run is declared final.

**Sizing arithmetic, checked.** ε_int = 0.07% is the planning target for sample sizes. It is not the pass rule; the pass rule is U = CP_upper(k, n; δ) + η_U ≤ ε, given below (`00-challenges.md` §6.5). The number of accepted items needed for a Clopper–Pearson upper bound ≤ ε at 95% confidence is:

| Errors observed k | n needed at ε_int = 0.07% [C] | n needed at ε = 0.1% [C] |
|---|---|---|
| 0 | 4,279 | 2,995 |
| 1 | 6,776 | 4,742 |
| 2 | 8,992 | 6,294 |
| 3 | 11,075 | 7,752 |

These were recomputed here from the exact binomial tail, P(Bin(n, ε) ≤ k) ≤ 0.05. `00-challenges.md` §1.6 and `04-alternatives.md` §4 quote rounded figures (3,000, 4,744, 6,300).

The plan is 9,000 accepted items per stratum in the test split. That is the size for two wrong items at ε_int. Under the pass rule with η_U it tolerates one wrong item (see "The third pass and the pass rule" below). Coverage (the share of labelled requests the frozen policy would show without asking) is estimated at 75% [E]. Hence 9,000 / 0.75 = 12,000 labelled requests per stratum per split.

| Part | Items | Authoring passes [C] |
|---|---|---|
| Test: 9 × 12,000, two blind authors, 10% third pass (pooled, diagnostic) | 108,000 | 216,000 + 10,800 = 226,800 |
| Calibration: 9 × 12,000, one blind author, 20% second author | 108,000 | 129,600 |
| Train: 9 × 6,000, one author | 54,000 | 54,000 |
| Adversarial (EA2), two authors | 15,000 | 30,000 |
| Out-of-scope and near-miss (EA3), two authors | 6,000 | 12,000 |
| **Total** | **291,000** | **452,400** |

The item total, 291,000, is confirmed. The pass total computed here is 452,400. The planning figure is 480,000 passes, which is 6% higher; the difference is kept as a margin for re-labelling after convention-book changes [E].

Hours: 480,000 passes × 70 s [E] = 9,333 h. Adjudication of about 12% of the 291,000 items [E] at 4 minutes [E] = 34,920 × 4 min = 2,328 h. Total 11,661 h, rounded to **about 11,700 planned annotator hours** [C from E inputs]. With the computed 452,400 passes the same arithmetic gives 8,797 h + 2,328 h = about 11,100 h [C]. So the figure is 11,100–11,700 h computed, depending on the pass count, and 11,700 h planned. The targeted third pass below adds about 1,420 h, which gives **about 13,100 h in total** [C from E inputs]. At 30 productive labelling hours per annotator per week [E], the 11,700 h are 65 annotators for 6 weeks; the third pass is done by a separate team (§8).

**To replace the estimates,** measure the 75% coverage, the 70 s per pass and the 12% adjudication share. All three are known after two weeks of labelling. At 60% coverage each split needs 15,000 items and the total grows by about 54,000.

**The third pass and the pass rule.** The certificate rule is U = CP_upper(k, n; δ) + η_U ≤ ε, with ε = 0.1%. η_U bounds the rate at which both annotators and the system share the same error (§3.3). A 10% third pass gives 1,200 items per stratum. With zero shared errors found, their 95% upper bound is 0.25% [C], which is larger than ε. Pooling the 10% pass over strata gives 10,800 items and 0.028% [C] with zero found, but this assumes that shared annotator error does not depend on the stratum, which is doubtful for voice.

The default for every stratum is therefore the **targeted full third pass**. Only items that the frozen policy accepts and judges correct can hide a shared error. The third pass covers all such items of each sealed test split, about 9,000 per stratum. With zero shared errors found, η_U ≤ 0.033% per stratum [C]. Gold errors that the third pass finds are corrected before the Clopper–Pearson test. For all nine strata this adds 72,900 passes beyond the 10% already counted, about 1,420 h at 70 s [C from E]. The pooled 10% pass is kept only as a diagnostic: it is available earlier and warns if shared error is far above expectation. The calibration split gets a 10% third-pass sample, for the same diagnostic purpose.

What the rule allows at n = 9,000 accepted items with η_U = 0.033%, at the first use of a sealed split. The spending schedule of §7.3 runs the first test at δ₁ = 3.04% [C]:

| Wrong items k | CP_upper at δ₁ = 3.04% | U | Result |
|---|---|---|---|
| 0 | 0.039% | ≈ 0.072% | pass; change budget ≈ 0.028% |
| 1 | 0.059% | ≈ 0.093% | pass; change budget ≈ 0.007% |
| 2 | 0.077% | ≈ 0.111% | **fail** |

For a split that is used only once, at δ = 5%, the figures would be U ≈ 0.066% with zero errors and ≈ 0.086% with one error. The plan re-uses splits, so the table above applies. Because the Clopper–Pearson term holds at 1 − δ_k and η_U at 95%, U holds jointly with confidence at least 1 − δ_k − 5%, about 92% at a first use, not 95% (`10-decision-and-certification.md` §6.3). If the product owner wants a joint 95%, the split must hold about 7,880 accepted items for zero errors and about 9,850 for one error (CP at 2.5%, η_U at 97.5%) [C].

The **change budget** of a stratum is ε − U. It is variable: it is whatever the certificate leaves. It replaces the earlier fixed split into ε_int = 0.07% and a 0.03% change budget. At the second and third use of a split the bounds are higher (§7.3).

### 2.3 EA2: the adversarial corpus

About 15,000 items in the style of G1–G5, written by people who know the system's rules and try to break them. Each item carries a tag group, the attack, the wrong answer the attack aims at, and gold authored against the convention book (Appendix A). The groups are: linguistic traps (negation, scope, coordination, ellipsis, question versus command); grounding traps (homophones, look-alike plates and IDs, the 17 Neustadts, "Frei" as a surname, G5-038); temporal traps (requests at 00:40 or on Sunday at 21:00, KW 53, "nächsten ⟨Wochentag⟩"); dialogue traps (carry-over, corrections, undo chains); form and write traps (must-stay-empty temptations, commands embedded in pasted mail, G5-058); and open-question traps (false premises, stale data, legal edge cases).

**Use.** Every release replays EA2. EA2 also defines the diagnostic slices: each tag group gets a Clopper–Pearson bound at whatever n it reaches, with an alarm when the upper bound exceeds 0.5%. Slices are not certified strata; a class × tag certificate at 0.1% would need over 400,000 accepted labels and is withdrawn (`04-alternatives.md` §9.4).

**How it fails.** Authors converge on the traps they already know. Detector: every production incident and every adjudicated "system wrong" item must be reproducible by an EA2 item; if not, an item and, where needed, a tag are added.

### 2.4 EA3: out-of-scope and near-miss sets

6,000 items in three parts: true out-of-scope requests from real chat ("wie wird das Wetter?"); **near-misses**, which use TMS vocabulary but ask for something the product does not support (e.g. a direction concept, G5-008); and **in-scope look-alikes**, which sound off-topic but are supported ("Essen" as a destination, G2-057). The third part exists so that the OOS head of LV is not rewarded for refusing. Measured: REFUSE precision, since a wrong "nicht möglich" for a supported request is a judged error (`00-challenges.md` §1.4), and OOS recall. Low recall costs clarifications, not wrong answers, because an out-of-scope request must still pass coverage to execute.

### 2.5 EA4: the mutation suite

**What it does.** Joint misses of two detectors at the 10⁻³ level are too rare to estimate on natural traffic. The suite manufactures them. For each labelled item, a mutation operator changes the gold plan; code confirms the mutant is outside the acceptable set; the pair (utterance, mutant) is shown to each detector. The operators are: swap an entity for a confusable, drop a constraint, add an unsupported constraint, flip a negation, swap roles, shift a date or its field, change the context mode (NEW or MERGE), change the class (view or write), and change a quantifier or connective.

**Outputs.** Per operator: each detector's miss rate, the pairwise co-miss rate, the phi coefficient ρ and its upper bound. A detector pair counts as two witnesses for an operator only if the upper bound of ρ is ≤ 0.3. The nightly co-miss rate is the detector-collapse alarm (§7.1).

**Limits.** Mutants are not the natural error distribution. The suite bounds detector behaviour per failure mode; it does not estimate R. It costs no labels and about 100,000 local inferences per night.

### 2.6 EA5 and EA6: form-field instances and must-stay-empty items

A form with ten fields at 0.1% per preview would need 0.01% per field, which no corpus certifies. S4 is therefore certified per binding rule B1–B10 (`08-forms-writes-workflows.md`). The unit is a **fired instance**: one application of one rule to one span and one field. Gold is the field, the parsed value and the state (filled, pending, tray).

- **Size.** Sample sizes are planned at ε_int = 0.07%: a Bind-R rule needs 4,279 fired instances with zero errors [C]. Ten rules give 42,790, about 43,000 instances. (At ε = 0.1% the figure would be 2,995 per rule, about 30,000.) If typed, voice and paste instances are certified separately, the total is up to three times that. A form request fires three to five rules [E], so the S4 splits of EA1 yield the instances for the frequent rules (B1, B2, B4) as a by-product. Rare rules (B8 old-value match, B9 copy) need targeted collection from real mails and chats.
- **Tiers.** A rule that misses ε alone is certified as Bind-J on the conjunction "rule fired ∧ Jev confirmed". Bind-H results are shown as "Vorschlag" and are not certified at launch.
- Typed, voice and paste instances are counted separately.

**Must-stay-empty (EA6).** At least 3,000 items in which a tempting value must *not* be filled. Gold is "empty" or "pending". The gate is 0 fills. The items are stratified by temptation: year-only expiry ("bis 2031", G5-043 corrected: no prefilled day), missing unit ("3,5", G4-035), unstated date field ("übermorgen", G4-019 corrected: both date fields empty), customer default, copy-down from a similar record, and values in a quoted mail or signature. Zero fills in 3,000 items bound the fill rate at 0.1% overall [C]. Per temptation type, about 430 items give only 0.7% [C], so per-type results are diagnostic.

### 2.7 EA7: the legal casebook

The kernel F decides driving-time, rest-time, licence, ADR, cabotage and driving-ban feasibility with three-valued verdicts (`09-open-questions.md`). It is not a stratum. Its release gate is a casebook of at least 2,000 scenarios, each with the legal source, the facts, and the expected verdict: PASS with a witness schedule, FAIL with a certificate from F1–F8, or UNKNOWN.

The scenario families are: daily, weekly and two-week driving time (G3-007); breaks, split rest, reduced rest chains and compensation; calendar edges such as DST nights, week and year boundaries and multi-day positioning (G3-018 corrected: the empty leg and the tours fall on different days); ferry and multi-manning; licences, Code 95, ADR classes and month-precision expiry dates; Sunday and holiday driving bans (G3-010); cabotage and posting (G3-013); and stale or missing data, which must give UNKNOWN (G3-008).

Target: 0 wrong PASS and 0 wrong FAIL. The UNKNOWN rate is reported, not gated. Each scenario is authored by one legal reviewer and checked by a second, and both kernel implementations (search and independent verifier) must agree with it. The casebook cannot prove the rule model complete. It shows that no known case fails. The production detector for the remainder is the search–verifier disagreement alarm (§7.1).

### 2.8 EA8 and EA9: golden files and property tests

**Golden files.** Every realiser template is rendered for every atom shape it accepts (singular, plural, zero, unknown, conditional) in every grammatical context. The outputs are reviewed once by a native-speaking linguist and frozen. A release must reproduce them byte for byte or carry a reviewed diff.

**Property tests.** For each value parser and grammar the tests are exhaustive over a stated domain, not sampled:

| Parser | Domain tested exhaustively |
|---|---|
| Dates and relative times | every date form × every τ in a two-year window, including KW 53, year rollover and both DST nights |
| Numbers and units | every number format (1.200, 1,2, "zwölfhundert") × every unit of the unit lexicon |
| Plates and record identifiers | the plate grammar × the official area codes; every identifier × every single-character edit, which must never map silently to another valid ID |
| Spoken digits | every grouping of every 4- to 6-digit number ("vierundsiebzig zwanzig" is 7420, not 4720: the error in G1-043) |
| Grammar | parse(render(p)) = nf(p) for every plan up to a bounded depth |

Properties: round trip, and three-valued output (complete, partial, none; never a guess). Target: 0 failures.

### 2.9 EA10 and EA11: voice sets and shadow logs

**Voice.** Two sources. (a) Synthetic: labelled utterances from EA1 and EA2 are spoken by several TTS voices with added noise and sent through the *production* ASR; the n-best lists are kept. About 2,000,000 utterances [E]. (b) Real: about 50 hours [E] of recorded dispatcher speech from the pilot tenants, transcribed twice. Synthetic voice trains and stresses the lattice. Only real pilot voice traffic, labelled as in §3, enters the S8 and S9 certificates.

**Shadow-mode logs.** Before the pilot, the input box is live but passive at pilot tenants: the dispatcher may type a request, nothing is executed, and the view or form the dispatcher then builds by clicking in the next 30 s is recorded as a **silver label**. About 300,000 requests [E]. Silver labels are noisy. They are used to measure q early (§5, row 1), to test whether the synthetic training distribution covers real phrasing, and as a weak training signal. They never enter calibration or test.

---

## 3. Gold authoring

### 3.1 Blind, in the plan language, with a plan builder

**What it does.** An annotator sees the request exactly as the system received it: utterance, screen state, history, and a read-only browser over the snapshot of D. The annotator does not see the system's output, its chips, or the other annotator's work. The annotator builds gold in a **plan builder**: a structured editor that produces a plan in L by selection (entity, field, operator, value picker, date picker) and emits its normal form nf.

The builder also records:
- the **acceptable set**: other plans the annotator considers correct, or MUST_CLARIFY with the readings that must be offered, or OUT_OF_SCOPE;
- for each SOFT convention the item touches, which alternative the annotator applied (the builder asks, from the convention book);
- for open questions, the required facts, exclusions and caveats.

**Why blind and why in L.** Annotators who judge the system's output anchor on it and accept plausible errors; `00-challenges.md` §1.4 assumes the same of users. Authoring in L makes the comparison automatic and exact, and it removes free-text gold, which is where the existing corpus went wrong (§4).

**How it fails.** The builder can make some plans easier to build than others, which biases gold towards them. Detector: per-construction comparison of builder gold against the dispatcher validation sample (§3.4).

### 3.2 Two annotators and four adjudication outcomes

For the test split, two annotators author independently. The judge then compares three things: gold A, gold B, and (after the split is frozen and the policy is run) the system's response. An adjudicator sees every item where A ≠ B, and every item where the system's shown result is outside the agreed gold. The adjudicator decides one of four outcomes:

| Outcome | Meaning | Consequence |
|---|---|---|
| System wrong | gold stands | counts as k in the certificate; a regression item is added to EA2 |
| Gold wrong | an annotator erred | gold corrected; the annotator's error is logged for training |
| Both acceptable | two readings are both correct under the book | acceptable set grows; if the book is silent, a convention-book change request is filed |
| Must clarify | the request is ambiguous and a shown result is wrong | gold becomes MUST_CLARIFY; if the system showed a result, it counts as k |

Adjudication is not blind, so it can side with the system. Two controls: adjudicators are separate from the engineers, and every "gold wrong" and "both acceptable" decision in the test split is reviewed by a second adjudicator.

For the calibration split, one annotator authors, a second authors 20%, and every system mismatch is adjudicated. For the train split, one annotator authors.

### 3.3 The third pass and η_U

Double annotation removes independent annotator errors. It does not remove a mistake that both annotators and the system share. A third annotator, from a separately trained team, authors blind. The rate at which the third gold contradicts an agreed, system-matching gold and is upheld in adjudication estimates the shared error. Its upper 95% bound is η_U.

**Default: targeted full third pass, for every stratum.** The third pass covers every item of the sealed test split that the frozen policy accepts and that the judge counts as correct: about 9,000 items per stratum, 81,000 in all. Of these, the 10% pass of §2.2 already covers a share, so the addition is 72,900 passes, about 1,420 h [C from E]. The order of work is fixed:

1. Run the frozen policy on the sealed test split; adjudicate (§3.2).
2. Third pass on all accepted, judged-correct items. Each upheld contradiction is a gold error: the gold is corrected, and the item is re-judged. If the system's result is wrong against the corrected gold, the item counts in k.
3. η_U is the 95% upper bound on the remaining shared-error rate. With zero upheld contradictions in 9,000 items it is 0.033% [C]. This reading treats the third annotator as independent of the first two; §3.4 and §9 say why that is an assumption.
4. Certificate: U = CP_upper(k, n; δ) + η_U ≤ ε. The change budget of the stratum is ε − U.

The pooled 10% third pass (10,800 items, 0.028% with zero found [C]) is a diagnostic only. It does not enter any certificate.

### 3.4 Validation against real dispatchers of the tenant

Annotators who share one convention book share its errors, and a third annotator trained on the same book shares them too. The only outside check is the user. A sample of 1,500 test items [E], stratified by stratum and enriched for convention-dependent items, is shown to 10–15 working dispatchers of the pilot tenants. Each sees the request and context and is asked, in their own UI terms and without L, what they would expect to see. A linguist maps the answers to plans.

- Disagreement with gold on a FIXED convention is a defect of the convention book, not of the item. The entry is reopened.
- Disagreement among dispatchers on the same item is evidence that the entry should be SOFT, TENANT or ALWAYS-CLARIFY.
- 1,500 items with zero disagreements bound the disagreement rate at 0.2% [C], which does not reach ε. The dispatcher sample detects systematic convention errors; it does not tighten the certificate.

### 3.5 The κ gate

Before any item is labelled for a certificate, annotators must reach Cohen's κ ≥ 0.9 on a set of at least 500 convention-dependent items [E] drawn from shadow logs: items that touch a date-field binding, a vague predicate, a carry-over decision, a bare place, or a homonym. κ is computed on the normal form of the preferred plan and separately on the MUST_CLARIFY mark. Below 0.9 the cause is found item by item; it is either training or a gap in the book. The gate is repeated after every convention-book release and for every new annotator.

κ ≥ 0.9 is necessary, not sufficient. Label noise must be well below ε, and κ on 500 items cannot show that. Adjudication and the third pass carry that burden.

---

## 4. What the existing G1–G5 corpus showed

The five corpus files hold 583 items (119, 150, 110, 94 and 110) [F: corpus/G1…G5]. Each file was audited by recomputing every gold answer against the tenant fixture [F: corpus/audit-G1.md … audit-G5.md].

| Verdict | G1 | G2 | G3 | G4 | G5 | Total |
|---|---|---|---|---|---|---|
| Wrong | 4 | 2 | 1 | 0 | 2 | **9** |
| Inconsistent (gold contradicts itself, its premise or the file's stated convention) | 6 | 9 | 7 | 5 | 1 | 28 |
| Underspecified (gold not derivable from the fixture) | 9 | 10 | 6 | 8 | 25 | 58 |
| Questionable clarification mark | 5 | 3 | 1 | 1 | 5 | 15 |
| **Flagged** | 24 | 24 | 15 | 14 | 33 | **110** |

110 of 583 items are flagged, which is 18.9%. Nine are plainly wrong, which is 1.5%, fifteen times ε.

**The nine wrong items** show what kind of error careful authors make:

| Item | Error in the gold | Kind |
|---|---|---|
| G1-041 | "zurück" returns to a tour detail the user never opened | dialogue state |
| G1-043 | "vierundsiebzig zwanzig" is 7420, not 4720 | spoken number |
| G1-077 | undo of sick → available must restore *sick* | undo direction |
| G1-095 | result set misses D-113 | set computation |
| G2-070 | branch reading returns two tours, not "the same rows" | set computation |
| G2-079 | perfect tense "geladen haben" means in progress only | tense |
| G3-018 | 10.9 h computed by adding legs that fall on different days | legal arithmetic |
| G5-030 | no date filter on screen, so 27 more Leipzig tours belong to the set | context |
| G5-031 | D-116 is free on the days asked; vacation starts later | date arithmetic |

Six of the nine are computations over sets, dates, numbers and state, which code does reliably and people do not. Hence gold is authored in L, its denotation is computed by code, and expected rows are never typed by hand.

**The 58 underspecified items** mostly assert completeness from an excerpt: "no driver named Schulz exists" from 15 of 640 drivers (G3-043), "empty result" without the flags that would make it empty (G5-029). The lesson for EA1 and EA2 is that gold must be computed against a full snapshot of D, never against a prose description of it.

**The convention conflicts.** A separate analysis extracted 103 conventions that the gold presupposes and found 13 conflicts between items [F: analysis/conventions.md]. Three are clock- or fixture-dependent. Examples:

| # | Conflict | Items |
|---|---|---|
| 1 | "nächsten ⟨Wochentag⟩" said on a Monday: resolved silently in one item, asked in the other | G2-093 vs G2-094 |
| 2 | "offene Sendungen": status created and no tour, or must ask | G1-005 vs G4-072 |
| 5 | Stale tachograph: proposed with a warning, or ineligible | G1-119 vs G3-008 |
| 7 | "morgen" at 10:15 is silent; at 00:40 it needs confirmation | G1-001 vs G5-081 |
| 8 | Bare place: origin only, or origin OR destination | G5-028 vs the G2 header rule |
| 13 | Exact typed "Schmidt" with homophones in D: ask, or exact decides | G1-036, G1-065 vs G2-120, G3-009 |

The analysis also lists conventions the corpus leaves open, for example "zwischen den Jahren", "bald" and diacritic folding of "Stefan".

**Why the convention book must be settled first.** The corpus authors worked from one brief and one fixture, and still contradicted each other on 13 conventions and produced inconsistent gold on 28 items. An annotator pool without a settled book would do the same at a rate two orders of magnitude above ε. A certificate computed on such labels measures agreement with noise. For each of the 13 conflicts, Appendix A (`A-convention-book.md`) must hold exactly one entry of kind FIXED, SOFT, TENANT or ALWAYS-CLARIFY, and the plan builder must enforce it. This is why weeks 0–4 of the rollout contain no labelling for certification.

**Status of the 583 items.** They are a development and regression set, with the corrected gold from the audits. They are never certification data, for four reasons: they are authored, not drawn from traffic; their tag mix is chosen to be hard, not representative; the system's designers have read them, so any tuning against them is adaptive; and 110 of them were unreliable as first written. After correction they are merged into EA2.

---

## 5. The measurement plan

One table. Rows are ordered by how much of the design depends on them. Part I holds the measurements that decide whether the design works at all; they are taken first, most of them before any labelling for certification. Owner roles: **EVAL** evaluation lead and statisticians; **LING** computational linguists; **ML** machine-learning engineers; **PLAT** platform and latency engineers; **DATA** data engineers; **LEGAL** legal reviewers; **UXR** user research; **PO** product owner.

Latency rows give a result in one of the two regimes of `11-latency.md`. The **assumed** regime is Jev 0.15 s and Haiku 1.4–3.0 s. The **measured** regime is Jev p50 0.26–0.65 s and p95 0.40–0.74 s, with p50 0.65 s and p95 0.72 s from a German host, and Haiku 5.5 median time to first token about 1.0–1.8 s with p95 unknown [F: brief, REQUIREMENTS; reports/AI dispatch workspace prior art.md]. Rows 3, 4 and 7 decide which regime production is in.

### Part I: measurements that decide the design

| # | Measurement | Method | Sample size | Decision it drives | Owner |
|---|---|---|---|---|---|
| 1 | **Tractable coverage q**: share of in-scope requests for which GR yields a tractable reading; with it, the gold-in-readings rate and the false-uniqueness rate (unique reading, but wrong) | run GR and CE on shadow logs and early pilot traffic; single-annotator gold | 5,000 requests first; repeated weekly | The budgets close only if q ≥ about 0.75 (`04-alternatives.md` §8.2). Below 0.6 at the end of the pilot's first month, grammar staffing doubles and LP becomes the primary candidate source for the residue. A false-uniqueness rate above ε means the tractable path needs LV agreement everywhere | LING |
| 2 | **Route L share and Route J share per stratum**, at the certified operating point | replay of the frozen policy on the calibration split | 12,000 per stratum | Whether the 10% clarification and 5% fallback budgets are reachable; which strata graduate to M1; whether Route J is worth operating | EVAL |
| 3 | **Jev latency from the production region**: p50, p95, p99, warm HTTP/2 connection, bundle sizes of 8, 20 and 40 options | synthetic probes from the production hosts over two weeks, all hours | ≥ 100,000 calls | Which regime applies. Sets the Jev deadline and the circuit-breaker thresholds. Under the assumed regime, Route J results fit in 0.5 s; under the measured regime, they arrive at about 0.6–0.9 s after a pending restatement, if the Jev veto passes in time for D_J = t_submit + 1.0 s (Jev answer by + 0.87 s) (`04-alternatives.md` §9.4, §9.5). Decides whether to request a regional endpoint (PO decision 4) | PLAT |
| 4 | **Haiku 5.5 latency from Germany**: time to first token and total time at p50, p95, p99; thinking disabled, effort low, cached prefix, DSL schema compiled; and whether two hedged calls are independent | probes with the real LT prompt | ≥ 20,000 calls | The C7 deadline and the fallback share caused by timeouts. No p95 is published, so the C7 claim at p95 is unproven until this row is filled | PLAT |
| 5 | **LV latency and accuracy**: p50 and p99 for the pair score on 8 pairs at sequence length 64 on the target CPU (int8) and GPU; per-head accuracy in German (content tags, class, OOS, sketch) | benchmark; EA1 train and calibration | 10,000 timed batches; 12,000 items per stratum | Whether LV fits the parallel stage of Route L; model size; which heads may block EXEC | ML |
| 6 | **LP latency and exact-match accuracy**, as a function of training-set size | benchmark; held-out human gold | as row 5 | Whether LP is a usable candidate generator at about 0.3 s; how much human training data to buy | ML |
| 7 | **Pause-to-Enter lead** for typing, and end-of-speech to final ASR result for voice | client instrumentation in shadow mode and pilot | 50,000 requests | How much of the live analysis and of a speculative Jev call finishes before submit; under the measured regime this decides the share of Route J requests that still meet 0.5 s | PLAT |
| 8 | **Typed-homophone confusion rate**: how often a typed, exactly matching surname is not the intended person when phonetic neighbours exist ("Meier" for Maier) | M0 picks, chip removals and corrections on such requests | ≥ 2,995 such requests with zero confusions for a bound of 0.1% [C]; fewer give a looser bound | Whether a tenant may be offered `ask_r2plus` instead of the default `ask_writes` for the setting `typed_homophone` (values: `ask_writes`, `ask_r2plus`, `always_ask`). No value lets the exact match decide a write of R2 or above, so this row no longer decides such a value. Also: settles conflict 13; whether reads keep the "klingt ähnlich" chip | EVAL |
| 9 | **Annotator agreement κ** on convention-dependent items | κ gate of §3.5 | ≥ 500 items per round | Whether the convention book is ready; no certification labelling below 0.9 | EVAL |
| 10 | **Shared-error bound η_U** and test-split label noise | targeted full third blind pass (§3.3); pooled 10% pass as a diagnostic | about 9,000 accepted, judged-correct items per stratum; 10,800 pooled for the diagnostic | Whether 0.1% is certifiable at all; otherwise the claim becomes 0.2–0.3% | EVAL |
| 11 | **Detector co-miss ρ per mutation operator**, LV against Jev, in German | mutation suite | ≥ 5,000 mutants per operator | Which ambiguity kinds may enter the Jev whitelist; whether Jev adds anything over LV; whether LV counts as a second witness | ML |
| 12 | **Jev in German**: accuracy, calibration, flip rate under rewording, behaviour on negation pairs, presupposition recall, veto rate v and its stability across versions | offline runs on the calibration split and contrast sets | 12,000 per stratum; 3,000 contrast pairs | Whether Route J is enabled, and for which question shapes; the veto bound R_J ≤ R_L′ / (1 − v) | ML |
| 13 | **Share of accepted errors that are convention gaps** | adjudication of every accepted error | all accepted errors | Whether to invest in the book or in data; size of the ALWAYS-CLARIFY list | LING |
| 14 | **Minority-reading rate per SOFT convention** | M0 pick statistics per convention entry | until the Clopper–Pearson upper bound of the minority is ≤ ε, or the entry stays SOFT | Which entries may become FIXED (`04-alternatives.md` M-5) | EVAL |

### Part II: per-component measurements

| # | Measurement | Method | Sample size | Decision it drives | Owner |
|---|---|---|---|---|---|
| 15 | Risk–coverage curve and certified operating point per stratum | Learn-then-Test on calibration; one sealed Clopper–Pearson test | 12,000 + 12,000 per stratum | Mode per stratum (M0, M1, M2) | EVAL |
| 16 | Clarification rate per cause (name, place, date field, role, coordination, carry-over) | pilot logs | all pilot traffic | Which conventions become tenant settings; where inline pickers pay most | UXR |
| 17 | Clarification option recall (gold among the options), target 99.5% | conformal risk control on calibration; "etwas anderes" share in production | 12,000 per stratum | Option threshold; beam width | EVAL |
| 18 | False carry-over rate under NEW and under MERGE for full-noun-phrase follow-ups; precision of resolving a unique partial or first-name match on reads | M0 chip use ("Filter X übernehmen") and picks | 3,000 requests each | Default of the convention entry C-FOLLOW-NP; whether a partial match may resolve in S1 | UXR |
| 19 | Precision per binding rule B1–B10, for typed, voice and paste | held-out fired instances (EA5) | 4,279 per rule and input kind (planned at ε_int; 2,995 is the minimum at ε with zero errors and η_U = 0) | Bind-R, Bind-J or Bind-H per rule | EVAL |
| 20 | Must-stay-empty fills | EA6 | ≥ 3,000 | Release gate, 0 fills | EVAL |
| 21 | Jev "stated?" calibration on German sentences; Haiku span-to-field accuracy; zone boundary accuracy in pasted mail by mail client | EA5 and labelled real mails; thresholds fitted on a split separate from the test | 5,000 instances; 2,000 pastes | Whether Bind-J and Bind-H exist at launch; which sources may bind from payload | ML |
| 22 | Write target precision for drivers, typed and voice separately, target ≥ 99.95% | S5 and S9 test splits | 9,000 accepted | Whether voice writes leave M0 | EVAL |
| 23 | Dry-run fidelity (preview diff = committed diff) and dry-run p99 for single and 100-row bulk writes | continuous assertion in production; load test | every commit | Release gate (100%); bulk row limit for a synchronous preview | PLAT |
| 24 | Kernel casebook error rate; UNKNOWN rate; share of "no schedule" results without an F1–F8 certificate | EA7 | ≥ 2,000 scenarios | Kernel release gate; whether the certificate family must grow | LEGAL |
| 25 | Search–verifier disagreement in the kernel | production counter | all kernel calls | Any disagreement is an incident (§7.2); whether a third implementation is needed | PLAT |
| 26 | Engine latency p50, p95, p99 at 600 drivers, 400 vehicles and 2,000 tours, and at five times that size; cache hit rate of the disruption watcher | load test on production-shaped data | 10,000 runs | Whether speculative engine runs are needed for the 1.0 s structured-result target | PLAT |
| 27 | Freshness distributions of tachograph, GPS and workshop data at real carriers; frequency of untimed tours | pilot tenant data | four weeks | Default freshness bounds; if most drivers are stale, answers are mostly UNKNOWN and the download process must change; value of CONDITIONAL verdicts | DATA |
| 28 | Long tail: share of in-scope traffic; DSL validity rate; validator rejection reasons; proposal acceptance rate; Jev–Haiku error correlation | pilot logs; S10 labels | 5,000 long-tail requests | Fallback budget; whether S10 can ever leave proposal-only (PO decision 2); grammar growth order | LING |
| 29 | ASR: per-class error on names, plates and tour numbers; n-best recall; inserted or dropped negators; identifier error rate after digit grammars; frequency of phonetic classes larger than one among the tenant's drivers | EA10 real speech; tenant data | 50 h; full driver list | Voice launch scope; number of hypotheses parsed; polarity-flag threshold; clarification budget for voice writes | ML |
| 30 | Coverage of the synthetic training distribution against shadow logs | share of logged requests within the pair-score radius of a synthetic item | 300,000 | Whether plan-first synthetic data is a valid training base; how long shadow mode must run | ML |
| 31 | Leave-one-field-out, leave-one-action-out and leave-one-tenant-out bounds | cross-validation on EA1 | calibration split | Whether template-level certificates may cover new catalogue elements and new tenants | EVAL |

### Part III: measurements about the user, not used in any bound

| # | Measurement | Method | Sample size | Decision it drives | Owner |
|---|---|---|---|---|---|
| 32 | Share of accepted requests in which the user typed a wrong but existing name or ID | audit follow-up; corrections within the session | audited items | The gap between certified risk and experienced risk; gold follows the utterance, so this is outside ε | UXR |
| 33 | Whether dispatchers notice a displayed wrong interpretation and read caveats before acting; preference for template text against model-phrased text | seeded study in a test tenant | 30 dispatchers | Chip and obligation layout; whether a Haiku style layer is ever worth 1.4–3.0 s (default: no) | UXR |
| 34 | Share of stated form fields bound by Bind-R at first paint; pending rate per form; tray size per paste | pilot S4 traffic | 12,000 form requests | Whether the 0.5 s form claim is meaningful in practice; which conventions to fix for forms | UXR |

### Part IV: measurements added at integration

Every threshold or default named in this part is an estimate [E] until its row is filled.

| # | Measurement | Method | Sample size | Decision it drives | Owner |
|---|---|---|---|---|---|
| 35 | **Latency of the unbiased second ASR pass** (or of a vendor flag that marks biased tokens) [E] | probes with the production recogniser, with and without the tenant biasing list | 10,000 utterances [E] | Whether a biased mention can get independent support inside the voice budget (`06-grounding.md`, biasing; `11-latency.md`); otherwise biased identifiers and places stay candidates only | PLAT |
| 36 | **Kölner Phonetik reference test**: the phonetic codes of LA against a reference implementation. The collisions quoted in the blueprint (Meier/Maier/Meyer; Schmidt/Schmitt/Schmid) are derivations, not verified facts | differential run over a German surname list and the tenants' names | full lists | Whether the confusable sets (U2) are what the design assumes; a mismatch is a defect, not a rate | LING |
| 37 | **Night boundary**: until what time a dispatcher on night shift means the previous business day by "heute" (default 04:00 [E]) | M0 picks and corrections on requests between 00:00 and 06:00, per tenant | 1,000 such requests [E] | Default of `night_boundary` (C-TEMP-NIGHT) | UXR |
| 38 | **Alias probation length**: wrong-admission rate of learned aliases and the number of uses until a wrong alias is corrected (default 20 kept uses [E]) | alias store logs in M0; time to suspension | all learned aliases in the pilot | Probation length; whether one day to detection is met (CH23) | EVAL |
| 39 | **Eligibility of `partial_id_reads` = `open_if_unique`**: how often a partial identifier with exactly one match is not the intended record | M0 acceptance and rejection of the one-option PROPOSE | ≥ 2,995 such reads with zero rejections for 0.1% [C] | Whether a tenant may be offered `open_if_unique` (C-REF-PARTIAL-ID); default stays `propose` | EVAL |
| 40 | **Surplus JOIN panel rate**: share of views that show a panel beyond the gold readings; target ≤ 5% of views [E] | judge output on the calibration split; production audit stream | 12,000 per view stratum | Whether SOFT entries need tighter defaults; reported next to D5. A surplus panel is a cost, not an error | EVAL |
| 41 | **"zwischen den Jahren" usage split**: share of dispatchers who mean 27.–31.12. against 24.12.–06.01. | M0 picks on JOIN and chip use; dispatcher panel | all occurrences in the pilot; panel of 10–15 | Default and kind of C-TEMP-ZDJ; tenant setting `zwischen_den_jahren`. The pilot must cover December, or the row stays open | UXR |
| 42 | **JOIN volume of the six convention entries without a silent default** (C-DEF-PLACE, C-DEF-DATEFIELD-SHIP, C-VAGUE-OFFEN for shipments, C-TEMP-WD-NEXT, C-REF-PLACE, C-FOLLOW-COORD): share of requests that touch each, and share answered by JOIN | M0 logs per convention entry | all pilot traffic | Whether dispatchers accept the JOIN rate (PO decision 1); which entries need a tenant default | UXR |
| 43 | **Picks before submit (D5-pre)**: share of requests with at least one inline pick before submit, per stratum | client instrumentation | all pilot traffic | Reported as D5-pre next to D5, never inside it; input to the product-owner decision on whether it counts against the 10% budget | UXR |

Rows 1, 3, 4, 5, 7 and 9 need no certified labels and are due before week 6. If row 1 or row 10 fails, the rest of the plan is re-scoped before the labelling budget is spent.

---

## 6. Rollout

### 6.1 Timeline

| Weeks | Activity | Exit condition |
|---|---|---|
| before 0 | Shadow mode at pilot tenants | 300,000 logged requests [E]; first value of q (row 1) |
| 0–4 | Convention book settled (all 13 conflicts and the open conventions decided with the product owner and the tenant); plan builder finished; annotators hired and trained | κ ≥ 0.9 (row 9); property tests, casebook and golden files green; latency rows 3, 4, 5 and 7 filled |
| 4 onwards | **M0 pilot** with about 300 dispatchers: every request is restated and confirmed before anything is shown or done | — |
| 6–14 | Labelling of pilot traffic into EA1; adjudication; dispatcher validation; targeted third pass on the accepted, judged-correct test items, after the frozen policy has run (weeks 10–16) | splits full for the high-volume strata |
| 14–16 | First certificates: S1, S2, S3, S7 | U = CP_upper + η_U ≤ ε on the sealed test split; these strata move to M1 |
| about 20 | S4 (per binding rule) and S5 | as above |
| 24–30, or later | S6, S8, S9 | as above, or the stratum stays in M0 or M1 |
| after each M1 certificate | Route J certificate for the stratum, on the same splits | union bound holds; stratum moves to M2 |

All durations are estimates [E]. They depend on pilot traffic, on coverage, and on the rows of §5 Part I.

### 6.2 The M0 pilot

**What it is.** About 300 dispatchers at a small number of tenants use the full system in mode M0. The system computes its response but shows it as a restatement ("Verstanden als: …") with confirm, change and "etwas anderes". Writes get the normal preview after that. Nothing reaches the screen as a result without a tap.

**Why it is safe.** An M0 response is a PROPOSE. A wrong proposal that the user rejects is a cost, not a judged error.

**What it yields.** At 60 requests per dispatcher per day in early use [E], 300 dispatchers produce 18,000 requests per day. It also yields the pick statistics that rows 8, 14 and 18 need, which no amount of annotation can supply.

**What it costs.** For simple requests the pilot is slower than clicking. This is the price of the labels (product-owner decision 5 in `04-alternatives.md` §10). In both latency regimes the restatement is produced by Route L stages alone and appears within 0.5 s; the confirming tap is the user's time.

### 6.3 Labelling and graduation order

A stratum needs 30,000 labelled real requests (12,000 + 12,000 + 6,000). The time to collect them depends on the stratum's share of traffic.

| Stratum | Share of pilot traffic [E] | Requests per day at 18,000 | Working days to collect 30,000 | First certificate (week) |
|---|---|---|---|---|
| S1 fresh view, typed | 35% | 6,300 | 5 | 14–16 |
| S2 follow-up view, typed | 20% | 3,600 | 9 | 14–16 |
| S3 navigation and meta | 15% | 2,700 | 12 | 14–16 |
| S7 open-question interpretation | 8% | 1,440 | 21 | 14–16 |
| S4 form prefill | 6% | 1,080 | 28 | about 20 |
| S5 single-write preview | 6% | 1,080 | 28 | about 20 |
| S6 workflow start | 2% | 360 | 84 | 24–30 |
| S8 voice reads | 2% (depends on voice adoption) | 360 | 84 | 24–30 |
| S9 voice writes and forms | 1% | 180 | 167 | later, or never at ε; stays in M0 (restate and confirm) at pilot scale |

The shares are replaced by measured values in the first pilot week. S1, S2, S3 and S7 graduate first for three reasons: they have the traffic, they are reads (a wrong result is visible and changes nothing in D), and they carry most of the speed benefit. For these four the constraint is annotator throughput, not traffic: 65 annotators deliver about 1,950 hours a week, so the 11,700 planned hours fit into the 8-week labelling window with slack. The 1,420 hours of the targeted third pass are done by the separate third-pass team in weeks 10–16 (§8).

For the rare strata, three measures shorten the wait:

- **Fill the test split first.** 12,000 items at 360 per day take 34 working days. A smaller calibration split makes passing less likely but does not weaken the claim, because the sealed test alone carries it.
- **Enlarge the pilot** for these strata, by enabling workflow starts and voice at more tenants in M0.
- **Certify a looser ε first.** 598 accepted items with zero errors give 0.5% [C]. Such a stratum stays in M0 unless the product owner accepts that figure in writing for reads. The blueprint does not claim ε for it.

**Graduation rule.** M0 → M1 needs: the κ gate passed; U = CP_upper(k, n; δ) + η_U ≤ ε on the sealed test split for Route L, with η_U from the targeted full third pass; no open severity-1 incident; all zero-defect gates green. M1 → M2 needs the union bound for Routes L and J on the same split, with the confidence spending rule of `10-decision-and-certification.md` for re-using a sealed split. Each use of a sealed split is counted against its limit of three (§7.3). Promotion always needs labels that were used for no earlier decision. Every certificate reports D5, D5-pre and D6 next to U; picks made before submit are D5-pre and are reported separately, not inside D5. Demotion needs no labels and no person (§7.2).

**Distribution caveat.** The certificate describes requests "drawn like the calibration window". M0 traffic may differ from later traffic, because people phrase differently when every request is confirmed. For four weeks after a stratum enters M1, its audit rate is raised to 10% of accepted requests [E], and the drift test (§7.1) compares M1 traffic with the calibration window weekly.

### 6.4 Tenant on-boarding: the collision audit

Certificates are pooled over tenants. A tenant's data changes risk mainly through its confusable sets. Before a new tenant leaves M0, an offline **collision audit** runs over its data:

| Check | Example | Consequence |
|---|---|---|
| Name collisions within a type, exact and phonetic (Kölner Phonetik classes of size > 1) | Meier, Maier, Meyer; three drivers "Schmidt" | sizes feed the clarification forecast; classes above a threshold are listed for the tenant |
| Collisions across types | "Becker" as driver and customer; surname "Frei"; a customer named like a city | role ambiguity entries; the lexicon marks the word as multi-typed |
| Words of the system lexicon that are tenant names | a driver called "Offen" or "Essen" | ALWAYS-CLARIFY entry for that tenant, or a chip |
| Identifier collisions | tour numbers that are also plate suffixes (4790 and HH-NL 4790, G3-070); overlapping number ranges | identifier grammar marks the overlap; bare numbers in that range are never resolved by type alone |
| Place collisions | the 17 Neustadts; "Hamm" as slang for Hamburg in this tenant (G2-054) | tenant alias entries reviewed by the tenant's administrator |
| TENANT convention entries | week definition, `typed_homophone`, `year_only_expiry`, `unknown_on_assign` | An entry whose alternatives are all risky must be set explicitly at on-boarding; it has no silent default. This holds for the week definition. Exception: an entry with a safe default, one that asks more and never less, may ship with it. Such defaults are `typed_homophone` = `ask_writes`, `year_only_expiry` = `ask` (A-convention-book C-ASK-PARTIAL, 00 CH13), and the shipped `unknown_on_assign` settings of A-convention-book (`tacho` = `warn_ack`, which needs the itemised acknowledgement; `block` for every check that has no setting). |

After the audit, the tenant runs for two weeks in M1 on the pooled certificate with 600 audited accepted items, which gives a tenant-specific bound of 0.5% with zero errors [C]. A per-tenant 0.1% certificate is not affordable for small tenants. The claim for them is the pooled bound plus the leave-one-tenant-out evidence of row 31, and the blueprint says so.

---

## 7. Operations

### 7.1 Dashboards and alarms

All monitors belong to AU. Each is shown per stratum and per tenant. Every alarm has an automatic action; none waits for a person.

| Monitor | Statistic | Alarm | Automatic action |
|---|---|---|---|
| **Accepted risk (e-process)** | Per stratum, on audited accepted items: multiply E by 3 for a wrong item and by (1 − 3ε)/(1 − ε) for a correct one; in production a mixture over 2ε…10ε | E ≥ 20 (anytime-valid at α = 0.05) | demote the stratum one mode; open an incident |
| Audit sampling | 50% uniform, 50% proportional to a proxy risk (undo ≤ 10 s, rephrase ≤ 30 s, chip removal, explicit "falsch", late Jev veto, shadow-teacher disagreement); Horvitz–Thompson weights | — | feeds the e-process and the next test split |
| **Covariate drift** | weekly classifier two-sample test, calibration window against live traffic, on the signal vector | AUC > 0.60 | importance-weighted re-estimate of risk on labelled data; demote if the weighted upper bound exceeds ε |
| Mix drift | χ² on stratum mix, construction mix, out-of-vocabulary rate, reading-count histogram | p < 0.001 two weeks running | targeted labelling of the new mass |
| **Detector collapse** | pairwise co-miss rate of LV and Jev on the nightly mutation suite, per operator | above its calibration upper bound | freeze Route J; if LV's own miss rate rose, demote to M0 |
| **Canaries** | 500 fixed items per pinned model per day; flip rate against the run-to-run noise floor | flip rate > floor + 3σ | Route J off for a Jev change (M2 → M1); LV or LP change → M0 for affected strata |
| **"etwas anderes" share** | share of clarifications answered with "etwas anderes" (proxy for option recall) | > 1.5% | refit the option threshold; widen options meanwhile |
| **Undo and rephrase rates** | undo within 10 s and rephrase within 30 s after an accepted result | above the calibration-window rate + 3σ | raise audit sampling for the stratum fivefold; no demotion by itself |
| **Chip removal** | rate at which users remove or change a shown chip, per convention entry | minority-reading upper bound for a FIXED entry rises above ε | the entry reverts to SOFT (denotations under both alternatives; JOIN or CLARIFY) |
| Unseen mass | share of accepted requests using a construction, field or alias with < 30 calibration examples | > 2% | those requests restate (probation) |
| **Kernel search–verifier disagreement** | count of cases where the search finds a schedule the verifier rejects, or the reverse on a FAIL certificate | any occurrence | the verdict is shown as UNKNOWN; the rule family is frozen to UNKNOWN; severity-1 incident |
| Shadow teacher | an offline large model re-interprets every executed request; disagreements go to the human queue | disagreement rate above baseline + 3σ | raise audit sampling; no user-visible action |

**What the e-process can and cannot see [C].** Three wrong items within about 150 audited items fire the alarm. A true error rate of 0.5% fires it after about 860 audited items on average, 0.3% after about 2,300, and 0.2% after about 15,000. The e-process therefore detects gross failure. **It is blind below about 3ε.** Operationally this means four things:

- A true error rate between ε and about 3ε (0.1% to 0.3%) raises no alarm in useful time. A rise from 0.07% to 0.15% is invisible to it.
- No alarm is therefore never read as "the stratum is within ε". Only a certificate says that.
- The gap is covered by scheduled re-certification on fresh audited labels (§7.3, refresh of sealed splits), by the drift tests, and by the release gates G-5 and G-6, which bound what a change can add.
- Between two certificates, a stratum can run above ε for weeks without detection if its traffic drifts and no gate or drift test fires. The blueprint states this as a limit (§9). The clarification and fallback budgets (10% and 5%) and dry-run fidelity (preview diff = committed diff; any mismatch rolls the commit back) are also on the dashboard; the budgets raise no automatic action, because ε has priority.

The noise floor of the canaries is real: 50 byte-identical Jev requests produced 15 distinct answer sets in one audit [F: research_notes, jev_quantitative_limits.md]. Jev answers are cached by request hash for that reason, and the canary alarm is set relative to the floor.

### 7.2 Incident response and automatic demotion

**Severity.**

| Severity | Trigger | Automatic response | Human response |
|---|---|---|---|
| 1 | a wrong committed write; a false fact shown (D1); kernel disagreement; dry-run mismatch | affected function disabled or demoted to M0 at once, for all tenants | on-call within 15 minutes [E]; tenant informed; root cause before re-enabling |
| 2 | e-process alarm; detector collapse; canary alarm | stratum demoted one mode | incident owner within one working day |
| 3 | drift alarm; "etwas anderes" alarm; unseen-mass alarm | recalibration, probation or extra audits | weekly review |

**Demotion** is a configuration value that DEC reads at each request: the mode per stratum per tenant. It takes effect within seconds. M2 → M1 removes Route J. M1 → M0 restates everything. A demoted stratum stays usable; it costs taps.

**Every confirmed wrong result** is handled in five steps: (1) reproduce it from the stored request; (2) classify the cause (grammar or lexicon, convention, grounding, model witness, data, kernel rule); (3) add it to EA2; (4) search the replay log for other requests the defect affected, and notify tenants if a write was involved; (5) fix through the gates of §7.4. A wrong result caused by a FIXED convention reopens that entry.

**Promotion after demotion** needs a fresh certificate on labels not used before. After a deterministic fix, this may be the replay argument with certificate debt (`10-decision-and-certification.md`); after an e-process alarm, it is a full re-certification on a fresh window, because the alarm means the old window no longer describes the traffic.

### 7.3 Model version pinning and re-certification by replay

- **Pinning.** Jev is called as a fixed version (for example `jev-1.14.0`), never by the alias `jev-latest`, which has moved between versions without notice [F: research_notes, jev_quantitative_limits.md]. Haiku is called by a fixed model identifier. LV and LP are our own artefacts with content hashes. The response log stores all four versions with every request.
- **New Jev version.** Route L does not involve Jev and is untouched. Route J is switched off for all strata (M2 → M1). Thresholds are refitted on the existing calibration split, the policy is re-run on the existing sealed test split, and Route J returns when the bound holds. No new labels are needed. The elapsed time is the replay, a matter of hours [E]. Re-using the sealed split spends confidence over versions (δ_k = δ · 6/(π²k²)) until a fresh split is ready (see "Refresh of sealed splits" below).
- **New LV or LP version.** Both routes change. The same replay is run for both. Strata stay on the old version until the new one passes.
- **New Haiku version.** It affects S10 proposals and Bind-H suggestions only, both of which are gated by deterministic validators and shown as proposals. The DSL validity rate and proposal acceptance rate are replayed; no certificate changes.
- **Vendor-forced retirement.** If a pinned version is withdrawn before its successor is certified, Route J stays off. In both latency regimes this costs clarifications and adds no latency to Route L.

Replay is exact for our own components. For Jev it is exact only up to run-to-run variance, so the replayed test stores the answers it used.

**Refresh of sealed splits.** A sealed test split is used for at most **three** certificate tests under δ spending; then it is replaced. The k-th test runs at δ_k = δ · 6/(π²k²): 3.04%, 0.76%, 0.34%, and 0.19% for a fourth. A use is any run whose result decides a promotion: the M1 certificate, the M2 certificate, and each re-certification after a model or policy change. What each use allows at n = 9,000 with η_U = 0.033% [C]:

| Use | δ_k | CP_upper, 0 errors | U, 0 errors | U, 1 error |
|---|---|---|---|---|
| 1 | 3.04% | 0.039% | 0.072% pass | 0.093% pass |
| 2 | 0.76% | 0.054% | 0.087% pass | 0.110% fail |
| 3 | 0.34% | 0.063% | 0.096% pass | fail |
| (4) | 0.19% | 0.070% | 0.103% **fail at n = 9,000**; not planned | fail |

So a split of about 9,000 accepted items carries three uses. The first tolerates one error. The second and third pass only with zero errors. The splits are not enlarged by default. A stratum that needs a fourth use before its refresh must enlarge its sealed split to about 9,400 accepted items [C] (about 12,500 labelled requests at 75% coverage [E]). This replaces the earlier count of four uses, which was made at ε_int without η_U.

When a new split is drawn:

- **Planned.** Collection of the next split of a stratum starts when its current split has had its second use, so that the new split is sealed before the third and last use is spent. M1 and M2 certificates take uses 1 and 2, so collection starts at the M2 certificate, and one use remains for a re-certification meanwhile.
- **Forced.** At once after an e-process alarm or a drift demotion, because the old window no longer describes the traffic (§7.2); and when a convention-book release invalidates the gold of more than a small share of the split (threshold 1% of items [E]).
- **Never re-opened.** A split whose uses are spent, or whose wrong items engineers have read, moves to the calibration or training pool.

What a new split costs, per stratum [C from the E inputs of §2.2]: 12,000 labelled requests for 9,000 accepted items; two blind authors, 24,000 passes; the targeted third pass, 9,000 passes; 33,000 passes × 70 s = 642 h; adjudication of 12% at 4 minutes = 96 h; about **740 h per stratum**, about 6,600 h for all nine. The items come from the uniform half of the audit stream plus dedicated sampling of live requests of that stratum; the audit stream alone (about 360 items a day over all strata) is too slow for a 12,000-item split. Collection time follows the traffic shares of §6.3. These hours are not in the 13,100 h of §2.2; they recur with each refresh. With one re-certification after the M2 certificate, a split lasts until the first model or policy change that needs a sealed test; at one to two such changes a year per stratum [E], that is six to twelve months.

### 7.4 Release gates for grammar, lexicon, conventions and catalogue

A deterministic change (a construction, a lexicon entry, a convention entry, a catalogue element, a threshold) ships only after all of these:

| Gate | Check | Pass condition |
|---|---|---|
| G-1 Unit and property tests | EA9, and the construction's own positive and negative examples | 0 failures |
| G-2 Golden files and casebook | EA8, EA7 (if RL or the kernel is touched) | byte-equal or reviewed diff; 0 wrong verdicts |
| G-3 Regression | EA2 including the corrected G1–G5 items; EA6 | no new wrong result; 0 fills |
| G-4 Ambiguity check | the new element is run against the whole lexicon and the last 1,000,000 logged requests: does it create a second reading for requests that had one, or remove a reading? | every newly ambiguous construction is reviewed; removed readings need a labelled justification |
| G-5 Replay diff | old and new system on the labelled corpus and the last 1,000,000 requests; Δ = requests whose response type or normal form differs | if no shown result changes, ship without labels; otherwise label a sample of Δ ∩ shown-by-new and add its upper bound to the stratum's certificate debt |
| G-6 Debt | accumulated debt of each stratum | below the stratum's change budget ε − U (variable; §2.2); otherwise full re-certification first |

New elements are also staged. A grammar element enters as draft, then shadow (proposals only), then certified (`05-understanding.md`). A plan that uses a field, action, enum value, rule or alias with fewer than 30 calibration examples restates until the element leaves probation.

A convention-book change is a release of its own. It re-runs the κ gate and invalidates the gold of every labelled item that touches the entry. The plan builder records which entries each item used (§3.1), so only those items are re-labelled. This is the main use of the 6% margin in §2.2.

---

## 8. Staffing

All team sizes are **estimates** [E]. They assume the build teams for the product itself exist separately.

| Role | Size [E] | Period | Work |
|---|---|---|---|
| Annotators (native German, trained on the convention book and the plan builder; ideally with dispatch experience) | 65 for 6 weeks of labelling inside the 8-week window; then 8–10 permanent | weeks 6–14, then continuous | about 11,700 planned hours for EA1–EA3 (11,100–11,700 computed, depending on the pass count) [C from E]; afterwards the audit stream, about 360 items a day |
| Adjudicators (senior annotators) | 8 | weeks 6–16, then 2 | about 2,300 of the hours above; second review of "gold wrong" and "both acceptable" |
| Third-pass annotators (separate team, separate training) | 6–10 | weeks 10–16 | targeted full third pass on every stratum's sealed test split: 72,900 passes, about 1,420 h (the pooled 10% pass, 10,800 passes, about 210 h, is inside the 11,700 h). Total with the row above: about 13,100 h |
| Annotation leads and trainers | 3 | from week 0 | training, κ gate, annotator quality tracking |
| Computational linguists | 6–8; 10–12 if row 1 shows q < 0.6 | from week 0, permanent | grammar and lexicon, construction coverage, convention book, golden-file review, gate G-4 |
| Legal reviewers (transport and driving-time law) | 2 in-house, plus an external second opinion on the rule registry | weeks 0–12, then 0.5 | rule registry of the kernel, the casebook, review of every rule change and every legal amendment |
| ML engineers | 5–6 | from week 0 | LP and LV training and distillation, synthetic data pipeline, mutation suite, Jev and Haiku evaluation |
| Data engineers | 4 | from week 0 | request logging with D snapshots, replay harness, sealed-split custody, audit sampling, dashboards |
| Evaluation statisticians | 2 | from week 0 | certification runs, e-process, drift tests, certificate debt ledger |
| Platform and latency engineers | 3 | from week 0 | probes for rows 3, 4 and 7, model serving, circuit breakers, on-call |
| User researchers | 2 | weeks 0–20 | dispatcher validation, Part III measurements, pilot support |
| Dispatcher panel (tenant staff) | 10–15 part time | weeks 2–16 | convention decisions, gold validation (§3.4), about 2 hours each per week |
| Tenant on-boarding analysts | 1 per 3–4 on-boardings a month | continuous | collision audit, TENANT settings |

The annotator peak is the only large figure. It can be traded against time: 33 annotators for 12 weeks cost the same hours and delay the first certificates by about four weeks. It should not be traded against double annotation of the test split.

---

## 9. Risks to the evaluation itself

These are the ways in which the evaluation can report a passing number while the system is wrong.

| Risk | Why it matters | What the design does | What remains |
|---|---|---|---|
| **Shared annotator blind spots** | Annotators trained on one book make the same error, the system (built from the same book) makes it too, and the judge reports "correct". The worst failures found in the design traces were of this kind | third blind pass by a separate team (η_U); validation against real dispatchers (§3.4); SOFT entries so that an unsettled convention produces JOIN or CLARIFY and not a silent default; chip-removal monitor per entry | η_U of 0.033% leaves a change budget of 0.028% at zero errors and 0.007% at one error at the first use (§2.2). A convention that the tenant's dispatchers, the annotators and the book all get "wrong" relative to one user's intent is undetectable; it is outside the formal definition |
| **Synthetic data mismatch** | LP and LV are trained mostly on plan-first synthetic paraphrases; if real dispatcher German differs (telegraphic style, dialect, jargon), the witnesses are weak exactly where the grammar is weak, and their errors correlate | row 30 measures coverage of the synthetic distribution; shadow logs and the EA1 train split are real; certificates use real traffic only | mismatch lowers coverage and raises clarifications; it cannot raise certified risk, but it can keep a stratum in M0 |
| **Small strata: S6, S8, S9** | at 180–360 requests a day, a 12,000-item split takes months; pressure to certify early or to pool | staged ε (0.5% first, with the stratum kept in M0 for writes); test split filled first; no pooling of voice with typed strata | S9 may never reach 0.1% at pilot scale. It stays in M0 (restate and confirm) at pilot scale: every voice write and voice form is restated and confirmed. This follows from the priority of ε. The blueprint claims nothing stronger |
| **Drift** | the certificate describes the calibration window; season (Christmas peak, holiday rules), new tenants, new product screens and the shift from M0 to M1 behaviour all move the distribution | covariate and mix drift tests; raised audit rate after graduation; unseen-mass probation; rolling re-certification from the audit stream | the e-process is blind below about 3ε (§7.1). Between re-certifications, a moderate rise can go unseen for weeks |
| Pilot tenants not representative | 300 dispatchers at a few carriers; other tenants haul different freight with different words | leave-one-tenant-out bounds; on-boarding collision audit; two weeks in M1 with 600 audits | a 0.5% tenant bound, not 0.1% |
| Gold follows the utterance | a user who types an existing but unintended name gets a result that is judged correct | row 32 measures the gap; chips and similarity strips display the referent | this risk is outside ε by definition (`00-challenges.md` §1.6) and the blueprint says so |

---

## 10. Open issues for integration

1. **Resolved (ID-3).** The certificate rule is U = CP_upper(k, n; δ) + η_U ≤ ε. η_U comes from a targeted full third pass on the accepted, judged-correct items of every stratum's sealed test split (72,900 passes, about 1,420 h). The change budget is ε − U and is variable. ε_int = 0.07% is the planning target for sample sizes only. The pooled 10% pass is a diagnostic (§2.2, §3.3).
2. **Resolved (00-challenges §6.5).** The exact Clopper–Pearson sizes are used: 2,995, 4,742 and 6,294 at ε = 0.1%, and 4,279, 6,776 and 8,992 at 0.07%. `00-challenges.md` §1.6 and `04-alternatives.md` §4 keep the rounded figures as the earlier record.
3. **Resolved (ID-5).** Hours: 11,700 planned (11,100–11,700 computed, depending on the pass count: 452,400 or 480,000 passes), plus about 1,420 for the third pass, about 13,100 in total. `10-decision-and-certification.md` must use the same figures.
4. **Resolved (integration log, 12).** Field instances are planned at ε_int: 42,790, about 43,000, for ten rules; up to three times that if typed, voice and paste are certified separately (§2.6). `08-forms-writes-workflows.md` must use the same figure.
5. **Resolved (integration log, 12).** The file names cited in `00-challenges.md` and `04-alternatives.md` were corrected.
6. **Resolved (00-challenges §6.5).** S4 stays certified per binding rule B1–B10. Request-level form correctness (form identity, target resolution, all fields of one request) is a monitored diagnostic slice, not a certificate. The S4 splits of EA1 remain the source of field instances.
7. **Resolved (integration log, 12).** Rare strata are not shown on a looser ε. S9 stays in M0 (restate and confirm) at pilot scale, and a stratum certified only at 0.5% stays in M0 unless the product owner accepts that figure in writing for reads (§6.3). This follows the priority of ε.
8. **Resolved (integration log, 12; Appendix A).** Convention conflicts 7 and 9 have time-of-day conditions in `A-convention-book.md`: C-TEMP-NIGHT with the boundary 04:00 [E] (row 37) for "morgen" and "heute" after midnight, and C-TEMP-WEEK-REST with `week_rollover` (default Sunday 18:00 [E]) for "diese Woche" on Sunday evening.
9. **Resolved (ID-6 revised, ID-3).** A sealed test split is used at most three times under δ spending, uses 2 and 3 only with zero errors at about 9,000 accepted items, and is then replaced at about 740 h per stratum. Splits are not enlarged by default; a stratum that needs a fourth use before its refresh enlarges its split to about 9,400 accepted items (§7.3). First-use values: U ≈ 0.072% with zero errors and ≈ 0.093% with one, at δ₁ = 3.04%. `10-decision-and-certification.md` must use three uses.
10. **Resolved (ID-6).** The refresh of sealed splits is planned in §7.3: trigger, limit and cost (about 740 h per stratum).
11. **Resolved (ID-11).** The evaluation assets are named EA1–EA13, so that they do not clash with the assumption ids A1–A12.
