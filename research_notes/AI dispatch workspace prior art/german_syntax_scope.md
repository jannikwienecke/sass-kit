# German syntactic analysis and negation/coordination scope for short commands

Research date: 2026-12-13. Sources are dated by year in each line. Search-snippet evidence is marked "(snippet)"; claims not verified against a primary page are marked "unverified". Inferences are listed separately.

Network limits hit during research: universaldependencies.org and stanfordnlp.github.io did not resolve (not retried). GitHub API access to explosion/spacy-models and stanfordnlp/stanza returned 403 (repo access not enabled), and raw.githubusercontent paths for Stanza docs returned 404. The UD, Stanza and spaCy numbers below therefore come from search snippets, not from the primary tables. arxiv.org and aclanthology.org were reachable only through search results, not fetches. Roughly 16 tool calls were used.

## 1. German dependency parsing accuracy and speed (key question 1)

### Takeaway
No primary-source UD German GSD/HDT table could be read in this session. Snippet-level figures put German GSD around UAS 86 / LAS 82 for a Stanza model on UD 2.12, and spaCy's current German md model around UAS 92.5. Both are for clean newswire/Wikipedia-style text. Nothing retrieved gives parser accuracy on short, lower-case, verb-less or typo-laden German. Parser speed was not measured in any source.

### Cited Findings
- Stanza's performance page reports a UD 2.12 German GSD row with values 85.80 and 81.80 in the UAS and LAS positions, and a German HDT row at 95.59 and 93.56 (snippet, 2024 Stanza v1.5.1 page). The column order is inferred from the snippet, not labelled. Source: [Stanza Model Performance](https://stanfordnlp.github.io/stanza/performance) (snippet only; page not fetchable). Status: unverified.
- Stanza's older v1.3 page states models were trained and tested on UD v2.8 treebanks (snippet). Source: [Stanza Past Performance 1.3](https://stanfordnlp.github.io/stanza/v130performance.html).
- spaCy de_core_news_sm version 2.3.0 (old, 2020 era) reports LAS 90.13 and UAS 92.32. Its model card warns that performance may be inconsistent on many genres, including social media (snippet). Source: [spaCy release page for de_core_news_sm-2.3.0](https://newreleases.io/project/github/explosion/spacy-models/release/de_core_news_sm-2.3.0). Not comparable to current versions.
- spaCy de_core_news_md (spaCy 3.x) model-index lists UAS of about 0.925; no LAS in the snippet (snippet). Source: [spaCy de_core_news_md model card](https://huggingface.co/spacy/de_core_news_md/blob/main/README.md). The card describes the pipeline as CPU-optimised.
- UDPipe 2 UD 2.12 models are distributed under CC BY-NC-SA (snippet, 2024-era UDPipe models page). The German GSD score was not visible. Source: [UDPipe 2 Models](https://ufal.mff.cuni.cz/node/2110). Licence note matters for a commercial SaaS.
- tweeDe is a German UD treebank of Twitter text: about 12,000 tokens from 519 tweets. Its authors report spelling errors, creative language use, unknown words and tokenisation problems (merged words), and report baseline parsing results (2019). Source: [tweeDe, W19-7811](https://aclanthology.org/W19-7811/); slides at https://www.cl.uni-heidelberg.de/~rehbein/slides/tweeDe.pdf. Baseline numbers were not visible in the snippet. No German equivalent of the Denoised Web Treebank was found.

### Inferences
- Published UD scores are on well-formed sentences of 10–30+ tokens with verbs. Short verbless commands ("Touren von Becker", "alle außer REWE") fall outside that distribution, so expect materially lower accuracy. Verify with an in-house set of 200+ real commands, not from literature.
- Parser speed: neural parsers (Stanza, UDPipe 2, spaCy CNN/transformer) run in the low milliseconds per short sentence on CPU for the small models, but Stanza's larger models and transformer pipelines are slower. This is an estimate, not a sourced figure. Benchmark on the target hardware.

### Gaps
- No primary UD German GSD/HDT UAS/LAS table for UDPipe 2 or spaCy (UD 2.12–2.15) could be read.
- No Trankit or ParZu German figures were searched; both are unmeasured here.
- No speed figures (ms per sentence) were retrieved from any source.

## 2. Negation scope detection (key question 2)

### Takeaway
No public German negation cue-and-scope gold set with reported parser or rule-based scores was found that is usable for commands. The English *SEM 2012 task gave scope results but no German numbers were retrieved. German clinical rule-based work (NegEx adaptation) gives good cue detection but weaker exact-scope results (about 54% exact scope in one study). Negation scope should be decided deterministically, with ambiguity routed to clarification.

### Cited Findings
- *SEM 2012 shared task on resolving the scope and focus of negation (English). The overview paper (Morante and Blanco, 2012) defines exact and looser metrics; the top closed-track system's paper is S12-1041 (2012). Exact F1 numbers were not retrieved. Sources: [S12-1035](https://aclanthology.org/S12-1035/), [S12-1041](https://aclanthology.org/S12-1041.pdf) (snippets).
- A 2021 technical report (Profitlich and Sonntag, arXiv 2105.09702) compares regex NegEx with dependency parsing for negation extraction from German medical documents. It reports NegEx as a good baseline with shortcomings (snippet). Source: [arXiv 2105.09702](https://arxiv.org/pdf/2105.09702).
- A 2016 German NegEx adaptation was evaluated on a gold-standard set of tagged clinical reports; the earlier version had been tested on only 12 cardiology reports (snippet, 2016). Source: [W16-5113](https://preview.aclanthology.org/moar-dois/W16-5113.pdf).
- Gros and Stede's Netopus system found German clinical negation triggers well but got the exact scope right in only 54% of cases (cited in a snippet; the citing paper is not identified). Source: [arXiv 2105.09702](https://arxiv.org/pdf/2105.09702) (secondary).
- Wiegand, Wolf and Ruppenhofer (2017) annotated 500 DeWaC sentences with polar expressions and negation scope; type-specific scope models beat a window-based baseline (snippet). Source: [GSCL 2017 paper](https://www.lsv.uni-saarland.de/wp-content/publications/2017/gscl2017_wiegand.pdf).
- A 2024 LREC paper releases annotated court decisions in German, French and Italian for negation scope resolution, and notes that few German negation corpora exist (snippet). Source: [LREC 2024 main.1220](https://aclanthology.org/2024.lrec-main.1220.pdf). Licence and German-portion availability unverified.
- CondaQA (EMNLP 2022): 14,182 contrastive QA pairs with 200+ negation cues; the best model (UnifiedQA-v2-3B) reached 42.18% consistency, about 40 points below humans (snippet). English only. Source: [CondaQA, arXiv 2211.00295](https://arxiv.org/pdf/2211.00295).

### Inferences
- Negation scope in commands is mostly lexically determined: "nicht"/"kein"/"außer" plus the immediately following NP or coordinated conjunct. That makes a small hand-written rule set reasonable, with explicit ambiguity flags for cases like "keine ADR-Touren nach Berlin oder Hamburg" (scope over both destinations, or only the first). Most of the risk is in coordination interaction, not the negation cue itself.
- "nicht unterwegs und nicht storniert" is a conjunction of two negations (NOT a AND NOT b), not NOT(a AND b). The grammar should encode this reading explicitly and test it, since "nicht A und B" can also read as NOT(A AND B).

### Gaps
- No German negation benchmark with reported accuracy for any parser or rule system was found. The clinical German numbers come from a different domain.
- The *SEM 2012 German equivalent does not exist; no German *SEM-style gold set was identified.

## 3. Coordination resolution (key question 3)

### Takeaway
Coordination and ellipsis are a known weak spot for data-driven parsers, including for German. Dependency parsers are reported to handle long-distance and coordination phenomena better than constituency parsers in one older German study, but coordination still produces attachment errors. Elliptical coordination ("REWE- und Edeka-Sendungen") is largely out of reach of automatic tools (Seeker et al., 2012).

### Cited Findings
- Seeker et al. (COLING 2012) predict empty heads for elliptical structures in data-driven dependency parsing on German and Hungarian. They report that elliptical structures remain mostly out of reach of automatic tools (snippet). Source: [Seeker et al. 2012 search result, aclanthology C12-2105](https://preview.aclanthology.org/moar-dois/C12-2105.pdf).
- Kübler and Prokić (TLT 2006) compare constituency and dependency parsing for German, with error analysis on coordination and long-distance phenomena (snippet). Source: [Kübler and Prokić, TLT 2006](https://www.lingexp.uni-tuebingen.de/sfb441/a1/Publikationen/kuebler_prokic_tlt06.pdf).
- BioNLP 2023 (German medical text) reports that elliptical coordinated compound noun phrases hurt downstream performance (snippet). Source: [2023.bionlp-1.26](https://preview.aclanthology.org/moar-dois/2023.bionlp-1.26.pdf).
- Clausal coordinate ellipsis in German has been studied on TIGER and TüBa-D/S treebanks (Harbusch and Kempen), mainly as corpus evidence (snippet). Source: [MPI record](https://www.mpi.nl/publications/item59820/clausal-coordinate-ellipsis-german-tiger-treebank-source-evidence).

### Inferences
- "REWE und Edeka Sendungen nach Berlin" is structurally ambiguous: distributive (REWE shipments to Berlin, and Edeka shipments to Berlin) versus scope-of-head reading. A parser will not reliably resolve it; the system should treat coordination of a head noun with a modifier as an ambiguity to clarify or resolve against the domain (both customers exist, both are customers).
- "Hamburg oder Berlin" is simple NP coordination and is well handled. The hard cases are "und"/"oder" across clauses or with negation.

### Gaps
- No German coordination-specific accuracy figure for any current parser was found.
- No German ellipsis benchmark with numbers was retrieved.

## 4. Grammar formalisms and command-language frameworks (key question 4)

### Takeaway
Hassil-style templates are an easy-to-maintain matcher for command sets with permutations and optional words. GF has a German resource grammar (RGL) but its coverage for command use is unverified. Neither framework addresses negation scope or coordination semantics by itself; both would require the same custom logic as the planned hand-written grammar.

### Cited Findings
- Hassil template syntax supports alternatives `(a|b)`, optional words `[the]`, permutations (semicolon-separated phrases combined in any order), slot lists `{list:slot}`, expansion rules `<rule>`, wildcards and numeric ranges. The README describes it as a parser implemented in custom Python that returns the intent and filled slots. No limitations for free word order or negation are stated (fetched 2025-era README). Source: [home-assistant/hassil README](https://raw.githubusercontent.com/home-assistant/hassil/main/README.md).
- The GF Resource Grammar Library is a fragment of 14 languages, German among them, with aim of full coverage (Ranta, 2009 LiLT; version pages 2002–2004 say grammars were incomplete). Sources: [Ranta 2009 LiLT](https://journals.colorado.edu/index.php/lilt/article/download/1205/1047/3321); [RGL 0.6](https://www.cse.chalmers.se/research/group/Language-technology/GF2/lib/resource-0.6).
- A January 2025 draft (Leiß) on the German grammar in GF has a chapter on the LangGer resource grammar; coverage claims were not visible (snippet). Source: [Leiß draft](https://www.cis.uni-muenchen.de/~leiss/gf-grammar.pdf).

### Inferences
- Hassil-style templates give deterministic matching and easy maintenance for a closed command vocabulary, but they do not produce a logical form for negation or coordination; they would need the same post-processing. Their permutation feature is a practical free-word-order mechanism for short commands.
- GF gives a type-checked logical form, which fits the "never show a wrong result" requirement. Cost is high: German RGL is large, and the command subset would need its own abstract syntax. Maintainability is a known concern; this is an inference from the library's documented history.

### Gaps
- No German RGL coverage percentage or parse-speed figure was found. Rasa and Duckling rules were not researched in this pass.

## 5. LLM and small-model accuracy on negation (key question 5)

### Takeaway
Two 2023–2025 findings support not delegating negation to the model. Truong et al. (2023) report that GPT-neo, GPT-3 and InstructGPT are insensitive to negation, with flat or inverse scaling; instruction tuning alleviates this. Vrabcová et al. (2025) report that LLM robustness to negation is worse in German and Czech than in English, although the snippet attributes this to word order, which is a claim needing checking.

### Cited Findings
- Truong, Baldwin, Verspoor and Cohn (*SEM 2023): LLM analysis on six negation benchmarks; reported limitations: insensitivity to negation, inability to capture its lexical semantics, failure to reason under negation; flat or inverse scaling reported (secondary snippet). Source: [Language models are not naysayers, *SEM 2023](https://aclanthology.org/2023.starsem-1.10); arXiv 2306.08189 (2023).
- Vrabcová et al. (2025): NoFEVER-ML and NoSNLI-ML NLI datasets in English, Czech, German and Ukrainian with negation-differing examples; reported better accuracy in English than in German or Czech; larger model size mattered more than language (snippet). Source: [arXiv 2503.22395](https://arxiv.org/abs/2503.22395v2).
- Hartmann et al. (2021) provide a multilingual NLI set including German that tests negation-sensitive examples (snippet, pre-2024). Source: not fetched.
- CondaQA results for LLMs were not found; 2023 CondaQA numbers were not visible in the snippets for Truong et al.

### Inferences
- A calibrated multiple-choice model choosing among readings is viable only if the candidate readings are generated deterministically, because the model's negation sensitivity is weak and the MC options must include the correct scope. This supports the planned split.

### Gaps
- No German-specific LLM negation accuracy with a number was found for 2024–2026.
- No German small-model (encoder) negation results were found.

## 6. Quantifiers and comparatives in German NLIDB/QA (key question 6)

### Takeaway
Not researched in depth in this pass. The "über 20 t" (more than) versus "über Hannover" (via) ambiguity is most likely resolved lexically: a numeral plus a unit selects the comparative; a place name selects the locative. This is an inference, not a sourced finding.

### Gaps
- No German NLIDB paper on quantifiers or comparatives was retrieved. Future work: search the German NLIDB literature and the Duckling-style numeric/unit rules.

## Evidence against the planned approach, and alternatives

- Evidence against: (a) no German parser accuracy was found for verb-less, lower-case or noisy commands, and public UD scores are not representative; (b) the only German negation numbers come from clinical text, and the best exact-scope figure found is 54%; (c) coordination and ellipsis are a documented weak point; (d) the LLM negation literature supports keeping negation out of the model.
- Alternatives to consider: a closed-vocabulary template matcher (hassil-style) as the first layer, with a GF-like typed logical form only for the command subset; explicit lexical rules for "außer", "nicht ... und nicht", and "über + numeral + unit" versus "über + place"; a deterministic clarification path for any coordination-with-negation or head-modifier ambiguity.
- Licence check: UDPipe 2 UD 2.12 models are CC BY-NC-SA, which may rule them out for a commercial product (snippet, UDPipe models page).

## Overall gaps

- Primary UD tables, Stanza, UDPipe 2 and spaCy German scores could not be read (host blocks and 403/404 responses).
- No parse-speed measurements were found.
- No German *SEM-style negation gold set or German NLIDB quantifier study was identified.
- Recommended next step: build an in-house test set of 200+ real short commands from the target domain and measure parser and grammar accuracy and latency directly.
