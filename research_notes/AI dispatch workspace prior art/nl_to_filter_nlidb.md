# NL-to-filter query understanding and NLIDB prior art

Research date: 2026-12-13. Tool budget was about 17 calls (slightly above the ~15 guideline). Several primary sources were not reachable: `powerbi.microsoft.com` failed DNS resolution in this session, and Otto, eBay, Zalando's spelling write-ups and the SymSpell/Norvig/Hunspell repos were not fetched. Everything below comes from search-result summaries unless marked "fetched". Treat numbers as "as reported by the cited source", not re-verified.

Tags: **[F]** = fact with source; **[I]** = inference by me; **[GAP]** = not found.

---

## 1. PRECISE (Popescu, Etzioni, Kautz, IUI 2003; COLING/AAAI 2004 follow-ups)

### Takeaway
PRECISE gave a correctness guarantee only on a defined class of "semantically tractable" questions, and refused the rest. This is the closest published precedent for the "abstain, never guess" requirement, and its coverage numbers are the main evidence on how far that approach reaches.

### Cited Findings
- **[F]** The system maps each question in a defined tractable class to SQL and is proven correct for that class; outside it, it reports that it does not understand. Source: Popescu, Etzioni, Kautz, "Towards a Theory of NLIDBs" (2003), https://www.cs.virginia.edu/~rmw7my/papers/popescu-etzioni-kautz.pdf (abstract/excerpts only; full text not fetched).
- **[F]** On several hundred questions from user studies over three benchmark databases, over 80% were semantically tractable and PRECISE answered them correctly. Same source (search summary).
- **[F]** On ATIS, PRECISE reported 93.8% accuracy. Source: "PRECISE on ATIS: Semantic Tractability and Experimental Results" (AAAI 2004), https://cdn.aaai.org/AAAI/2004/AAAI04-161.pdf.
- **[F]** A 2015 replication/generalisation study (arXiv 1508.01306, https://arxiv.org/pdf/1508.01306) notes there was little follow-up work after PRECISE.
- **[F]** The 2004 extension composes statistical parsing with semantic tractability (search summary, title only; https://cdn.aaai.org/AAAI/2004/AAAI04-161.pdf).

### Inferences
- **[I]** The tractable class is defined by a matching step: every query token must map to a unique database element. Ambiguous or unknown tokens fall outside the class. This is the same logic that the blueprint's "abstain on unmatched entity" rule would need.
- **[I]** "Share of tractable questions" is the number that decides whether the design is usable. The 80% figure came from user-study questions on small schemas; in a transport SaaS, the share of questions that are fully covered by a fixed filter vocabulary is likely to be similar in kind but must be measured on the tenant's own logs.
- **[I]** What happened to the rest: PRECISE did not guess; it reported non-understanding. The research literature lacks a clean follow-up on how users reacted to refusals, which is the gap to test in the blueprint.

### Gaps
- **[GAP]** Full-text tractability definition (the exact conditions) was not read. Needed before we claim the blueprint matches it.
- **[GAP]** No production deployment of PRECISE was found.

---

## 2. NaLIR (Li & Jagadish, PVLDB 2014/2015) and ATHENA (Saha et al., PVLDB 2016)

### Takeaway
NaLIR made interpretation visible and let users disambiguate; ATHENA reported very high precision on its own workloads by using an ontology. Neither was evaluated on a production dispatch-style vocabulary, and their reported numbers are not comparable to each other.

### Cited Findings
- **[F]** NaLIR: "Constructing an Interactive Natural Language Interface for Relational Databases", PVLDB 8(1), 2014, pp. 73–84, https://www.vldb.org/pvldb/vol8/p73-li.pdf. User studies found the system usable, including by naive users for fairly complex ad-hoc queries (search summary; full text not fetched).
- **[F]** NaLIR's key design: user interaction is part of interpretation. An ablation with interaction disabled always takes the top-ranked interpretation. Same source.
- **[F]** NaLIR pipeline (per survey, https://arxiv.org/pdf/1906.08990): parse with the Stanford parser, ask the user about ambiguous phrases, present candidate interpretations to pick from; the approach is highly dependent on parse-tree quality.
- **[F]** NaLIR demo (SIGMOD 2014, pp. 709–712, https://dl.acm.org/doi/10.1145/2588555.2594519) supports nested queries, aggregation and several join types.
- **[F]** ATHENA: "ATHENA: An Ontology-Driven System for Natural Language Querying over Relational Data Stores", PVLDB 9(12), 2016, https://www.vldb.org/pvldb/vol9/p1209-saha.pdf. Reported 100% precision on GEO and MAS workloads and 99% on FIN (financial ontology). Search-summary source; verify against the PDF before quoting.
- **[F]** ATHENA maps query tokens to ontology elements using database values and synonyms, then ranks interpretations, then generates OQL. Same source.
- **[F]** ATHENA++ (PVLDB 13, 2020, https://www.vldb.org/pvldb/vol13/p2747-sen.pdf) reports 78.89% on Spider dev and 88.33% on FIBEN. Different benchmark; not comparable to 2016 precision.
- **[F]** One ResearchGate snippet for ATHENA gives 88.3% recall without naming the workload. Unverified; do not cite.
- **[F — conflict]** A ResearchGate page for NaLIR contained a sentence saying "we make no user-study or benchmark claims". It contradicts the PVLDB paper and is most likely mixed-in text from another document. Do not use it.

### Inferences
- **[I]** Showing the interpretation (NaLIR's candidate list, ATHENA's ranked interpretations) is the pattern closest to the blueprint's chips. The lesson is that the interpretation must be shown *before* execution when the result would be consequential, not only as a label after the fact.
- **[I]** Both systems depend on a curated ontology or schema mapping per domain. That is the same dependency that killed many NLIDBs in industry, and it is the main risk for tenant-specific values (cities, customers, ADR codes).

### Gaps
- **[GAP]** NaLIR and ATHENA user-study numbers (task completion times, error rates) were not extracted. Read PVLDB 8 p.73 and PVLDB 9 p.1209 before citing specifics.
- **[GAP]** No production deployment reports for either system.

---

## 3. Why commercial NL query features were wound down

### Tableau Ask Data
- **[F]** Tableau retired Ask Data and Metrics: in Tableau Cloud in February 2024, and in Tableau Server with 2024.2. Lens-related REST methods are retired in API 3.22. Source: Tableau help, https://help.tableau.com/current/api/rest_api/en-us/REST/rest_api_ref_ask_data_lens.htm (search summary; page not fetched).
- **[F]** Tableau's own blog (https://www.tableau.com/blog/tableau-metrics-and-natural-language-query-evolve-tableau-pulse) frames the change as moving to Pulse. Search summary says Tableau described customers as finding it "not natural enough". I could not verify that exact wording in the primary text.
- **[I]** The replacement is a proactive, curated-metrics model (Pulse) rather than free-form questions. That is a vendor-side signal that free-form NL search did not earn trust at scale.

### Power BI Q&A
- **[F]** Microsoft Message Center notice MC1218421 (https://mc.merill.net/message/MC1218421, a third-party mirror of the Microsoft notice) and Microsoft's blog "Deprecating Power BI Q&A" (https://powerbi.microsoft.com/en-us/blog/deprecating-power-bi-qa/, not fetched) announce retirement and point to Copilot for Power BI. Original date per these sources: end of December 2026.
- **[F — conflict]** Later third-party sources (metisbi.co.uk, mwpro.co.uk, Sept 2026) say the date moved to February 2027. I could not verify this on Microsoft pages; the Microsoft blog host was unreachable in this session. Treat the date as unresolved.
- **[F]** Copilot for Power BI requires paid capacity (F2 or P1) per a third-party source (datastudios.org); a later source says smaller Fabric capacities now work. Not verified against Microsoft.
- **[F]** No Copilot replacement is planned for embedded Q&A (PaaS), per a third-party migration blog. Not verified.
- **[F — user reports]** Forum threads on the Fabric community (2022–2025) report: same question giving different answers after refresh; correct in Power BI Desktop but wrong in the Service; answers depend on how well the semantic model is named (https://community.fabric.microsoft.com/t5/Service/Q-amp-A-tool-gives-inconsistent-answers-for-the-same-question/m-p/2679108; https://community.fabric.microsoft.com/discussions/power-bi-web-app/power-bi-qa-visual-works-in-desktop-but-not-in-power-bi-service/4699604). A third-party blog says Q&A can show a confidently rendered wrong chart (https://lets-viz.com/blogs/how-power-bi-q-a-natural-language-queries-work). This is an outside view and a sample of threads, not a survey.
- **[GAP]** No Microsoft statement on Q&A accuracy was found.

### ThoughtSpot (token-based search)
- **[F]** ThoughtSpot translates NL into token-based relational search over a semantic model; the matched tokens (measures, attributes, filters) are displayed so the user can verify them. Source: ThoughtSpot documentation as summarised by third-party reviews (https://archive-docs-thoughtspot-com.vercel.app/cloud/10.14.0.cl/search-sage); primary not fetched.
- **[F]** ThoughtSpot's documentation (search summary) states average accuracy above 80% for a single-use-case model with clear names and at most 50 columns, and around 60% for complex models with thousands of columns and overlapping names. Accuracy depends on the semantic model quality.
- **[F — third-party]** One review reports 82.8% across 1,533 questions for the newer Spotter product, with the vendor's own exam showing roughly one error in six. Indicative only.
- **[I]** The speed and predictability of ThoughtSpot comes from (a) restricting the grammar to a finite set of tokens, (b) matching against a pre-modelled, joined warehouse, and (c) showing the tokens. This is deterministic in the same sense as PRECISE: no free SQL generation. Its accuracy ceiling is the semantic model, which is the same ceiling our design would hit.
- **[GAP]** No ThoughtSpot latency figures were found. "Speed" claims in the search results were unsourced.

### Summary of wind-down evidence
- **[I]** The common failure in the sources is not the parser, it is the semantic model: naming, joins, overlapping columns. Vendors that kept the feature (ThoughtSpot) tie it to a curated model and show tokens. Vendors that retired it (Tableau, Power BI) report weak trust and move to curated/proactive features or to LLM copilots. This is an inference from few sources, not a finding that either vendor stated.

---

## 4. E-commerce query understanding (Amazon, eBay, Zalando, Otto)

### Takeaway
Attribute extraction and spelling correction in production e-commerce search are published mainly by Amazon, with an emphasis on weak supervision from behaviour logs. Zalando and Otto were not found with detailed spelling-latency write-ups in this session.

### Cited Findings
- **[F]** QUEACO (Amazon, 2021): query attribute value extraction in two phases, named-entity recognition and attribute-value normalisation, using weakly labelled behaviour data. https://www.amazon.science/publications/queaco-borrowing-treasures-from-weakly-labeled-behavior-data-for-query-attribute-value-extraction
- **[F]** Amazon "Implicit query parsing for product search" separates explicit attributes (in the text) from implicit ones (inferred from behaviour and a knowledge graph). https://www.amazon.science/publications/implicit-query-parsing-for-product-search
- **[F]** Amazon "Query Attribute Recommendation at Amazon Search" describes structuring open-text queries into metadata tags to improve precision and relevance. https://www.researchgate.net/publication/363645860_Query_Attribute_Recommendation_at_Amazon_Search (ResearchGate, search summary).
- **[F]** Phonetic spelling correction in e-commerce, ACL ECNLP 2022, reports deployment serving hundreds of millions of customers. https://aclanthology.org/2022.ecnlp-1.9/ (abstract-level claim from search summary).
- **[F]** "Search Query Spell Correction with Weak Supervision in E-commerce", ACL Industry 2023, notes that most spelling errors come from users who do not know the spelling and type phonetically. https://aclanthology.org/2023.acl-industry.66/
- **[F]** A Walmart Search Science slide deck identifies over-correction as a trade-off: a term that looks wrong may be a valid query. https://www.slideshare.net/slideshow/spelling-correction-systems-for-ecommerce-platforms/59660708
- **[F]** "Domain specificity and data efficiency in typo-tolerant spell checkers: the case of search in online marketplaces" (2023). https://arxiv.org/pdf/2308.01976 (title only read; not fetched).
- **[F]** Zalando Engineering (March 2026) describes AI-as-a-judge for search quality, used to validate spell correction and lemmatisation in new languages and to compare NER tags across translated queries. https://engineering.zalando.com/posts/2026/03/search-quality-assurance-with-llm-judge.html
- **[F]** Chang & Deng (eds.), *Query Understanding for Search Engines*, Springer IR Series vol. 46, 2020, DOI 10.1007/978-3-030-58334-7. Chapters include Query Classification (Guo & Lan), Query Segmentation and Tagging (Wang), Query Intent Understanding (Dou & Guo), Query Spelling Correction (Li, pp. 103–127), Query Rewriting, Query Auto-Completion. https://link.springer.com/book/10.1007/978-3-030-58334-7 (chapter list from search results; page numbers differ between Springer and Google Books, so check the publisher).

### Inferences
- **[I]** For a closed vocabulary of filter values (tenant-specific cities, statuses, ADR codes), the e-commerce pattern of learned attribute extraction is more than needed. A deterministic dictionary plus fuzzy match is the more controllable option; the e-commerce papers mostly solve open-vocabulary extraction, which we do not have.
- **[I]** The over-correction trade-off (Walmart deck) is the central risk for the blueprint: a dispatcher's valid rare word, a short city code, or a customer name must not be rewritten silently.

### Gaps
- **[GAP]** No Otto or eBay publication on query understanding was found in this session.
- **[GAP]** Spelling-correction latency numbers for production systems were not found; the phonetic paper's latency was not extracted.
- **[GAP]** Amazon "e-commerce workshop" venue was not confirmed.

---

## 5. Spelling correction at low latency

### Cited Findings
- **[F]** SymSpell (Garbe, https://github.com/softwx/symspell and https://github.com/wolfgarbe/SymSpell): symmetric-delete algorithm; the author reports about 0.000033 s/word at edit distance 2 and 0.000180 s/word at edit distance 3, single core, 2012 MacBook Pro. Author's self-reported benchmark; the README also reports speedups against BK-trees (about 1,870x) and Norvig's corrector.
- **[F]** Independent test (Solr-based customisation, search-summary source): vanilla SymSpell 88.80% vs Lucene spellchecker 78.96% on one domain dataset; a weighted variant scored 75.74%. Single dataset; no source link fetched beyond the search result.
- **[F]** A C99 port reports 82–84% correction accuracy (own estimate; https://suman-pokhrel.com.np/symspell-c99.html).
- **[F]** Tektite tutorial and Medium write-up (2012) describe the same algorithm; https://wolfgarbe.medium.com/1000x-faster-spelling-correction-algorithm-2012-8701fcd87a5f.
- **[GAP]** Norvig's noisy-channel corrector, Hunspell German dictionaries, and error-rate data on proper names were not fetched in this session. Known from general background only; cite primary sources before use.

### Inferences
- **[I]** SymSpell's latency (tens of microseconds per word) is far below the 0.5 s budget, so latency is not the constraint; the constraint is precision of the candidate ranking. Correction should be applied only when the corrected token maps to a known tenant value, which avoids rewriting valid rare words.
- **[I]** For proper names (cities, customers), a phonetic key (Kölner Phonetik or similar) plus edit distance against the tenant's own value list is more likely to help than a general-language dictionary. Not verified; needs an evaluation on tenant data.

---

## 6. German decompounding

### Cited Findings
- **[F]** CharSplit (Tuggener, https://github.com/dtuggener/CharSplit): n-gram splitter trained on ~1 million German nouns from Wikipedia. README claims ~95% accuracy for head detection on the GermaNet compound test set.
- **[F]** Cooking-domain evaluation: 91.4% correct splits without special training (search summary; source not fetched).
- **[F]** Tuggener 2018 neural sequence model paper (https://ceur-ws.org/Vol-2226/paper5.pdf, Swiss German): CharSplit 0.879 vs GRU 0.956 in one comparison; CharSplit 2 points below a dictionary method on GermaNet. Swiss German: 90.65 with Fugen-S, 93.26 without.
- **[F]** CharSplit's known weakness: linking elements (Fugen-s, Fugen-en) attached to the head are often mis-handled (search summary).
- **[F]** EMNLP 2023 "Evaluating and Improving Decompounding Performance" exists (https://aclanthology.org/2023.emnlp-main.24.pdf); not read.
- **[GAP]** SECOS, compound-split and Hunspell decompounding accuracy/latency were not retrieved.

### Inferences
- **[I]** Transport vocabulary is domain-specific (e.g., "Rewe-Sendung", "Palettenstellplatz"). A decompounder trained on general German nouns will over-split or under-split. Splits should be used only as candidates that must map to tenant values; never as the final interpretation.
- **[I]** Decompounding accuracy ranges from ~88% to ~95% across the cited sources, all on different data. A 5–10% error rate on compounds is material if the system acts on it without confirmation.

---

## 7. Text-to-SQL error rates (2023–2026)

### Cited Findings
- **[F]** Spider 2.0 (Lei et al., ICLR 2025; https://rhythmcao.github.io/publication/2025-spider2/2025-spider2.pdf): the strongest reported text-to-SQL method at publication solved only about 5.7% of Spider 2.0-lite tasks (DAIL-SQL + GPT-4o, per a summary at https://atlas.scime.ai/paper/82500/spider-2-0-evaluating-language-models-on-real-world-enterprise-text-to-sql).
- **[F]** Same work: 91.2% on Spider 1.0 and 73.0% on BIRD for the reference method in the search summary (CHESS was the top BIRD system at the time).
- **[F]** A 2025 paper reports Spider 2.0 under multi-step agentic evaluation at about 21.3% (https://arxiv.org/pdf/2509.23579 is a related Jackal paper; the 21.3% figure itself is from the search summary and not verified).
- **[F]** BIRD scores strict execution-match including column order; Spider 2.0-Snow uses a more lenient script, so the two are not comparable (search summary citing a 2025 paper).
- **[F]** A 2026 audit reports substantial annotation errors in BIRD (Jin et al. 2026, cited in search summary). Absolute BIRD scores are therefore uncertain.
- **[F — unverified]** A 2026 blog reports best BIRD at 83.4% (humans 93%) and Spider 2.0-Snow at 96.70%. Could not confirm on leaderboards; do not cite as fact.
- **[F]** Jackal (text-to-JQL, enterprise): an execution-based benchmark exists (https://arxiv.org/pdf/2509.23579, and agentic follow-up 2604.09470). Numbers not extracted.

### Inferences
- **[I]** The silent-wrong-answer risk is the main production issue: execution succeeds, and the SQL answers a different question. Benchmarks measure execution match against a gold query, not whether a human would accept the interpretation. For the blueprint, the relevant metric is "wrong filter applied and shown", which no benchmark above measures directly.
- **[I]** A deterministic plan with a fixed filter vocabulary has no free SQL generation, so it avoids the join and aggregation errors that dominate text-to-SQL error rates. The trade-off is coverage.

### Gaps
- **[GAP]** No enterprise production error rate with a sourced denominator was found. Vendor numbers (ThoughtSpot, Power BI) are the only production-ish figures, and they are self-reported.

---

## 8. Implications for the blueprint (inferences only)

1. **[I]** The PRECISE model (proof for a bounded class, refusal outside it) is the right precedent for "never show a wrong result". The blueprint should state its tractable class explicitly (filter vocabulary, operators, date forms) and measure the share of dispatcher queries inside it on logs before committing.
2. **[I]** The evidence against the plan: the wind-down of Ask Data and Q&A, and their forum reports, all point to the semantic model and value-matching being the failure point, not the parser. The blueprint's entity/value recognition against tenant data is exactly that point, so it needs its own accuracy target and test set.
3. **[I]** Over-correction is the main spelling risk. Apply correction only when the corrected form matches a tenant value or a closed vocabulary term; otherwise abstain or show the candidate as a question.
4. **[I]** German compound splits are candidates, not decisions. Benchmarks of 88–95% imply a material error rate on unseen domain words.
5. **[I]** Showing the applied filters as removable chips is consistent with NaLIR's interpretation-in-the-loop finding and ThoughtSpot's visible tokens. Neither source measured whether chips reduce wrong-result acceptance; that is an open test.
6. **[I]** Latency is not the binding constraint: SymSpell-class lookup is microseconds, and the budget is 0.5 s. The binding constraints are ranking precision and clarification cost.

## 9. Source-quality notes
- Primary sources not reached: powerbi.microsoft.com (DNS failure), Otto/eBay/Zalando spelling write-ups, SymSpell/Norvig/Hunspell READMEs (only search snippets), PRECISE full text, NaLIR/ATHENA full text.
- Conflicts flagged: Power BI retirement date (Dec 2026 per Microsoft message center mirror vs Feb 2027 per third parties); NaLIR ResearchGate snippet contradicts PVLDB paper; ATHENA recall figure unsourced.
- Year of each source: PRECISE 2003/2004; NaLIR 2014; ATHENA 2016; ATHENA++ 2020; Amazon QUEACO 2021; ACL ECNLP 2022; ACL Industry 2023; Spider 2.0 2025; Chang & Deng 2020; Tableau retirement 2024; Power BI retirement notice 2025 (mirror), updated 2026 by third parties; Zalando 2026; Tuggener neural paper 2018; CharSplit repo (undated, ~2018); SymSpell self-benchmark 2012.
