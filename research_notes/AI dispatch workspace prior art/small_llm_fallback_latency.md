# Small, fast LLMs as structured-output fallback parser and narrator: latency and reliability

Status date: 2026-12-13. Scope: claude-haiku-5-5 (primary), with peers (GPT nano/mini, Gemini Flash-Lite, Llama 3.1 8B on Groq/Cerebras) for context. Serves a 3.5 s end-to-end budget (ack <= 0.5 s, done <= 3.5 s) for (a) a long-tail parser returning a JSON-schema plan and (b) a narrator of deterministic results.

## Access and method (read first)

- Reachable and used: platform.claude.com docs (structured outputs, prompt caching, reduce-latency), anthropic.com/claude-haiku-5-5 (dated 2026-10-07), web search snippets, bundled claude-api skill (reference data, cached 2026-11-03).
- Blocked by session network allowlist (DNS failure): artificialanalysis.ai (fetch), gorilla.cs.berkeley.edu (BFCL leaderboard), www.requesty.ai. GitHub gh API for ShishirPatil/gorilla returned 403 (repo not attached), raw.githubusercontent path returned 404. Consequence: no primary BFCL, tau-bench or Artificial Analysis table was read. Numbers from those sources below come from search-result snippets or secondary blogs and are labelled as such.
- Labels: [F] fact with source; [S-snip] search-snippet only, not fetched; [Sec] secondary/blog, low reliability; [Inf] my inference; [Gap] not found.
- Carried from the earlier note 06-latency.md: Haiku 4.5 Artificial Analysis (AA) figures. I could not re-verify them because AA was unreachable; they are marked [Carried].

## Bottom line for the 3.5 s budget

1. [Inf] One Haiku 5.5 call fits the done <= 3.5 s budget at median only if it is the single LLM call on the path. Two sequential Haiku calls (parse, then narrate) at the measured median (~1.8 s TTFT, below) already reach ~3.5 s before any tool time. Do not chain two Haiku calls on the critical path.
2. [Inf] The ack <= 0.5 s cannot come from Haiku 5.5. Its median streaming TTFT (~1.76 s, secondary) and the Haiku 4.5 AA TTFT (0.66-1.10 s, carried) both exceed 0.5 s. The ack must come from the deterministic/local layer (or a sub-0.5 s small model, see section 6).
3. [Inf] A full structured plan (say 200-400 output tokens) at 240-290 tok/s adds ~0.7-1.7 s of generation on top of TTFT. Estimated total 2-3.5 s at median, with p95 unknown and likely above 3.5 s. A narrator of 80-150 tokens fits more comfortably (~1.5-2.5 s estimated).
4. [F] Thinking is on by default on Haiku 5.5 (bundled skill), and effort defaults to medium. Effort `low` is Anthropic's own recommendation for time-sensitive use (reduce-latency page). Set effort low explicitly and measure; disabled thinking is allowed at effort high or below (skill).
5. [F] Prompt caching is usable for a Haiku 5.5 system prompt of 512+ tokens (the earlier note assumed a larger threshold). Cache lifetime 5 min default, refreshed on hit. Caching does not come with a published TTFT figure.
6. [Gap] No independent TTFT or tok/s measurement for Haiku 5.5 was found. No German function-calling accuracy figure for any small model was found. Local/self-hosted and speculative-decoding options were not researched (budget exhausted); see section 8.

## 1. TTFT and output tokens/s

### Claude Haiku 5.5

- [F] Anthropic calls Haiku 5.5 "our fastest model to date at each model's standard speed" and "the cheapest, fastest, and most capable small model we've ever released." It gives no TTFT or tok/s figure. Customer quotes: Asana "over a 30% reduction in latency for task completions and up to 2.5x faster inference per agent turn"; Box "scored 11 points higher than Haiku 4.5 at about half the latency" (vendor-reported customer quotes). Source: https://anthropic.com/claude-haiku-5-5 (dated 2026-10-07).
- [F] Haiku 5.5 is not on the fast-mode list (fast mode is Opus 5.5 / Opus 5 / Fable 5.2 / Mythos 5.2 only). So no 2x output-speed option. Source: bundled claude-api skill, Fast Mode section (cache 2026-11-03).
- [S-snip] One report gives 237 tok/s output speed for Haiku 5.5. A Requesty gateway weekly log (week of Nov 9-15, 2026) shows median output 291 tok/s, down from 462 the prior week, and median streaming TTFT 1.76 s, down from 2.21 s. Source: search snippet of https://www.requesty.ai/data/weekly/2026-w46/speed-up (page itself unreachable). This is a gateway measurement, not AA; route, region and sample size are unknown.
- [Sec] One report lists a TTFT of 337 s for Haiku 5.5. This is clearly an error or reasoning-inclusive figure; discard. Another blog claims sub-60 ms TTFT and 282 tok/s; not corroborated, discard the TTFT figure.
- [Inf] Working estimate for Haiku 5.5, non-reasoning/low effort: TTFT ~1.0-1.8 s median, 240-290 tok/s. This is consistent with the brief's 1.4-3 s "simple request" assumption, at the lower half of it for simple requests and the upper half for longer outputs. p95 unknown.

### Haiku 4.5 baseline (carried from 06-latency.md, NOT re-verified; AA unreachable)

- [Carried, AA] Non-reasoning, P50 over 72 h, ~10k input tokens: Google Vertex ~0.66-0.68 s TTFT; Anthropic first-party ~0.98-1.02 s; Amazon Bedrock ~1.00-1.10 s; output ~90-102 tok/s. Reasoning variant 12-17 s to first answer token.
- [Carried] These are a prior snapshot. The Haiku 5.5 gateway figure above (240-290 tok/s) suggests Haiku 5.5 is materially faster than Haiku 4.5 in output speed, but this is one secondary source.

### Peers (search snippets, AA via snippets, not fetched)

- Gemini 2.5 Flash-Lite, non-reasoning: Google AI Studio TTFT 0.37 s (P50, trailing 72 h, AA provider page); German and Portuguese AA page snapshots 0.28 s and 0.33 s; one DEV Community post 0.35 s (author combines own tests with AA, less independent). Source: https://artificialanalysis.ai/models/gemini-2-5-flash-lite/providers (search snippet). AA marks Flash-Lite as deprecated in favour of a Sept 2025 preview. Model is a 2025 generation; no 2026 Flash-Lite figure found.
- GPT-5 nano (High reasoning): AA time to first answer token 97.45 s, including reasoning. Reasoning-off or minimal settings are needed for any latency use. GPT-5 (minimal) 1.14 s vs Flash-Lite (reasoning) 31.17 s (AA comparison snippets). No independent non-reasoning TTFT for GPT-5 nano or mini was found. [Gap]
- Llama 3.1 8B on Groq: AA median output ~665 tok/s (Korean AA page); a third-party page citing AA gives 699-721 tok/s, mid-2026. AA provider listing TTFT Groq 0.33 s vs FriendliAI 0.28 s. Source: search snippets of artificialanalysis.ai provider pages and a DEV Community comparison (https://dev.to/gowtham21/groq-vs-cerebras-which-is-fastest-llm-inference-in-2026-29hj).
- Llama 3.1 8B on Cerebras: vendor launch claim 1,800 tok/s (2024 launch material, https://www.cerebras.ai/blog/introducing-cerebras-inference-ai-at-instant-speed). [Sec/V] Dated; no 2026 measurement found. Cerebras's own Llama 405B post reports 240 ms TTFT for that larger model (vendor).
- [Inf] Llama 3.1 8B is a 2024 open model. Its speed does not carry to a 2026 Haiku-class model's quality, and its German function-calling quality is unmeasured (section 5).

### EU / regional effects

- [F] Anthropic inference_geo accepts "global" (default) and "us" (1.1x price on Claude 4.6+) per the earlier note's source; the earlier note found no EU value. Not re-verified this session.
- [Gap] No EU-region TTFT for Haiku 5.5 found. The Anthropic Haiku 5.5 page says it is "available now on all platforms, including Amazon Web Services, Google Cloud, and Microsoft Azure" but gives no region or residency detail (https://anthropic.com/claude-haiku-5-5). Measure from a German test box.
- [Carried] Vertex was fastest on Haiku 4.5 in AA snapshots; the snapshots disagree on ordering. Treat +/-0.3 s as noise.

## 2. Structured outputs (Anthropic)

- [F] Structured outputs are supported on claude-haiku-5-5 (and on claude-haiku-4-5-20251001). Two features: JSON outputs via output_config.format, and strict tool use via strict: true on the tool; they can be combined. Source: https://platform.claude.com/docs/en/build-with-claude/structured-outputs (undated page, read 2026-12-13).
- [F] First-request compile latency: "The first time you use a specific schema, there is additional latency while the grammar compiles." Quantity not stated. Source: same page.
- [F] Compiled grammars are "cached for 24 hours from last use." ZDR note: "Only the JSON schema is cached, for up to 24 hours since last use." Source: same page.
- [F] Cache invalidation: changing the JSON schema structure, or with strict tool use the set of tools in the request, invalidates the cache. Changing only name or description does not. Source: same page.
- [F] Unsupported features (as far as read; list truncated): recursive schemas; oneOf (use anyOf); not; anyOf in the same object as type or properties. Supported: array minItems only 0 or 1. SDK helpers remove minimum, maximum, minLength and maxLength from the sent schema and validate them locally. Pattern and additionalProperties constraints were not visible in the read portion; the remaining ~14k characters were not read. [Gap] confirm the full list.
- [Inf] Latency mitigation: warm each schema once at deploy time (or on first use per tenant) with a cheap request, since the grammar is cached for 24 h from last use. Keep the tool set stable and do not put per-request values into schema structure, or the cache is lost on every request. Cost of compile on Haiku 5.5 is unmeasured [Gap].
- [F] Haiku 5.5 sampling: temperature, top_p and top_k other than defaults return 400 (bundled skill table). A parser cannot rely on temperature 0. Structured outputs make this less of a problem; confirm on the API.
- [F] Forced tool_choice (any / tool): the bundled skill lists it as removed on Fable 5.2/5.1, Mythos 5.2/5.1, Opus 5.5 and Sonnet 5.5, and not on Haiku 5.5. Not a documented guarantee for Haiku 5.5; verify with one test call before relying on it. Use auto + strict: true otherwise.

Other providers' JSON-schema modes: [Gap] not researched (budget exhausted). Expect OpenAI and Gemini to have analogous constrained decoding with first-request compile cost; not verified here.

## 3. Prompt caching

- [F] Minimum cacheable prefix, Haiku 5.5: 512 tokens. Haiku 4.5: 4,096 tokens. Other rows: Opus 4.7 2,048; Opus 4.8, Sonnet 5 and Sonnet 4.6 1,024. Source: https://platform.claude.com/docs/en/build-with-claude/prompt-caching (undated, read 2026-12-13). This corrects the earlier note, which assumed the Haiku 5.5 minimum was unknown and possibly 4,096.
- [F] Write cost: 1.25x base input for 5-min TTL; 2x for 1-h TTL. Read cost 0.1x (Haiku 5.5 read $0.01/MTok up to 100K prompt tokens; $0.05 beyond). Source: same page and https://anthropic.com/claude-haiku-5-5 (2026-10-07).
- [F] Default lifetime 5 min; refreshed at no cost on each use; the lifetime is measured from the start of the request that writes or reads the entry, so time spent streaming a long response counts against it. Source: prompt-caching page.
- [F] TTFT: docs give no numbers. They say "You generally see improved time-to-first-token for long documents," and that pre-warming "can reduce the cache-miss latency penalty on the first user interaction." Source: prompt-caching page.
- [Carried, unverified] Earlier Anthropic launch figure: 100k-token prompt TTFT 11.5 s to 2.4 s; 10k-token prompt 1.6 s to 1.1 s (Claude 3.5 Sonnet). Not re-checked this session; treat as old and for a different model.
- [Inf] For a 2-8k token parser prompt the TTFT saving is likely a fraction of a second, not seconds. Measure cache_read_input_tokens and TTFT with and without caching from the target region.
- [F] Pre-warm pattern (max_tokens: 0 request to write the cache) is documented in the prompt-caching page as a pre-warm option; the earlier note and the bundled skill describe it. Its first-interaction benefit is the docs' stated purpose.
- [F] Keep stable content first (tools, then system, then messages); volatile content after the last breakpoint. Any byte change in the prefix invalidates downstream cache. Source: bundled skill, prompt caching section.

## 4. Thinking and effort on Haiku 5.5

- [F] Haiku 5.5: adaptive thinking, on by default; budget_tokens returns 400; disabled accepted at effort high or below. Effort levels low to max; default medium. Source: bundled claude-api skill thinking table (2026-11-03).
- [F] Anthropic reduce-latency page recommends claude-haiku-5-5 with output_config: {effort: "low"} for time-sensitive applications, and says effort "is its main control for speed and cost." Source: https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency (undated).
- [F] Anthropic says Haiku 5.5 is "our first Haiku-class model to come with an adjustable effort setting." Source: anthropic.com/claude-haiku-5-5 (2026-10-07).
- [Inf] Action: for the parser, effort low with thinking on, or thinking disabled at effort low (allowed). Measure both; the reasoning penalty on Haiku 4.5 (12-17 s, carried) is the largest single latency risk, so confirm thinking is not silently running at medium.
- [Gap] No measured latency difference between effort low and medium on Haiku 5.5 found.

## 5. Function-calling accuracy and German

- [Gap] No primary BFCL table for Haiku 5.5 or any Haiku model was read (gorilla.cs.berkeley.edu unreachable). Search snippet: the official BFCL page shows "Last Updated: 2025-12-16" (search snippet of https://gorilla.cs.berkeley.edu/leaderboard, not fetched).
- [S-snip, third party] A Dec 8, 2025 GitHub gist compilation (not official BFCL): Qwen3-0.6B (FC) 22.59 overall; Phi-4-mini-instruct (FC) 21.7; Hammer2.1-0.5b (FC) 21.11; Llama-3.2-1B-Instruct (FC) 10.85; Claude-Sonnet-4-5 68.68. Source: https://gist.github.com/monday8am/59c1741d2a81dd394bf152aa3b0c0437 (search snippet). Shows the scale gap; no Haiku figure.
- [S-snip] llm-stats.com BFCL-V4: Qwen3.5-397B-A17B leads at 0.729 across 8 models listed. Not a small model. Epoch AI rates BFCL v4 "Flawed" (search snippet, https://epoch.ai/benchmarks/berkeley-function-calling-leaderboard/review). Cross-version comparisons are unreliable.
- [S-snip] tau-bench (original 2024 paper, arXiv 2406.12045, not fetched): GPT-4o retail pass^1 ~61%, pass^8 below 25%. The pass^k reliability gap is the relevant metric: a 90% pass^1 model has pass^8 ~43% even with uncorrelated failures (aiwiki summary of tau2-bench, secondary).
- [S-snip, Sec] Quesma blog: GPT-5-mini on tau2 telecom_small average reward 0.55; a prompt rewrite raised success by >20% (https://quesma.com/blog/tau2-benchmark-improving-results-smaller-models). Blog, single model, prompt-sensitive.
- [Gap] No tau2 pass^k figure for Haiku 5.5 found.
- German: [Gap] No independent German function-calling benchmark for any small model was found. Closest: arXiv 2509.18420 (instruction-following in function calling; no evaluated model above 80%; English only; multilingual listed as future work); arXiv 2511.22138 TinyLLM (1-3B models beat <1B; up to 65.74% overall; not German); arXiv 2504.19277 Small Models, Big Tasks (English, 60k samples). Sources are search snippets.
- Error types: [Gap] No source read for error taxonomy in this session. The task brief's error classes (wrong argument values, hallucinated arguments, dropped constraints) are assumed; the earlier note did not measure them either.
- [Inf] For German: the parser's failure mode is likely in entity and date normalization (German number and date formats, umlauts, compound nouns) and dropped negations, not schema violations. Structured outputs guarantee shape, not value correctness. Build a German eval set (a few hundred real dispatcher utterances) and measure argument-level accuracy before any latency decision. This is the largest unresolved risk.

## 6. Peer options for the ack path and fast parsing

- [Inf] Sub-0.5 s ack: a local deterministic parser or a fast non-reasoning small model. Gemini 2.5 Flash-Lite non-reasoning (TTFT ~0.3-0.4 s, snippets) or Llama 3.1 8B on Groq (TTFT ~0.3 s, snippets) can meet a TTFT-level ack. Quality for German plan parsing is unmeasured for both. Neither is in the Anthropic stack; a provider switch needs the compliance review first.
- [Inf] GPT-5 nano/mini must run with reasoning disabled or minimal to be usable here (AA snippet: 97 s with reasoning). Verify the reasoning parameter on the API before using either.
- [Sec] Groq and Cerebras serve open-weight models at 600-1,800 tok/s (vendor or AA snippets). Speed is not the risk; the 8B model's German function-calling quality is.

## 7. Latency tricks: what each saves (ranked by expected impact here)

| Trick | Evidence | Expected effect here | Source/label |
|---|---|---|---|
| Single LLM call on critical path | Arithmetic from TTFT ~1.8 s median | Avoids ~1.8 s per extra call | [Inf] |
| effort low (thinking low or disabled) | Anthropic recommends for time-sensitive use | Removes reasoning tokens; size unknown | [F] reduce-latency; [Gap] Haiku 5.5 magnitude |
| Short output schema (few fields, enum codes, no prose) | 240-290 tok/s | Each 100 output tokens ~0.35-0.4 s | [Inf] from throughput |
| Warm schema grammar (24 h cache) | structured-outputs docs | Removes first-request compile latency | [F] existence; [Gap] magnitude |
| Stable prefix with 5-min or 1-h cache (512+ tokens) | prompt-caching docs | TTFT gain on long prefixes; small for 2-8k | [F] minimum/TTL; [Inf] size |
| Streaming partial JSON / text | UX only | Changes perceived, not total latency | [Inf]; eager_input_streaming in bundled skill |
| Hedging Haiku | Doubles token spend | Only past ~1.5 s, with deterministic fallback | [Inf] (Dean and Barroso as carried in earlier note) |
| Speculative parallel requests | Earlier note | Cost doubles; unmeasured here | [Carried] |

## 8. Local/self-hosted options and speculative decoding

- [Gap] Not researched this session (budget exhausted; the gorilla and AA hosts were unreachable, and no search was run on local seq2seq or grammar-constrained decoding). The brief asks for latency and accuracy evidence for a German-capable local parser on GPU, and for speculative decoding and grammar-constrained decoding. None is sourced here. A follow-up search is needed before any build-vs-buy decision.

## 9. Corrections and carried items for the earlier note 06-latency.md

- Cache minimum for Haiku 5.5 is 512 tokens (earlier note: unknown, 512-4096). [F]
- Haiku 5.5 price: $0.10 input / $0.50 output per MTok up to 100K prompt tokens; $0.50 / $2.50 beyond. Cache read $0.01 / $0.05. [F] Anthropic page 2026-10-07.
- Structured-output grammar is cached 24 h from last use, invalidated by schema-structure or tool-set change. [F]
- Haiku 5.5 is not a fast-mode model. [F]
- Haiku 4.5 AA TTFT and tok/s figures remain unverified. [Carried]
- "Haiku 5.5 thinking on by default": confirmed from bundled skill, not from a docs page read this session. [F, secondary]
- Forced tool_choice on Haiku 5.5: still unresolved (not listed as removed, not confirmed). [Gap]

## 10. Gaps (consolidated)

1. Haiku 5.5 TTFT and tok/s p50/p95, independent (AA blocked; only a gateway snippet).
2. Haiku 5.5 EU-region latency and availability (Bedrock eu-central-1, Vertex EU).
3. Schema-compile latency in ms, and the full unsupported-features list (page truncated).
4. Haiku 5.5 effort low vs medium latency delta.
5. BFCL, tau2 and NESTFUL numbers for Haiku 5.5 and small peers (primary sources unreachable).
6. German function-calling accuracy: none found.
7. Argument-error taxonomy from independent measurement: none read.
8. OpenAI and Gemini JSON-schema mode latency: not researched.
9. Local/self-hosted parser latency and accuracy; speculative and grammar-constrained decoding: not researched.

## Sources

- https://anthropic.com/claude-haiku-5-5 (Anthropic, dated 2026-10-07; read 2026-12-13) [F]
- https://platform.claude.com/docs/en/build-with-claude/structured-outputs (undated; read 2026-12-13) [F]
- https://platform.claude.com/docs/en/build-with-claude/prompt-caching (undated; read 2026-12-13) [F]
- https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency (undated; read 2026-12-13) [F]
- Bundled claude-api skill, Haiku 5.5 thinking, fast-mode, sampling and forced-tool tables (cache 2026-11-03) [F, secondary]
- https://www.requesty.ai/data/weekly/2026-w46/speed-up (search snippet only; site unreachable; week Nov 9-15, 2026) [S-snip]
- https://artificialanalysis.ai/models/gemini-2-5-flash-lite/providers (search snippet only; AA unreachable) [S-snip]
- https://artificialanalysis.ai/models/comparisons/gpt-5-5-vs-claude-4-5-haiku-reasoning and related AA comparison pages (search snippets) [S-snip]
- https://gist.github.com/monday8am/59c1741d2a81dd394bf152aa3b0c0437 (BFCL third-party compilation, Dec 8, 2025; snippet) [S-snip, Sec]
- https://gorilla.cs.berkeley.edu/leaderboard (snippet only; site unreachable; "Last Updated 2025-12-16") [S-snip]
- https://epoch.ai/benchmarks/berkeley-function-calling-leaderboard/review (snippet) [S-snip]
- arXiv 2406.12045 (tau-bench), 2509.18420, 2511.22138, 2504.19277 (snippets; not fetched) [S-snip]
- https://quesma.com/blog/tau2-benchmark-improving-results-smaller-models (blog; snippet) [Sec]
- https://dev.to/gowtham21/groq-vs-cerebras-which-is-fastest-llm-inference-in-2026-29hj (blog; snippet) [Sec]
- https://cerebras.ai/blog/introducing-cerebras-inference-ai-at-instant-speed (vendor, 2024 launch) [V]
- Carried from /tmp/claude-0/s/935342147568/scratchpad/research/06-latency.md (Haiku 4.5 AA figures; not re-verified)

Blocked hosts for the session owner to allow if a follow-up is wanted: artificialanalysis.ai, gorilla.cs.berkeley.edu, www.requesty.ai. The GitHub repo ShishirPatil/gorilla would need add_repo for a clone of the BFCL data.
