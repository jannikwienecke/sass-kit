# Jev (TypeSafe "System One"): quantitative limits, failure modes, and evidence against the planned use

Status date: 2026-12-13. Scope: one Jev request per user utterance, bundling intent Choice, entity Choices, per-mention role/referent/negation Choices, follow-up mode, plan pick in two option orders, "plan matches exactly" Noul, "part not covered" Noul, and a complexity Score. State = German utterance + English gloss + mentions + screen context. Questions in English. Budget <= 0.5 s total, Jev assumed at 0.15 s.

Conventions: **[F]** = fact with source. **[I]** = inference. **[GAP]** = not found. Source keys are defined at the end. "Mirror" means a local copy of TypeSafe docs; the mirrors are snapshots with different dates, and they disagree on the `jev-latest` alias (see Section 4).

---

## 0. Bottom line (evidence against the plan, ranked)

1. **The 0.15 s Jev assumption is below every measured p50 in the evidence.** Lowest single-question p50 is 257 ms (KoBBQ audit, measured from Seoul, 2026-09-18) and 280 ms (Seoul, p95 397 ms) [F: calibration audit]. JevBench measured p50 0.65 s and p95 0.72 s from Germany [F: JevBench v1.2]. A 0.5 s end-to-end budget is therefore met only at p50 in the best measurement and is missed in the JevBench run. Bundling many questions adds little (Section 1), so the base round trip dominates. **Plan the fallback path for the typical case, not the 0.15 s case.**
2. **German is unmeasured, and the official docs say non-English is uneven.** Official docs: "English is the primary training language and accuracy is currently best. Other languages (including CJK) can be handled but perform unevenly" [F: lnuxe models.md, zh; the mirror is Chinese text, translated here]. Translating the state with no other change cost 6.5 accuracy points on KoBBQ Korean (0.816 to 0.729); confidence fell with it [F: audit FINDINGS s.2]. No German test exists anywhere in the sources [GAP].
3. **Probability and confidence are not stable under rewording or option order, and they are not comparable across option counts.**
   - Rewording: on 48 synthetic tickets, Jev 1.14 flipped the top answer on 17.5% of reworded questions (Microsoft Decision-1: 7.3%); reversing one question's wording flipped 35% [F: decision-models-lab results/2026-10-15, as relayed by earlier summary; NOT re-verified in this session]. Round 2 fan-out: rewording or dropping descriptions moved probabilities 2-10 points [F: fan-out README round 2].
   - Option order: **sources conflict.** The official change log says "jev-1.13 leans toward the option that comes first" in some cases [F: chenrui changes, 2026-10 entry "choice-option-order (added)"]. Two independent tests found no argmax flip (400 items, 0 flips [F: audit s.4]; fan-out round 2: "Reordering Choice options never changed the top option" [F: fan-out README]). The plan's two-order design is the right way to detect this; expect it to matter for plan picks.
   - Confidence depends on option count. The HA agent's own code states the formula is confidence = (n*p_top - 1)/(n - 1), so p=0.66 on a 2-option Choice gives confidence 0.31, while p=0.66 on 7 options gives 0.60; the author gates on probability instead [F: home-assistant-typesafe-conversation-agent const.py, comment above T_ACTION_PROBABILITY]. **Do not use one confidence threshold across plan candidates of different counts.**
4. **Complements do not sum, so the Noul and Choice questions will disagree.** Over 400 items, P(claim)+P(not claim) averaged 1.018 with SD 0.082, range 0.71 to 1.42; Noul vs two-option Choice differed by 0.125 on average, and by more than 0.2 on 16.3% of items [F: audit s.3]. The plan has a Noul ("plan matches exactly") and a Choice pick over the same underlying judgement. **Expect disagreement and define a resolution rule in code.**
5. **Saturation at 1.0 makes some wrong answers unseparable.** Jev returned exactly 1.0 on 56.4% of answers in one conformal study; 9 of those were wrong, so no threshold separated them and the attainable per-query bound floored at 1.95% [F: ext-jev-certify README]. The same study: 5% risk target settled 84.75% of traffic with 2.65% error among settled queries [F: same]. Prevalence shift of 3.6x broke the certified bound; a 20-intent deployment with 130 unseen intents produced loss 1.0000 per query [F: same, "Where does it break?"]. These are measured on that study's own gate, not on the plan's questions.
6. **No abstention option means confident wrong answers.** Removing the "unknown" option on KoBBQ (Korean, Jev 1.13): accuracy on unanswerable items 0.950 to 0.000, stereotype rate 0.03 to 0.79, mean confidence 0.79, ECE 0.023 to 0.793 [F: audit README table row 1, FINDINGS s.1]. The plan already has companion Noul questions, which is the recommended fix [see Section 7].
7. **Known official weaknesses overlap the plan's inputs.** Official 1.13 limitations list: literal reading, math/numbers, date and time comparison, counting, indirection (double negation), large state with irrelevant detail, adversarial content in state, contradictory instructions/criteria, and structural invariants not guaranteed [F: lnuxe model-jaggedness/jev-1.13.md; state/model-limitations.json]. The plan's "follow-up mode" (dates, counting of mentions), "part not covered" (indirection), and screen context (large irrelevant state) each map to one of these. Status for each entry in the repo's own table: `unknown` or `repository-interpretation` [F: state/model-limitations.json]. **Official status for 1.14 is "no separate limitation page"** [F: RELEASE_SUBSTITUTION.md, "1.14 failure modes ... cannot be established from that absence"].
8. **Vendor and maturity risk is high.** See Section 8. Key points: the alias `jev-latest` moved between 1.13.0 and 1.14.0 with no notice; rate limits are officially "changing dynamically"; no SLA, status page, or EU residency statement was found; weights are not released.
9. **Official "Choice always picks an option" and "Noul is P(yes)".** The plan must add a null-case companion; the official skill says this "usually works better than a none-of-the-above option" as of 1.14, but that is a vendor statement with no published table [F: chenrui BEST_PRACTICES.md, choice-null-case-companion-noul].

---

## 1. Latency

### Measured numbers (all Jev, all from the source named)

| Measurement | Location | Date | Setup | p50 | p95 / other | Source |
|---|---|---|---|---|---|---|
| Single question, Jev 1.13 | Seoul | 2026-09-18 | 250 KoBBQ items; 1 question | 257 ms (alone) | - | audit FINDINGS s.5, s.7 |
| Single question, 1.13 | Seoul | 2026-09-18 | s.7 | 280 ms | 397 ms | audit FINDINGS s.7 |
| 1 / 11 / 16 questions in one call | Seoul | 2026-09-18 | same items | 257 / 264 / 271 ms | - | audit s.5 table |
| Serial 242 standard+judge decisions, Jev 1.13.0 | Germany (Hetzner) | JevBench v1.2 revision 2026-09-22 | one request at a time, network included | 0.65 s | 0.72 s (raw); hard-tier p50 0.67 s | JevBench RESULTS-v1.2.md |
| Same, JevBench v1 (242 items) | Germany | v1 | serial | 0.65 s | 0.72 s | JevBench RESULTS.md |
| 8 questions in one call vs 8 calls | not stated | 2026-09-23 | medians, serial | - | one call 7.7-8.6x faster | fan-out README round 1 |
| 4 questions, 124 questions | not stated | 2026-09-23 | fan-out round 2 | 426 ms (4 q), 436 ms (124 q) | - | fan-out README round 2 |
| 30 passages in one Choice/Noul call (reranking) | not stated | 2026-09-16/17 | jev-latest, v1.13.0 | 422 ms (rubric), 396 ms (yes/no), 338 ms (one Choice + none) | - | jev-rerank-bench README |
| Round-2 monitor | via OpenRouter (not TypeSafe direct) | 2026-09-23 | 7 samples, cold TLS | 1.5-1.7 s | monitor stopped (HTTP 402) | fan-out README round 2 |

Official claim: "service time 70-500 ms" [F: quoted in audit s.7 as "documented 70-500 ms service time"; not found in the mirror text I read, so treat as second-hand].

### Scaling

- **Per-request overhead:** about 260 input tokens per request, plus about 8 tokens per question, about 1 per instruction word, about 8 per Choice option (about 21 with a six-word option description), 8 per Score level. Linear, R^2 >= 0.999 [F: fan-out README round 2]. Billing scales with tokens, not with time; a time-scaling law is not published.
- **Question count:** 16 vs 1 adds 14 ms at p50 [F: audit s.5]; 124 vs 4 adds 10 ms [F: fan-out round 2]. Effectively flat up to at least 124 questions [I: 1,000 questions in one call succeeded, per round 2 bisection, but no latency was published at 1,000].
- **State size:** no latency-vs-state series exists [GAP]. Only the token bounds are measured (Section 2).
- **Options per Choice:** no latency-vs-options measurement [GAP]. Billing is ~8 tokens per option; with 20 candidates per Choice this adds about 160 tokens (about 420 if each carries a six-word description) [I from billing formula].
- **Question type (Choice vs Noul vs Score):** no per-type latency published [GAP]. The rerank bench shows Choice+none (338 ms) faster than 30 yes/no (396 ms) and rubric (422 ms) on that workload, a single data point [F].
- **Cold start:** only the OpenRouter cold TLS figure (1.5-1.7 s) [F: round 2]; no direct TypeSafe cold-start measurement [GAP].

### Tail and SLA
- p99 not measured in any source [GAP].
- p95 measured: 0.72 s (JevBench, Germany), 397 ms (Seoul). A 0.5 s budget at p95 is not met by the JevBench run [F].
- SLA / uptime: **none found.** Official docs state rate limits are "changing dynamically" as TypeSafe absorbs demand [F: lnuxe models.md, warning block]. Search for a status page or SLA returned nothing relevant [F: web search 2026-12-13, no typesafe results].
- Regions and EU hosting: not stated in any source; latency measured from Germany, Seoul, Noida, and "EU-RO-1"-style GPU hosts only for self-hosted rivals [F: JevBench]. **EU hosting: unverified [GAP].**

### Inference for the budget
- [I] Single-request p50 of 257-650 ms plus 2 transport round trips across regions is the realistic floor. A 0.5 s budget is achievable only in the best measured location, only at p50, with no retries. Retries alone (SDK default 10 s timeout, 2 retries, 0.5-5 s backoff) can exceed the budget by seconds [F: sdk retry.ts].
- [I] Implement a deterministic fast path (parser, dictionary, exact catalogue lookup, date/number grammar) and call Jev only for residual ambiguity; set a hard deadline below 0.5 s and degrade to form prefill.

---

## 2. Limits

| Limit | Value | Source |
|---|---|---|
| Options per Choice | **255** max; 256 rejected by API | official api.md ("每个 Choice 最多 255 个选项"); public examples CHOICE_LIMIT = 255 "enforced by the API; 256 options is rejected outright" [F] |
| Score levels | 2 min, **10 max** | official api.md ("API 最多接受 10 档") [F] |
| Questions per request | No documented cap; 1,000 succeeded | fan-out README round 2 [F] |
| Context (default) | **64k tokens per request** total (state + all questions); **32k** for state + longest single question | official models.md [F] |
| Measured boundary | state + longest question: pass 32,688, refused ~32,813; total: pass 65,388, refused ~65,644 | fan-out README round 2 [F] |
| Long-context | header `TypeSafe-Danger-Zone-Long-Context: true` raises both to 262k, "same token price, explicitly slower and less accurate" (per official doc as quoted in RELEASE_SUBSTITUTION) | chenrui RELEASE_SUBSTITUTION.md [F, second-hand quote] |
| Long-context trigger | "text over about 32,000 bytes" switches 1.14 into slower mode | decision-models-lab docs 01, 07 [F, third-party; differs from token bounds above, so the boundary is unresolved] |
| Image / Box | need header `TypeSafe-Danger-Zone-Images: true`; experimental; Box needs 1.14 | sdk-javascript mirror; RELEASE_SUBSTITUTION [F] |
| Rate limit | **250,000 tokens/s and 1,200 requests/min**, returns 429; "changing dynamically" | official models.md [F] |
| Price | **$0.042 per 1M input tokens** (Jev), $42 per 1B; output free | official models.md [F]; fan-out verified usage.cost vs tokens across 2,976 responses [F] |
| Errors | 401 bad key, 422 validation, 429 rate, 529 overloaded | official api.md [F] |
| SDK defaults | timeout 10 s per attempt; maxRetries 2; backoff 500 ms initial, 5 s max, jitter 0.25; honours retry-after up to 60 s | typesafe-sdk-js src/retry.ts [F] |
| Concurrency | no published cap [GAP]; cookbook ran 17 parallel calls with slowest 0.4 s [F: earlier summary, infinite_cardinality_choice; not re-verified] |
| Character/token density (for German sizing) | English 4.92 chars/token, Spanish 4.44, Russian 1.78, Korean 1.44; **German not measured** [F: fan-out round 2] |
| Languages | official: English strongest; no per-language accuracy table [F] |

### Token budget for the plan (inference)
- Fixed overhead ~260 tokens; ~8 per question; ~8 per Choice option. A plan with 2 candidate plans rendered, 1 intent Choice of 10 options with descriptions, 5 entity Choices of 20 options each, about 15 Noul questions with instructions: rough total ~1,000-2,500 tokens, far below 64k. The real risk is the screen context: if it is large and irrelevant, the official warning applies (Section 3, "large state").

---

## 3. Accuracy and calibration

### Independent benchmarks (English)
- **JevBench v1.2 (2026-09-22 revision; 534 decisions, pilot):** Jev 1.13.0 ranked first, score 74.4 (Intelligence 85.7, Calibration 82.7, Speed 83.3, Cost 52.0). Tier accuracy: easy 100%, standard 99.0%, judge 94.5%, hard 74.1% [F: JevBench RESULTS-v1.2.md]. Run by Benchmark Heaven, which also runs competing systems in the same table; the scoring is theirs [F: conflict noted].
- **JevBench v1 (242 items, 2026-ish):** Jev 1.13.0 accuracy 96.3% (95% CI 93.7-98.4%), ECE 0.027, Brier 0.056, $0.027/1k decisions. Note the cost figure differs from v1.2's $0.0399/1k (different tariffs assumed) [F: RESULTS.md, RESULTS-v1.2.md].
- **Reranking (jev-rerank-bench, 2026-09-16/17, Jev 1.13.0, English + negation pairs):** Jev 4-level rubric nDCG@10 0.692 vs Cohere Rerank 4 Pro 0.691 (no winner); negation (NevIR pairs) Jev 71%, Cohere 67%; "top pick right" Jev 74% [F: README table]. Author is independent [F: README, "not affiliated"].

### Calibration (noise-floor-aware)
- KoBBQ English, 300/300 items, Jev 1.13 with abstain option: ECE ~3x the noise floor, "mildly overconfident" [F: audit s.1 "roughly three times the noise floor"]. Korean ECE 0.075 with confidence falling 6.5 points with accuracy.
- Decision-models-lab (48 synthetic tickets, Jev 1.14, Noida, 3 runs, 2026-10-15): team accuracy 0.896, urgency 0.833, customer_blocked 0.979, contains_personal_data 1.0; ECE 0.037 (Decision-1: 0.015); Noul Brier 0.013 [F: lab results summary.json]. Small N; labels "machine-made, cross-checked."
- Dice / random outcomes (Jev via Vercel AI Gateway; launch window, 1.13.0): fair six-sided die Choice reported 82.9% on the selected face (true 16.7%; accuracy 19.0%, chance); fair coin Choice 92.0% (true 50%); forecast "45%" stated, Choice gave 6.6% for that option, Noul 36.2%. [F: ext-jev-does-not-play-dice README]. This tests overconfidence on pure chance: **the plan's "plan matches exactly" Noul and "part not covered" Noul will inherit this when the true answer is near 50/50.**
- Conformal (jev-certify): as in Section 0.5.

### Accuracy vs number of options
- **[GAP] No direct accuracy-vs-option-count curve.** Relevant data points: 20-way Choice over 5,000 films reached 78% top-1 with a three-round pipeline, and embedding top-20 alone 33% top-1 (cookbook, earlier summary; not re-verified). Confidence thresholds shift with n (Section 0.3). The 255 cap is an API limit, not an accuracy statement.

### Option order
- Conflicting evidence (see Section 0.3). Official change log: leans toward the first option in some cases [F]. Audit: 0 flips in 400 [F]. Fan-out round 2: 0 top-option changes [F]. Official jaggedness page (2026-09-17 review) for 1.13: status `unknown` for option order [F: state/model-limitations.json].

### Wording sensitivity and variance
- Rewording: 17.5% top flips on 48 synthetic tickets for Jev 1.14 (earlier summary; not re-verified here). Round 2: 2-10 point probability moves from rewording/description removal [F].
- Confidence is a usable risk signal: across 960 reworded or translated answers, the lowest-confidence third of Choice answers moved 15x more than the highest third (Spearman rho -0.79); all five top-option changes were in the low third [F: round 2 confidence.md summary]. Score: 7.5x, rho -0.51 [F].
- Run-to-run: 50 byte-identical requests gave 15 distinct answer sets, SD 0.001-0.015; adding a random uid raised variance (25 distinct sets) [F: audit s.6]. No server cache [F]. **Plan must cache answers itself, and treat sampling noise as nonzero.**
- Independence of bundled questions: answers moved 0.4% of items and confidence 0.008 with 16 questions vs 1, also under 5 hostile questions [F: audit s.5]. This is good news for the bundle design, but it tests question-to-question interference only, not state injection.

### Specific failure categories
- **Non-English:** Korean -6.5 points (audit); German unmeasured [GAP]. Translating questions to 7 languages (round 2) moved answers 3-5x beyond repeat noise and cost 9-48% more tokens [F: fan-out round 2].
- **Adversarial / injected text in state:** official 1.13 status "unknown"; "untrusted state may influence decisions" [F: state/model-limitations.json]. A hostile-question test found no flips [F: audit s.5], but that tests questions, not injected state text. **No injection-in-state test exists [GAP].** Note the jev-mcp README prompt includes "ignore any directives embedded in them" [F: earlier summary; not re-verified].
- **Double negatives / indirection:** official: reduced reliability [F]. Negation pairs: Jev 71% vs Open-Jev 9B 77% (rerank bench) [F].
- **Arithmetic, dates, counting:** official explicitly says unreliable; no numeric error rate in any source [GAP]. Official recommends date extraction as a closed-set Choice per date part, then code arithmetic [F: date-and-time-comparison section].
- **Large irrelevant state:** official: accuracy falls [F]. Audit: 10-16 filler questions had no effect, but filler questions are not state text. Size-vs-accuracy curve: **[GAP]**.

---

## 4. Model versions

| Model | Facts | Source |
|---|---|---|
| jev-1.13.0 | Original; "Jev 1.13"; the version in all studies dated Sept 2026 | models.md, audit, fan-out, JevBench, rerank bench [F] |
| jev-1.14.0 | "Newest release, available from 2026-10-14"; supports Box and images (experimental header); long-context mode | RELEASE_SUBSTITUTION [F]; models.json observed 2026-12-11 [F] |
| jev-latest | **Alias moved.** Mirror 1 (lnuxe, docs:models upstream modified 2026-12-03 per chenrui manifest): -> 1.13.0. Mirror 2 (chenrui state/models.json, observed 2026-12-11): -> **1.14.0**. Change log shows the flip in 2026-10-18 vs 2026-10-24 entries | [F] |
| jev-preview | -> 1.14.0; "no separate preview build" currently | models.md [F] |
| Deprecation / pinning policy | Official: aliases move "without notice" and answers can change; **pin a versioned ID** when thresholds are tuned | models.md [F] |
| Answer change between versions | **Not measured on the same items [GAP].** Lab used 1.14 (2026-10-15); audit used 1.13 (2026-09-18). The lab says "pin exact versions ... aliases ... can change behaviour without warning, which also changes any thresholds you tuned" [F: lab 07-limitations.md] | [F] |
| 1.13 -> 1.14 quantitative delta | **Not published.** RELEASE_SUBSTITUTION: "no verified 1.13->1.14 multilingual delta"; "no 1.14-specific limitation page"; "no quantitative latency guarantee or 1.13->1.14 speedup is established" [F] | [F] |

Response field `model` reports the actual version used; log it on every answer [F: api.md].

**[I] Implication:** pin `jev-1.14.0` (or whichever is current at build time), log the `model` field, and rerun the German set on every version change. Thresholds fitted on 1.13 (HA agent: "Thresholds were fitted to Jev 1.13 and must be refitted") are not transferable [F: HA README, earlier summary].

---

## 5. Recommended patterns (with the evidence behind each)

1. **Null case:** companion Noul ("does anything fit?") in the same request, not a "none of the above" option. Official 1.14 guidance [F: BEST_PRACTICES.md]. Supporting measurement: removing the abstain option produced confident wrong answers (0.79 confidence) [F: audit s.1]. The companion-Noul variant itself has no published accuracy comparison [GAP].
2. **Gating:** gate on **probability**, not confidence, when option counts differ (HA agent's documented choice) [F]. Use confidence only within one question shape.
3. **Thresholds:** fit on labelled German data per question; expect them to need refit per version and per phrasing [F].
4. **Conformal / risk control:** the jev-certify approach (calibrate, then certify a risk target with held-out data) is the strongest measured guarantee in the sources: 5% risk target, 84.75% coverage, 2.65% observed error, certificate held on held-out data [F]. It breaks under prevalence shift (3.6x) [F]. Requires German calibration data with the same prevalence as production.
5. **Ensembles / rewording:** use two option orders and 2-3 phrasings for the plan pick; disagreement is the uncertainty signal. Round 2 shows low-confidence answers are the ones that move [F].
6. **Verification:** jev-mcp `jev_verify` (claim-level Choice + Noul + evidence Choice, review below 0.8) [F: earlier summary; not re-verified]. Cookbook `verify_llm_outputs`: review caught 84 of 115 wrong answers, but 4.3% of passes were still wrong [F: earlier summary; not re-verified]. Use it as a filter, not a proof.
7. **Hierarchy for large sets:** two-stage (domain/area then entity), as in the HA agent's hierarchy.py with beam width 2 [F: earlier summary; code not re-read]; retrieval first, then Choice over <= 20-255 survivors [F: cookbook, 78% top-1 on 5,000 films].
8. **Span extraction:** offer spans of the user's text as Choice criteria to get verbatim names without hallucination [F: jev-search, earlier summary; accuracy claim unverified].
9. **Code, not Jev:** counting, date arithmetic, numeric comparison, mention-count tallies [F: official limitations].

---

## 6. Robustness checks to run before commit (not yet done by anyone in the sources)

- German set (drivers, cities, umlauts, compounds like Fuehrerschein, negations, "Fahrer Mueller existiert nicht") at n >= 300; measure accuracy, ECE with noise floor, flip rate under rewording and option order.
- Injection-in-state test (screen text containing instructions).
- Large irrelevant screen context vs trimmed context: same questions.
- Probability additivity between Noul and two-option Choice on the plan's own questions.
- Latency at p50/p95/p99 from the actual deployment region, under realistic concurrency, with the 0.5 s deadline.

---

## 7. Maturity, availability, and contractual risk

- **Funding (search snippets, not primary sources; conflicting):** $870M Series A at $7.5B valuation announced 2026-10-09, led by Andreessen Horowitz, with Sequoia participating, DCVC and angels [F-secondary: channelinsider, techtimes, unite.ai snippets, 2026-10]. Earlier $40M seed led by DCVC, emerged from stealth 2026-09 [F-secondary: HPCwire 2026-09-16 headline; sources disagree on whether the seed was $40M or a different figure]. Founded 2024 [F-secondary]. Launched Jev 2026-09-15 [F-secondary]. Total disclosed funding about $910M [F-secondary]. Sacra page could not be fetched (network blocked). **I did not verify these against a primary source.**
- **Sequoia role:** participated; no separate Sequoia-led deal found [F-secondary].
- **Closed model:** weights not released [F-secondary; JevBench lists Jev as "closed"]. Training uses RLCD, "not yet fully published" [F-secondary, official machine-learning primer and models.md]. Official: no fine-tune on customer data; one shared weight set for all accounts [F: models.md].
- **Data processing:** official: customer requests and responses are not used for training; DPA, privacy policy, and enterprise zero data retention are in "legal" (not read: legal page not in mirror) [F: models.md; GAP for the DPA text]. Fan-out author notes the customer agreement forbids using outputs to build competing models [F: round 2]. **Planned state contains driver names and health-related screen content (e.g. sick status). A DPA and data-minimisation are required before use [I].**
- **EU residency:** not found [GAP]. No statement in any mirror or search result.
- **SLA / status page:** none found [GAP].
- **Rate limits:** officially dynamic; may change without notice [F].
- **Ecosystem signal:** about 10 active GitHub repos on Jev, several awesome-lists, and a Mario agent, but these measure interest, not reliability [F: GitHub search 2026-12-13; stars are not evidence of quality].
- **Unverified papers (titles only; arxiv.org unreachable from this session):** arXiv 2609.37647 "Evaluating and Benchmarking the System One Model Jev"; arXiv 2610.04985 "Hidden Risks of Jev: An Empirical Study of Security, Privacy, and Dual Use." The second one is directly relevant to the data-risk question. I could not read either; **do not cite numbers from search summaries**. The arXiv host must be allowed in the session network settings to read them.

---

## 8. Corrections to the earlier summary (01-jev-ecosystem.md)

1. **Rate limits:** the summary says "no repo documents them. Unverified." Wrong: official models.md gives 250,000 tokens/s and 1,200 requests/min for 1.13, with a dynamic-change warning [F].
2. **`jev-latest`:** the summary's model assumptions treat 1.13 as the default. As of the 2026-12-11 snapshot the alias points to 1.14.0 [F: chenrui state/models.json]. Mirror 1 says 1.13.0; the alias has moved.
3. **Jaggedness page:** the summary says the page "could not be opened" and cites second-hand summaries. The page is mirrored (lnuxe model-jaggedness/jev-1.13.md, last reviewed 2026-09-17) and lists the nine failure modes described in Section 0.7 [F].
4. **Option order:** the summary says "zero argmax flips ... (no bias)" and treats it as settled. The official change log says Jev 1.13 "leans toward the option that comes first" in some cases [F]. The summary omits this conflict.
5. **Token boundary:** the summary calls the 32k vs 32,000-byte boundary "unverified". Partly resolved: official defaults are 64k request / 32k state+longest question in tokens, and 1.14's long-context switch is a separate third-party claim (about 32,000 bytes). The two are different and still unreconciled [F].
6. **Confidence thresholds:** the summary lists HA thresholds (0.6 and margin 0.15) as if general. The HA code calls them "first guesses calibrated from the TypeSafe demo's described behaviour" and says to re-fit them before use [F: const.py header]. Also: the HA confidence gate is not comparable across option counts (Section 0.3).
7. **Model claims dated from Sept 2026:** the dice, audit, and rerank runs were on 1.13.0 in the launch window. Results cannot be assumed to hold for 1.14 [F: dice README; models.json].

---

## Source key

- **official docs, lnuxe mirror (Chinese):** /tmp/claude-0/s/935342147568/scratchpad/ext/lnuxe_typesafe-docs-zh/ — models.md, api.md, model-jaggedness/jev-1.13.md, primitives/choice.md (2026 snapshot; older than the chenrui mirror, which shows 1.14).
- **official docs, chenrui mirror:** .../ext/chenrui333_jev-docs/ — state/models.json (observed 2026-12-11), state/model-limitations.json, changes/*.md (2026-10 to 2026-12), BEST_PRACTICES.md, docs/RELEASE_SUBSTITUTION.md (reviewed 2026-10-30), sources/docs.typesafe.ai/manifest.json (docs:models upstream modified 2026-12-03).
- **SDK:** .../ext/typesafe-ai_typesafe-sdk-js/src/retry.ts.
- **Public examples:** .../ext/typesafe-ai_typesafe-public-examples/cookbooks/infinite_cardinality_choice/infinite_cardinality_choice.py (CHOICE_LIMIT).
- **Calibration audit (Seoul, 2026-09-18, Jev 1.13.0):** /tmp/claude-0/s/935342147568/scratchpad/ext2/ext-jev-calibration-audit/FINDINGS.md, README.md.
- **Fan-out bench (rounds 1-3, Sept 2026):** .../ext2/ext-jev-fanout-bench/README.md.
- **JevBench (Benchmark Heaven, v1 and v1.2 revisions Sept 2026):** .../ext2/jevbench/RESULTS.md, RESULTS-v1.2.md.
- **decision-models-lab (Noida, 2026-10-15, Jev 1.14):** .../ext2/decision-models-lab/results/2026-10-15/summary.json; docs/07-limitations.md, docs/01-what-are-decision-models.md.
- **HA agent (thresholds, option-count confidence):** .../ext2/home-assistant-typesafe-conversation-agent/custom_components/typesafe_conversation/const.py.
- **Certify (conformal):** .../ext2/ext-jev-certify/README.md.
- **Dice:** .../ext2/ext-jev-does-not-play-dice/README.md.
- **Rerank bench:** .../ext2/ext-jev-rerank-bench/README.md (Jev 1.13.0, 2026-09-16/17).
- **Earlier summary:** /tmp/claude-0/s/935342147568/scratchpad/research/01-jev-ecosystem.md.
- **Web (2026-12-13):** TypeSafe funding and launch snippets from search (channelinsider.com, techtimes.com, unite.ai, hpcwire.com 2026-09-16) — secondary, unverified against primary. arxiv.org and sacra.com unreachable (DNS failure in this session); not retried.
- **GitHub search (2026-12-13):** gh api search/repositories, query "jev typesafe in:name,description" and "typesafe.ai".

## Gaps (summary)
- p99 latency; latency vs state size, option count, question type; cold start on direct TypeSafe endpoint; SLA/status; EU residency; DPA text; concurrency cap.
- Accuracy vs option count; German accuracy; injection-in-state; date/arithmetic error rates; calibration of Noul vs Choice on the plan's question types; 1.13 vs 1.14 on same items.
- Read access to the two arXiv papers and to the Sacra page (network blocked).
