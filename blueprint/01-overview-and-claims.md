# 01 — Overview, requirements and claims

This section is the entry point. It states the problem, the requirements (R1–R8), the definitions of error (D1–D6), and the assumptions (A1–A16). It then states what the blueprint claims, which part of each claim is proven by construction and which part is conditional, and where the proof is. Every later section refers back to the identifiers defined here.

Labels used throughout: **[F: source]** is a fact from a named file or source; **[E]** is an estimate that a named measurement must replace; **[C]** is computed from stated inputs. External evidence is cited by its id in `B-evidence-register.md` (E-nnn).

---

## 1. The problem and the answer in one page

**The problem.** German dispatchers and freight customers work in a transport-management workspace with orders, tours, shipments, drivers, vehicles, customers, tasks and actions. Everything that can be done by clicking must also be possible by asking, typed or spoken, in colloquial German with typos, partial names and Denglisch. A filter must apply within 0.5 s, or the dispatcher clicks it himself. Forms, navigation, previews and workflow starts have the same budget. Open dispatch questions ("Maier ist krank, wer übernimmt?") may take 3–4 s. The system must never show a wrong answer.

**Why the obvious design fails.** A large language model that reads the request and emits a filter is too slow (one simple Haiku 5.5 request is 1.4–3.0 s by assumption, TTFT 1.0–1.8 s measured) and its errors are not bounded: no natural-language interface has a published zero error rate, and confidence scores saturate on wrong answers (Jev: 51–56% of answers at 1.0, wrong ones included) [F: B-evidence-register, Jev entries]. "Never wrong" therefore cannot mean "always reads the user's mind". It has to be built from two kinds of guarantee: properties that no request can violate, and a statistical bound on the one error that cannot be excluded, with everything else turned into a question.

**The answer.** Five layers, two vendor models beside the path, never on it (`02-architecture.md`).

1. **Understanding.** Deterministic code (LA, GR, CE) enumerates every complete typed reading of the request as a plan in the plan language L, aligned to the user's tokens, and applies a written convention book (`A-convention-book.md`). Two self-hosted models, a pointer parser (LP) and a verifier encoder (LV), read the same text independently. They can agree, disagree, tag or point; they cannot supply a value (`05-understanding.md`, `06-grounding.md`).
2. **Data.** Code computes what each reading denotes on the tenant's data at a frozen request time τ: rows, counts, premises, no-op checks, record versions (DL).
3. **Decision.** A pure function (DEC) chooses the cheapest response whose covered readings are certified: EXEC, PREVIEW, ANSWER, JOIN, CLARIFY, PROPOSE, FALLBACK or REFUSE (`03-plan-language-and-responses.md`, `10-decision-and-certification.md`).
4. **Execution.** Views are applied. Writes become previews built by a dry run and commit only with a token bound to the shown preview. Workflows start as declared state machines. Open questions are answered by deterministic engines over a feasibility kernel (`08-forms-writes-workflows.md`, `09-open-questions.md`).
5. **Presentation.** Templates render plans, facts and options in German. Every executed interpretation is shown as chips and is undoable.

**Jev** (TypeSafe System One) is used only to veto an interpretation or confirm a code-generated option, under an absolute deadline; a late answer counts as a veto (Route J). **Haiku 5.5** proposes plans for the long tail in a language without literals, and assigns spans of pasted prose to form fields; both results are shown as proposals. Neither model produces a displayed value or an executed parameter (INV10). Most of the work happens while the user types (speculation, `02-architecture.md` §4.1), so at submit the system usually looks up a cache and decides.

**What this buys.** False facts, unconfirmed writes and overclaiming are excluded by construction. Silent misinterpretation is bounded at 0.1% per stratum (joint confidence about 92% at the first use of a test split), on labelled data from the target distribution, and monitored in production. Every other uncertainty becomes a question, a proposal or a fallback, and those are budgeted costs, not errors. A request on the certified local route needs no vendor model and renders in 205–350 ms as a p99 sum in both latency regimes.

---

## 2. Requirements

| Id | Requirement | How it is measured |
|---|---|---|
| R1 | Applying a filter, sort or view change takes at most 0.5 s. | Wall clock from submit (Enter, or the final speech transcript) to the moment the changed view with its interpretation chips is visible. p99 under the assumed regime, p95 under the measured one (§4). Two quantities are reported separately: the **response** (the first rendered response of any type) and the **result** (the executed view, preview or answer). |
| R2 | Opening a form, opening a record, navigating, or starting a workflow takes at most 0.5 s, by the same measure. Fields stated in the utterance are prefilled within R2. | As R1. A workflow counts as started when its first confirmable step is visible. Fields derived from pasted prose may follow within 3.5 s, marked "Vorschlag" (00 §1.7, C3). |
| R3 | Open questions are answered in 3–4 s. | Submit to complete answer; the structured result has a 1.0 s target (00 §1.7, C6). |
| R4 | The system never shows a wrong answer. | Defined by D1–D4 (§3); D1, D3, D4 by construction, D2 by certificate per stratum. |
| R5 | Misspelled words, misspelled and partial names, colloquial German, Denglisch and voice transcripts work. | Through the interface requirements U1–U6 (00 §6.6), the grounding rules of `06-grounding.md`, and the voice strata S8 and S9. Recall and wrong-pick rates per error class are reported (`12-evaluation-and-operations.md` §5). |
| R6 | Every action a dispatcher can take by clicking can also be requested in natural language. | Every registered UI action has a frame in the catalogue K, a binding, a template and evaluation items (`03-plan-language-and-responses.md`, `08-forms-writes-workflows.md`). |
| R7 | All edge cases and difficult questions work, or are answered with an honest clarification. | The challenge catalogue CH0–CH26 (`00-challenges.md` §2), the adversarial corpus, and the traces in `13-traces-and-gaps.md`. |
| R8 | Degradation is safe: when a model is slow, rate-limited or down, the system falls back to a slower or narrower behaviour, never to a guess. | INV8; the degradation tables in `02-architecture.md` §9.2 and `11-latency.md` §12; fault-injection tests. |

Two budgets go with R4, because R4 is bought with questions (00 §1.6): the **clarification budget** (D5, including proposals) is ≤ 10% of in-scope requests, and the **fallback budget** (D6) is ≤ 5%. ε has priority over both: when a stratum cannot meet ε and a budget, the threshold rises and the budget miss is reported (00 §6.5).

---

## 3. What "wrong" means

The formal definitions are in `00-challenges.md` §1.5–§1.6, amended in §6.2–§6.3. In short:

- **D1 False fact.** A displayed statement about the world (number, name, status, date, eligibility verdict) that does not match the data at the time it was computed.
- **D2 Silent misinterpretation.** An executed plan that differs from what the user meant, where the difference is not visible in the same view.
- **D3 Unconfirmed wrong write.** A change to persistent data that the user did not see as a preview and confirm.
- **D4 Overclaiming.** A judgement stated with more certainty than the data supports, for example "Becker kann übernehmen" while the driving-time data is stale.
- **D5 Clarification.** A CLARIFY (two to five concrete options; four readings plus "etwas anderes" is the maximum), a request for one missing value, or a PROPOSE (one restated plan to confirm). A cost, not an error. Picks made in the inline picker before submit are reported separately as **D5-pre**; they are not counted against the 10% budget.
- **D6 Coverage gap.** A FALLBACK: the system shows what it understood and opens the manual path. A cost, not an error.

A clarification, a proposal, or "dazu habe ich keine gesicherte Information" is never a wrong answer. A JOIN, which shows the results of two or three readings side by side, each with its plan, is correct when the gold reading is among them. Its extra panels are a monitored cost (00 §6.3).

The certified claim is "wrong among shown". It does not cover a wrong but existing name that the user typed, a faithful transcript of a slip of the tongue, or a wrong record in the database. The judge calls those correct, and the dispatcher's experienced error rate is the certified rate plus the rate of such inputs (`10-decision-and-certification.md` §13, limit 5).

---

## 4. Assumptions

Each claim is given for two **latency regimes**. The **assumed regime** uses the client's figures: one Jev call 0.15 s, one simple Haiku request 1.4–3.0 s. The **measured regime** uses the third-party measurements: Jev p50 0.26–0.65 s and p95 0.40–0.74 s; from a German host p50 0.65 s and p95 0.72 s; Haiku 5.5 median TTFT about 1.0–1.8 s, then 240–290 output tokens per second, with no published p95 [F: B-evidence-register; `11-latency.md` §1].

| Id | Assumption | Value used | Status |
|---|---|---|---|
| A1 | One Jev request (any number of bundled questions), round trip from the core | assumed 150 ms; measured p50 0.26–0.65 s, p95 0.40–0.74 s, German host 0.65 / 0.72 s; cold connection 1.5–1.7 s | Assumed value given by the client; measured values from third-party runs. No German-language accuracy measurement of Jev exists. |
| A2 | One simple Haiku 5.5 request (thinking disabled, effort low, structured output, ≤ 250 output tokens) | assumed 1.4–3.0 s total; measured median TTFT 1.0–1.8 s plus 240–290 tokens/s | Given by the client (total); measured figures are a gateway median of low reliability; p95 unknown. |
| A3 | Client to core and back, persistent socket, in country | 35 ms p99 one way | Engineering budget [E]. |
| A4 | Rendering a response on the client, pre-mounted shells | 90 ms p99 | Engineering budget [E]. |
| A5 | Deterministic analysis of one utterance (normalisation, lattice, entity retrieval on in-memory indexes of ≤ 100k names, reading enumeration, conventions) | ≤ 25 ms p99 | Engineering budget; comparable libraries search 162k phrases in about 5 ms [F: B-evidence-register]. |
| A6 | DEC, Jev request building, plan compilation | ≤ 5 ms p99 | Engineering budget (pure in-memory code). |
| A7 | Denotations on the read replica: count plus first page for ≤ 8 readings in parallel | ≤ 60 ms p99 | Engineering budget [E]. |
| A8 | Deterministic engines (eligibility and ranking over ≤ 2,000 drivers, delay analysis, aggregates) | ≤ 120 ms p95, 200 ms p99 [E] | Engineering budget. |
| A9 | Jev rate limits per account | 1,200 requests/min, 250,000 tokens/s | From the vendor documentation [F: B-evidence-register]. Headroom: `11-latency.md` §11. |
| A10 | The database D is the source of truth and is correct; driver-hours, qualification and availability data carry freshness timestamps | — | Precondition. Stale or missing data is handled explicitly (INV7, D4). |
| A11 | Every UI action exists as a typed server-side command with a validator, a preview (dry-run) function, an executor and a declared inverse | — | Precondition the app team delivers (client: "everything else can be delivered"). Contract in `08-forms-writes-workflows.md`. |
| A12 | A labelled German evaluation corpus can be built by dispatchers, linguists and annotators | about 291,000 labelled requests and about 13,100 annotator hours before all strata graduate | Unlimited resources (client). Plan and cost in `12-evaluation-and-operations.md` §2–§3. |
| A13 | LP and LV run self-hosted in the same region as the data | LV 15 ms p99, LP 70 ms p99 (GPU) | Engineering budget [E]; CPU fallbacks are slower and are handled by deadlines (`11-latency.md` §12). |
| A14 | The convention book can be settled per tenant: every phrase class whose meaning is a business convention gets a FIXED, SOFT, TENANT or ALWAYS-CLARIFY entry, and annotators reach κ ≥ 0.9 on convention-dependent items | κ gate on 500 items per convention class | Precondition of certification (CH0; `12-evaluation-and-operations.md` §3.5). The existing 583-item corpus already shows about 1% conflicting gold, so this is a real obligation, not a formality. |
| A15 | Production requests are exchangeable with the calibration and test windows of each stratum | — | Statistical precondition (A-EXCH in `10-decision-and-certification.md` §12.2). Monitors can refute it, not prove it. |
| A16 | The typing pause before submit (speculation lead L) | median 250 ms typed, 300–600 ms voice [E] | Unmeasured. It decides how often a Route J result meets 0.5 s under the measured regime (`11-latency.md` §3.3). |

Out of scope by the client's instruction: security, authentication, authorisation, frontend transport and UI component design. Where the blueprint says "the UI shows", it specifies content, not form.

---

## 5. The claims

The blueprint makes four claims. Each is stated with its conditions; nothing is claimed beyond them.

### 5.1 Claim 1 — Correctness by construction (no statistics)

Ten invariants hold for every request, in every mode (00 §3 and §6.4; `10-decision-and-certification.md` §12.1):

| Invariant | In one line |
|---|---|
| INV1 facts from code | Every displayed number, name, status, date and reason comes from code over D at snapshot τ, rendered from typed atoms. |
| INV2 no write without confirmation | DEC has no EXEC branch for writes. A commit needs a token bound to the hash of the rendered preview and re-checks record versions. Undo of a write is a preview of the inverse. |
| INV3 complete display, undo | The shown view is rendered from the executed plan, atom by atom, including carried context and defaults. Every EXEC stores its inverse. |
| INV4 no direct execution of model output | Model plans pass the grammar mask and the validator; only DEC emits a response. |
| INV5 time | Every relative expression is resolved against the frozen τ. |
| INV6 disambiguating attributes | An entity is always rendered with its id and distinguishing attributes. |
| INV7 three-valued | Unknown and stale are never treated as true (strong Kleene, plus CONDITIONAL verdicts). |
| INV8 safe on failure | Every missing signal takes its worst value; a late Jev answer is a veto; the default rows are PROPOSE, CLARIFY, FALLBACK. |
| INV9 data text cannot change the plan | Record text is typed `Untrusted<Text>` and never enters a model instruction, the grammar or a template. |
| INV10 no model value | A model selects a code-generated option or points at a span that code parses. No model token becomes a value or parameter. Slot-mode text from Haiku appears only between code-filled slots, gated, and as an optional alternative wording. |

**Consequence.** D1 cannot arise from the system's own reasoning; a false displayed fact needs a false record (A10) or a defect in deterministic code, and the latter is bounded by exhaustive property tests, golden files and a legal casebook, not by statistics. D3 cannot occur. D4 statements ("gibt es nicht", "0 Touren", "niemand kann übernehmen") are emitted only by code that computed them over complete indexes. A write may proceed on an UNKNOWN precondition only after an explicit, itemised acknowledgement in the preview; a FAIL blocks (integration decision ID-10, `04-alternatives.md` §11; `08-forms-writes-workflows.md`; tenant setting `block` available). Five sub-modes of D2 are excluded by complete detectors (an uncovered content token, a weak entity resolution, a non-existent identifier, context deciding across roles, a stale screen), conditional on the interface requirements U1–U6, which are test obligations.

### 5.2 Claim 2 — Silent misinterpretation is bounded per stratum

Requests are divided into ten strata observable at runtime (00 §6.5): S1 fresh view typed, S2 follow-up view typed, S3 navigation and meta, S4 form prefill (per binding rule), S5 single-write preview, S6 workflow start, S7 open-question interpretation, S8 voice reads, S9 voice writes and forms, S10 long-tail plans. Each stratum is in one of three modes: M0 (restate and confirm everything), M1 (Route L automatic), M2 (Routes L and J automatic). A stratum is promoted only by certificate and demoted automatically by monitoring.

**Certificate rule.** A stratum passes when

`U = CP_upper(k, n; δ) + η_U ≤ ε = 0.1%`

where CP_upper is the one-sided Clopper–Pearson bound for k errors among n accepted items of a sealed test split, and η_U bounds the gold errors that hide a system error. η_U comes from a full third annotation pass over the accepted, judged-correct sealed-test items; gold errors found there are corrected before the test. With about 9,000 accepted items per stratum and no gold error found in the third pass, η_U ≤ 0.033%, so at the first use of a split (δ₁ = 3.04%) 0 errors give U ≈ 0.072%, 1 error ≈ 0.093%, and 2 errors fail [C: `10-decision-and-certification.md` §6.5]. The difference ε − U is the change budget until re-certification. Sample sizes are planned at ε_int = 0.07% (4,279 / 6,776 / 8,992 accepted items for 0 / 1 / 2 errors).

**Conditions.** The Clopper–Pearson term holds at 1 − δ_k for the k-th use of a split (all uses together at 95%), and η_U at 95%, so the sum holds jointly with confidence at least 1 − δ_k − 5%: about 92% at a first use. A joint 95% is possible at about 9,850 accepted items per stratum for one error (about 7,880 for zero), a product-owner option (`10-decision-and-certification.md` §6.3). The bound holds if A10 (correct data), A14 (settled conventions), A15 (exchangeability) and the change discipline of `10-decision-and-certification.md` §11 hold. If any of them fails, Claim 2 gives nothing and Claim 1 still holds. Certificates are marginal over the stratum: a slice such as double negation can be worse inside a passing stratum; slices are monitored and alarmed, not certified.

**What it costs.** About 291,000 labelled requests and about 13,100 annotator hours before all strata graduate (11,700 for authoring and adjudication, about 1,420 for the third pass); the high-volume strata graduate first (`12-evaluation-and-operations.md` §6.3). Until a stratum graduates it runs in M0, which is correct but asks more often.

### 5.3 Claim 3 — Latency

Times are p99 sums under the assumed regime and medians or p95 under the measured regime (`11-latency.md`, which owns all deadlines). "Response" and "result" as defined in R1.

| Class | Route L (both regimes) | Route J, assumed | Route J, measured (German host) |
|---|---|---|---|
| C1 view | result 250 ms | result 340 ms | response (pending restatement) ≤ 470 ms; result 0.6–0.9 s |
| C2 navigation, C8 meta | result 230 ms | 340 ms | as C1 |
| C3 form | stated fields 239 ms; Bind-J fields 343 ms (assumed) or patched at 0.55–0.87 s (measured); pasted-prose suggestions 1.6–3.2 s (assumed), about 1.6–2.5 s (measured), deadline 3.3 s | | |
| C4 preview | 270 ms single, 350 ms bulk ≤ 100 | 340 / 350 ms | as C1 |
| C5 workflow start | 260 ms | 340 ms | as C1 |
| C6 open question | structured and complete answer 0.25–0.37 s | 0.34–0.46 s | ≤ 0.95 s (Jev deadline 700 ms) |
| C7 unusual, in scope | acknowledgement 250 ms; local proposal 335 ms; Haiku proposal 1.7–3.4 s (assumed), 2.0–2.9 s (measured medians); hard deadline 3.49 s, then FALLBACK | | |
| C9 out of scope | refusal 205 ms | | |

**What is proven.** Under the assumed regime every class meets its constraint with at least 150 ms of headroom, conditional on the engineering budgets A3–A8 and A13, which are requirements on the implementation and are benchmarked before launch. Every [E] figure on the C1 path can double and the result stays at 470 ms. Under the measured regime, Route L is unchanged, every request gets a rendered response by 470 ms, and open questions meet the 1.0 s structured target and the 3.5 s limit without any Haiku call.

**What is not met, stated plainly.** Under the German-host Jev measurement, a request that only Route J can accept gets its *result* at about 0.6–0.9 s (0.59 s at the median with a 250 ms typing lead, 0.84 s without). It sees a pending restatement ("Verstanden als … · wird geprüft", no button) by 470 ms, and the result replaces it automatically if the Jev veto passes in time for D_J = t_submit + 1.0 s, the deadline by which the result is rendered (the Jev answer must arrive by t_submit + 0.87 s); a veto or a miss of that deadline turns it into a PROPOSE (decision ID-1; tenant option `hold_restatement` keeps tap-to-apply). This share is estimated at about 20% of fast-class requests at launch and about 10% after six months [E]. It is an R1 latency miss for that share, not a correctness risk. Three levers close it (`11-latency.md` §3.5): graduating the stratum to Route L, distilling the Jev veto into LV, or a Jev endpoint that meets 0.15 s from Germany. **C7 at p95 is not proven** under the measured regime, because no Haiku p95 is published; the deadline turns the unknown tail into FALLBACK, never into a guess.

### 5.4 Claim 4 — The question and fallback budgets (conditional)

D5 and D6 are the price of Claim 2. `10-decision-and-certification.md` §12.3 proves that the budgets hold if and only if

`(B1)  a·(1 − m) + p + q_J·(1 − (1 − v)·π) + t·s ≤ 0.10`
`(B2)  t·(1 − s) + f₀ ≤ 0.05`

where q_J is the share eligible only for Route J, v its veto rate and π the probability that Jev arrives in time; a is the genuinely ambiguous share and m the part of it settled by inline pickers before submit; p the single readings that fail a gate; t the long tail with proposal rate s; f₀ direct fallbacks. With ID-1, π ≈ 1 also under the German-host fit (the window to D_J is about 0.81 s against a median of 0.65 s and a narrow distribution).

With the estimates of `04-alternatives.md` §8.2 (all [E]): the fallback budget holds in every scenario (4.4% at launch, 1.2% after six months). The clarification budget fails at launch (about 21.6% asked) and holds after six months only with pickers (10.8% without, about 8.3% with m = 0.5) [C]. **None of these inputs is measured** for German dispatcher traffic. The M0 pilot measures them first (`12-evaluation-and-operations.md` §6.2). No lever on (B1) touches ε.

---

## 6. Proof map

| Requirement | Mechanism | Where | Status |
|---|---|---|---|
| R1, R2 | Route L without vendor models; speculation before submit; absolute deadlines; pending restatement for Route J | 02 §4, §9; 05; 11 §3–§5 | Proven under the assumed regime, conditional on A3–A8, A13. Under the measured regime: response proven; Route-J-only results miss (§5.3). |
| R3 | Deterministic engines over a feasibility kernel; template realiser; disruption pre-answering | 09; 11 §6 | Proven in both regimes (≤ 0.95 s), conditional on A8. |
| R4 / D1, D3, D4 | INV1–INV10 | 00 §3, §6.4; 08; 09; 10 §12.1 | By construction, conditional on A10, A11 and tests of deterministic code. |
| R4 / D2 | Reading enumeration, convention book, independent witnesses, eliminations, Route L/J decision, certificate per stratum | 03; 05; 06; 07; 10 | Statistically bounded at 0.1% per stratum (Claim 2), conditional on A10, A14, A15. |
| R5 | Interface requirements U1–U6; grounding with match kinds and confusable sets; typed-homophone rule; voice lattices | 00 §6.6; 06; 05 | U1–U6 are test obligations; recall per error class measured. |
| R6 | Catalogue K with a frame per action; bindings; DSL for the long tail | 03; 08; 09 | Coverage check at build time; rare write phrasings fall back to a prefilled manual form at launch (the DSL has no write plans). |
| R7 | Challenge catalogue; convention book; JOIN and CLARIFY; traces of the adversarial corpus | 00 §2; A; 07; 13 | Traced item by item in 13; residual gaps listed there. |
| R8 | INV8; deadlines; circuit breakers; shedding order; mode demotion | 02 §9; 11 §10–§12; 12 §7 | By construction; fault-injection tests. |
| D5, D6 budgets | (B1), (B2) | 10 §12.3 | Proven as conditions; whether they hold is measured in the M0 pilot. |

---

## 7. What the blueprint does not claim

1. **A zero error rate for interpretation.** D2 is bounded, not excluded. At 200 requests per day a dispatcher sees at most about one silent misinterpretation per week at the bound, and each is visible in the chips and undoable with one action.
2. **That the bound holds before certification.** Until a stratum graduates it runs in M0. The pilot is correct and slower to use.
3. **That the budgets hold at launch.** They probably do not (§5.4).
4. **That Route J results meet 0.5 s under the German-host latency.** They do not (§5.3).
5. **That Jev adds accuracy in German.** No German measurement exists. The design is correct without Route J and only slower to graduate.
6. **That the gold is right.** η_U is measured, not assumed; the existing corpus shows about 1% conflicting gold, so the convention book must be settled first (A14).
7. **That an unmeasured [E] figure is a fact.** Every [E] has a named measurement in `12-evaluation-and-operations.md` §5 or `11-latency.md` §13.

---

## 8. Document map and reading order

| File | Content |
|---|---|
| `00-challenges.md` | The formal problem model (request, plan language L, responses, judge, error classes), the challenge catalogue CH0–CH26, invariants and proof obligations; §6 holds the v2 amendments that the later sections implement. |
| `01-overview-and-claims.md` | This file. |
| `02-architecture.md` | Components, data flow per class, what runs when, interfaces, deadlines, degradation, caching, isolation of text from data. |
| `03-plan-language-and-responses.md` | The plan language L, edit operations, form-plan states, the response types and their exact effects. |
| `04-alternatives.md` | The alternatives considered (six approach families, five full proposals), their comparison, the merge record (§9) and the product-owner decisions (§10). |
| `05-understanding.md` | The understanding pipeline UP0–UP6: lattice, construction grammar, reading enumeration with over-generation, conventions, witnesses, the tractability certificate, the residue path. |
| `06-grounding.md` | Entity and value grounding: match kinds, confusable sets, partial identifiers, typed homophones, places, voice. |
| `07-dialogue.md` | Context, follow-ups, references, clarification design, inline pickers, session bindings, undo. |
| `08-forms-writes-workflows.md` | Form binding classes Bind-R, Bind-J, Bind-H; previews and dry runs; preconditions; workflows; compound requests. |
| `09-open-questions.md` | Engines, the feasibility kernel, the answer graph, generators, freshness, narration, slot-mode drafts. |
| `10-decision-and-certification.md` | DEC step by step, the Jev bundle, modes, strata, certification, conformal option sets, monitoring, change management, the correctness and budget theorems, honest limits. |
| `11-latency.md` | Stage budgets, both regimes, deadlines, tails, load and degradation. |
| `12-evaluation-and-operations.md` | Evaluation assets, gold authoring, third pass and η_U, the measurement plan, rollout, operations, staffing. |
| `13-traces-and-gaps.md` | The adversarial corpus traced through the design, item by item, with the gap matrix. |
| `A-convention-book.md` | The convention entries (FIXED, SOFT, TENANT, ALWAYS-CLARIFY), conflicts and gold corrections. |
| `B-evidence-register.md` | Every external fact used, with its source and reliability. |

Reading order for a reviewer: this file; `00` §1 and §6; `02` §1; `10` §12; `11` §3; then the section for the class of interest. The arguments against simpler designs are in `04`.
