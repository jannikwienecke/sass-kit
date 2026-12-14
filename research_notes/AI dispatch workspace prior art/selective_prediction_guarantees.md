# Selective prediction, calibration and statistical guarantees for "answer only when sure" systems

Status: research notes, December 2026. Scope: what error-rate guarantees an abstaining classifier or parser can give, sample sizes, shift behaviour, and recipes, with a verdict on the planned "several signals must agree" design.

## Access limits and how to read this file

- Most academic hosts were unreachable from this session: arxiv.org, ar5iv, aclanthology.org, transacl.org, proceedings.neurips.cc, proceedings.mlr.press, en.wikipedia.org, api.semanticscholar.org all returned DNS failures (ENOTFOUND). Author GitHub repos (geifmany/selective_deep_learning, aangelopoulos/conformal_risk, aangelopoulos/ltt, clinc/oos-eval, clinicalml/learn-to-defer) returned HTTP 403 "GitHub access not enabled for this session". Arxiv access needs to be allowed in the session's network settings before the primary sources can be checked.
- Consequence: most paper-level claims below rest on WebSearch snippets (secondary, abstract-level) and on the local audits. Background knowledge that I could not re-verify in this session is marked **[M]** (memory, verify before citing). Claims from snippets are marked **[S]**. Claims from local data are marked **[L]** with the file path. Inferences are marked **[I]**.
- Every claim from a primary paper should be checked against the paper before it goes into the blueprint.

## Summary and verdict on the planned design

- **No finite test set can certify "never wrong".** With zero observed errors in n accepted cases, the one-sided 95% upper bound on the error rate is about 3/n. Certifying 0.1% needs about 3,000 accepted labelled cases; a literal zero-error guarantee does not exist. The requirement must be restated as "accepted-error upper bound ≤ p at confidence 1−δ, measured on a stated distribution" (see Q6).
- **The planned signals are not four independent votes.** Three of the four signals (two Jev option orders, "plan matches exactly", "uncovered part") are queries to the same model on the same input. Their errors are correlated, so their agreement reduces error much less than the independence arithmetic suggests (see Q5, with numbers).
- **Jev's raw probabilities are saturated.** In the local CONFORMAL certify run, Jev returned top probability 1.0 on 234 of 460 calibration queries (51%) [L: ext2/ext-jev-certify/results/REPORT.md]. Ties at 1.0 set a resolution floor for risk control and make a probability threshold a poor gate. Use ranks, margins and the agreement pattern instead, and certify on those.
- **The 0.5 s budget is at risk.** Local measurements: Jev routing p50 0.37 s, p95 0.744 s [L: ext-jev-certify REPORT.md, measured on OpenRouter]; a second run from Seoul gave p50 280 ms, p95 397 ms for one question [L: ext2/ext-jev-calibration-audit/FINDINGS.md §7]. A p95 of 0.744 s already exceeds 0.5 s for a single call. Two sequential Jev calls cannot meet the budget; they must run in parallel, with the grammar parse in the same window.
- **Stronger alternative, recommended for the blueprint:** (a) make writes and workflow actions accept only when a deterministic, typed parse matches the schema and the user confirms a rendered preview; (b) for reads/filters/navigation, use a deterministic grammar or retrieval gate first and Jev only as ranker; (c) certify the accepted-error rate per action class with LTT/CRC on a stratified, recent, production-like labelled set, with a separate OOS class; (d) monitor with prediction-powered inference (PPI) on a small live label stream (local evidence: 25 hand labels gave a 95% interval width 0.102 vs 0.270 from labels alone [L: ext-jev-certify REPORT.md]).

---

## Q1. Selective classification with risk guarantees (Geifman & El-Yaniv 2017; SGR)

### Takeaway
Geifman & El-Yaniv (NeurIPS 2017) define selective classification as a pair (f, g) with a confidence-thresholded acceptance function g and a risk bound estimated on held-out data; the guarantee is probabilistic, uses a binomial-type bound on the selective risk, and needs held-out accepted samples in proportion to 1/target-risk. I could not re-read the bound's exact form in this session.

### Cited Findings
- The paper proposes constructing a selective classifier from a trained network, with a guaranteed risk level at a stated confidence; it reports guaranteed risk control on image benchmarks (CIFAR-10/100, ImageNet) and that thresholding the softmax response is a strong confidence measure for discriminatively trained CNNs — [S: Geifman & El-Yaniv, NeurIPS 2017, https://arxiv.org/abs/1705.08500 and https://proceedings.neurips.cc/paper_files/paper/2017/file/4a8423d5e91fda00bb7e46540e2b0cf1-Paper.pdf (snippet only)]
- Follow-up SelectiveNet (ICML 2019) states that the 2017 method derives a selective classifier from any confidence score function — [S: https://proceedings.mlr.press/v97/geifman19a/geifman19a.pdf (snippet only)]
- Authors released code for VGG-16 on CIFAR-10/100 with the risk bound — [S: https://github.com/geifmany/selective_deep_learning (listed in search; repo not readable from this session)]
- **[M]** The SGR procedure picks the largest-coverage threshold θ such that a Clopper–Pearson (binomial) upper bound on the empirical selective risk on m held-out accepted samples is ≤ r*, at confidence 1−δ. This is recalled from the paper's structure and was not verified here.

### Inferences
- A guarantee of the form P(R(g) ≤ r*) ≥ 1−δ using a binomial bound on accepted samples needs roughly m ≥ ln(1/δ)/r* accepted samples at zero errors (see the sample-size table in Q6). For r* = 1%, δ = 5%, that is about 300 accepted validation items; for 0.1%, about 3,000.
- SGR-style bounds are per-threshold and marginal over the calibration draw. Choosing a threshold on the same data used for bounding is not allowed without correction (Q2 covers the fix).

### Gaps
- Exact SGR bound statement, the union/multiplicity correction, and the reported coverage at 1% risk: not verified (primary PDF unreachable).

---

## Q2. Conformal prediction and conformal risk control; class-conditional and shift variants

### Takeaway
Split conformal gives marginal coverage P(Y ∈ C(X)) ≥ 1−α with a finite-sample guarantee under exchangeability. Conformal risk control (CRC) extends this to any monotone loss bounded by B. Learn-then-Test (LTT) gives high-probability (1−δ) guarantees with multiple-testing control. Covariate-shift weighting and non-exchangeable bounds exist but make the guarantee depend on shift size, which is not known for production traffic.

### Cited Findings
- Angelopoulos & Bates, "A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification", 2021 (arXiv 2107.07511, v6 cited) — conformal sets with user-specified coverage around 90% for any pre-trained model — [S: https://arxiv.org/abs/2107.07511]
- Angelopoulos, Bates, Fisch, Lei, Schuster, "Conformal Risk Control", 2022 (arXiv 2208.02814; later cited as ICLR 2024) — procedure bounds the expected value of a monotone loss; generalises split conformal; claimed tight up to an O(1/n) factor; extensions to distribution shift and multiple losses — [S: https://arxiv.org/abs/2208.02814]
- **[M]** CRC theorem for loss bounded by B: with λ̂ = inf{λ : (n/(n+1))·R̂_n(λ) + B/(n+1) ≤ α}, the expected loss on a fresh point satisfies E[ℓ_{n+1}(λ̂)] ≤ α. The B/(n+1) term is the resolution floor. Not verified in this session.
- Learn then Test (Angelopoulos, Bates, Candès, Jordan, Lei), arXiv 2110.01052, 2021; ICML 2022 proceedings pp. 986–1011; Annals of Applied Statistics 19(2), June 2025 — reframes risk control as multiple testing: a p-value per candidate threshold using Hoeffding–Bentkus-type bounds; fixed-sequence testing or Bonferroni gives P(R(λ̂) ≤ α) ≥ 1−δ — [S: https://arxiv.org/abs/2110.01052; https://projecteuclid.org/journals/annals-of-applied-statistics/volume-19/issue-2/Learn-then-test--Calibrating-predictive-algorithms-to-achieve-risk/10.1214/24-AOAS1998.full]. Code listed at github.com/aangelopoulos/ltt (not readable from this session).
- Tibshirani, Barber, Candès, Ramdas, "Conformal Prediction Under Covariate Shift", NeurIPS 2019 — weighted conformal with likelihood-ratio weights w(x) = dP_test(x)/dP_train(x); exact coverage under known weights; coverage error when weights are estimated — **[M]** (arXiv 1904.06019; the primary was unreachable).
- Barber, Candès, Ramdas, Tibshirani, "Conformal prediction beyond exchangeability", arXiv 2202.13415 (2022; Annals of Statistics 2023 **[M]**) — coverage gap for split conformal bounded by a weighted sum of total-variation distances between data distributions; gap vanishes when data are exchangeable; weights trade coverage against interval width — [S: search snippet, https://arxiv.org/abs/2202.13415; the constant factor was not confirmed].
- Local implementation check: CRC on Jev routing, calibration n = 460, target 5%, certified loss 0.0499, measured loss on 400 held-out human-labelled queries 0.0225 (certificate held), 1% target infeasible at this n because the floor is about 1/(n+1) = 0.0022 plus ties at probability 1.0 [L: ext-jev-certify/results/REPORT.md §1].

### Inferences
- **Class-conditional (Mondrian) guarantees:** per-intent or per-action-class coverage needs per-class calibration sets of size about 3/α_class or more. With 150 intents (CLINC-style taxonomy) and a German corpus of a few thousand items, most classes have too few calibration points for a meaningful per-class bound. Use stratification by action class (read / filter / navigate / write / workflow / OOS), not by intent.
- **Shift:** covariate shift (new phrasing, dialect, ASR noise) is partly handled by weighted conformal only if the density ratio is known or estimated well; estimated ratios in high-dimensional text embeddings are unreliable. Label shift (e.g. OOS share rising in winter) is not handled by covariate weighting, because P(Y|X) changes; it needs prior-shift correction or a fresh label sample. Barber et al.'s bound makes the gap explicit and proportional to drift; under adversarial drift it is large.
- **Practical point:** CRC and LTT are marginal over the calibration distribution. A certificate on "last quarter's traffic" does not carry to next year's traffic unless the shift is quantified. The blueprint needs a drift monitor with a stated trigger, and a re-certification rule.
- LTT with fixed-sequence testing lets you scan thresholds from conservative to permissive and stop at the first failure; this avoids paying a Bonferroni penalty for every candidate.

### Gaps
- Exact constants and proofs in CRC, LTT, weighted conformal and non-exchangeable bounds: not verified in this session. Re-check before citing numbers.
- No published conformal guarantee for LLM or parser outputs under German domain shift was found in the search results I could read.

---

## Q3. Semantic parsing calibration and clarification trade-offs (Stengel-Eskin & Van Durme)

### Takeaway
Stengel-Eskin & Van Durme show that semantic parsers' token- or sequence-level confidence can be reasonably calibrated, especially on task-oriented dialogue parsing, and that thresholding confidence trades execution errors against user burden (clarification). This is the closest published analogue to an "answer / ask / abstain" parser. Exact calibration numbers were not retrieved.

### Cited Findings
- "Calibrated Interpretation: Confidence Estimation in Semantic Parsing", TACL vol. 11, 2023 (arXiv 2211.07443, Nov 2022) — benchmarks calibration of multiple semantic parsers, finds some well calibrated, especially for task-oriented dialogue; releases a library of calibration metrics; sequence confidence = minimum over token confidences — [S: https://transacl.org/index.php/tacl/article/view/5333; https://esteng.github.io/publications/]
- "Did You Mean...? Confidence-based Trade-offs in Semantic Parsing", EMNLP 2023 (arXiv 2303.16857; ACL ID 2023.emnlp-main.159) — in a simulated annotator-in-the-loop setup, calibrated confidence lets the system trade annotation cost against accuracy; thresholding substantially reduces incorrect low-confidence programs being executed, at a cost to usability; low-confidence queries get a paraphrase-confirmation, high-confidence ones execute — [S: https://arxiv.org/abs/2303.16857; https://aclanthology.org/2023.emnlp-main.159/ ; secondary review https://liner.com/review/did-you-mean-confidencebased-tradeoffs-in-semantic-parsing]
- The exact reduction in wrong executions and the clarification rate were not retrieved.

### Inferences
- The "Did You Mean" design is the right shape for the product: low-confidence interpretations are turned into a rendered paraphrase the dispatcher confirms, not into silent execution. This maps onto the plan's "ask" branch and is better than a bare abstain.
- Their finding that confidence thresholding costs usability is the trade-off the blueprint must quantify on its own German data. There is no transfer guarantee from TOP/SMCalFlow-style English parsing to German dispatch requests.
- Minimum-over-tokens sequence confidence is a weak signal for long plans: one uncertain token drives the score down. For plan-level decisions, use plan-level agreement or verifier outputs.

### Gaps
- Calibration metrics (ECE, Brier), per-model numbers and clarification rates: not verified.
- Out-of-domain calibration numbers in the TACL paper: not verified.

---

## Q4. Out-of-scope detection, learning to defer, selective QA under shift

### Takeaway
OOS detection is the weakest link in intent classifiers. On CLINC150 the best published baselines reach only modest OOS recall, so a plan that relies on confidence to reject out-of-scope requests will leak. Learning-to-defer and selective QA-under-shift work show that rejection needs data from the rejected population, which the blueprint must collect.

### Cited Findings
- Larson et al., "An Evaluation Dataset for Intent Classification and Out-of-Scope Prediction", EMNLP 2019 (arXiv 1909.02027; dataset repo github.com/clinc/oos-eval) — 150 intents; the dataset reports in-scope accuracy and OOS recall; OOS is the harder metric — [S: https://arxiv.org/abs/1909.02027; https://aclanthology.org/D19-1131/]
- A third-party model card reports, from the paper's table, BERT 96.7% in-scope accuracy with 59.2% OOS recall and Rasa 90.9% / 66.0% — [S, secondary, unverified against the paper: https://huggingface.co/VibeHash/laya-clinc150]
- Dataset size: the official repo gives 100 train/validation OOS examples and 1,000 test OOS examples; a survey cites 22,500 in-scope and 1,200 OOS — sources disagree, so the paper should be checked — [S: search snippet of the repo and survey]
- Local replication: on CLINC150 human test data, Jev top-1 routing accuracy 93.00% on 400 held-out queries; the scope guardrail (noul ≥ 0.671) passes 82.00% of in-scope traffic and accepts 1.67% of the human OOS test set; its certified OOS-accepted bound is 0.0065 per incoming request [L: ext-jev-certify/results/REPORT.md, headline and §3]. The report states the OOS guarantee is prevalence-sensitive.
- Local KoBBQ result: with the "unknown" option present, Jev abstains on 95% of unanswerable items (ECE on the noise floor); with the option deleted, accuracy on unanswerable items falls to 0.000 and it picks the stereotype with mean confidence 0.79 [L: ext2/ext-jev-calibration-audit/FINDINGS.md §1]. This is the strongest local evidence that OOS safety depends on whether an explicit no-match class exists.
- Mozannar & Sontag, "Consistent Estimators for Learning to Defer to an Expert", ICML 2020 — surrogate loss for deferral that is consistent with the cost-sensitive objective — **[M]** (arXiv 2006.01862; not retrieved).
- Kamath, Jia & Liang, "Selective Question Answering under Domain Shift", ACL 2020 (arXiv 2006.09462) — a calibrator trained to predict when the QA model will err, using out-of-domain data, to decide when to answer under shift; a secondhand account reports that a random-forest calibrator beat raw model probability — [S: https://aclanthology.org/2020.acl-main.503/ ; https://liner.com/review/selective-question-answering-under-domain-shift ; secondary, unverified numbers]

### Inferences
- A no-match or abstain option is not a free safety net. The KoBBQ contrast shows that the decision is entirely driven by whether the option set includes a no-match class; the blueprint must make the OOS class an explicit, mandatory part of every action taxonomy, and test it with German OOS examples.
- Kamath et al.'s recipe (train the rejector on the error-prone population) implies the German labelled corpus must include OOS and near-OOS items drawn from real dispatcher chatter, not only from in-scope intents. CLINC-style OOS sets do not cover German transport jargon.
- Expected OOS recall of about 60–70% on the public benchmark means roughly one-third of OOS requests leak through a confidence-only gate. If OOS requests are a material share of traffic, the design needs a second, independent rejector (for example, a retrieval-similarity gate against the known action catalogue).

### Gaps
- Mozannar & Sontag numbers and Kamath et al. result tables: not retrieved.
- No German OOS benchmark for dispatch found.

---

## Q5. Do agreement signals reduce error of accepted answers? Correlated errors

### Takeaway
Agreement between two signals reduces accepted-error only by the factor their errors are *not* correlated. Signals drawn from one model (same weights, similar prompts) share most of their errors, so the gain is far smaller than independence suggests. Independent signals (a deterministic grammar, a typed schema check, a separate retrieval model) are the ones that actually cut risk.

### Formula (inference, derived from standard probability)
Let e1, e2 be the per-signal error rates on a set of requests, and ρ the correlation of the two error indicators. Then

P(both wrong) = e1·e2 + ρ·√(e1(1−e1)·e2(1−e2)).

If both signals are wrong, they agree on the same wrong interpretation with probability c. The accepted-error rate after agreement is approximately

P(wrong | agree) ≈ c·P(both wrong) / [P(both right) + c·P(both wrong)] (rough, ignoring the case where one is wrong and both agree by chance).

### Worked numbers (inference from the formula, not measured)
With e1 = e2 = 7% (Jev-level error from the local 93% accuracy figure):
- Independent (ρ = 0): P(both wrong) = 0.49%. With c = 0.5, P(wrong | agree) ≈ 0.25%.
- Moderately correlated (ρ = 0.5): P(both wrong) = 0.49% + 0.5·6.51% = 3.75%. With c = 0.5, P(wrong | agree) ≈ 2%.
- Same model, two prompts or two option orders (ρ ≈ 0.8–0.9 is plausible, not measured): P(both wrong) ≈ 5–6%, and with c near 1 the agreement barely helps.

So a claim like "two Jev passes agree → 0.1% error" is not supported by independence arithmetic. The local order-invariance result (argmax flipped 0 out of 400 when option order was reversed [L: ext-jev-calibration-audit FINDINGS.md §4]) is evidence that the two-order signal is nearly a repeat of the same computation: it adds almost no independent information. This is the single most important finding against the plan's "two option orders" signal.

### Cited Findings
- Verbalised LLM confidence tends to be overconfident and poorly discriminating; vanilla verbalised confidence gives identical values for correct and incorrect answers; combining verbalised confidence with ensembles helps — [S: Xiong, Hu, Lu, Li, Fu, He, Hooi, "Can LLMs Express Their Uncertainty?", ICLR 2024, https://arxiv.org/abs/2306.13063]
- Self-consistency (Wang et al., 2022) — sampling multiple reasoning paths and majority-voting improves accuracy; majority agreement is a usable confidence proxy — **[M]** (arXiv 2203.11171; not retrieved).
- Local: 400 items, one judgement asked four ways (Noul, negation, two-option Choice, reversed Choice): P(claim) + P(not claim) has mean 1.018, SD 0.082, range 0.71–1.42; Noul vs two-option Choice mean absolute gap 0.125; 16.3% of items differ by more than 0.2 [L: ext-jev-calibration-audit FINDINGS.md §3]. This shows phrasings of one judgement are not independent and not coherent; agreement across phrasings can be measured, but it does not guarantee correctness.
- Local: 50 byte-identical requests gave 15 distinct answer sets (SD 0.001–0.015); there is no cache, so repeat sampling works, but variance is real [L: FINDINGS.md §6]. Sampling-based agreement therefore has to be measured, not assumed to be deterministic.

### Inferences
- Use agreement across *heterogeneous* mechanisms: (1) a deterministic grammar, (2) a typed schema validator, (3) a retrieval match against the action catalogue, (4) Jev. Accept only when at least two of these, with low pairwise correlation, agree on the same typed plan. Measure ρ on the calibration set, do not assume it.
- The "uncovered part" yes/no check is a second query about the same request to the same model; treat it as a single signal with the Jev error rate, not as a verifier. A verifier that is a deterministic rule (for example, "every noun phrase is consumed by a slot") is much better.
- Correlated errors are the normal case here: all Jev calls share the same wording sensitivity (local: complement sums off by up to 0.29 [L: FINDINGS.md §3]), so the error pattern is shared.

### Gaps
- No published measurement of ρ for same-model prompt ensembles on semantic parsing was found in the readable sources.

---

## Q6. Sample sizes for certifying accepted-error rates; label noise

### Takeaway
Zero observed errors in n accepted cases certify an upper bound of about 3/n at 95% (one-sided). Certifying 1% needs about 300 accepted cases, 0.5% about 600, 0.1% about 3,000, all with zero errors and a representative sample. Any observed error roughly doubles to triples the requirement. Label noise above the target rate makes the target uncertifiable regardless of n.

### Formulas and table (exact binomial/Poisson arithmetic; computed here)
- Zero-error one-sided 95% upper bound (Clopper–Pearson, one-sided): p_upper = 1 − 0.05^(1/n). Solve for n: n ≥ ln(0.05)/ln(1−p). Approximately 3/p.
- Two-sided 95% (α/2 = 0.025 each side), zero errors: n ≥ ln(0.025)/ln(1−p) ≈ 3.69/p.
- With k errors allowed, approximately n ≈ λ_k / p, where λ_k is the one-sided 95% Poisson upper limit: λ_0 = 3.00, λ_1 = 4.74, λ_2 = 6.30, λ_5 = 10.51 (chi-square values χ²(2k+2, 0.95)/2 — computed).

| Target accepted-error p | Zero errors (one-sided 95%) | 1 error | 2 errors | 5 errors | Zero errors (two-sided 95%) |
|---|---|---|---|---|---|
| 1% | ≈ 299 | ≈ 474 | ≈ 630 | ≈ 1,051 | ≈ 369 |
| 0.5% | ≈ 598 | ≈ 949 | ≈ 1,259 | ≈ 2,102 | ≈ 738 |
| 0.1% | ≈ 2,995 | ≈ 4,744 | ≈ 6,296 | ≈ 10,513 | ≈ 3,689 |

These are accepted-set sizes. If coverage is c, the labelled set must be about (accepted size)/c. For example, 0.1% at 80% coverage needs about 3,750 labelled requests; at 50% coverage about 6,000.

### Label noise
- **[I]** If the reference labels are wrong with rate η (and a wrong label disagrees with the system), the observed disagreement is about ε(1−η) + η(1−ε) ≈ ε + η for small ε. A perfect system then shows error η. Consequence: an accepted-error target p is uncertifiable if the label error rate η ≥ p. For 0.1% targets, the label error rate must be well under 0.1%, which is achievable only with double-annotation and adjudication.
- Local evidence on noise floors: the calibration audit prints a noise floor (the ECE a perfectly calibrated model shows at that sample size); e.g. 0.023–0.027 at n ≈ 1000 [L: FINDINGS.md]. Same logic applies to error rates.
- Local evidence: PPI++ with 25 hand labels out of 550 decisions gave a 95% interval width 0.102 vs 0.270 from labels alone [L: ext-jev-certify REPORT.md]. PPI is useful for auditing a deployed policy with cheap automatic labels, but the audit still needs human labels to be unbiased.

### Inferences
- Resolution floor: with n calibration points and ties at probability 1.0, the best achievable CRC certificate is about 1/(n+1) plus tie effects. The local run hit this at n = 460 (floor 0.0022; certified 0.0195 at best at 2%, 1% infeasible) [L].
- For the German corpus: the number of labelled requests needed for a per-class-stratified certificate at 0.1% is roughly 3,000 accepted per stratum. With six action strata, that is about 18,000 labelled requests plus a held-out set. This is probably the largest cost item in the blueprint and should be budgeted.
- An accepted-error bound of 0.1% on writes is probably not achievable in a reasonable labelling budget. A write-confirmation UI (the user confirms a rendered plan) is the practical route, and the certificate can then target the rate at which unconfirmed wrong writes reach execution.

### Gaps
- No German dispatch labelled corpus exists yet (not a source gap; a blueprint input).

---

## Q7. LLM confidence: verbalised vs token probability vs consistency (2023–2026)

### Takeaway
Verbalised confidence from LLMs is systematically overconfident and coarse; token probabilities are better calibrated in-distribution but degrade under shift and format change; consistency across samples is more informative but costs several calls. None of these is a guarantee.

### Cited Findings
- Xiong et al., ICLR 2024 — verbalised confidence overconfident, poor failure prediction, improved by ensembling and consistency-style aggregation — [S: https://arxiv.org/abs/2306.13063]
- A 2025 critique, "Anthropomimetic Uncertainty: What Verbalized Uncertainty in Language Models is Missing", argues verbalised uncertainty mimics human phrasing rather than model uncertainty — [S: https://arxiv.org/pdf/2507.10587 (snippet only)]
- Local: Jev's probabilities are mildly overconfident on MMLU-ProX (ECE 0.076 vs noise floor 0.023; mean confidence 0.816 vs accuracy 0.813 in English; 0.729 vs 0.748 in Korean) and the language change lowers accuracy and confidence together, leaving ECE unchanged [L: FINDINGS.md §2]. This is evidence that a confidence threshold set in one language is not automatically wrong in another, but it does not transfer to German dispatch data.
- Local: state-blind baselines reach 0.38–0.46 accuracy where chance is about 0.15; a sizeable part of apparent MCQ accuracy is recoverable from options alone [L: FINDINGS.md §2]. Benchmarks that do not run this control overstate accuracy.
- Local: probability is not additive across phrasings (see Q5). Calibration of a single phrasing does not transfer.
- **[M]** Kadavath et al. 2022 ("Language Models (Mostly) Know What They Know") — P(True) self-evaluation is reasonably calibrated on some multiple-choice tasks; not retrieved.

### Inferences
- For Jev, the calibration audit found no evidence that its probability is a usable absolute risk. Use it as a ranking score and certify the accepted-error rate with CRC/LTT on the ranking-based rule, not on the raw probability.
- Consistency across phrasings (Q5) is more informative than a single verbalised number, but it needs measured ρ.

### Gaps
- No 2025–2026 head-to-head of verbalised vs logprob vs consistency on German semantic parsing or dispatch tasks was found.

---

## Recipes (from the above, for the blueprint)

1. **Stratify by action class**, not by intent: read, filter, navigate, form-field write, workflow trigger, OOS. Certify each class separately, with an explicit OOS class in every taxonomy (Q4).
2. **Use an LTT fixed-sequence search** over acceptance thresholds, ordered from most to least conservative, with a p-value per threshold based on a binomial/Clopper–Pearson or Hoeffding–Bentkus bound; stop at first failure. Target p ∈ {1%, 0.5%, 0.1%} by class (Q2, Q6).
3. **Accept on heterogeneous agreement**: grammar parse + typed schema validation + retrieval match + Jev rank. Estimate ρ between signals on the calibration set. Do not count two Jev passes as independent (Q5). Run all calls in parallel to fit the budget.
4. **Writes:** deterministic parse + rendered confirmation. The certificate targets the rate of unconfirmed executions, not the rate of parses.
5. **Labelling budget:** about 3,000 accepted labels per class for 0.1%; double-annotate a sample and measure label error η; keep η well below the target (Q6).
6. **Monitoring:** daily PPI audit on live decisions with a small human label stream; trigger re-certification on drift (covariate or prevalence) using weighted or non-exchangeable bounds; treat the certificate as valid only for the calibration distribution (Q2).
7. **Latency:** single parallel fan-out of grammar + two or three Jev calls; measure p95 (not p50). Local p95 0.744 s would already breach 0.5 s on a single call [L].

## Evidence against the plan (ranked)

1. "Several independent signals" is mostly one model asked several ways; the two option orders are near-identical (0 of 400 argmax flips) [L]. Independence is not established.
2. Jev probabilities saturate at 1.0 on about half of calibration queries [L]; probability thresholds are a weak gate.
3. Abstain behaviour depends on whether a no-match class is in the option set; deleting it causes confident errors (0.79) [L].
4. A 1% target is infeasible at 460 calibration points for a 150-intent Jev deployment [L]; 0.1% needs about 3,000 accepted labels per stratum.
5. Probability is phrasing-dependent; complements do not sum (0.71–1.42) [L].
6. The 0.5 s p95 budget is not met by one Jev call in the local measurement (0.744 s) [L].
7. Public OOS benchmarks suggest about 60–66% OOS recall for baseline classifiers [S, secondary].

## Alternatives worth prototyping

- Deterministic-first gate: typed grammar parse with a schema check; Jev only as ranker or for disambiguation.
- Did-You-Mean style confirmation for low-confidence interpretations [S: Stengel-Eskin & Van Durme 2023].
- Learning to defer with a learned rejector trained on error-prone and OOS German examples [S/M: Mozannar & Sontag; Kamath et al.].
- Conformal candidate sets with a clarification step when the set has more than one member; set size, not probability, drives the UI (local conformal-set result: LAC sets averaged 150 labels at 100% coverage — set-valued routing unusable at 150 labels without a better score [L: REPORT.md §2]).
- LTT/CRC certification per action class plus PPI monitoring.

## Open items to verify before citing

- Re-read Geifman & El-Yaniv 2017 (SGR bound), Angelopoulos et al. 2022 (CRC theorem constants), LTT, Tibshirani 2019, Barber 2022 (constants), Stengel-Eskin 2023 (numbers), Larson 2019 (table), Mozannar & Sontag 2020, Kamath et al. 2020 — requires arxiv.org and aclanthology.org to be allowed in the session network.
- Check the CLINC150 OOS count discrepancy (1,000 test vs 1,200 in a survey).
- Measure Jev's p95 latency from the production region; the two local runs (0.744 s in one report, 0.397 s in another) differ.
