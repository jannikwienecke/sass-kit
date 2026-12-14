# Intent engines with deterministic or local matching and LLM fallback: prior art notes

Scope: how deployed assistants route between fast local matching and LLMs, how they handle out-of-scope input, latency and accuracy numbers, user-reported failures, with attention to German. Research date: 2026-12-13. Sources are labelled with their year. "Fact" means stated in a cited source. "Inference" means my reading. Where a source could not be reached, that is stated.

Access limits in this session: `www.home-assistant.io` does not resolve, so the Home Assistant blog posts were not read directly (search snippets and a netlify mirror were used). GitHub REST and GraphQL calls to `home-assistant/core`, `OHF-Voice/hassil` and `OHF-Voice/intents` issues returned 403 "access not enabled", so issue texts were taken from search snippets only. Local clones were read as data: `/tmp/claude-0/s/935342147568/scratchpad/ext3/home-assistant_intents`, `.../ext3/home-assistant_hassil`, `.../ext3/RasaHQ_rasa`, and `/tmp/claude-0/s/935342147568/scratchpad/ext2/home-assistant-typesafe-conversation-agent` (the Jev agent README).

---

## 1. Home Assistant Assist: templates, fuzzy matching, local-first routing, German

### Takeaway
Home Assistant matches commands with hand-written Hassil sentence templates first and sends unmatched text to an LLM only when the "prefer handling commands locally" option is set. German has a large template set, but German-specific failures are open in the tracker: the name-plus-area case, wrong-template selection, and compound or mis-transcribed device names. The 2025 fuzzy matcher is officially English-first. I found no published share of commands handled locally.

### Cited Findings
- Hassil is the template language. Its README describes it as the "Home Assistant Intent Language (HassIL) parser for intents" — [hassil README, local clone, 2025](https://github.com/OHF-Voice/hassil)
- German templates live in `sentences/de/<Intent>/<slot-shape>.yaml`. In the local clone of `OHF-Voice/intents` there are 224 German YAML files and 212 English. A rough count of list items (`^\s*-\s`) gives about 2,389 lines for German and 1,393 for English. The count is approximate: it includes `_common.yaml` and list-style entries, so it is not a count of distinct utterances. Templates expand combinatorially at match time, so utterance coverage is much larger than the file count — [intents repo, local clone](https://github.com/OHF-Voice/intents)
- Largest German intent families by list-item count: HassGetState ~277, HassTurnOn ~253, HassLightSet ~212, HassTurnOff ~205, timer intents ~150 each — same source
- The intents repo has 66 language directories, including `de` and `de-CH` — same source (`sentences/` listing)
- Hassil versions: 1.5.0 added edit-distance fuzzy matching; 3.1.0 added an "n-gram fuzzy matcher (beta)"; 3.9.0 "Remove ngram fuzzy matcher"; 3.10.0 added `filter_intents` scoping by domain or supported intent; 3.13.0 added `recognize_ranked` — [hassil CHANGELOG, local clone and GitHub, 2025–2026](https://github.com/home-assistant/hassil/blob/main/CHANGELOG.md). The changelog does not say why the n-gram matcher was removed.
- Official fuzzy matcher: "Starting in Home Assistant 2025.9, we've included an improved 'fuzzy matcher' … pre-trained on the existing sentence templates … initially only available for the English language." — [Home Assistant Voice Chapter 11, 2025-10-22](https://www.home-assistant.io/blog/2025/10/22/voice-chapter-11/) (quoted from search snippet; page not fetched). I found no source saying German fuzzy matching has shipped.
- Local-first routing: Assist tries built-in sentence matching first and calls the LLM only when nothing matches, according to Home Assistant's own description — [Voice Chapter 9, 2025-02-13, netlify mirror](https://current--home-assistant-docs.netlify.app/blog/2025/02/13/voice-chapter-9-speech-to-phrase/) (snippet, not fetched in full)
- Known bug: since 2025.3 beta, commands reached the LLM even when they could be handled locally; reproduced with a plain typed "Hello" — [core#139415, 2025](https://github.com/home-assistant/core/issues/139415) (snippet)
- Mid-conversation fallback: a local command issued during an LLM conversation does not fall back to local intents; a PR (#139421) was said to fix this, but users still reported light commands going to the LLM — [HA community feature request, 2025](https://community.home-assistant.io/t/prefer-handling-commands-locally-during-continued-conversation/883012) (snippet). Related: [core#197004, ~2026](https://github.com/home-assistant/core/issues/197004) reports STT turning "Licht an" into "Nicht an" and a sentence trigger skipped after `continue_conversation`.
- Latency regression: one user reported about 52 s with local-first on versus about 2.5 s with it off; a community reply attributed the delay to the local matching step — [HA community, 2025](https://community.home-assistant.io/t/why-prefer-handling-commands-locally-increases-the-time-from-2-5s-to-52s/947662) (snippet). Unmatched German input reportedly takes about 50 s to fail — [core#130969](https://github.com/home-assistant/core/issues/130969) (snippet).
- Some status questions still reach the model even with local-first on — [TechnoGecko guide, 2025](https://technogecko.net/home-assistant/integrations/ollama-local-llm/) (snippet)
- German failures in the tracker:
  - Name plus area finds no target; name alone and area alone work — [core#195072, open, ~2026](https://github.com/home-assistant/core/issues/195072). A closed as-not-planned duplicate with a binary sensor is reported in [core#145277](https://github.com/home-assistant/core/issues/145277) (snippet).
  - Adding an area selects the wrong German template — [intents#4376, ~2026](https://github.com/OHF-Voice/intents/issues/4376) (snippet). The snippet says `sentences/de/HassClimateSetTemperature/name_temperature.yaml` needs a lead word that the English templates already cover.
  - German recognition failing entirely (2023), closed as not planned — [core#93148](https://github.com/home-assistant/core/issues/93148)
  - Compound and spelling variants of device names ("Sofalicht") do not match local intents even when STT is correct — [mdopp/laib PR #763, third party, ~2026](https://github.com/mdopp/laib/pull/763) (snippet)
  - Aliases such as "licht" conflict with other entities; the German word for lights works where "light" does not — [HA community, older](https://community.home-assistant.io/t/problem-with-sentence-recognition-in-german/814464) (snippet)
- Official troubleshooting advice: use entity and area names exactly as defined; test sentences in the Assist debug view, where `match: false` means the command type was recognised but the full sentence was not — [Home Assistant Troubleshooting Assist](https://www.home-assistant.io/voice_control/troubleshooting/) (snippet)
- Third-party German fuzzy layers exist: `hass-closest-intent` corrects STT output to the nearest intent before Hassil — [charludo/hass-closest-intent](https://github.com/charludo/hass-closest-intent) (year not shown); `hass-polyglot-assist` runs Hassil per language across DE, EN and FR with an LLM fallback proxy — [Nosdave/hass-polyglot-assist](https://github.com/Nosdave/hass-polyglot-assist); `voice-assist-improver` is an LLM fallback that logs unhandled requests and proposes aliases, automations and scenes — [fdaneluzzi/voice-assist-improver](https://github.com/fdaneluzzi/voice-assist-improver)

### Inferences
- The HA design is a closed-world template matcher with an LLM as the open-world path. Its failure reports are mostly "no target" for valid German phrasing, and "wrong template" for name-plus-area. Silent wrong-target reports are rare in the tracker but come from alias collisions. This supports the plan's "abstain, don't guess" rule.
- The HA 2025 fuzzy matcher is trained on templates and is English-first. A German equivalent would need German training data, so the plan should not count on it.
- The n-gram matcher was added and then removed within about 8 minor versions. That is weak evidence that fuzzy matching over templates is hard to make precise. The reason is not stated in the sources.

### Gaps
- The share of commands handled locally versus by the LLM: no published figure found.
- The fetched text of the HA Voice Chapter 11 and Chapter 9 posts: not read directly (domain did not resolve).
- Issue bodies for core#195072, #197004, #130969 and intents#4376: REST access blocked; snippet-level only.

---

## 2. Rasa, Snips, Liu et al., and other NLU routing and thresholds

### Takeaway
Classic intent systems use one confidence threshold on the top intent, which is a poor fit for typos and out-of-scope input. Rasa's default NLU fallback threshold in code is 0.3, which is low. Published benchmarks (Snips 2018, Liu 2019) measure accuracy on clean intent sets and do not test out-of-scope rejection or German. Rasa's newer CALM path puts an LLM command generator in the loop, with a 7 s default timeout and a documented 500 ms median only on a recommended GPU setup.

### Cited Findings
- Rasa `FallbackClassifier`: triggers `nlu_fallback` when top confidence is below `threshold`, and also when the gap between the top two intents is below `ambiguity_threshold`. Defaults in code: `DEFAULT_NLU_FALLBACK_THRESHOLD = 0.3`, `DEFAULT_NLU_FALLBACK_AMBIGUITY_THRESHOLD = 0.1`, `DEFAULT_CORE_FALLBACK_THRESHOLD = 0.3` — [RasaHQ/rasa, local clone `rasa/core/constants.py`, `rasa/nlu/classifiers/fallback_classifier.py`, 2025–2026](https://github.com/RasaHQ/rasa). The docs example uses 0.7 — [Rasa Fallback docs, search snippet](https://legacy-docs-oss.rasa.com/docs/rasa/fallback-handoff/). The 0.3 default and the 0.7 example conflict; the code default is the one that applies if not overridden.
- The fallback confidence is set equal to the threshold, so reported confidence is not a real score on fallback — [RasaHQ/rasa issue #8801](https://github.com/rasahq/rasa/issues/8801) (snippet, year not shown)
- Two-stage fallback: rules in RulePolicy activate a two-stage flow on `nlu_fallback` — [Rasa docs, legacy](https://legacy-docs-oss.rasa.com/docs/rasa/fallback-handoff/) (snippet)
- CALM LLM command generator: default timeout 7 s; the docs warn that large prompts raise cost and latency; fine-tuned small models are used to cut inference time — [Rasa LLM Command Generators reference, 2025](https://rasa.com/docs/reference/config/components/llm-command-generators) (snippet)
- Deployment benchmark on a recommended GPU: about 5 requests/s at median under 500 ms, depending on prompt size (number of flows, description length, flow retrieval). Recommended hardware: A100, L40S, H100; an 8B model needs at least 16 GB for 16-bit weights — [Rasa, Deploying fine-tuned LLMs, 2025](https://rasa.com/docs/pro/deploy/deploy-fine-tuned-model) (snippet). One figure from one page; not verified.
- CALM is contrasted with ReAct-style agents that chain LLM calls in series — [Rasa, CALM concept page](https://rasa.com/docs/learn/concepts/calm) (snippet)
- Rasa Pro 3.14 added a `latency` field to `LLMResponse` — [Rasa migration guide](https://rasa.com/docs/reference/changelogs/rasa-pro-migration-guide) (snippet)
- Snips NLU (Snips Voice Platform, 2018): benchmark on the Snips dataset of 15,884 utterances in 7 intents; the main metric is average intent F1; compared against Luis, Dialogflow, Wit.ai and Alexa — [arXiv 1805.10190, 2018](https://arxiv.org/pdf/1805.10190v3). Later surveys report SNIPS intent accuracy above 99% — [joint intent/slot survey, arXiv 2101.08091, 2021](https://arxiv.org/pdf/2101.08091v3). The dataset is clean and English; it does not test out-of-scope input or German.
- Liu et al. (2019) benchmark: four services on a 25K-utterance, 21-domain dataset. Watson significantly outperformed Dialogflow, LUIS and Rasa on intent; Dialogflow, LUIS and Rasa showed no significant difference for intent; LUIS had the top entity F1 of 0.777 — [arXiv 1903.05566, 2019](https://arxiv.org/pdf/1903.05566). The dataset is public: [xliuhw/NLU-Evaluation-Data](https://github.com/xliuhw/NLU-Evaluation-Data). A later paper says these services changed after the comparison — [arXiv 2011.09825, 2020](https://arxiv.org/pdf/2011.09825).
- Dialogflow: an arXiv comparison (2020) found Dialogflow's performance dropped for thresholds above about 0.3, and recommends per-application tuning — [arXiv 2012.02640, 2020](https://arxiv.org/pdf/2012.02640) (snippet). Dialogflow CX scores each candidate 0.0–1.0, sets the threshold per flow, and routes below-threshold input to no-match. Negative training phrases are recommended for out-of-scope input — [Dialogflow CX intents docs](https://docs.cloud.google.com/dialogflow/cx/docs/concept/intent) (snippet). Forum posts suggest 0.7 works better than 0.8 (anecdotal, about three years old) — [Google developer forums](https://discuss.google.dev/t/dialogflow-cx-intent-matching/152408).
- Amazon Lex V2 assisted NLU: in Fallback mode, the LLM classifies intent when NLU confidence is below the threshold or would route to FallbackIntent; it also fills slots the traditional NLU misses — [AWS Lex V2 assisted NLU docs, 2024–2025](https://docs.aws.amazon.com/lexv2/latest/dg/assisted-nlu.html) (snippet). Lex scores are relative, not absolute — [Lex post_text reference](https://docs.aws.amazon.com/boto3/latest/reference/services/lex-runtime/client/post_text.html). No per-slot confidence was found.
- Picovoice Rhino (vendor claims, not independently verified): 97.3% acceptance on an open-source NLU benchmark; 84.3% for Lex and 77.3% for Dialogflow on the same benchmark; 93% versus 60% for Watson at 6 dB SNR; claimed about 70x faster than Watson on a local run — [Picovoice product page](https://picovoice.ai/products/voice/speech-to-intent/) and [benchmark docs](https://picovoice.ai/docs/benchmark/benchmarking-rhino-against-amazon-lex/). Small benchmark sets (about 600–620 commands). Pages are undated, one about 1,500 days old.
- Apple App Intents (WWDC22; WWDC26): disambiguation asks the user to choose a value when the parameter is ambiguous; parameter confirmation checks a filled-in value; WWDC26 says Siri runs a final confirmation before calling intents with side effects — [WWDC22 10032](https://developer.apple.com/videos/play/wwdc2022/10032/), [WWDC26 343](https://developer.apple.com/videos/play/wwdc2026/343/). Third-party guide: a phrase failed because slots matched full titles ("Chicken Biryani") rather than simple words — [third-party guide, undated](https://skillselion.com/skills/dpearson2699/swift-ios-skills/app-intents) (snippet, low reliability).

### Inferences
- Every system here uses a score threshold on top intent. None of the cited sources shows a threshold chosen from German out-of-scope data.
- Rasa's default NLU threshold (0.3) and Dialogflow's observed drop above 0.3 suggest that top-1 confidence is a weak signal for rejection. A single Jev confidence (the plan's decision gate) will have the same weakness unless it is calibrated on the target distribution.
- Apple's pattern (confirm or disambiguate before a side-effecting action) is the closest production analogue to "show the applied interpretation and make it undoable". It is preferred over acting on the top candidate.
- The Rasa CALM numbers come from GPU-hosted small models at 5 req/s. They do not show the latency of a single cold request on dispatcher hardware, and Haiku at 1.4–3 s is in the same order as the LLM path, not a local path.

### Gaps
- Rasa TwoStageFallback behaviour in detail, and the CALM current-version latency page: only snippets read.
- Mycroft Adapt and Padatious, Rhasspy, Microsoft CLU/LUIS current docs, NeMo Guardrails official docs: not researched in depth (budget).
- Snips per-system accuracy table: only the 2018 paper's framing was read; no German results found.

---

## 3. Latency of local intent paths and what an LLM fallback adds

### Takeaway
Local template or model paths are reported at tens to a few hundred milliseconds. The Jev agent README reports about 250 ms per command or question. The plan assumes 0.15 s, so the README figure should be used for the budget. The cost in practice comes from fallbacks and retries: an unmatched request can add tens of seconds, and guardrail self-checks add an extra LLM round trip.

### Cited Findings
- Jev conversation agent (local clone, README): "a command or a question about the home takes about 250 ms" on the stated setup; a bundled answer costs about 97 input tokens and "almost no extra latency, while a second round trip would cost ~250 ms" — [home-assistant-typesafe-conversation-agent README, local clone, 2026](file:///tmp/claude-0/s/935342147568/scratchpad/ext2/home-assistant-typesafe-conversation-agent/README.md). The README also states "Thresholds were fitted to Jev" (routing thresholds in `const.py`) — same file.
- Jev README's routing: a branch is acted on only when confidence clears its bar and the answer is confident; `processed_locally: false` with roughly 250 ms marks the LLM path — same file. Jev's example response shows `latency_ms: 244` and `input_tokens: 6482` — same file.
- NeMo Guardrails off-topic and self-check rails: a blocked request needs one round trip; a passed request needs three sequential calls, about 0.5 s blocked versus 10–15 s passed in one arXiv evaluation (2026) — [arXiv 2610.09906](https://arxiv.org/pdf/2610.09906). An NVIDIA forum benchmark with a local model: blocked 94 ms versus 707 ms unguarded; clean +123 ms (2.1%) — [NVIDIA forums, 2026](https://forums.developer.nvidia.com/t/nim-vs-ollama-on-rtx-5090-7-3x-faster-inference-nemo-guardrails-at-2-1-overhead-870-data-points/365275). A substack benchmark: median overhead about 443 ms, about 65% more tokens — [Liu substack, 2026](https://zihaoliu.substack.com/p/quantifying-the-safety-tax-where). Vendor blogs give conflicting totals (20–80 ms to 200–600 ms p95); these are not authoritative.
- Rasa CALM: 7 s default timeout; about 500 ms median per request at about 5 req/s on recommended GPUs — [Rasa docs, 2025](https://rasa.com/docs/pro/deploy/deploy-fine-tuned-model) (snippet)

### Inferences
- The 0.5 s budget for filters and forms leaves about 0.35 s after a 0.15 s or 0.25 s Jev call, so only one Jev call fits, and STT and network time must also fit. The plan's bundled single call is the right shape; two calls do not fit.
- A self-check or out-of-scope LLM call on every turn would consume the whole 0.5 s budget. Guardrail-style checks should be deterministic or run only on the fallback path.
- Haiku at 1.4–3 s is comfortable for the 3–4 s open-question budget if it is called once and not in a loop.

### Gaps
- No published end-to-end latency (STT plus match plus render) for a German dispatch-style path.
- The Jev 250 ms figure is from its own README and is not independently measured here.

---

## 4. How systems decide input is out of scope, and how accurate that is

### Takeaway
Production systems reject out-of-scope input with a confidence threshold plus a catch-all fallback intent, and in Dialogflow's case with negative training phrases. I found no published precision or recall figures for out-of-scope detection on German dispatch-style input.

### Cited Findings
- Rasa: below-threshold or ambiguous input goes to `nlu_fallback` — [Rasa docs, legacy](https://legacy-docs-oss.rasa.com/docs/rasa/fallback-handoff/); code defaults 0.3 and 0.1 — [RasaHQ/rasa, local clone](https://github.com/RasaHQ/rasa)
- Dialogflow CX: no-match below threshold; negative examples for known out-of-scope phrases, with a warning that too many hurts matching — [Dialogflow CX docs](https://docs.cloud.google.com/dialogflow/cx/docs/concept/intent)
- Lex: below-threshold input gets FallbackIntent or KendraSearchIntent — [AWS Lex, search snippet](https://docs.aws.amazon.com/lexv2/latest/dg/assisted-nlu.html)
- NeMo: a classifier or self-check rail can block off-topic input; blocked requests are cheaper than passed ones — [arXiv 2610.09906, 2026](https://arxiv.org/pdf/2610.09906)
- Jev README: confidence gating with a per-branch bar; thresholds fitted to Jev itself — [local clone README](file:///tmp/claude-0/s/935342147568/scratchpad/ext2/home-assistant-typesafe-conversation-agent/README.md)

### Inferences
- A threshold on top-1 confidence rejects by score, not by meaning. Out-of-scope and misspelled-but-valid input both get low scores, so the threshold trades false rejections for false acceptances.
- Fitting thresholds on the same model that makes the decision (Jev README) gives no independent check. The plan needs a held-out German set that contains out-of-scope and typo cases.

### Gaps
- No precision or recall numbers for out-of-scope rejection in any cited production system.

---

## 5. Confident wrong actions: post-mortems and user reports

### Cited Findings
- Home Assistant: "Licht an" transcribed as "Nicht an" and a skipped sentence trigger after an LLM follow-up — [core#197004](https://github.com/home-assistant/core/issues/197004) (snippet). Alias collisions where the wrong entity was controlled: [HA community](https://community.home-assistant.io/t/problem-with-sentence-recognition-in-german/814464) (snippet).
- Home Assistant: a wrong-template selection on German name-plus-area produces a different action — [intents#4376](https://github.com/OHF-Voice/intents/issues/4376) (snippet).
- Apple: Siri slot matching on full titles led to a wrong or failed order; the vendor's answer is disambiguation and confirmation — [WWDC26 343](https://developer.apple.com/videos/play/wwdc2026/343/) (vendor), [third-party guide](https://skillselion.com/skills/dpearson2699/swift-ios-skills/app-intents) (snippet, low reliability).
- I did not find a published post-mortem of a confident wrong action from a production intent system with a German-language incident.

### Inferences
- The reports show two wrong-action modes: entity collision after alias or ASR errors, and template mismatch after adding a slot. Both act with no visible signal unless the applied interpretation is shown.
- Silent "no target" is the safer failure and is common in HA reports. The plan's "abstain or ask" rule matches that.

### Gaps
- No systematic dataset of wrong-action incidents. Only issue snippets were read, not full threads.

---

## Implications for the blueprint (inferences from the evidence above)

1. Threshold calibration: the Jev README says its routing thresholds were fitted to Jev. Thresholds for the blueprint need a separate German dispatch corpus with out-of-scope and typo cases, or the decision tables will be tuned to the same model that decides.
2. Latency: use Jev's measured 250 ms, not 0.15 s, in the budget. One bundled Jev call fits the 0.5 s budget only if STT and rendering are small.
3. Out-of-scope: no production system provides a published rejection accuracy. Treat out-of-scope rejection as a measured property of this system, not a borrowed one.
4. Writes: Apple's disambiguation and confirmation pattern and HA's "no target" behaviour both favour asking over acting when candidates are close. The plan's "always show and undo" is consistent with this.
5. German: HA's fuzzy matcher is English-only, and German failures are open in the tracker (name plus area, wrong template, compounds). The blueprint should not assume a German fuzzy layer exists in HA.
6. Fallback path: do not add an LLM self-check on every turn; NeMo-style self-checks add a full round trip.
7. Counter-evidence to the plan: HA's n-gram fuzzy matcher was removed (hassil 3.9.0), and Rasa and Dialogflow show top-1 thresholds are fragile across datasets. A single calibrated Jev choice over rendered candidates may still be correct, but its failure rate on German typos is unmeasured in any source here.

## Overall gaps
- Not covered: Mycroft Adapt/Padatious, Rhasspy, Microsoft CLU, NeMo official docs, Rasa TwoStageFallback details, Snips per-system German results, any published German out-of-scope rejection numbers.
- Home Assistant blog and GitHub issue bodies were not read in full (domain and API access blocked in this session).
