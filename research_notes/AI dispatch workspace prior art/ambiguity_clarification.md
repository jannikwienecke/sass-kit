# Ambiguity Detection and Clarification Strategies in Natural-Language Interfaces

Scope note: research as of 2026-12-13. Sources are arXiv/ACL/SIGIR/EMNLP/NeurIPS/ICML papers, mostly read through search-result abstracts and snippets. Full texts were not opened, so exact numbers are marked where they come from a snippet or a secondary summary. Where a number, method or claim could not be verified, it is listed under Gaps and not stated as fact. Labels: "Fact" = stated in a cited source; "Inference" = my reasoning from the sources.

Coverage limits: no sources were retrieved on German names, place-name disambiguation, negation scope, or voice-specific user tolerance numbers. Those are Gaps. Research effort was about 17 tool calls, slightly over the 15-call guideline.

---

## 1. How often are real requests ambiguous, and can models detect it?

### Takeaway
Ambiguity is common in open-domain QA (more than half of NQ-open questions in AmbigQA) and in text-to-SQL (AMBROSIA). LLMs detect ambiguity poorly and tend to answer confidently, so a detector cannot be assumed to work without measurement on the target domain.

### Cited Findings
- AmbigQA (Min et al., EMNLP 2020): built AmbigNQ from 14,042 NQ-open questions; more than half of the questions were found to be ambiguous, with event and entity references among the sources. Fact — [arXiv 2004.10645](https://arxiv.org/abs/2004.10645); [ACL Anthology 2020.emnlp-main.466](https://aclanthology.org/2020.emnlp-main.466).
- AMBROSIA (Saparina & Lapata, NeurIPS 2024 Datasets & Benchmarks; arXiv June 2024): text-to-SQL questions with scope, attachment and vagueness ambiguity, each with human interpretations and matching SQL. The ambiguity persists even when the database is supplied. Even the most advanced models struggle to identify and interpret the ambiguity. Fact — [arXiv 2406.19073](https://arxiv.org/abs/2406.19073); [NeurIPS 2024 page](https://nips.cc/virtual/2024/poster/97762). A secondary summary gives 846 databases, 16 domains and 4,242 SQL queries; treat as unverified until the paper is read.
- CLAMBER (ACL 2024, arXiv 2405.12063): about 12K items with an LLM-oriented ambiguity taxonomy (epistemic misalignment, aleatoric output, linguistic ambiguity). Reports limited practical utility of current LLMs for identifying and clarifying ambiguity, even with chain-of-thought and few-shot prompting; these techniques can induce overconfidence and yield only marginal gains. Fact — [arXiv 2405.12063](https://arxiv.org/abs/2405.12063); [ACL Anthology 2024.acl-long.578](https://aclanthology.org/2024.acl-long.578); [code](https://github.com/zt991211/clamber).
- Saparina & Lapata (arXiv 2511.10453, Nov 2025, rev. Feb 2026): LLMs usually answer ambiguous requests by silently choosing one reading, which the authors say frustrates users and can create safety risks. Fact (as stated by the authors) — [arXiv 2511.10453](https://arxiv.org/abs/2511.10453). Their test sets include Abg-CoQA and AMBROSIA.
- Not retrieved: AmbiQT (2023) and Abg-CoQA rates. See Gaps.

### Inferences
- Ambiguity rates are high in the benchmark constructions, but those benchmarks were built to contain ambiguity. Real dispatcher query rates must be measured from logs. The blueprint should not assume a low rate.
- LLM self-detection is not a reliable gate. This argues for using a deterministic analysis plus a calibrated classifier (the Jev plan), with the LLM kept out of the detection path, or with its output verified on a labeled set.

### Gaps
- Exact ambiguity rates per benchmark beyond AmbigQA's "more than half" (not verified in the AMBROSIA or CLAMBER full texts).
- Abg-CoQA and AmbiQT figures.

---

## 2. When to ask vs. guess (detection and decision methods)

### Takeaway
The main research line uses uncertainty or calibrated confidence to decide whether to ask. Its central trade-off is that thresholding reduces wrong executions but also reduces usability. The "ask only when confidence is low" approach is established, but the threshold cost has to be measured.

### Cited Findings
- Stengel-Eskin & Van Durme, "Did You Mean...? Confidence-based Trade-offs in Semantic Parsing" (EMNLP 2023): thresholding on confidence cuts the number of wrong low-confidence programs that get executed, but reduces usability. The proposed DidYouMean method rephrases low-confidence inputs and asks the user to confirm the restated request, instead of rejecting. In a simulated annotator-in-the-loop setting, well-calibrated confidence improves accuracy with few interactions. Fact — [arXiv 2303.16857](https://arxiv.org/abs/2303.16857); [ACL Anthology 2023.emnlp-main.159](https://aclanthology.org/2023.emnlp-main.159). Predecessor on calibration: "Calibrated Interpretation" ([arXiv 2211.07443](https://arxiv.org/abs/2211.07443), TACL 2023), which reports that many parsers are reasonably calibrated, with a calibration/performance trade-off.
- Yao et al., MISP: "Model-based Interactive Semantic Parsing" (EMNLP-IJCNLP 2019): an error detector introspects the parser's uncertainty (probability-based or dropout-based) to decide where human intervention is needed. Reports asking about half as many questions as DialSQL for better accuracy. On SQLova, execution accuracy rose from 0.853 to 0.939 with the probability-based detector (secondary summary; verify in paper). Fact (method) — [arXiv 1910.05389](https://arxiv.org/abs/1910.05389); [code](https://github.com/sunlab-osu/MISP). The numeric results are from a snippet, not the paper text.
- Kuhn, Gal & Farquhar, "CLAM: Selective Clarification for Ambiguous Questions with Generative Language Models" (arXiv Dec 2022, rev. Feb 2023; ICML 2023): LMs rarely ask clarifying questions and instead give wrong answers. The method is a few-shot pipeline: detect ambiguity, ask only if ambiguous, then answer. Reports +20.15 percentage points accuracy over SOTA on a TriviaQA-derived ambiguous set. Fact — [arXiv 2212.07769](https://arxiv.org/abs/2212.07769); [ICML 2023](https://icml.cc/virtual/2023/28967).
- Zhang & Choi, "Clarify When Necessary: Resolving Ambiguity Through Interaction with LMs" (arXiv 2311.09469, Nov 2023; NAACL 2025 Findings): splits the task into deciding whether to clarify, choosing what to ask, and responding after the answer. Introduces IntentSim, an uncertainty estimate based on entropy over user intents. Tested on QA, MT and NLI. Fact (method) — [arXiv 2311.09469](https://arxiv.org/abs/2311.09469); [ACL Anthology 2025.findings-naacl.306](https://aclanthology.org/2025.findings-naacl.306). Quantitative results were not retrieved.

### Inferences
- The Jev plan (a calibrated choice among deterministic candidates, asking when confidence is low) matches the DidYouMean and MISP designs. Both are evidence that the approach is workable.
- The main evidence against the plan: all these methods ask by returning to the user, and their gains depend on calibration. A calibrated model on a small transport-domain label set may not stay calibrated when vocabulary or query mix changes. Calibration must be re-measured on dispatcher logs, not assumed.
- Recall bottleneck: a clarification that lists only the system's existing candidates can only help if the correct reading is among them. If the deterministic analysis misses the right reading, the one-click clarification cannot fix it, and a confident wrong answer is still possible. Measure candidate recall, not just top-1 accuracy.

### Gaps
- Zhang & Choi and CLAM quantitative results beyond the headline numbers in the snippets.
- Whether the MISP error-detector numbers hold on non-SQL tasks.

---

## 3. User studies on clarification (formats, tolerance, costs)

### Takeaway
Clarifying questions improve retrieval when they are good, and users generally accept being asked. Oracle gains are large, but real-world engagement with clarification panes is an uncertain benefit that depends on question quality and presentation. Measured tolerance limits and costs were not found.

### Cited Findings
- Aliannejadi & Zamani et al., "Asking Clarifying Questions in Open-Domain Information-Seeking Conversations" (SIGIR 2019; Qulac): 762 topic-facet pairs and more than 10K question-answer pairs, crowdsourced. In oracle experiments, a single good clarifying question gave more than 150% relative improvement in P@1 and nDCG@1. Fact (oracle upper bound, not a deployed result) — [arXiv 1907.06554](https://arxiv.org/abs/1907.06554); [Qulac repo](https://www.github.com/aliannejadi/qulac).
- Zamani et al., "Generating Clarifying Questions for Information Retrieval" (WWW 2020): a taxonomy of clarification types derived from Bing reformulation logs, with templates plus slot filling; candidate answers are offered so users can pick from options. Fact — [Microsoft Research page](https://www.microsoft.com/en-us/research/publication/generating-clarifying-questions-for-information-retrieval/).
- Zamani et al., "Analyzing and Learning from User Interactions for Search Clarification" (SIGIR 2020): clickthrough from Bing's clarification pane, more than 74.6M pane impressions and 5.5M unique queries; about 2.99 candidate answers per pane on average. Reports position and presentation biases in engagement, and a model that re-ranks clarifying questions using clicks as implicit feedback. Fact — [arXiv 2006.00166](https://arxiv.org/abs/2006.00166). The per-template engagement rates were not retrievable from the snippets and are listed as a Gap.
- MIMICS (Microsoft, 2020): derived from Bing clarification panes; MIMICS-Click has more than 400k unique queries with aggregated click signals; MIMICS-Manual has about 2k real queries with manual labels. Fact (per search summary) — [Microsoft Research](https://www.microsoft.com/en-us/research/?p=667983).
- Kiesel et al., "Toward Voice Query Clarification" (SIGIR 2018, short paper): studies clarification of ambiguous voice queries. Findings in the abstract: users are generally not dissatisfied when the system asks for clarification; user experience varies with language proficiency; the most effective clarification approach depends on context. Fact (abstract, partly truncated in the snippet) — [DBLP record](https://dblp.uni-trier.de/rec/conf/sigir/KieselBSAH18.html). A later SIGIR 2020 paper by Bennett, Craswell & Dumais, as summarized in search results, reads this as users liking to be prompted for clarification.
- Options vs. open questions: the Bing work (Zamani 2020) and MISP/DialSQL use candidate-option (multiple-choice) formats. Open questions are used in the Qulac and CLAM settings. The sources reviewed did not give a direct controlled comparison of option lists against open questions for dispatch-style tasks.

### Inferences
- Option-list (one-click) formats are the best supported by the evidence: MISP, DidYouMean (rephrase-and-confirm), and the Bing panes all use them. The blueprint's one-click candidate list fits here.
- Voice interaction is a separate case. Kiesel 2018 is the only voice-specific source retrieved, and it is from 2018 with small samples. Treat the tolerance claim as weak evidence.

### Gaps
- No measured tolerance number (how many clarifications per session users accept before abandoning). Not found.
- Bing per-template engagement rates and absolute clarification-pane click rates (not retrieved).
- Clarification cost in time or task completion for desktop and voice users (not retrieved).

---

## 4. "Execute and show the interpretation" as an alternative

### Takeaway
Showing the interpretation is supported by studies, but the evidence says users rely on explanations in ways that can make errors harder to catch. For a read-only filter with undo, this is a reasonable choice. For writes, it is not enough.

### Cited Findings
- Saparina & Lapata (arXiv 2511.10453, 2025/2026): produce several interpretation-answer pairs in one response, each tied to an explicit reading, instead of asking. Reported improvements are transparency and efficiency (one generation step). Fact (as stated by authors; not yet a user study) — [arXiv 2511.10453](https://arxiv.org/abs/2511.10453). Predecessor "Disambiguate First, Parse Later" (arXiv 2502.18448, Findings of ACL 2025) generates interpretations before parsing — [arXiv 2502.18448](https://arxiv.org/abs/2502.18448).
- Li & Jagadish, NaLIR (SIGMOD 2014): converts the query to a query tree, verifies it interactively with the user, then translates to SQL. Reports usability in user studies. Fact — [dblp](https://dblp.org/rec/conf/sigmod/LiJ14); [PDF](https://datavis.cs.columbia.edu/files/papers/nlpdb.pdf).
- DBPal critique of NaLIR (via a survey summary): perfect user feedback did not significantly improve NaLIR accuracy, because the parser fails on less well-structured sentences. Fact (as reported by the cited survey summary) — [DBPal, arXiv 1909.06182](https://arxiv.org/pdf/1909.06182).
- Rai et al. (arXiv 2410.16283; about 100 participants): compared explanation transparency levels for text-to-SQL. Low transparency led to less user reliance on model output and high transparency led to more; medium transparency gave the best balance. The paper also examines whether explanations help users separate correct from incorrect predictions. Fact (from the study abstract as quoted in snippet) — [arXiv 2410.16283](https://arxiv.org/abs/2410.16283).
- Tian et al., STEPS (EMNLP 2023): step-by-step NL explanations; within-subjects study with 24 users; participants completed about 2x and 4x more tasks correctly than the DIY and MISP baselines. Fact (authors' claim) — [arXiv 2305.07372](https://arxiv.org/abs/2305.07372).
- CycleSQL (arXiv 2411.02948) and SQLucid (arXiv 2409.06178): both report user studies that they say help users detect errors. Self-reported by the authors; the SQLucid 49% to 89% accuracy figures are from the authors' own evaluation and the snippet does not say what they measure. Treat as weak evidence.
- "Insights into Natural Language Database Query Errors" (arXiv 2402.07304; 26 participants): compares three error-handling mechanisms. Specific findings not retrieved.

### Inferences
- Automation bias: Rai et al. indicate that more visible interpretation can increase reliance, which can push users to accept a wrong reading. The direct question "how often do users notice a wrong interpretation shown to them" was not answered by any source found. This is a key gap.
- Evidence against "execute and show" as a stand-alone design: a wrong filter result that is shown is still a wrong answer on screen, and the requirement "never show a wrong answer" is violated the moment it renders, even if an interpretation chip is visible. Undo does not cover that gap for reads. The blueprint should consider showing the interpretation before results for low-confidence cases, which is close to the clarify-first approach.
- Reasonable split (inference): read-only filters with a high-confidence single reading can execute and show chips; low-confidence reads should clarify first; writes and workflows always confirm before execution, regardless of confidence. Undo helps only for reversible actions.

### Gaps
- A controlled study comparing error-detection rates for "execute and show with chips" against "clarify first" in a read-only setting. Not found.
- Automation-bias rates for interpretation chips specifically. Not found.

---

## 5. Best practices for clarifying names, places and scope

### Takeaway
No sources were retrieved for these questions. There is no evidence in this note for specific practices on German person names, places such as Frankfurt, or negation scope. These need a separate search.

### Cited Findings
- None retrieved. The AMBROSIA paper covers scope and attachment ambiguity in text-to-SQL (see Section 1), which is relevant to negation scope but does not give practices for resolving it.

### Inferences
- Structurally, the three cases differ. Names and places are entity-resolution problems: the candidate list should show distinguishing attributes (for example, the depot or the region) rather than bare labels. Scope and negation are parse-structure problems: showing a restated form, as in the DidYouMean approach, is more useful than a list of options. These are design inferences, not sourced findings.

### Gaps
- Entity-disambiguation UX evidence (person and place names) for search or maps products. Not searched.
- German-language ambiguity and negation handling ("nicht", "außer", "ohne") in NL interfaces. Not searched.

---

## Summary of evidence against the current plan, and alternatives

1. LLM self-detection is unreliable (CLAMBER, AMBROSIA). Keep the detector deterministic plus calibrated, and measure its calibration on dispatcher logs.
2. Threshold trade-off: thresholds reduce wrong executions but reduce usability (Stengel-Eskin 2023). The "never wrong" requirement pushes the threshold toward asking more often, so the measured cost in clarification rate has to be budgeted.
3. Candidate recall is a hard limit on the one-click design. Measure it.
4. Show-and-execute is not safe for reads that render a wrong answer, and explanations may increase reliance (Rai 2024/2025). Prefer clarify-first for low confidence.
5. Alternative worth considering: DidYouMean-style rephrase-and-confirm, which shows a restated request in plain German instead of a bare list (Stengel-Eskin 2023). Also Saparina & Lapata's multi-reading answer, which is less established for interactive UIs.

## Gaps (consolidated)
- Real dispatcher ambiguity rate: must be measured; no benchmark transfers directly.
- User tolerance limit for clarifications per session, and abandonment cost: not found.
- Quantitative Zhang & Choi and Zamani per-template engagement results: not retrieved.
- Automation-bias rates for interpretation chips: not found.
- Names, places, negation, German-language practices: not searched.
- AmbiQT (2023) and Abg-CoQA rates: not retrieved.
- Kiesel 2018 full findings: only the abstract was seen.
