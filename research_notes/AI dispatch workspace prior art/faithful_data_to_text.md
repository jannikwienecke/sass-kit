# Faithfulness of LLM narration of structured data (data-to-text) and fast verification

Status as of 2026-12-13. Evidence base: web search result summaries and one fetched abstract. Most full papers were NOT opened; claims marked [snippet] come from search summaries only and should be checked against the paper before the blueprint cites a number. arxiv.org, docs.anthropic.com and GitHub repos (Liyan06/MiniCheck, yuh-zha/AlignScore) were unreachable from this session (DNS failure / HTTP 403), so the MiniCheck, AlignScore and Anthropic citation details below are from secondary summaries, not from the repos or docs.

## 1. Hallucination rates when LLMs narrate structured facts

### Takeaway
There is no clean, cross-study hallucination rate for LLM narration of tables. The best-known number is from 2021 (ToTTo baseline, about 20 percent hallucinated content). Newer work shows that input-data quality and table serialization format drive many numeric errors, so a "faithful by default" claim is not supported. Treat the plan's premise (the LLM will make errors, so it must be checked) as correct, but expect errors that are omissions and subtle comparisons, not only wrong numbers.

### Cited Findings
- Wiseman, Shieber, Rush (EMNLP 2017) argue that standard n-gram metrics hide large fidelity problems in neural data-to-document generation on NBA box scores (RotoWire), and propose "extractive evaluation": run an information-extraction step over the generated text and compare the extracted records with the source. Their neural systems were fluent but not faithful. [Challenges in Data-to-Document Generation](https://aclanthology.org/D17-1239/) (2017)
- Dhingra et al. (2019) PARENT metric: the generated text should be checked against the table, not just against the reference, because references omit facts and metrics then penalize correct content. Precision uses the table plus reference as the support set. [arXiv 1906.01081](https://arxiv.org/pdf/1906.01081) (2019)
- ToTTo (Google, 2021): the top baseline "appears to hallucinate information ~20% of the time" per the Google AI blog. Source is a blog, not a controlled study; the 20 percent figure is an informal estimate. [Google AI blog on ToTTo](https://ai.googleblog.com/2021/01/totto-controlled-table-to-text.html) (2021)
- Sundararajan, Sripada, Reiter (2024): manual error annotation on ToTTo outputs found that many factual and number errors were caused by problems in the table inputs themselves; fixing the inputs reduced factual errors by 62 percent for T5-base and 57 percent for T5-large. [snippet] Source is an Aberdeen 2024 paper, located via the ToTTo search; exact venue not verified.
- A 2025 follow-up on ToTTo (politics subset) reports numeric mistakes and states that switching the table serialization from row-based to JSON cut errors by a further 32 percent (Llama 3.1 70B) and 27 percent (Qwen 2.5 72B). [snippet] Exact paper URL not captured; verify before citing.
- A November 2024 evaluation of factual consistency across five data-to-text datasets (E2E, ViGGo, WikiTableText, DART, WebNLG) and five LLM families found that Llama 2 was often more factually consistent and that larger models within a family were often more consistent. [snippet] [arXiv 2411.19203](https://arxiv.org/html/2411.19203v1) (2024)
- A 2025 INLG shared-task system combined symbolic content structuring with LLM surface realisation to reduce hallucination. Reported strength: grammatical, fluent output with limited hallucination. Reported weakness: omissions. [snippet] [ACL Anthology 2025.inlg-genchal.3](https://preview.aclanthology.org/ingest-luhme/2025.inlg-genchal.3.pdf) (2025)
- TempLM (2022): distilling a PLM into a template-based generator yielded outputs that were more faithful than the original PLM and more fluent than earlier template systems on E2E and SynthBio. Known drawback: rigid templates cause disfluency on unexpected inputs. [arXiv 2205.11055](https://arxiv.org/pdf/2205.11055) (2022) [snippet]
- Faithfulness/hallucination in data-to-text is a known open problem; a 2024 systematic review of data-to-text NLG notes that low-resource languages get little attention. [arXiv 2402.08496](https://arxiv.org/pdf/2402.08496) (2024) [snippet]

### Inferences
- A single "LLM narration hallucinates X percent" figure cannot be taken from the literature for a Haiku-class model on German transport facts. Any number must come from our own measurement on our own fact sets.
- For the plan's use case, error types matter more than rate: (a) wrong number, (b) wrong name or ID, (c) wrong comparison ("mehr", "kürzer", "als einziger"), (d) omission of a blocking reason, (e) causal claims the data do not support ("weil Maier krank ist" is fine, "wegen Fahrzeugausfall" is not in the facts). Checks by slot-matching catch (a) and (b) reliably; (c) and (e) need explicit comparison rules; (d) needs a completeness check, which the plan does not mention.

### Gaps
- No 2025–2026 controlled study found that measures hallucination rate of a current small/fast LLM (Haiku-class) on structured fact narration with German text. Not found: a study with comparable error taxonomy across models.
- The ToTTo 20 percent figure is 2021 and for an older baseline; it should not be presented as current.

## 2. Production practice: template NLG vendors and hybrids

### Takeaway
Template and rule-based NLG vendors (Arria, AX Semantics) market deterministic control as the reason for trust in regulated settings, and now add LLMs on top with human/rule control. The vendor accuracy claims (100 percent, "eliminates hallucinations") are marketing, not measured. No independent measurement of template vs. LLM accuracy was found.

### Cited Findings
- Arria (2025 converging-technologies whitepaper): claims "100% accuracy, 100% of the time" for its deterministic rules-based generation, paired with probabilistic LLMs. [Arria 2025 whitepaper (issuu)](https://issuu.com/arrianlg/docs/arria_converging_technologies_2025_wp102) (2025) — vendor claim.
- Arria/patent literature: template systems fill fixed sentences with data; the cost is lower variability, limits on how many data ideas fit one sentence, and heavy human investment in rules. [Arria-linked patent, template bootstrapping](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10095692) — patent text, not evidence of accuracy.
- AX Semantics (German vendor): describes its platform as "deterministic, data-driven NLG" with a central rule set and editor control; claims consistent and correct product descriptions in up to 110 languages; on its G2 page it claims an AI-supported QA workflow "eliminates hallucinations". [AX Semantics product page (de)](https://de.ax-semantics.com/software) (current) and [G2 listing](https://www.g2.com/products/ax-semantics/reviews) (current). All vendor self-description, not verified externally.
- AX Semantics German case: automated fine-dust reports for the Stuttgarter Zeitung (Baden-Württemberg case study, 2020). [Steckbrief AX Semantics, 2020](https://www.wirtschaft-digital-bw.de/fileadmin/media/Dokumente/KI-Champions/Steckbrief_AX_Sematics_Stand_28-09-2020.pdf) (2020). Shows production use in German; does not report error rates.
- AX Semantics research (2025, arXiv 2501.16135): multilingual data-to-text with NMT-assisted grammar transfer and human post-editing evaluation, on SportSett:Basketball. Relevant as the vendor's own research on hybrid multilingual output; not a hallucination study. [arXiv 2501.16135](https://arxiv.org/pdf/2501.16135v1) (2025) [snippet]
- Hybrid template + LLM: TempLM (2022) explicitly uses the LLM as a smoothing step over delexicalized templates to handle paraphrase variants (e.g. "3 stars" vs "3 out of 5"). [arXiv 2205.11055](https://arxiv.org/pdf/2205.11055) (2022) [snippet]
- Slot-level checking: slot error rate (pattern-based) is the standard semantic-accuracy metric in template/NLG evaluation; a 2020 proposal checks that output contains all and only facts supported by the input, using trivial per-fact templates to make the check tractable. [snippet; paper "Have Your Text and Use It Too!" 2020, arXiv 2004.06577](https://arxiv.org/pdf/2004.06577) (2020)

### Inferences
- Vendors chose templates because they can be audited rule by rule, not because templates were measured to be more accurate. The plan should cite them for the design pattern (deterministic facts, editorial control), not for a measured accuracy advantage.
- The strongest published pattern that matches our plan is TempLM-style: constrain the LLM to paraphrase or connect pre-validated slot fillers, then check the slots. This is more constrained than the plan's "free narration then check" design.

### Gaps
- Narrative Science (Salesforce) and Automated Insights: not researched in this session; no source obtained. Their historical template approach would need the same vendor-claim caveat.
- No German-language study of template vs. LLM narration accuracy was found (see section 4).

## 3. Verification: claim checking, speed and error rates

### Takeaway
Small NLI-style verifiers (MiniCheck, AlignScore) are published as matching GPT-4-class judges on grounding benchmarks at a fraction of the size and cost. But their published numbers are on English benchmarks, the reported error rates are balanced accuracy, not false-accept rates on our fact types, and no latency figure for a 0.15 s verifier could be verified in this session. Programmatic checks of numbers, names and comparisons are exact and cheaper, and should carry the safety claim; the yes/no model is a secondary, residual check.

### Cited Findings
- MiniCheck (Tang, Laban, Durrett; EMNLP 2024): fine-tuned Flan-T5 (770M for MiniCheck-FT5) on synthetic GPT-4-generated grounding data; authors claim it reaches GPT-4-level accuracy on LLM-AggreFact at roughly 400x lower cost and beats comparable-size systems including AlignScore by 4–10 absolute points. Authors also release LLM-AggreFact. [arXiv 2404.10774](https://arxiv.org/abs/2404.10774) (2024) [snippet; abstract fetch failed on arxiv.org due to DNS, numbers are from search summary]
- AlignScore (Zha et al., ACL 2023): RoBERTa-based alignment (125M and 355M) trained on 4.7M examples across tasks; 22 evaluation datasets, 19 unseen in alignment training; the 355M model reportedly matches or beats ChatGPT/GPT-4-based metrics. [ACL Anthology 2023.acl-long.634](https://aclanthology.org/2023.acl-long.634) (2023) [snippet] Code: github.com/yuh-zha/AlignScore (not reachable from this session).
- FActScore (Min et al., EMNLP 2023): decompose output into atomic facts and compute the share supported by a knowledge source; biography task; precision only, no recall; automatic estimator reported at under 2 percent error against human labels; reported precision for InstructGPT 42.5, ChatGPT 58.3, PerplexityAI 71.5 (biographies). [arXiv 2305.14251](https://arxiv.org/abs/2305.14251) (2023) [snippet]
- OpenFActScore (2025) is an open-source reimplementation of atomic evaluation. [arXiv 2507.05965](https://arxiv.org/pdf/2507.05965) (2025) [snippet]
- Wiseman et al. (2017) extractive evaluation (see section 1): an extraction-based check that catches what n-gram metrics miss. [ACL Anthology D17-1239](https://aclanthology.org/D17-1239/) (2017)
- Anthropic citations (Claude API): search-result and document content blocks return citations automatically on text blocks that draw on the supplied content, no beta header needed for the standard Messages API; all active models support it except Claude Haiku 3. Citation objects carry a search_result_location (source and title). [Anthropic search-results docs](https://platform.claude.com/docs/en/build-with-claude/search-results) (current) [snippet]. The citations page itself (docs.anthropic.com) was unreachable; exact span guarantees and structured-output compatibility are NOT verified.
- Not found in this session: independent false-accept and false-reject rates for MiniCheck, AlignScore, SummaC, QAFactEval or SAFE on numeric or superlative claims; latency measurements for any of these on Claude-class or German text.

### Inferences
- A yes/no verifier at 0.15 s is plausible for a small encoder or T5-770M on GPU; it is not verified for our hardware or for Jev (no public information on Jev was found; its calibration must be measured internally).
- Any verifier based on a learned model has a non-zero false-accept rate. Because the requirement is "never show a wrong statement", a learned verifier cannot be the guarantee. Only deterministic checks (exact value, ID, name and comparison rules, with a whitelist of allowed sentence types) can carry that claim, and they only cover what they parse.
- Balanced accuracy on LLM-AggreFact-style data (summaries of news and documents) is not transferable to a German sentence about driver exclusions. Calibrate on our own adversarial set: swapped numbers, swapped names, negated reasons, flipped comparatives ("mehr" vs "weniger"), dropped exclusion reasons, plus correct paraphrases to measure false rejects.
- Latency: running verifier per sentence, sequentially, can exceed budget. With Haiku at 1.4–3 s plus 0.15 s per sentence for a 4–6 sentence answer, a sequential check is 0.6–0.9 s on top; run checks in parallel with streaming and cap sentence count. (Arithmetic inference, not a measurement.)

### Gaps
- No verified latency numbers for MiniCheck or AlignScore models. Not measured.
- No verified false-accept rate for any verifier on numeric claims. Not measured.
- arxiv.org and GitHub repos were unreachable, so the code-level behaviour (what MiniCheck's chunking does with long context) is unverified.

## 4. German-specific evidence

### Takeaway
No German data-to-text hallucination study was found. German-language evidence exists for hallucination detection in summarization and token-level detection, which are adjacent and do not measure the plan's failure modes.

### Cited Findings
- absinth dataset (2024): German summarization hallucination detection dataset; the authors note that recent multilingual approaches lack German data. [arXiv 2403.03750](https://arxiv.org/pdf/2403.03750v1) (2024) [snippet]
- ANHALTEN (ACL SRW 2024): German extension of an English token-level hallucination detection benchmark, for free-form generation. [arXiv 2407.13702](https://arxiv.org/html/2407.13702v1) (2024) [snippet]
- AX Semantics (2025, arXiv 2501.16135): German and multilingual data-to-text with human post-editing. [arXiv 2501.16135](https://arxiv.org/pdf/2501.16135v1) (2025) [snippet]

### Inferences
- German morphology (case, gender, compound nouns, separable verbs) adds slot-filling failure modes that English checks do not cover: "Maier" vs "Maiers", gender agreement, "Tour 12" vs "Tour 12a". Name and ID matching must normalize case and inflection, or the check either rejects correct text or misses substitutions.

### Gaps
- No German data-to-text faithfulness benchmark found. The team should build a German test set (on the order of 200–500 generated answers with injected errors) before trusting any threshold.

## 5. Evidence against the planned approach, and better alternatives

### Evidence against the plan (inferences, with the source each rests on)
1. The plan's "calibrated yes/no model before display" cannot give the requirement "never show a wrong statement". Learned verifiers have false-accept rates that are not measured here (section 3). Only deterministic checks give a guarantee. Basis: general property of learned verifiers; no published rate found.
2. Omissions are the known weak point of hybrid pipelines (2025 INLG shared task; section 1). The plan drops or replaces failed sentences, which can leave out the blocking reason ("Maier ist krank" with no mention of why candidate X is excluded). A check that only tests sentences present, not completeness against the fact set, misses this.
3. Citing fact IDs does not make a sentence correct. An LLM can cite a valid ID and still state a wrong comparison or a wrong quantity. Basis: general; the Anthropic citation feature links text to sources, it does not verify the claim's truth (inference from the docs summary).
4. Verifying free text and then dropping sentences creates unstable output: the same question can yield different sentence sets. Users see inconsistent explanations. Basis: inference.
5. Sentence-level verification with a per-sentence call multiplies latency. Basis: arithmetic in section 3.
6. Table serialization and input quality are major error sources (Sundararajan et al., 2024; 2025 JSON result). The plan should serialize facts in a fixed, validated format (JSON or key-value) and test formats, not assume the LLM receives clean input. Basis: [snippet] results in section 1.

### Better alternatives (ranked by safety under the 3–4 s budget)
1. Deterministic rendering as the answer, LLM optional. Render the explanation from the fact set with templates (the structured result already shown first is the core answer). Use the LLM only for an optional natural-language phrasing that is accepted only if every number, ID, name and comparison in the output maps exactly to the fact set and the sentence count and fact coverage match the template version. Otherwise show the template. This gives the guarantee the plan asks for, with the LLM as a style layer. Basis: TempLM pattern [snippet] and vendor practice (section 2); inference on fit.
2. Constrained output to fact IDs with per-fact templates (TempLM-style): the LLM chooses from pre-validated sentence frames and fills only allowed slot values; no free text. Validation is then exact string or ID match. Basis: TempLM and 2020 slot-checking proposal [snippet].
3. Completeness rule: the explanation must contain one sentence per blocking fact (every exclusion reason, the headroom figure for the top candidate). Checked deterministically. Basis: inference from section 1 omission finding.
4. Verifier role narrowed: use a learned check only on sentences the deterministic parser cannot cover, and log its rejections for calibration. Basis: section 3.
5. Calibration program before go-live: build an adversarial German set (errors injected by type from section 1 and section 3), measure per-type false-accept (target 0 for numbers, names and IDs, which deterministic code can reach) and false-reject rate, and measure p95 latency for the full chain on production hardware. Basis: gaps in section 3.

### What is safe to say in the blueprint now
- Deterministic facts first, narration second, is consistent with vendor practice (section 2) and with the faithfulness literature's preference for controlled generation (section 1). Strength: moderate; sources are vendor material and snippets.
- The verifier (MiniCheck/AlignScore class) reaching GPT-4-level grounding accuracy is an author claim on English benchmarks (section 3). Do not use it as evidence for German transport facts.
- Do not state any hallucination rate for Haiku-class narration as fact; none was verified.

## Source status and limits
- Not reachable from this session: arxiv.org (abstract fetch failed, DNS), docs.anthropic.com (DNS), GitHub repos Liyan06/MiniCheck and yuh-zha/AlignScore (HTTP 403 via gh api; the add_repo tool was not invoked, since the repos are public research code and no code was needed). The research brief stated GitHub works; this was true only for some resources.
- Jev: no public source; treat as internal, calibrate in-house.
- Not researched: SummaC, QAFactEval, SAFE (Google), ALCE (Princeton), Narrative Science/Automated Insights, constrained-decoding literature, Haiku latency figures. These remain open.
