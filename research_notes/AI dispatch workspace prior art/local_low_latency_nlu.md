# Local low-latency German NLU for the ≤0.5 s path (intent, slots, reranking, constrained parsers)

Research date: December 2026. Scope: self-hosted models that could replace or back up a remote decision API on the ≤0.5 s path.

**Coverage caveat.** This pass used about 14 tool calls. Most sources were read as search-result snippets, not full papers, because arxiv.org, aclanthology.org and huggingface.co are blocked by the allowlist or only partly reachable. Items marked "snippet" were not verified against the full text. Several key numbers the brief asks for (German MASSIVE per-locale scores, CPU latency tables at seq 32–128, German GLiNER scores, reranker latency at N=5–50, 1–3B planner latency) were **not found** and are listed as gaps. This note is therefore weaker on numbers than the brief wants; the gaps section says which measurements to run.

Evidence labels: **[F]** = fact stated by a cited source (snippet or abstract); **[V]** = vendor or self-reported number; **[I]** = my inference.

---

## 1. German intent classification and slot filling (MASSIVE de-DE, MTOP de, xSID; XLM-R, gbert/GottBERT, mDeBERTa, mE5; SetFit few-shot)

### Takeaway
The only usable public number is an aggregate XLM-R Base result on MASSIVE (about 70.6 intent accuracy, 50.3 slot F1, 38.7 exact match), and its locale and setting are unclear. I found no de-DE-specific intent or slot score for any small model. Few-shot SetFit numbers exist for English intent sets with 8–16 shots per class, not for German.

### Cited Findings
- MASSIVE dataset (FitzGerald et al., 2022; ACL 2023) is 1M utterances in 51 languages for intent and slot tasks, with XLM-R and mT5 baselines reporting intent accuracy, slot F1 and exact match. [F] — [MASSIVE paper, 2022/2023](https://arxiv.org/abs/2204.08582); [ACL 2023 version](https://aclanthology.org/2023.acl-long.235)
- A HIT-SCIR paper for MMNLU-22 (2023) lists XLM-R Base at 70.62 intent accuracy, 50.27 slot F1 and 38.70 exact match, attributed to FitzGerald et al. (2022). The table caption says zero-shot and the text says full-set, so **it is not clear whether these are averages over locales or de-DE values.** Treat as unverified for de-DE. [V/unclear] — [HIT-SCIR, 2023](https://arxiv.org/pdf/2301.02010)
- The MASSIVE repo points to an eval.ai leaderboard for official test scores, and the per-locale tables are in the ACL 2023 paper. I did not reach either. [F] — [alexa/massive repo](https://github.com/alexa/massive)
- AdaSent (2023) evaluates SetFit on MASSIVE Intent (60 classes) and MTOP Intent (113 classes) with 8 labelled shots per class. The result numbers were not in the snippet. [F, numbers missing] — [AdaSent, arXiv 2311.00408](https://arxiv.org/pdf/2311.00408)
- A 2026 agent-caching paper reports SetFit-EN on BANKING77 at 82.6% with 16 shots per class, and an LLM 4-shot result of about 79% on MASSIVE. The language used for the MASSIVE figure is not stated in the snippet. [F, snippet] — [arXiv 2602.18922, 2026](https://arxiv.org/pdf/2602.18922)
- The original SetFit paper (2022) headlines RAFT, not intent tasks. It reports SetFit with a 355M RoBERTa body beating PET and GPT-3 on RAFT. [F] — [SetFit, arXiv 2209.11055, 2022](https://arxiv.org/pdf/2209.11055)
- GottBERT (2020 arXiv; EMNLP 2024 version) is a German-only RoBERTa, 125M base and 355M large, trained on German OSCAR. Its NER tests are CoNLL 2003 and GermEval 2014, and it reports competitive or leading results against German and multilingual baselines. The v1 abstract and the 2024 paper differ in strength of wording. I did not get the per-task numbers. [F] — [GottBERT, arXiv 2012.02110](https://arxiv.org/pdf/2012.02110); [EMNLP 2024](https://aclanthology.org/2024.emnlp-main.1183.pdf); [model card](https://huggingface.co/TUM/GottBERT_large)
- License discrepancy: the v1 arXiv abstract says AGPLv3, while the 2024 paper and the model card say MIT. [F] — same sources. Check the repo before use.

### Inferences
- [I] If the 70.6 / 50.3 XLM-R Base figures apply to German, a plain fine-tuned encoder on MASSIVE-style data does not clear the bar "never show a wrong result" without an abstention layer. Slot F1 near 50 is too weak for form prefill unless slots are verified against the UI.
- [I] Domain data for dispatch (transport jargon, city names, ADR codes) will differ from MASSIVE. Any local model must be trained or evaluated on in-house German data, so the MASSIVE number is a floor-and-direction signal only.

### Gaps
- No de-DE per-locale numbers for XLM-R, gbert, mDeBERTa or multilingual-e5 on MASSIVE, MTOP or xSID. Source to check: the ACL 2023 per-locale tables and eval.ai.
- No SetFit German few-shot numbers at 8–64 shots.
- Measure on in-house German dispatch utterances: intent accuracy, slot F1, and the abstention rate at a fixed precision.

---

## 2. Latency on CPU (ONNX Runtime, int8) and small GPU: classification, token classification, cross-encoder, seq 32–128

### Takeaway
I found no clean public table of ONNX Runtime int8 BERT-base latency at seq 32, 64 and 128 on a named CPU. Relative gains from int8 and VNNI are reported, but the absolute ms figures are scattered and mostly vendor-sourced. Latency under 50 ms for a base-size encoder on CPU is plausible but **not established** by anything I read.

### Cited Findings
- AWS Graviton guide (ONNX Runtime 1.16): int8 gives up to about 30% throughput and latency gains for BERT, RoBERTa and GPT2 on ARM. [V] — [AWS Graviton ONNX guide](https://aws.amazon.com/blogs/machine-learning/accelerate-nlp-inference-with-onnx-runtime-on-aws-graviton-processors/)
- Microsoft ONNX Runtime post on Intel CPUs (2021): quantized BERT-12 with Intel DL Boost VNNI reaches up to 2.9× speedup. No sequence-length breakdown was visible. [V] — [MS Open Source blog, 2021](https://opensource.microsoft.com/blog/2021/03/01/optimizing-bert-model-for-intel-cpu-cores-using-onnx-runtime-default-execution-provider) (attributed from snippet; verify the post)
- DistilBERT-on-CPU paper (2022): ONNX Runtime INT8 sparse baseline minimum latency 2.76 ms/sample at seq 32, versus 1.24 ms for Neural Magic in the same table. This is a competitor comparison, and it is DistilBERT, not base. [V] — [arXiv 2211.07715, 2022](https://arxiv.org/pdf/2211.07715)
- NAS-for-quantized-transformers paper (2022): int8 BERT on an Intel Ice Lake Xeon at 128 tokens, PyTorch dynamic quantization; fitted latency_fp32 ≈ 1.75 × latency_int8 − 2.65. Units and batch size are not clear in the snippet. [F, snippet] — [arXiv 2209.12127, 2022](https://arxiv.org/pdf/2209.12127)
- Microsoft's TensorRT int8 results on A100 use seq 128. These are GPU numbers and do not transfer to CPU. [V] — [MS Open Source blog, 2022](https://opensource.microsoft.com/blog/2022/05/02/optimizing-and-deploying-transformer-int8-inference-with-onnx-runtime-tensorrt-on-nvidia-gpus)
- The ONNX Runtime transformers benchmark script (exports, quantizes int8, sweeps seq length and batch) is the reproducible route. [F, described in AWS guide]

### Inferences
- [I] Results depend heavily on CPU instruction set (VNNI, AVX-512, ARM). Published numbers will not transfer to our hardware, so we need our own benchmark on the target box.
- [I] A base-size int8 encoder at seq 32–64, batch 1, is plausibly in the low tens of ms on a modern VNNI x86 core. This is a guess from the 2.76 ms DistilBERT figure and the 2.9× gain, not a measurement. Run it.

### Gaps
- No absolute ms for BERT-base or XLM-R-base int8 at seq 32/64/128 on CPU from a source I could read.
- No GPU latency for small token classifiers at batch 1 from a source I could read.
- Action: run `benchmark.py` from ONNX Runtime transformers on the target CPU for gbert-base, XLM-R-base and multilingual-e5-small at seq 32, 64, 128, and report p50 and p95.

---

## 3. Zero-shot NER and span models (GLiNER, GLiNER multi, NuNER): German results and latency

### Takeaway
GLiNER's multilingual variant is reported as the strongest zero-shot model in MultiCoNER, but German-specific scores are scattered and show large variance (0.61 to 0.85 F1 in one PII case). A GLiNER-family model needs German evaluation before use, and I found no latency number for it.

### Cited Findings
- GLiNER (2023; NAACL 2024) uses a bidirectional span-based architecture on mDeBERTa-v3 for the multilingual variant, and is fine-tuned on English only. [F] — [GLiNER, arXiv 2311.08526, 2023](https://arxiv.org/pdf/2311.08526)
- The same source reports the multilingual variant as the strongest zero-shot model in MultiCoNER, surpassing ChatGPT in most languages. German is not broken out in the snippet. [F, snippet] — [arXiv 2311.08526](https://arxiv.org/pdf/2311.08526)
- SauerkrautLM-GLiNER (year not visible) is trained on EN, DE, FR, IT, ES. On a German literature benchmark it reaches about 37.9 F1, versus about 15.1 for gliner_multi-v2.1. The thresholds differ (0.8 vs 0.65), so this is not like-for-like. [V, model card mirror] — [model card mirror](https://good23hfaccelerating.pages.dev/VAGOsolutions/SauerkrautLM-GLiNER)
- nobody-pii-de (German PII, year not visible): zero-shot gliner_multi_pii-v1 at 0.610 F1; fine-tuned version of the same project at 0.791; Piiranha-v1 at 0.853. [V] — [naeyn/nobody-pii-de](https://huggingface.co/naeyn/nobody-pii-de)
- Otter (arXiv 2601.06347, January 2026): universal multilingual NER over 100+ languages, +5.3 F1 over GLiNER-x-base on zero-shot benchmarks. [V/self-reported] — [arXiv 2601.06347, 2026](https://arxiv.org/html/2601.06347)
- HisQu CEUR study (2025/26): GLiNER2 on German historical sources is judged insufficient for ontology-based indexing; a feasibility probe only. [F] — [CEUR-WS Vol-4212](https://ceur-ws.org/Vol-4212/short2.pdf)
- The local GLiNER clone's README confirms GLiNER is "optimized to run on CPUs and consumer hardware" and points to a GLiNER2-PII multilingual model. It gives no German or latency numbers. [F] — local clone README (read only)

### Inferences
- [I] Zero-shot GLiNER on dispatch entities (city, place, ADR class, date range) is plausible for spans but unreliable without in-house German tuning. The variance across German datasets is the main risk.
- [I] The span model fits the "mentions" role of the pipeline; it does not give intent or structured roles. It needs a separate classifier.

### Gaps
- No German GLiNER result on MASSIVE/MTOP-style slots and no latency at seq 32–128.
- Action: evaluate gliner_multi and a fine-tuned German token tagger on in-house German dispatch mentions; measure threshold sensitivity.

---

## 4. Cross-encoder rerankers for N = 5–50 candidate interpretations rendered as text

### Takeaway
Latency for rerankers scales with candidate count and length. I found no clean measured number for N = 5–50 on CPU. One research paper reports about 275 ms median at 200 candidates on unspecified hardware for bge-reranker-v2-m3, so **the cross-encoder path is at or over the 0.5 s budget unless N is small and the model runs on GPU.** This is an inference from the figures below.

### Cited Findings
- bge-reranker-v2-m3 at 200 candidates: median about 275 ms at batch 128, about 286 ms at batch 200 (hardware not stated); a comparison method took 8.67 ms. [F, snippet] — [arXiv 2610.15642, 2026](https://arxiv.org/pdf/2610.15642)
- Same model in a memory-retrieval study: mean 241.0 ms, p95 271.4 ms; candidate count and hardware not in snippet. [F, snippet] — [arXiv 2605.06132, 2026](https://arxiv.org/pdf/2605.06132)
- A personal wiki reports 20 s for 30 candidates at max_length 256 on CPU. Unreliable source; cited only as the slow extreme. [V, low trust] — [wiki](https://myforgelabs.github.io/myforge-vault-1111/wiki/reranker-cost-optimization-not-size.en/)
- A Mixpeek doc gives a production p50 of 3.26 s for the model, with no hardware or N stated. [V, unreliable] — [Mixpeek](https://www.mixpeek.com/docs/retrieval/stages/rerank)
- Jina reranker v3.5 (2025–26, vendor): average latency on BEIR NQ (about 145 tokens per doc) fell from 371.1 ms to 305.3 ms versus v3. v3 reports 61.94 nDCG@10 on BEIR. It is a 0.6B listwise "last but not late" model, not a pairwise cross-encoder, so the numbers are not comparable. Multilingual training covers 52 languages. [V] — [Elastic write-up of Jina v3.5](https://www.elastic.co/search-labs/blog/jina-reranker-35-legal-medical-structured-data); [Jina v3 paper, arXiv 2509.25085, 2025](https://arxiv.org/pdf/2509.25085v2)

### Inferences
- [I] At N=5–50 with seq ~64–128, a base-size cross-encoder on a single modern GPU should be tens of ms, but this is not measured here. On CPU it is likely above budget for N=50.
- [I] Rerankers rank whatever candidates are given. If the candidate generator is wrong, reranking cannot fix it. Reranking only helps if the candidate set reliably contains the right interpretation.

### Gaps
- No German-specific reranker accuracy for picking among N interpretations.
- No measured latency for N=5, 10, 20, 50 at seq 64–128 on CPU or small GPU.
- Action: benchmark bge-reranker-v2-m3 and a multilingual MiniLM reranker at N = 5/10/20/50 and seq 64/128 on target hardware.

---

## 5. Small LLMs with grammar-constrained decoding (llguidance, Outlines, XGrammar, GBNF) for plans

### Takeaway
Constrained decoding reliably removes schema failures on small models (0.6B–4B) but does not fix semantic errors, and for some models it reduces accuracy. The per-step mask cost is small. Plan latency is dominated by the model's forward pass, which I did not find measured for 1–3B models on a single GPU in German.

### Cited Findings
- llguidance README: mask computation about 50 µs single-core CPU for a 128k-token tokenizer; about 1.5 ms for a typical JSON schema. These are self-reported and the two figures are not directly comparable. [V] — [guidance-ai/llguidance README](https://github.com/guidance-ai/llguidance)
- Trie Automata preprint (2026, authors' method): llguidance v1.6.1 on Qwen3-8B, 151K vocab, per-step mask about 73–141 µs across enum sizes 10 to 10,000; llguidance had the lowest compile time. Competitor paper, so treat as vendor-favourable. [V, arXiv 2608.12574, 2026](https://arxiv.org/pdf/2608.12574)
- Parser-stack classification preprint (2026): claims end-to-end throughput beyond llguidance, close to unconstrained decoding, with a larger gap on programming-language grammars. [V, arXiv 2608.03065, 2026](https://arxiv.org/pdf/2608.03065)
- Serving report (2026): grammar-mask generation overlaps with model compute on a modern engine; the constraint costs under 27% throughput. Not llguidance-specific. [F, arXiv 2611.10845, 2026](https://arxiv.org/pdf/2611.10845)
- Raspanti et al., ACL 2025 industry track: grammar-constrained decoding consistently improves syntactic and semantic accuracy for logical parsing; it can replace in-context examples for smaller models; unconstrained generation sometimes beats it for larger models. [F] — [aclanthology 2025.acl-industry.34](https://aclanthology.org/2025.acl-industry.34)
- Chavan (2026), 0.6B–4B models: constrained decoding eliminates structural failures (schema validity 78.6–92.9% to 100%), but a scale-dependent semantic gap remains; instruction-level failures (multi-step function calling) are not fixed. [F, arXiv 2609.23742, 2026] — [arXiv 2609.23742](https://arxiv.org/pdf/2609.23742)
- Ray, "Constraint Tax": for sub-3B models, the schema wrapper can change the answer, i.e. constraints can reduce accuracy. [F, snippet only, no URL retrieved] — title only, not verified
- EMNLP 2025 grammar-pruning paper for SLMs (2025.emnlp-main.858): reports accurate, schema-compliant parsing via dynamic output-space pruning; numbers not in snippet. [F, snippet] — [aclanthology](https://aclanthology.org/anthology-files/pdf/emnlp/2025.emnlp-main.858.pdf)

### Inferences
- [I] A grammar guarantees the plan is well-formed, not that it means what the user asked. "Never show a wrong result" therefore needs a verifier (typed slot checks, a confirm step, or abstain) on top of constrained output. The failure mode is a valid but wrong filter.
- [I] Per-step mask cost (tens of µs to ~1.5 ms) is small next to a 1–3B forward pass. The budget question is the model's decode time for a 30–80 token plan, not the grammar engine.
- [I] A 1–3B model with a German plan grammar is a fallback candidate, not a primary: it adds GPU maintenance and its semantic accuracy on German dispatch is unmeasured.

### Gaps
- No measured German semantic-parsing accuracy for 1–3B models with constraints on a transport or dispatch domain.
- No measured tokens/s or per-plan latency for 1–3B models on a single GPU.
- Action: build a 200–300 example German plan set from the dispatch corpus; run a 1–3B model with llguidance or XGrammar; measure plan accuracy, unsafe-wrong rate and p95 latency.

---

## 6. Distillation from LLM-labelled data (generation of training utterances, teacher-student gap, OOS behaviour)

### Takeaway
LLM-generated utterances plus distillation into a small encoder are shown to work for few-shot intent detection, with reported zero-shot gains over classic augmentation. Teacher-student gaps and out-of-scope behaviour are not quantified for German in what I found.

### Cited Findings
- "Minimizing PLM-Based Few-Shot Intent Detectors" (arXiv 2407.09943, 2024): LLM-generated utterances augment a few labelled examples, a compressed BERT student is trained by distillation, and a vocabulary-pruning step (V-Prune) shrinks the model. The authors note LLM labels can shift, and say the compression method tolerates this. [F] — [arXiv 2407.09943 v2](https://arxiv.org/html/2407.09943v2)
- COLING 2025 pseudo-data method for low-resource intent detection (validity and diversity filters, contrastive feedback, ROUGE-L filtering): reports 19–26% zero-shot gains over traditional augmentation. [V, from abstract snippet] — [aclanthology 2025.coling-main.151](https://aclanthology.org/2025.coling-main.151.pdf)
- PGKD (Amazon, arXiv 2411.05045, 2024): iterative LLM data generation with hard-negative mining and student-validation early stopping for industrial text classification including intent. [F] — [arXiv 2411.05045](https://export.arxiv.org/pdf/2411.05045)
- "A Rigorous Evaluation of LLM Data Generation Strategies" (arXiv 2506.12158, 2025): low-resource-language study including intent recognition, XLM-R (279M) as student. [F, snippet] — [arXiv 2506.12158 v3](https://arxiv.org/html/2506.12158v3)

### Inferences
- [I] Distilling from our LLM labels is a credible path, but the student will inherit label noise and the teacher's German style. Human-checked samples per intent are needed to measure the gap.
- [I] For OOS (unsupported requests), generated data does not give a principled OOS class. A separate calibrated threshold or an explicit OOS class built from negatives is still needed (see section 7).

### Gaps
- No teacher-student accuracy gap for German dispatch-like intents.
- No measurement of OOS behaviour of distilled students in German.
- Action: distill an encoder from LLM labels on the dispatch corpus; report student vs teacher agreement, OOS false-accept rate, and label-noise audit results.

---

## 7. Calibration of fine-tuned transformers and OOS detection with small models

### Takeaway
Pre-trained transformers are reasonably calibrated out-of-the-box, and temperature scaling improves in-domain calibration. But OOS detection with small BERT-style models is weak, especially with few shots, so an abstain rule cannot rely on softmax confidence alone.

### Cited Findings
- Desai & Durrett, EMNLP 2020: BERT and RoBERTa are fairly well calibrated out-of-domain, with out-of-domain calibration error up to 3.5× lower than non-pretrained baselines. Temperature scaling (one scalar) improves in-domain calibration; label smoothing helps OOD. Tasks were NLI, paraphrase and commonsense, not intent. [F] — [arXiv 2003.07892](https://arxiv.org/abs/2003.07892); [EMNLP 2020](https://aclanthology.org/2020.emnlp-main.21)
- CLINC150 (2019): BERT strong on in-scope intents, but all methods struggled with OOS; the best system reached about 66% OOS recall even with OOS training data. [F, snippet] — [arXiv 1909.02027](https://arxiv.org/pdf/1909.02027)
- Zhang et al. (2021): pre-trained models (BERT, RoBERTa, ALBERT, ELECTRA, ToD-BERT) perform poorly on in-domain and general OOS, especially few-shot. [F] — [arXiv 2106.04564](https://arxiv.org/pdf/2106.04564)
- One-vs-all classifiers (2020): BERT-Mini on CLINC; one-vs-all matched softmax accuracy and improved in-distribution ECE. [F, snippet] — [arXiv 2007.05134](https://arxiv.org/pdf/2007.05134)
- MIntRec2.0 (2024): a (K+1)-way OOS class hurt in-scope performance, so the authors used outlier exposure. [F, snippet] — [arXiv 2403.10943](https://arxiv.org/pdf/2403.10943)

### Inferences
- [I] Temperature-scale the classifier on held-out German dispatch data and measure ECE, but do not treat calibrated confidence as OOS detection. Use an explicit OOS class or a distance-based check, and measure it separately.
- [I] A 0.9 threshold on calibrated softmax is unlikely to give the "never wrong" guarantee on out-of-scope requests without measured precision-at-coverage on in-house data.

### Gaps
- No calibration numbers for German intent models.
- No German OOS benchmark.
- Action: report ECE before and after temperature scaling, and selective accuracy at coverage 50/80/95% on in-house data.

---

## Bottom line for the blueprint

1. **Local encoders are plausible for intent and slots**, but no German number I found supports them as a primary decision path. The one aggregate figure (XLM-R Base on MASSIVE, about 71 intent and 50 slot F1, locale unclear) is too weak to ship without in-house training and an abstain layer.
2. **Cross-encoder reranking** is at or over the 0.5 s budget on CPU for N up to 50 based on the sourced latency figures. It is a candidate for GPU only, and only if the candidate generator is already good.
3. **Constrained small LLMs** remove structural errors but not semantic ones. They need a verifier and a German evaluation set; latency is not measured.
4. **GLiNER-family** zero-shot spans are variable on German (0.61 to 0.85 F1 on PII; about 15 vs 38 F1 on a literature set). Usable for mentions only after German tuning.
5. **Distillation from LLM labels** is a credible training route; its German teacher-student gap is unmeasured.
6. **Calibration**: temperature scaling is cheap and helpful in-domain, but OOS needs its own mechanism.

**Recommended measurements before the blueprint relies on any local model** (none of these numbers exist in the sources read): ONNX int8 latency on the target CPU at seq 32/64/128; German in-house intent and slot F1 for gbert-base, XLM-R-base and mE5-small; reranker latency at N=5/10/20/50; 1–3B constrained plan accuracy and p95; ECE and selective accuracy at coverage.

---

## Source quality notes
- Preprints dated 2608–2611 (arXiv IDs) were seen only as search snippets. Treat their numbers as unverified.
- Vendor and competitor numbers (Jina, Neural Magic, llguidance README, Microsoft/AWS blogs, the Trie Automata paper) are self-reported.
- Two sources are low trust: a personal wiki for reranker latency and a Hugging Face mirror domain for SauerkrautLM-GLiNER.
- Jev/TypeSafe latency numbers (p50 0.26–0.65 s, p95 up to 1.0 s) come from the brief and were not re-verified here.
