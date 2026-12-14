# Semantic parsing by candidate selection vs. generation, and German task-oriented parsing

Status as of 2026-12-13. Research was done in a session where arxiv.org and aclanthology.org did not resolve (network allowlist), so paper facts come from search-result snippets and the GitHub READMEs (fetched via raw.githubusercontent.com). Where a number is a snippet summary and not checked against the paper table, it is marked "snippet". No per-language German table values were retrieved; the German numbers are a gap. Nothing from the literature after 2024 was reached; 2025-2026 coverage is a gap.

Bottom line (inference from the evidence below): candidate selection buys precision only when the gold parse is in the candidate set, and the literature offers no measured recall figure for enumerated canonical candidates on real user German. The main risks in a German dispatcher setting are slot-value errors (entity and value resolution), not the choice among candidates. A selector's self-reported confidence is not a calibrated abstention signal without held-out validation.

## Q1. Canonical-utterance selection: Wang et al. 2015 and Berant & Liang 2014

### Takeaway
Both papers generate logical forms from a grammar, render each as a canonical utterance, and pick the candidate whose rendering matches the user input. Wang et al. 2015 bootstrap a new domain from grammar-generated canonical utterances paraphrased by crowdworkers. Berant & Liang 2014 rank candidates with a paraphrase model. Neither source found in this session reports a candidate-recall figure for real user language or a list of failure modes, so those are gaps.

### Cited Findings
- Wang, Berant & Liang (2015) "Building a Semantic Parser Overnight" (ACL-IJCNLP 2015, pp. 1332-1342): the method generates canonical utterances from a grammar, has crowd workers paraphrase them, and trains a log-linear parser on the paraphrased data, for a new domain with no training examples — [ACL Anthology P15-1129](https://aclanthology.org/P15-1129/) (from search snippet)
- Berant & Liang (2014) "Semantic Parsing via Paraphrasing" (ACL 2014, P14-1133): the system generates candidate logical forms, each with a canonical natural-language realization, then uses a paraphrase model to pick the realization that best paraphrases the input. It reports a relative 12% accuracy gain on WebQuestions over the prior state of the art and matches the best system on Free917; WebQuestions has 5,810 question-answer pairs — [ACL Anthology P14-1133](https://aclanthology.org/P14-1133.xml) (snippet; absolute accuracy not retrieved)
- Shin et al. (2021) report that the Overnight dataset, the source of the Wang et al. domains, is one of three evaluation sets (Overnight, Break, SMCalFlow) for LM paraphrasing into a controlled English-like sublanguage, and say the authors do not expect to match state-of-the-art models trained on large task-specific data; the aim is rapid prototyping — [Shin et al. 2021 arXiv 2104.08768](https://arxiv.org/abs/2104.08768) (snippet)

### Inferences
- Candidate selection over canonical utterances is bounded by candidate recall: if the user phrasing is not paraphrased into any rendered candidate, the selector cannot pick the right parse. Wang et al. 2015's paraphrase step is the mechanism that raises recall, and it costs crowd annotation. This is an inference from the design, not a reported result.
- The Berant & Liang 2014 method ranks against the input and does not abstain. A production design needs an explicit "no candidate is good" outcome that the paper does not supply.

### Gaps
- Per-domain Overnight accuracies and the oracle candidate coverage (fraction of examples whose gold parse is among the candidates) were not retrieved for either paper. The PDFs were not reachable.
- Failure modes and coverage limits as stated by the authors were not retrieved. The snippets say nothing about them.
- The number of Overnight domains and the exact Wang et al. 2015 accuracies are not confirmed here.

## Q2. Constrained decoding over canonical or grammar-valid outputs: Shin 2021, BenchCLAMP, constrained LM

### Takeaway
Constraining an LM's output to a grammar guarantees well-formed parses and helps few-shot prompted models most. It does not guarantee the parse is the intended one: a constrained output can be well-formed and wrong. BenchCLAMP reports that constraining output lets encoder-decoder LMs match or beat prior state of the art on semantic parsing. Exact figures were not retrieved.

### Cited Findings
- Shin et al. (2021, EMNLP, pp. 7699-7715): LM priming (dynamic prompt creation or fine-tuning) plus constrained decoding, to keep outputs well formed for a target representation; evaluated on Overnight, Break and SMCalFlow; the code is at github.com/microsoft/semantic_parsing_with_constrained_lm — [ACL Anthology 2021.emnlp-main.608](https://aclanthology.org/2021.emnlp-main.608); [repo README (fetched, raw)](https://raw.githubusercontent.com/microsoft/semantic_parsing_with_constrained_lm/main/README.md) (README confirms the EMNLP 2021 citation and points to a separate BenchCLAMP README; it contains no result numbers)
- BenchCLAMP (Roy et al. 2022 arXiv; NeurIPS 2023 Datasets and Benchmarks): pairs context-free grammars for seven semantic parsing datasets and two syntactic parsing datasets with a constrained decoding interface; the paper reports that encoder-decoder pretrained LMs can match or surpass state-of-the-art when outputs are constrained to be valid; constrained decoding matters most for few-shot prompted models — [arXiv 2206.10668](https://arxiv.org/abs/2206.10668); [NeurIPS 2023 abstract](https://proceedings.neurips.cc/paper_files/paper/2023/hash/9c1535a02f0ce079433344e14d910597-Abstract.html) (snippet)
- BenchCLAMP source discrepancy: the arXiv v2 abstract says eight LMs were benchmarked (including two GPT-3 variants); the NeurIPS abstract says seven. Flagged as a source conflict; the NeurIPS version is treated as authoritative but not verified.
- BenchCLAMP uses Lispress match for SMCalFlow and treats the development set as the test set, because no public SMCalFlow test set exists (snippet).

### Inferences
- A grammar-constrained decoder is a structural guarantee against invalid parses, so it fits the "never show a wrong answer" rule only for the validity half. The semantic half still needs a confidence or abstention mechanism (see Q4).
- A small constrained seq2seq model could in principle run inside the 0.5 s budget for filters and forms, while Haiku at 1.4-3 s cannot. This is an inference; no latency measurement exists here.

### Gaps
- Microsoft's repo README lists no result tables; BenchCLAMP's per-dataset numbers (including the constrained vs. unconstrained gap) were not retrieved.
- No measured Overnight or SMCalFlow numbers from Shin et al. 2021 were retrieved.

## Q3. SMCalFlow, TOP/MTOP/MASSIVE/xSID/MultiATIS++ results for German

### Takeaway
German is covered by MTOP (German is one of six MTOP languages), MASSIVE (locale de-DE of 51) and xSID (Standard German plus Swiss German and Bavarian test sets). None of the German per-language exact match or slot F1 numbers were retrieved, so the German-specific comparison is open. The dominant error classes reported for MTOP-type models are slot-value mismatches for LLM-bootstrapped parsers and intent and slot errors for transformer baselines.

### Cited Findings
- SMCalFlow (Andreas et al. 2020, TACL vol. 8, pp. 556-571): about 40K natural English dialogues on calendars, locations, people and weather; dataflow representation and metacomputation — [ACL Anthology 2020.tacl-1.36](https://aclanthology.org/2020.tacl-1.36); [project page leaderboard](https://microsoft.github.io/task_oriented_dialogue_as_dataflow_synthesis) (snippet)
- SMCalFlow leaderboard (snippet, Microsoft project page): the top listed single model is "Value-Agnostic Conversational Semantic Parsing" (May 2021) at test accuracy about 0.7375 (0.7527 ignoring refer cases); a Seq2Seq single model (Aug 2020) is at about 0.6678 — [leaderboard](https://microsoft.github.io/task_oriented_dialogue_as_dataflow_synthesis). Exact match on the original SMCalFlow is the accuracy metric here; these are English numbers.
- Wizwand aggregator values of 88.5 (CS i.i.d.) and 77.3 (8-shot CS) and a "program accuracy" of 88.9 are a codeswitching variant and a different metric. Not comparable; do not use as German or standard EM figures — [Wizwand SMCalFlow](https://www.wizwand.com/dataset/smcalflow) (snippet; aggregator, unverified)
- MTOP (Li et al. 2020 arXiv 2008.09335; EACL 2021 pp. 2950ff, [aclanthology 2021.eacl-main.257](https://aclanthology.org/2021.eacl-main.257)): six languages incl. German; the arXiv abstract reports zero-shot cross-lingual exact match of 67.2% averaged over five target languages vs. 77.7% for the best in-language model (snippet; not checked against the table). A 2021 paper cites XLM-R at 77.20 exact match on MTOP overall, not German-only (snippet).
- MTOP error analysis (Desai & Aly 2021, [arXiv 2105.13496](https://arxiv.org/abs/2105.13496)): BART and XLM-R on TOP and MTOP, German included; error taxonomy covers intent, slot, out-of-domain, mode and validity errors; about 100 errors annotated per MTOP language (snippet; counts ambiguous in the snippet).
- MTOP LLM bootstrapping (Rosenbaum et al. 2022, [arXiv 2210.07313](https://arxiv.org/abs/2210.07313)): on the MTOP dev set across five languages, "slot value mismatch" (right structure, wrong slot values) is the most frequent error class at 41.1% (snippet).
- ZeLa (LREC 2024, [aclanthology 2024.lrec-main.1547](https://aclanthology.org/2024.lrec-main.1547.pdf)): LLM-based zero-shot multilingual parser evaluated on MTOP and MASSIVE with exact match; on MTOP its exact match exceeds a prior state of the art by 1.43 points (snippet). No German breakdown and no error analysis seen.
- MASSIVE (FitzGerald et al., arXiv 2204.08582, ACL 2023): 1M utterances, 51 locales, 18 domains, 60 intents, 55 slot types, translated from SLURP; German is locale de-DE; baselines XLM-R and mT5 with intent accuracy, slot F1 and exact match — [arXiv 2204.08582](https://arxiv.org/abs/2204.08582); [dataset README (fetched, raw)](https://raw.githubusercontent.com/alexa/massive/master/README.md). The README notes an evaluation-code bug fix in June 2022 and that the leaderboard and paper baselines were updated, so only the corrected numbers should be cited. Per-language de-DE numbers were not retrieved.
- xSID (NAACL 2021): cross-lingual slot and intent benchmark, English-trained, 13 languages incl. German; best slot transfer via joint masked LM, best intent transfer via machine translation (snippet) — [NAACL 2021 paper](https://preview.aclanthology.org/moar-dois/2021.naacl-main.197.pdf). Standard German numbers not retrieved.
- XSemPLR (2023, [arXiv 2306.04085](https://arxiv.org/abs/2306.04085)): cross-lingual semantic parsing incl. German, but on geography with SQL and mT5, with execution-based exact match; not a task-oriented benchmark (snippet).
- MultiATIS++ results: not searched in this session (gap).

### Inferences
- For a German dispatcher stack, the most likely failures are value and entity errors (slot values, place names, names with typos, date expressions), because the MTOP and Rosenbaum error classes point there. The selection step matters less than value grounding.
- German compounding, separable verbs and date grammar are not analysed in any retrieved source. Treat them as untested risks.

### Gaps
- German exact match and slot F1 for MTOP, MASSIVE and xSID: not retrieved (paper tables unreachable; GitHub READMEs have no tables). The MTOP 67.2 and 77.7 figures are averages, not German.
- MultiATIS++ and TOP German numbers: not retrieved.
- SMCalFlow exact match for T5 or other LLM baselines: not retrieved.
- No 2024-2026 German-specific error analysis of LLM parsers was found.

## Q4. Detecting that the correct parse is not among the candidates

### Takeaway
The retrieved literature gives confidence-modelling and threshold methods but no measured method for detecting missing-gold candidates. Dong, Quirk & Lapata (2018) show that posterior probability is a poor confidence signal for neural parsers and that a dedicated confidence model with a threshold gives a coverage/accuracy trade-off. The design's "Jev yes/no: plan matches exactly" check is a form of this, and no evidence in this session shows it is calibrated.

### Cited Findings
- Dong, Quirk & Lapata (2018, ACL, pp. 743-753, P18-1069): posterior probability is no longer a good confidence indicator for neural parsers; they define metrics for three sources of uncertainty; their confidence model significantly outperforms a posterior-probability baseline and gives better interpretations than attention scores; thresholding gives a good coverage/accuracy trade-off; datasets are IFTTT and DJANGO — [ACL Anthology P18-1069](https://aclanthology.org/P18-1069/) (snippet; no numbers retrieved)
- "Make a Choice! Knowledge Base Question Answering with In-Context Learning" (2023, [arXiv 2305.13972](https://arxiv.org/abs/2305.13972)): a ranker shortlists candidate logical forms, the LLM answers a multiple-choice version, and the LLM's direct answer is the fallback when the ranker is uncertain (snippet). This is the closest retrieved design to "select among candidates, fall back otherwise"; its numbers were not retrieved.
- CASPER (Pasupat, Zhang & Guu, EMNLP 2021, [arXiv 2110.08458](https://arxiv.org/abs/2110.08458); [aclanthology 2021.emnlp-main.607](https://aclanthology.org/2021.emnlp-main.607)): retrieves exemplars from an editable index, appends them to the query and generates the parse with a fine-tuned T5; reports state of the art on MTOP and new-domain parsing; changing the index changes behaviour without retraining (snippet). No SMCalFlow result was found, contrary to the brief's suggestion.

### Inferences
- Retrieval-augmented exemplars (CASPER) offer a second recall channel that does not depend on hand-written canonical utterances, which is an alternative to enumeration. It still has no abstention signal of its own.
- Any abstention threshold (for Jev confidence, or for an "exact plan match" yes/no) must be fit on held-out German dispatcher utterances, with a coverage/accuracy curve as in Dong et al. 2018. Jev's calibration claim is not evidenced here and must be measured.
- A "part of request not covered" check can only catch uncovered spans if the candidate renderer exposes which tokens each candidate consumed. Inference from the design.

### Gaps
- No retrieved paper measures the rate at which the gold parse is absent from an enumerated candidate set, nor the false-accept rate of a "plan matches exactly" check.
- Option-order (position) bias in multiple-choice LLM and small-model selectors was not researched; the two-order design is plausible but unevidenced here.

## Q5. Coverage of hand-written grammars on real user language

### Takeaway
No measured coverage figure for hand-written grammars on real German dispatcher language was found. The closest evidence is Wang et al. 2015 and Berant & Liang 2014, whose grammars and paraphrases give coverage numbers that were not retrieved. The brief's deterministic-grammar coverage is therefore unmeasured.

### Cited Findings
- Grammar-generated canonical utterances plus crowd paraphrase are the Wang et al. 2015 method (see Q1); the paper's reported coverage was not retrieved.
- BenchCLAMP's grammars cover seven semantic parsing datasets (see Q2), but their coverage of real user phrasing is not reported in the retrieved text.

### Inferences
- A hand-written grammar's coverage of real input is an empirical quantity that must be measured on a sample of logged or simulated German requests before the blueprint relies on it. The blueprint's per-phrasing grammar has no evidence behind any coverage target.

### Gaps
- No measured coverage numbers for hand-written grammars on natural German input were found. This is the main gap for the blueprint's planned approach.

## Q6. LLM-era evidence (2023-2026): generate-then-rerank vs. select-from-enumerated candidates

### Takeaway
The retrieved LLM-era evidence is mostly on KBQA and logical-form-to-text, not German task-oriented parsing. Generate-then-rerank and select-from-candidates both appear in the literature; the candidate-selection variant ("Make a Choice") uses a small ranker to build the shortlist and an LLM to choose, with an LLM fallback. No retrieved paper directly compares "enumerate then select" against "generate" on precision for task-oriented parsing with German data, and 2025-2026 work was not reached.

### Cited Findings
- "Make a Choice!" (2023, [arXiv 2305.13972](https://arxiv.org/abs/2305.13972)): see Q4; select-from-candidates with LLM and fallback (snippet).
- Haroutunian et al. (2023, IJCNLP, [aclanthology 2023.ijcnlp-main.69](https://aclanthology.org/2023.ijcnlp-main.69)): generate candidates with an LLM (Codex) then rerank with a fine-tuned reranker, for logical-form-to-text generation, not parsing (snippet).
- ChatKBQA (2023, [arXiv 2310.08975](https://arxiv.org/abs/2310.08975)): generate-then-retrieve with fine-tuned open LLMs (snippet).
- Li et al. (2023) on in-context KBQA: LLM drafts logical forms, then binds entities and schema items iteratively until an executable form is found (snippet, cited via the same search).
- Rosenbaum et al. (2022) and ZeLa (2024): see Q3; the dominant error class is slot-value mismatch.

### Inferences
- The cited LLM-era designs all keep a generator in the loop, so a pure enumerate-and-select design has no published counterpart at the level of task-oriented German parsing. The blueprint's claim that selection "beats" generation on precision is not supported by these sources.
- The Haiku-only long-tail path has an evidenced failure mode (slot-value mismatch) that candidate selection does not fix, because selection can only choose among slot values the renderer already produced.

### Gaps
- No 2025-2026 sources were reached. Any LLM result from that period, and any measured precision comparison of select vs. generate, remains open.
- No LLM error analysis specific to German task-oriented parsing was found.

## Recommended next steps (inference, for the blueprint)
1. Measure candidate recall on a German dispatcher corpus before relying on enumeration: the fraction of requests whose intended plan appears among rendered candidates. Without this number, the precision claim has no basis.
2. Measure Jev's confidence calibration on held-out data with a coverage/accuracy curve (Dong et al. 2018 method) before fixing the accept/clarify/fallback thresholds.
3. Evaluate a grammar-constrained decoder (BenchCLAMP-style) against the candidate-selection design on the same corpus, with latency measured on the target hardware. This is the main alternative the research surfaced.
4. Treat slot-value grounding (entities, places, dates, typo-corrected names) as the primary error source to test, following the MTOP error classes.
5. Obtain the MTOP, MASSIVE and xSID German tables directly (paper PDFs) once arxiv.org and aclanthology.org are allowed in the session network; the numbers above are not usable for the blueprint until then.

## Source list
- ACL Anthology P15-1129: https://aclanthology.org/P15-1129/
- ACL Anthology P14-1133: https://aclanthology.org/P14-1133.xml
- Shin et al. 2021, arXiv 2104.08768: https://arxiv.org/abs/2104.08768; EMNLP 2021 https://aclanthology.org/2021.emnlp-main.608
- microsoft/semantic_parsing_with_constrained_lm README: https://raw.githubusercontent.com/microsoft/semantic_parsing_with_constrained_lm/main/README.md
- BenchCLAMP, arXiv 2206.10668: https://arxiv.org/abs/2206.10668
- SMCalFlow, TACL 2020: https://aclanthology.org/2020.tacl-1.36; leaderboard https://microsoft.github.io/task_oriented_dialogue_as_dataflow_synthesis
- MTOP, arXiv 2008.09335: https://arxiv.org/abs/2008.09335; EACL 2021 https://aclanthology.org/2021.eacl-main.257
- MASSIVE, arXiv 2204.08582: https://arxiv.org/abs/2204.08582; README https://raw.githubusercontent.com/alexa/massive/master/README.md
- xSID, NAACL 2021: https://preview.aclanthology.org/moar-dois/2021.naacl-main.197.pdf
- XSemPLR, arXiv 2306.04085: https://arxiv.org/abs/2306.04085
- Desai & Aly 2021, arXiv 2105.13496: https://arxiv.org/abs/2105.13496
- Rosenbaum et al. 2022, arXiv 2210.07313: https://arxiv.org/abs/2210.07313
- ZeLa, LREC 2024: https://aclanthology.org/2024.lrec-main.1547.pdf
- Dong, Quirk & Lapata 2018, P18-1069: https://aclanthology.org/P18-1069/
- CASPER, arXiv 2110.08458: https://arxiv.org/abs/2110.08458; EMNLP 2021 https://aclanthology.org/2021.emnlp-main.607
- Make a Choice (KBQA), arXiv 2305.13972: https://arxiv.org/abs/2305.13972
- Haroutunian et al. 2023, IJCNLP: https://aclanthology.org/2023.ijcnlp-main.69
- ChatKBQA, arXiv 2310.08975: https://arxiv.org/abs/2310.08975
- Wizwand SMCalFlow (aggregator, not used for numbers): https://www.wizwand.com/dataset/smcalflow
