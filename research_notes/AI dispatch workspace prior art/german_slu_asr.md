# German spoken-language understanding robust to ASR errors (names, numbers, plates, places)

Status as of 2026-12-13. Research budget was roughly 16 tool calls. Several primary hosts were unreachable from this session (arxiv.org, huggingface.co, deepgram.com, picovoice.ai; DNS failure), so many numbers below come from search-result snippets and are marked as such. Treat them as leads to verify, not as settled figures. Where a claim is my own reasoning, it is labelled Inference.

Bottom line for the blueprint: the evidence supports "ASR text enters the same pipeline as typed text" and "identifiers are exact keys after normalisation." It does not support (a) phonetic keys as an automatic resolver for anything that must be right, or (b) contextual biasing as a way to make the system "never wrong." Biasing raises recall and also raises false insertions, so every biased entity still needs a confirmation step.

---

## 1. German ASR word error rates (Whisper large-v3, large-v3-turbo, other models; hard token classes)

### Takeaway
Whisper large-v3 and large-v3-turbo are in the low-to-mid single digits WER on German read speech with a standard normaliser. Published numbers are not per token class (names, numerals, alphanumerics), and I found no source that reports those breakdowns for Whisper on German. Headline WER is therefore a poor predictor for dispatcher speech, which is spontaneous, noisy, and full of identifiers.

### Cited Findings
- Common Voice 19.0 German, WER with the Whisper normaliser: openai large-v3-turbo 4.08, openai large-v3 3.73, primeLine German fine-tune of large-v3 2.83. Source: HF discussion thread on the primeLine German model (search snippet only; the discussion page was not fetched) — [HF discussion](https://huggingface.co/primeline/whisper-large-v3-turbo-german/discussions/1) (year not stated in snippet; the thread concerns Common Voice 19, which dates the figures to 2024–2025).
- The same thread says the standard English normaliser does not convert German number words, so the authors wrote a German number normaliser (ordinals and Roman numerals included). Without this, digit-versus-word mismatches are scored as errors. This means published German WERs vary with normalisation. Source: same thread.
- The same thread says ß vs. ss mismatches penalise every Whisper model except the fine-tune. This is a normalisation artefact, not a recognition error. Source: same thread.
- Tuda-De WER per the primeLine model card (search snippet, not fetched): openai large-v3-turbo about 8.30, openai large-v3 about 7.88, primeLine large-v3-turbo German fine-tune about 6.44. Source: [primeLine model card](https://huggingface.co/primeline/whisper-large-v3-turbo-german) (publisher's own evaluation; treat as unverified until the card is read directly).
- Open ASR Leaderboard (arXiv 2510.06961, 2025) has a multilingual track covering German, French, Italian, Spanish and Portuguese, reporting WER and inverse RTF together. A snippet gives an average WER of 7.44 for Whisper large-v3 across all datasets. This is not a German figure. The per-language German table was not retrieved. Source: [Open ASR Leaderboard paper](https://arxiv.org/html/2510.06961v3) (arxiv.org unreachable from this session; link from search results only).
- Swiss German qualitative study (Whisper, arXiv 2404.19310, 2024): the authors report named-entity transcription errors (place names such as Forchbahn and Stadelhofen) and number errors in the examples they examined. Small qualitative sample, Swiss German input, not Standard German. Source: [arXiv 2404.19310](https://arxiv.org/html/2404.19310v2).
- Older pre-Whisper baseline: best German model reported 11.8% WER on Mozilla Common Voice in an earlier Common Voice version (Wirth and Peinl error analysis; year and version not confirmed from snippet). Source: [scitepress 2025 paper](https://scitepress.org/Papers/2025/133781/133781.pdf) (as returned by search; not fetched).
- Deepgram's German benchmark (2025-era page, not fetched because deepgram.com was unreachable) reportedly excludes Common Voice on the grounds that clean read speech overstates accuracy on uncurated audio. Source: search snippet only, [Deepgram German benchmarks](https://deepgram.com/learn/german-benchmarks).

### Inferences
- The published German WER numbers come from read or semi-read corpora with clean audio. Dispatcher speech (radio or phone, background noise, abbreviations, spelled letters) will be worse, and the gap is probably largest for the tokens this blueprint cares about. No source I found quantifies that gap.
- Plate spellings are a special case: spelled letters ("Ka En El") and abbreviations ("K NL") are rare in training transcripts. Expect higher error rates than the headline WER, but I have no measured number.

### Gaps
- Per-class WER (proper names, cardinal and ordinal numbers, alphanumeric strings, place names) for Whisper large-v3 and turbo on German. Not found. Needs a self-run evaluation on tenant-like text with a fixed German number normaliser.
- Open ASR Leaderboard German row for each model: not retrieved (arxiv and huggingface unreachable). Retrieve from hf-audio/open_asr_leaderboard once the host is allowed.
- Other 2024–2026 German-capable models (e.g. NVIDIA Parakeet/Canary, Google Chirp, Azure/Deepgram/AssemblyAI German): not researched in this pass.
- Call-centre or radio German benchmark numbers: not found.

---

## 2. Contextual biasing (CLAS, TCPGen, Whisper prompting with entity lists, vendor keyword boosting)

### Takeaway
Biasing reduces errors on listed rare words, with the largest relative gains on the listed words themselves. Vendor boosting is documented to cause false positives: words get inserted that were never said. The blueprint should treat biased hits as candidates to confirm, not as facts.

### Cited Findings
- TCPGen (Sun et al., arXiv 2205.09058, 2022): a neural pointer generator plus a prefix-tree search over a biasing list, with a learned generation probability for when biasing is needed. On LibriSpeech and DSTC, consistent WER reductions, with roughly 40% relative reduction in recognition error on biasing words. Source: [arXiv 2205.09058](https://arxiv.org/pdf/2205.09058) (snippet; PDF not fetched).
- TCPGen on Whisper (2025, arXiv 2509.09197): applying vanilla TCPGen to Whisper can overfit. A modified loss gave up to 16.6% relative WER reduction. Reported NSC Part 2 WER falling from 29.71% to 11.81% after adapting Whisper with 10 hours of synthetic data. Source: [arXiv 2509.09197](https://arxiv.org/pdf/2509.09197) (snippet; not fetched). Note: the NSC figure is for Singaporean English, not German. Verify the language before citing.
- CLAS (contextual LAS, cross-attention biasing): one JHU-related snippet reports a 60% and 25% relative reduction in rare-word error on LibriSpeech versus no context. The baseline wording was cut off, so this is unverified. Source: search snippet only; no URL retrieved for that claim (search result set, see [arXiv 2306.01942](https://arxiv.org/pdf/2306.01942.pdf) for the cited family, not fetched).
- Google Speech-to-Text (v1 docs, 2025–2026): boost is applied to whole phrases; practical maximum boost 20; boost increases false positives, meaning a boosted word can appear in the transcript when not spoken. Negative boost is ignored (anti-biasing not enabled). chirp_3 ignores boost and uses prompt-based adaptation. Source: [Google boost docs](https://docs.cloud.google.com/speech-to-text/docs/boost) and [Google model adaptation docs](https://docs.cloud.google.com/speech-to-text/docs/speech-adaptation) (search snippets; the boost page was not fetched).
- Azure Speech phrase list: applied at runtime without training; weight 0.0–2.0 (default 1.0; 0.0 disables). Limit is 500 phrases in en-US docs and 2,000 in the China-region docs, with quality and latency degrading past that. Source: [Azure phrase list docs](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/improve-accuracy-phrase-list) and the China-region copy at https://docs.azure.cn/en-us/ai-services/speech-service/improve-accuracy-phrase-list (search snippets). No false-positive statement found in Azure docs.
- Home Assistant Speech-to-Phrase is closed-set: it recognises only predefined sentence templates (built from Assist entity and area names) plus custom list values, and the project states it "is not a general purpose speech recognition system." Pronunciations for unknown words are guessed by a phonetisaurus model. Source: [OHF-Voice/speech-to-phrase](https://github.com/OHF-Voice/speech-to-phrase) (fetched 2026).

### Inferences
- Vendor boost and TCPGen both trade misses for false insertions. For this blueprint that means a biased list can make a wrong name or plate appear. The "never wrong" rule must therefore be enforced downstream (tenant lookup, confirmation for any entity not exactly matched), not by the ASR layer.
- Boosting a whole tenant entity list (thousands of driver names, plates, places) is likely to exceed practical limits: Azure's documented 500/2,000 phrase guidance and Google's per-phrase boost behaviour both suggest a small, dispatcher-specific hint list (drivers on shift, active tour numbers, nearby places) is more realistic than the full list. This is an inference from documented limits, not a measured result.
- Whisper has no native contextual biasing API. Prompting with an entity list (initial_prompt) is a common approximation. I found no source quantifying its effect on German names; treat it as unmeasured.

### Gaps
- Head-to-head German numbers for CLAS, TCPGen, Whisper prompting, and vendor boost on named entities: not found.
- Measured false-insertion rates for vendor boost on German: not found. Only Google's qualitative warning.
- Latency cost of biasing in streaming: not found.

---

## 3. German spoken numbers and identifiers (ITN, NeMo German grammars)

### Takeaway
NVIDIA NeMo-text-processing has a German ITN grammar (WFST, Pynini-based, with a pre-built Riva/NGC artefact). I could not confirm its coverage of identifiers (plate letter sequences, tour numbers, date ordinals) from the repo page. ITN is the only place these spoken forms become keys, so it is the highest-risk component. The blueprint should own its own deterministic parser for the identifier classes and test it against fixtures.

### Cited Findings
- NeMo TN/ITN moved to the standalone NVIDIA/NeMo-text-processing repo, which lists German (`de`) with ITN support. Source: [NeMo WFST text normalisation docs, NeMo 25.09](https://docs.nvidia.com/nemo-framework/user-guide/25.09/nemotoolkit/nlp/text_normalization/wfst/wfst_text_normalization.html) (search snippet).
- The grammars are written in Pynini, exported to OpenFst FAR files, and deployed in the Sparrowhawk C++ engine. Source: same docs.
- The NGC catalog has a "Riva ASR German Inverse Normalization Grammar" (deployable v1.0, last updated 2023-10-06), built with the NeMo toolkit; full download needs sign-in. Source: [NGC catalog](https://catalog.ngc.nvidia.com/orgs/nvidia/riva/models/inverse_normalization_de_de/-) (search snippet).
- NeMo ITN paper (Zhang, Bakhturina, Gorman, Ginsburg; arXiv 2104.05055, 2021) describes the WFST pipeline. Source: [arXiv 2104.05055](https://arxiv.org/pdf/2104.05055v1) (search snippet).
- Fetching the NeMo-text-processing German `inverse_text_normalization/de` directory returned only `taggers`, `verbalizers`, and `__init__.py`. I could not read the grammar files, so I cannot confirm handling of "siebenundvierzig elf", "vier-sieben-elf", spelled letters, or "vierzehnter Zwölfter". Source: [GitHub directory](https://github.com/NVIDIA/NeMo-text-processing/tree/main/nemo_text_processing/inverse_text_normalization/de) (fetched; directory listing only).

### Inferences
- German compound numbers ("siebenundvierzig", "elf") and digit-group readings ("vier-sieben-elf" vs "dreiundzwanzig") are ambiguous at the token level. "Tour vier sieben elf" could be 4711, 47 11, or 4 7 11. The grammar has to be told the expected identifier class (tour number of N digits, plate, PLZ), or the result must be confirmed. ITN alone cannot resolve this.
- Plate letter spelling ("Ka En El") is an ITN-to-letter mapping problem plus German letter names that ASR often confuses (B/P/D/T/E/V/3 family). I have no sourced error rate for this.
- Date forms ("vierzehnter Zwölfter") are a tagger/verbaliser problem in NeMo-style grammars. Coverage is unverified.

### Gaps
- Coverage of NeMo German ITN for identifiers and dates: not verified (grammar source not read).
- Error rate of German digit and letter strings in ASR output: not found.

---

## 4. Phonetic post-correction (Kölner Phonetik, Daitch–Mokotoff, Double Metaphone, learned phoneme similarity)

### Takeaway
I found no empirical source on phonetic keys for German ASR-output correction in this pass. The algorithms are designed for German surnames, but a phonetic key is a many-to-one function. The blueprint's own example pair (Meier/Maier) is a collision by design. That makes phonetic matching good for proposing candidates and bad for silently resolving them.

### Cited Findings
- None retrieved in this session (no search was run on this subtopic due to budget).

### Inferences
- Kölner Phonetik (my own derivation, not sourced): "Meier" and "Maier" both encode to 67, so the phonetic key cannot separate the two names the user explicitly wants separated. Phonetic keys should therefore be candidate generators feeding a disambiguation step (driver list, tour assignment, recency), never auto-resolution.
- Phonetic keys do not apply to numbers and identifiers. "Vier sieben elf" and "4711" map to different keys with no phonetic relation, so identifiers need normalised exact-match after ITN, as the plan already states.
- Learned phoneme-confusion similarity (e.g. edit distance over an ASR confusion matrix) is likely to beat static Kölner/Daitch codes for ASR errors, because the errors are acoustic, not orthographic. I have no measured comparison.

### Gaps
- Comparative accuracy of Kölner Phonetik, Daitch–Mokotoff, Double Metaphone, and learned confusion models on German ASR output: not found.
- Recommended: build the blueprint's own corpus (driver and place names read aloud through the chosen ASR) and measure top-k recall and false-top-1 rate per method.

---

## 5. n-best, lattices and SLU robustness (SLURP, SLUE, Spoken MASSIVE)

### Takeaway
N-best and lattice inputs help SLU when the correct form is present in the alternatives. Gains are documented on English benchmarks; I found no German n-best number. Reranking struggles when the correct information is spread across several hypotheses, which is the usual case for multi-token identifiers.

### Cited Findings
- Li et al. (2020), "Improving SLU by Exploiting ASR N-best Hypotheses": other hypotheses are sometimes closer to the transcript than the top one; reranking before NLU helps but struggles when correct information is spread across hypotheses. Source: [arXiv 2001.05284](https://arxiv.org/pdf/2001.05284) (snippet; not fetched). Dataset not confirmed from snippet.
- Weng et al. (ICASSP 2020), "Joint Contextual Modeling for ASR Correction and Language Understanding": fine-tuned GPT reranks n-best ASR outputs and jointly identifies dialogue acts and slots. Source: [arXiv 2002.00750](https://arxiv.org/pdf/2002.00750.pdf) (snippet).
- Ganesan et al. (2021), "N-Best ASR Transformer": concatenates n-best hypotheses plus dialogue context as BERT/XLM-R input; usable with third-party ASR APIs that expose no lattices. Source: [arXiv 2106.06519](https://arxiv.org/pdf/2106.06519.pdf) (snippet).
- Villatoro-Tello et al.: on SLURP, word-consensus-network inputs let intent models beat 1-best text. Source: search snippet; arXiv 2212.08489 (not fetched; dates to 2022–2023).

### Inferences
- The blueprint's ASR-to-typed-text design discards n-best and confidence. That is a loss of information the literature uses. Keeping the top-k list (or a confusion network if the vendor provides one) and running entity resolution over all alternatives would be a cheap improvement, and "ambiguity leads to clarification" is the natural place to use it.
- SLURP is English. SLUE and Spoken MASSIVE have German variants (MASSIVE covers German), but I did not check their n-best results.

### Gaps
- German n-best or lattice SLU numbers (Spoken MASSIVE de, or internal data): not found.
- SLURP and SLUE per-slot error figures for entity classes: not retrieved.

---

## 6. Streaming latency (end-of-speech to final transcript) and endpointing

### Takeaway
I found no German streaming benchmark with end-of-speech-to-final-transcript numbers. The only measured latency in this pass is for a closed-set local system, which is not comparable to open German ASR. Whisper as published is a batch model over 30-second windows, so meeting a 0.5 s budget after end of speech needs a streaming engine or a separate endpointing and final-pass design. That is an inference from the model's design, not from a source I retrieved.

### Cited Findings
- Speech-to-Phrase (closed-set, local): under 1 s on Raspberry Pi 4 / Home Assistant Green; reportedly around 150 ms on Raspberry Pi 5 per the project's blog. Source: [HA Voice chapter 9, 2025-02-13](https://www.home-assistant.io/blog/2025/02/13/voice-chapter-9-speech-to-phrase/) (search snippet). Not comparable to open German ASR.
- Vendor phrase/boost APIs (Google, Azure) add latency: Azure's docs say very long phrase lists "impact quality and latency" (search snippet, see Section 2).

### Inferences
- The 0.5 s post-endpoint budget leaves little room for a second, full-utterance ASR pass plus entity resolution. Practical design: streaming partials for display, a short endpointing hold, and entity resolution that runs on the final hypothesis only.
- Endpointing on short German commands ("zeig mir Tour ...") with pauses inside identifiers will cut early. A plate or tour number with inter-digit pauses will be split unless endpointing is tuned or the identifier class is held open. Inference, not measured.

### Gaps
- Measured German streaming latency (p50/p95 end-of-speech to final) for any open engine: not found.
- Endpointing behaviour on German identifier pauses: not found.

---

## 7. Home Assistant Speech-to-Phrase and Picovoice Rhino (constrained speech-to-intent) vs open ASR

### Takeaway
Closed-set and speech-to-intent systems are fast and reliable inside a fixed sentence set. Home Assistant's own users report exact-phrase failures, and Picovoice's accuracy claims are vendor-reported on a narrow scenario. Neither is evidence that an open dispatcher workspace can be "never wrong." Both support one idea worth taking: constrain the grammar for command verbs and identifiers, and leave open entities to a separate, confirmed path.

### Cited Findings
- Speech-to-Phrase: German is among six supported languages (en, fr, de, nl, es, it); the rewrite serves ca, cs, de, en, es, fr, it, nl. Source: [OHF-Voice/speech-to-phrase](https://github.com/OHF-Voice/speech-to-phrase) (fetched).
- Community reports: one user calls it "finally reliable local speech-to-text"; another says exact phrases are sometimes required and failures occurred, asking for a Whisper fallback. Source: [HA community thread, Speech-to-Phrase fallback](https://community.home-assistant.io/t/speech-to-phrase-fallback-to-faster-whisper-no-cloud/997205) (search snippet). Anecdotal.
- Picovoice Rhino (vendor claim, search snippet; picovoice.ai unreachable for direct fetch): voice command acceptance accuracy 97.3% vs Amazon Lex 84.3% and Google Dialogflow 77.3%, on 600+ commands from 50+ speakers across 6–24 dB SNR. The benchmark code is reportedly Apache 2.0 on GitHub. Source: [Picovoice Rhino product page](https://picovoice.ai/products/voice/speech-to-intent/) (snippet). Comparison is against NLU pipelines, not against Whisper or other open ASR.

### Inferences
- The Speech-to-Phrase failure mode is the same one the blueprint must avoid: a valid utterance outside the known set is either rejected or forced into a wrong one. The "ambiguity leads to clarification" rule covers this.
- Rhino's scenario is a limited command set (a coffee maker), so its accuracy edge tells us little about open German entity names.
- Rhino's end-to-end design avoids the STT-error path entirely for its command set. A narrow intent layer for the dispatcher's verbs (show, assign, locate, open tour) with identifiers parsed separately would capture that benefit without closing the vocabulary.

### Gaps
- Independent third-party benchmark of Rhino or Speech-to-Phrase against open German ASR: not found.
- Rhino German support and German accuracy: not verified (site unreachable).

---

## Evidence against the current plan (summary for the blueprint writers)

1. "Phonetic keys resolve names" fails on the user's own example. Meier and Maier share a Kölner Phonetik code (my derivation, unsourced; verify with a reference implementation). Phonetic keys should propose candidates, not decide.
2. "Biasing makes entity recognition reliable" is contradicted by vendor docs: boost increases false positives (Google). Biased hits need the same confirmation as unbiased ones.
3. "Identifiers are exact keys" is right in principle, but the ITN step producing those keys is the least-verified component. NeMo German coverage of identifiers is unconfirmed, and the digit-grouping ambiguity ("vier sieben elf") is real. A tenant-specific identifier grammar with fixtures is needed.
4. Using only the 1-best text discards n-best and confidence, which the SLU literature uses. This is a design loss, not a fatal flaw.
5. Headline German WER (2–8%) on read speech is not evidence for dispatcher speech. Per-class WER is the number that matters and was not found.
6. Open German ASR is batch-oriented in Whisper's design. Hitting 0.5 s after end-of-speech needs a streaming engine, and no German latency number was found.
7. Closed-set Speech-to-Phrase is a cautionary example: in user reports it fails on exact-phrase constraints. Clarification UX is therefore essential, not optional.

## Recommended next steps (not done in this pass)
- Read the Open ASR Leaderboard German row and the primeLine model card directly once huggingface.co and arxiv.org are allowed in the session network settings.
- Build a small German test set (plates, tour numbers, PLZ, driver names with Meier/Maier-type pairs, place names such as Halle) and measure per-class error for the chosen ASR, with and without biasing and with n-best kept.
- Read NVIDIA/NeMo-text-processing German tagger and verbaliser files directly (clone to scratchpad, read only; do not run) to confirm identifier and date coverage.
