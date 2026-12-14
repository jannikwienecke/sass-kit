# Context-dependent interpretation: follow-ups, ellipsis, pronouns, on-screen reference

Research date: December 2026. Sources are dated by year of publication. Network note: arxiv.org, aclanthology.org and machinelearning.apple.com did not resolve from this sandbox, so several papers were read only through search-result summaries, not full text. Those claims are marked "(search summary)". Numbers marked "unverified" could not be checked against the paper.

## Summary for the blueprint

- No source reports a system that is "never wrong" on follow-up interpretation. The best reported numbers are far from that: SParC's best baseline at publication reached 20.2% exact set match over all questions and under 10% over full interaction sequences (2019, search summary). CoSQL turn-1 question-match for the best model in a 2022 comparison was 66.2%, and every model's accuracy falls on later turns (2022). The requirement "never wrong" therefore cannot be met as an accuracy target. It has to be met as a safety property: no unconfirmed state change, every change previewed and undoable, and a fallback to a clarification question below a confidence threshold.
- The plan's core input, "current view state plus last plan", is state carry-over. Dialogue-state-tracking work shows carry-over is the main error source in multi-turn systems. That is evidence against relying on the model to decide what to carry over implicitly. The plan does mitigate this because patches are shown and the view state is the explicit carrier, which is the right direction.
- The Alexa line (CQR, 2019) and Apple MARRS (2023) both split the problem into (a) a rewrite of the follow-up into a context-independent request and (b) a reference resolver over candidates. The plan's Jev-plus-patch design is closer to a DST formulation than to a rewrite formulation. Rewriting into a readable restatement ("Verstanden als: ...") may be a cheaper and more auditable UI than a state diff alone.
- The referent-among-candidates step maps onto ReALM's formulation (2024), which ranks serialized on-screen entities. ReALM's numbers could not be verified in this session.
- German evidence is thin. No German context-dependent text-to-SQL or follow-up dataset was found. Gender and number agreement is a usable deterministic filter for referent candidates, but this is inference from grammar plus a German anaphora-resolution paper that uses agreement filtering.

---

## Key Question 1: How much does accuracy drop on later turns, and which phenomena cause errors (SParC, CoSQL)?

### Takeaway
Context-dependent text-to-SQL accuracy is much lower than single-turn accuracy and keeps falling over turns. Reported errors concentrate on ellipsis, coreference and topic change, but the per-phenomenon error breakdowns were not readable in this session.

### Cited Findings
- SParC: about 4,300 question sequences, over 12,000 questions with SQL, across 200 databases in 138 domains; built on Spider with disjoint databases across splits — [SParC, ACL 2019](https://aclanthology.org/P19-1443/) (search summary of arXiv 1906.02285, 2019).
- SParC best baseline at publication: 20.2% exact set match over all questions, under 10% over full interaction sequences — [SParC arXiv 1906.02285](https://arxiv.org/pdf/1906.02285) (2019, search summary).
- CoSQL: 3k Wizard-of-Oz dialogues, 30k+ turns, 10k+ annotated SQL, 200 databases in 138 domains; splits 2,164 / 292 / 551 — [CoSQL, EMNLP 2019](https://arxiv.org/abs/1909.05378) (2019, search summary).
- CoSQL dev-set question-match at turn 1: EditSQL 50.0, IGSQL 53.1, IST-SQL 56.2, SCORE 60.8, CQR-SQL 66.2; accuracy "falls on later turns for all models" (no per-turn numbers for later turns were visible) — [CQR-SQL, 2022](https://arxiv.org/pdf/2205.07686) (search summary).
- An Amazon Alexa paper reports T5-3B with multi-task and reranking gives +1.0 absolute exact match and +3.4 execution match over a SOTA CoSQL baseline, and finds compositional generalization across turns remains hard, especially for unseen parse trees — source link not identified in the search result (2023, search summary).
- Survey of conversational text-to-SQL: [Conversational Text-to-SQL survey, 2023](https://arxiv.org/pdf/2302.11054) (search summary only).

### Inferences
- The gap between turn-1 and later-turn accuracy is the relevant baseline for a dispatcher UI. Single-turn "und morgen?" style requests should be evaluated separately from long sessions, because the error rate compounds with turn count.
- The benchmarks measure full SQL generation over unseen schemas. The plan's task is narrower (a small closed set of view operations over a known schema), so these absolute numbers overstate the expected error rate for the plan. They still show the direction of effect.

### Gaps
- The SParC and CoSQL papers' error analyses (ellipsis vs coreference vs topic switch shares) were not readable. Full-text access to arxiv.org or aclanthology.org is needed to get the percentages.
- No later-turn numeric accuracy for CoSQL was found.

---

## Key Question 2: Query rewriting (CANARD, QReCC, Alexa CQR): accuracy, latency, failure modes; rewrite-then-parse vs state carry-over

### Takeaway
Rewriting a follow-up into a standalone request is the established approach for context resolution in QA and spoken dialogue. It is auditable because the rewrite is text. Its failure modes are the rewrite dropping or inventing constraints, which the literature measures mainly by BLEU or F1, not by user-visible correctness.

### Cited Findings
- CANARD: about 40,500 question-in-context rewrites on QuAC, produced by crowdworkers; test set 5,571 pairs; used to measure coreference and ellipsis handling; baselines scored with BLEU against human rewrites — [CANARD, EMNLP 2019](https://aclanthology.org/D19-1605/) (2019).
- QReCC: 13.6K conversations, about 6 turns each, every QA pair with a self-contained rewrite; built from TREC CAsT, QuAC and Natural Questions. The reported baseline end-to-end F1 is 19.10 against a human upper bound of 75.45 (the end-to-end task includes retrieval over about 10M pages, so this is not a rewrite-only number) — [QReCC, NAACL 2021](https://arxiv.org/pdf/2010.04898) (2021, search summary).
- Alexa CQR: Regan, Rastogi, Gupta and Mathias define contextual query rewrite for spoken dialogue referring expressions, extending the Stanford dialog corpus — [Regan et al., CQR dataset, 2019](https://arxiv.org/pdf/1903.11783) (2019).
- Rastogi et al. reformulate dialogue state tracking as context-aware query reformulation, serializing the dialogue state into natural-language tokens and using a pointer-generator with multi-task learning; reports significant absolute F1 gains on an internal and a public benchmark — [Rastogi et al., NAACL 2019](https://arxiv.org/pdf/1903.05164) (2019).
- A 2023 Alexa industry paper describes Rastogi et al. (2019) as formulating contextual carry-over as CQR — [ACL 2023 industry track](https://preview.aclanthology.org/fix_video/2023.acl-industry.58.pdf) (2023, search summary).

### Inferences
- Rewrite-then-parse makes the model's interpretation visible as text. For a dispatcher, a restatement such as "Touren morgen mit ADR" is a cheaper check than reading an RFC 6902 patch. This is a UX argument, not something the cited papers measure.
- The plan's direct state-carry-over avoids a second generation step, which helps latency, but it removes the human-readable intermediate.
- Latency figures for rewrite models were not found in this session. A small rewriter on a fixed-size prompt is likely feasible under 0.5 s, but this has not been verified.

### Gaps
- No latency or user-facing error-rate numbers for CQR in production were found.
- The "rewrite drops or invents a constraint" failure rate was not quantified in any source read here.

---

## Key Question 3: On-screen reference resolution (ReALM, MARRS, other): methods, accuracy, latency, model size

### Takeaway
Apple's ReALM (2024) resolves on-screen, conversational and background references by serializing the screen to text and ranking entity candidates with a language model. Its smallest model is reported to match GPT-4 on this task. MARRS (2023) splits the task into a query rewriter and a reference resolver, but reports no full benchmark. Exact ReALM numbers and model sizes could not be checked.

### Cited Findings
- ReALM frames reference resolution as language modeling: the screen is rebuilt as text from parsed entities with their positions, entities are tagged, and candidates are encoded as natural text while keeping relative spatial positions — [ReALM, arXiv 2024](https://arxiv.org/abs/2403.20329) (2024, search summary).
- ReALM's authors report that the smallest model gives absolute gains of over 5% on on-screen references over an existing system, and per press coverage the smallest model is comparable to GPT-4 while the larger ones outperform it — [ReALM, arXiv 2024](https://arxiv.org/abs/2403.20329); [VentureBeat, 2024](https://venturebeat.com/ai/apple-researchers-develop-ai-that-can-see-and-understand-screen-context) (search summary; press figures are secondary).
- ReALM's authors note limits: complex queries relying on nuanced positional understanding may fail, and not all on-screen entities are textual, which conflicts with a core assumption — [ReALM, SIGDIAL 2024](https://aclanthology.org/2024.sigdial-1.5.pdf) (2024, search summary).
- MARRS: an on-device system with a query rewriter (makes the request context-independent, handles anaphora and ellipsis) and a reference resolver (mention detector plus mention resolver producing reference spans) — [MARRS, CRAC 2023](https://arxiv.org/abs/2311.01650) (2023). The authors state that detailed benchmarks are out of scope for that paper.

### Inferences
- ReALM's candidate-ranking over serialized entities fits the plan's "referent among on-screen candidates" step well. The plan could serialize the visible rows with stable IDs, row attributes and position, then make the model output an ID or "none", which is a closed-set choice that can be validated in code.
- The reported on-screen gain is measured on a different entity type (UI elements, not table rows with attributes). Transfer to dispatch records is unverified.

### Gaps
- ReALM model sizes, per-model accuracy table, and latency: not verified (the Apple research page and arXiv full text were unreachable).
- No independent replication of ReALM was found.
- Whether MARRS has a public evaluation was not established.

---

## Key Question 4: Dialogue-state-tracking lessons on carrying over vs resetting slots

### Takeaway
In DST, carrying a slot forward when the user meant to drop it is a major and under-measured error source. Errors from earlier predictions propagate, and zero-shot LLMs miss carry-over of system-stated values. The plan carries the full view state into every turn, which is the setting where this propagation is most likely.

### Cited Findings
- Reading-comprehension DST adds an explicit binary carry-over decision before slot-type and value prediction, with gains on MultiWOZ 2.0 — [Dialog State Tracking: A Neural Reading Comprehension Approach, 2019](https://arxiv.org/pdf/1908.01946) (2019, search summary).
- One generative DST study reports that error propagation from its own previous predicted state raises error rate by about 2.47 times compared with using gold previous states, with carry-over operations as the largest error source — paper not identified in the search summary (search summary only).
- A zero-shot ChatGPT DST study on MultiWOZ reports failure to carry over about 28% of system-informed values — [ChatGPT for Zero-shot DST, 2023](https://arxiv.org/pdf/2306.01386) (2023, search summary).
- A multi-user MultiWOZ paper finds carry-over from earlier utterances is more reliable than from later ones — [Multi-User MultiWOZ, 2023](https://arxiv.org/pdf/2310.20479) (2023, search summary).
- SOM-DST proposes selectively overwriting memory so unchanged slots are not re-predicted — [SOM-DST, 2019](https://arxiv.org/pdf/1911.03906) (2019, search summary).
- Annotation inconsistencies in MultiWOZ 2.0 degrade slot carry-over models (search summary of the reading-comprehension DST work, 2019).
- SGD unseen-service evaluation: 57% of dev and 78% of test dialogues involve unseen services in one analysis; the top DSTC8 team reached 87% joint goal accuracy (92% seen, 85% unseen) — [SGD, 2019](https://arxiv.org/pdf/1909.05855); [SGD-X, 2021](https://arxiv.org/pdf/2110.06800) (search summary).
- SGD-X: two top schema-guided DST models (BERT- and T5-based) drop 12–18% joint goal accuracy under schema variations — [SGD-X, 2021](https://arxiv.org/pdf/2110.06800) (2021, search summary).

### Inferences
- Schema changes are relevant to the plan: if view columns are renamed or added, the carry-over model may degrade the way SGD-X reports. The patch layer should validate every path against the current schema and refuse silently changed meanings.
- Carry-over should be a per-slot decision, not a whole-state copy. A reasonable design is that each view constraint has an explicit "keep / drop / replace" status that the user can see, which matches the DST literature's separation of carry-over from value prediction.
- Measured "carried over a constraint the user wanted dropped" rates were not found. The only numbers are about omission (not carrying over), so the false-carry-over rate is a gap that the blueprint's own evaluation must measure.

### Gaps
- No source reports the rate at which systems wrongly keep a constraint the user meant to drop. This needs an in-house measure.
- The 78% carry-over error propagation figure was read in a search summary without a paper identified; do not cite it without the primary source.

---

## Key Question 5: German specifics: pronoun agreement, demonstratives, German context-dependent datasets

### Takeaway
German pronouns and demonstratives carry gender, number and case, which can filter referent candidates deterministically. No German context-dependent parsing or follow-up dataset was found. German anaphora work exists, and TüBa-D/Z-based resolvers use gender and number agreement as a candidate filter.

### Cited Findings
- A hybrid German anaphora resolver (Hinrichs, Filippova, Wunsch) keeps only candidate antecedents that match the pronoun in number and gender, using the TüBa-D/Z anaphora corpus — [Hinrichs et al., German anaphora resolution](https://www.lingexp.uni-tuebingen.de/sfb441/a1/Publikationen/GermanCAR.pdf) (year not confirmed in the search result).
- German permits semantic (lexical, referential or stereotypical) gender agreement as well as syntactic agreement; animacy and pronoun-antecedent distance can moderate which rule applies — [Cambridge chapter on gender (dis)agreement](https://www.cambridge.org/core/product/515DD4DA3ABC1074BDFB9C5E6C56A640) (year not confirmed).
- An English-German parallel coreference corpus (LREC 2018) notes that German pronouns and adjectives carry grammatical gender agreement, while English person pronouns are the only marked case — [English-German parallel coreference corpus, LREC 2018](https://aclanthology.org/L18-1065.pdf) (2018, search summary).
- Tuggener's dissertation reports state-of-the-art German coreference results with novel pronoun-resolution features — [Tuggener, University of Zurich](https://www.cl.uzh.ch/dam/jcr:b2212d28-6248-47dc-a4e3-04206ff4c6db/tuggener_diss.pdf) (year not confirmed).
- A 2025 corpus study of gender shifts in copular constructions (deTenTen20) tests biological gender, word length and distance as factors — [Graz RED abstract, 2025](https://static.uni-graz.at/fileadmin/_files/_cooperation_sites/_sfb-redundancy-deficiency/DAMPFHOFER_ONEA_RED_Abstract.pdf) (2025, search summary).
- German-20K is a TIB dataset for German semantic parsing; its context dependence is not confirmed — [German-20K, TIB](https://service.tib.eu/ldmservice/dataset/german-20k) (search summary).

### Inferences (grammar-based; not from a cited source unless stated)
- "ihn" (masc. accusative) and "ihm" (masc./neuter dative) point to masculine or neuter referents. "sie" is feminine singular or plural. "es" is neuter. "die" is ambiguous: feminine singular, plural, or relative pronoun. "der" is masculine nominative singular, feminine dative/genitive, or relative. The dispatcher's entity nouns have fixed genders (for example, Fahrer masc., Tour fem., Fahrzeug neut.), so gender filters candidate types. This is a deterministic filter the plan could use before the model call. Note that "der da" is not disambiguated by gender alone.
- "dessen" (masc./neuter genitive relative) and "deren" (feminine/plural genitive) mark possession and need the antecedent's gender. In a UI, they can be resolved to the row whose attribute matches, but this is an inference.
- German ordinals ("der zweite", "die zweite") carry the gender of the noun they modify, so the ordinal itself is a position reference when the list is visible. This is an inference from grammar.
- The "die" and "der" ambiguity means the model needs the sentence context, so a deterministic gender filter should narrow candidates, not decide them.

### Gaps
- No German context-dependent text-to-SQL, follow-up, or spoken-dialogue dataset was found. The dispatcher phrasings in the brief need an in-house dataset.
- Demonstrative-specific and possessive reference usage in dialogue was not found in the sources.
- The gender-agreement filter's accuracy on dialogue (vs written corpora) is not measured.

---

## Key Question 6: UX: should follow-ups narrow or replace by default?

### Takeaway
No source found compares narrow-versus-replace as a default in a dispatch or table-filter UI. Adjacent search studies show that a poor clarifying question hurts satisfaction, and that specific questions beat generic ones. This points toward asking only when confidence is low and keeping each change visible.

### Cited Findings
- A 2022 UvA study with 89 participants: a low-quality clarifying question lowered search performance and satisfaction, and a follow-up high-quality one recovered it — [Zou et al., 2022](https://irlab.science.uva.nl/wp-content/papercite-data/pdf/zou2022asking.pdf) (2022, search summary).
- A 2020 study of clarification panes in search engines (Zou et al.) found users respond to clarifying questions and that a model can predict which questions will not disrupt users — [Zou et al., arXiv 2020](https://arxiv.org/pdf/2006.00166) (2020, search summary).
- MIMICS-MM (UMass): users prefer multi-modal clarification over uni-modal, and crowd workers found the multimodal versions easier to understand — [UMass CIIR publication](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=1478) (year not confirmed, search summary).
- A 2024 study defines useful clarifying questions as those that raise satisfaction; specific questions beat generic ones and shorter ones helped — [arXiv 2402.01934](https://arxiv.org/pdf/2402.01934v2) (2024, search summary).
- A 2025 crowdsourced study (73 participants) found a gap between preference and performance for multimodal clarifying questions, which varied by task — [arXiv 2507.21285](https://arxiv.org/pdf/2507.21285v1) (2025, search summary; not confirmed as the same study).

### Inferences
- Narrow vs replace is a choice of default that should follow the cost of each error. Narrowing a view that the user expected to be replaced hides rows silently. Replacing a view the user expected to be refined loses context. The blueprint should make the default visible and reversible, not pick one silently.
- Because the search studies show a bad clarifying question costs more than it gains, clarifying should be used only when confidence is genuinely low. Otherwise a visible, undoable apply with a one-line "Verstanden als" restatement is the lower-cost path.

### Gaps
- No study of narrow-vs-replace in a filtered table, dispatch list or record view was found.
- No measure of how often users accept a wrong narrowing before noticing.

---

## Key Question 7 (evidence against the plan and alternatives)

### Takeaway
The plan's weakest points are the "never wrong" target (not met by any cited system), the reliance on implicit state carry-over (the main DST error source), and a single Jev choice over four modes plus referents (a compound decision whose errors are not separately measured). Alternatives with better auditability are rewrite-then-restate, a closed-set referent choice over serialized rows, and deterministic parsing for ordinals, attributes and gender.

### Cited Findings
- Benchmarks show that accuracy falls on later turns and that carry-over errors propagate (see Q1 and Q4), so an approach that relies on the model keeping state right on every turn has a known failure mode.
- ReALM's candidate-ranking approach over serialized entities is the closest published design to the plan's referent step — [ReALM, 2024](https://arxiv.org/abs/2403.20329).
- Alexa's rewrite approach produces an inspectable intermediate — [CQR, 2019](https://arxiv.org/pdf/1903.11783).

### Inferences
- Replace "never wrong" with a measurable safety property: every state change is previewed, undoable, and applied only above a confidence threshold; anything below it becomes a one-line clarification with two or three concrete options. This is achievable; accuracy alone is not.
- Split the Jev decision: keep deterministic parsing for ordinals ("der zweite"), attribute filters ("mit ADR") and gender-filtered candidates; use the model only for the residual choice (mode and referent). Evaluate mode and referent errors separately, because a wrong mode is usually more costly than a wrong referent.
- Consider a rewrite-plus-restatement step ("Verstanden als: ...") shown above the patch. It costs a generation step, so latency must be measured against the 0.5 s budget before committing.
- Validate every RFC 6902 patch against the schema and against the current view state before applying it, and refuse patches that reference an entity ID not present on screen.
- Latency of a small multiple-choice model on a serialized screen was not measured in any source. The 0.5 s budget should be tested on the target hardware before the design is fixed.

### Gaps
- No source reports an end-to-end system with a 0.5 s budget and zero-error requirement; the requirement cannot be checked against published work.
- Calibrated multiple-choice models for context mode classification were not found in the literature read here.

---

## Source access and limits

- arxiv.org, aclanthology.org and machinelearning.apple.com did not resolve in this sandbox. Papers were read through search-result summaries, not full text. Figures marked "search summary" should be checked against the primary PDF before the blueprint cites them.
- Allowing arxiv.org, aclanthology.org and machinelearning.apple.com in the session network settings would let the per-turn SParC/CoSQL numbers, ReALM model sizes and latency, and MARRS evaluation status be verified.
- GitHub README for taoyds/sparc (fetched) gives no leaderboard numbers and no dataset counts; it points to the SParC task page and cites the ACL 2019 paper and Spider (2018).
