# 11 — Latency: stage budgets, both regimes, tails, load and degradation

This section proves the latency constraints of 00 §1.7 for every class C1–C9, or says exactly where they are not met and what closes the gap. Every claim is given twice:

- **Assumed regime**: one Jev call takes 0.15 s; one simple Haiku 5.5 request takes 1.4–3.0 s [F: brief, hard requirement 6].
- **Measured regime**: Jev p50 0.26–0.65 s and p95 0.40–0.74 s; from a German host p50 0.65 s and p95 0.72 s. Haiku 5.5 median time to first token (TTFT) about 1.0–1.8 s, then 240–290 output tokens per second; no p95 is published [F: research notes jev_quantitative_limits §1 and small_llm_fallback_latency §1].

Labels: **[F: source]** is a fact from a named file. **[E]** is an estimate that a benchmark must replace (§13). A figure taken from 00 or 01 as an engineering budget is marked **[F: 00 …, budget]**: the source is a fact, the value is a requirement on the implementation and is not yet measured.

Result in short. Route L uses no vendor model and takes 205–350 ms in both regimes. Every fast-class request gets a rendered response by 470 ms. Route J results take 340 ms under the assumed regime; under the German-host measurement they miss 0.5 s: the request shows a pending restatement by 470 ms and its result at about 0.6–0.9 s, without a tap (§3.4). Open questions are complete at 0.35–0.95 s without Haiku. C7 holds under the assumptions and at the measured medians; its p95 is not proven.

---

## 1. Stage table

Times are in milliseconds. "Server" means the application region in Germany. Components are named as in 02-architecture.

| # | Stage | p50 | p99 | Label | Note |
|---|---|---|---|---|---|
| 1 | N↑ client → server, persistent socket, in country | 15 | 35 | [E] | no connection set-up on the path |
| 2 | N↓ server → client | 15 | 35 | [E] | |
| 3 | LA + GR + CE for one utterance: normalise, mention lattice, reading enumeration, conventions | 4 [E] | 15 | [F: 01 A5, budget] | deterministic |
| 4 | Entity resolution inside LA, per mention, mentions in parallel | 2 [E] | 10 | [F: 00 CH4, budget] | in-memory indexes |
| 3+4 | LA/GR/CE total | 6 | 25 | sum of the above | |
| 5 | LV: tags, class, OOS, sketch, pair score for ≤ 8 (utterance, rendering) pairs | 6 | 15 | [E] | GPU; 60 ms on CPU int8 [E] |
| 6 | LP: pointer parse, constrained beam 4 | 40 | 70 | [E] | GPU; 150–250 ms on CPU int8 [E]; hard deadline 250 ms |
| 7 | DL denotations: count plus first page for ≤ 8 readings in parallel, snapshot at τ | 25 | 60 | [E] | requirement on the read replica; 01 A7 gives 50 ms p95 for one query |
| 8 | DL preconditions for navigation and meta: record fetch, history pop | 10 | 40 | [E] | |
| 9 | DEC | 1 [E] | 5 | [F: 00 CH11, budget] | pure code |
| 10 | WR dry run, single write: version read, rule engine, diff, confirmation token | 35 | 80 | [E] | |
| 10b | WR dry run, bulk up to 100 targets | 90 | 160 | [E] | frozen set |
| 10c | WF start: instance and scope queries, first step | 30 | 70 | [E] | |
| 10d | Form compile, parse-and-bind, duplicate probe, serialise | 8 | 19 | [E] | 5 + 3 + 8 + 3 at p99 |
| 11 | EN engine, cache miss, worst request | 60 [E] | 120 (p95) | [F: 01 A8, budget] | p99 200 [E] |
| 12 | RL realiser | 1 | 2 | [E] | templates over atoms |
| 13 | Render on the client, pre-mounted shells | 50 | 90 | [E] | |
| 14 | JV, assumed regime | 150 | 150 | [F: brief] | a constant by assumption |
| 14m | JV, measured regime | 257–650 | not measured | [F: jev_quantitative_limits §1] | p95 397–744; German host p50 650, p95 720 |
| 15 | LT Haiku call, assumed regime | 1,400–3,000 total | — | [F: brief] | |
| 15m | LT Haiku call, measured regime | TTFT 1,000–1,800 median, plus output tokens ÷ (240–290 per s) | not published | [F: small_llm_fallback_latency §1; gateway snippet and inference, low reliability] | |
| 16 | LT validator: schema, grounding, licensing, coverage, polarity | 5 | 20 | [E] | |

Two facts about Jev latency shape the design [F: jev_quantitative_limits §1]. The number of questions barely matters: 1, 11 and 16 questions gave p50 257, 264 and 271 ms, so one bundled call per request is the right unit. The German-host distribution is narrow (0.65 s to 0.72 s between p50 and p95), so the problem there is the median, not the tail.

---

## 2. Method

### 2.1 Sums of p99 values

The per-class budgets below add stage p99 values along the critical path and take the maximum over parallel stages. This sum is not the p99 of the total.

- If the stages are independent, the sum of p99s overstates the p99 of the total, because all stages are rarely slow at once. With six serial stages, the event "every stage is within its own p99" already has probability ≥ 94% by the union bound, and the true p99 of the sum is well below the sum of the p99s.
- If the stages are fully dependent (one loaded host or one garbage-collection pause slows them all), the sum of p99s equals the p99.
- In neither case is the sum a guaranteed bound. A quantile of a sum can exceed the sum of the quantiles under unusual dependence.

So the sums are a conservative planning figure, and they are not the proof. The proof is §2.2: fixed deadlines. The measured end-to-end p99 from the pilot replaces the sums (§13).

### 2.2 Absolute deadlines on the client clock

A budget per stage lets lateness accumulate. The design instead gives each class absolute deadlines, counted from the moment of submit on the client, `t_submit`. The client sends `t_submit` with the request. The server converts it to its own clock with an offset that it estimates from ping round trips on the persistent socket (error of a few milliseconds [E]).

| Class | Vendor answer admissible until | DEC runs at the latest | Server emits by | Rendered by (adding N↓ 35 + render 90) |
|---|---|---|---|---|
| C1–C5, C8, C9 | t_submit + 340 ms (Jev) | + 340 ms | **+ 345 ms** | + 470 ms |
| C1–C5, late Route J result (§3.4) | + 870 ms (Jev) | + 870 ms | + 875 ms | **+ 1,000 ms = D_J** |
| C6 | + 700 ms (Jev, interpretation only) | + 700 ms | + 827 ms (after engine and realiser) | + 952 ms |
| C7 acknowledgement | none | + 120 ms | + 125 ms | + 250 ms |
| C7 result | + 3,280 ms (Haiku output complete) | + 3,360 ms | + 3,365 ms | + 3,490 ms |
| C3 Bind-H patch | + 3,300 ms (Haiku and Jev) | — | — | later answers are discarded |

Rules that go with the table:

1. DEC is called as soon as its inputs are complete, and at the deadline in any case. At the deadline every missing signal takes its worst value (INV8). A missing or late Jev answer is a veto (Route J definition). A missing LV score means Route L does not hold.
2. After DEC, only DEC itself (5 ms), N↓ and render remain. None of them calls a model or a vendor. So a rendered response by 470 ms for the fast classes depends only on our own network and client figures.
3. A Route-J-only request whose Jev answer is missing at + 340 ms gets a *pending restatement* in the + 345 ms emission, and a second DEC run when the answer arrives, at + 870 ms at the latest (§3.4). The tenant option `hold_restatement` removes the second row: the + 345 ms emission is then a PROPOSE.
4. A deadline never produces a guess. It produces the best response that is certified with the signals present: EXEC or PREVIEW if Route L holds, otherwise JOIN, PROPOSE, CLARIFY or FALLBACK (10-decision-and-certification).

How it fails: a wrong clock offset shifts the deadline. Detector: the client reports the time of first paint for every request, and the monitor alarms on any class whose p99 exceeds its "rendered by" value.

### 2.3 Speculation lead L

LA, GR, CE and LV run on every debounced prefix (120 ms debounce) and on every stable ASR partial (M-1 in 04-alternatives §9.2). When a prefix is *plausibly final*, the server also starts the read-only work that the final request would need: denotations, the Jev bundle if Route L does not already accept, engines for C6, the Haiku call for C7. "Plausibly final" means: at least one covered reading, the last token is complete in the lexicon, and a pause of at least 150 ms.

The **speculation lead L** is the time from that launch to submit, for a launch whose text is identical to the submitted text. All speculative results are keyed by `hash(norm(u), s.version, K.version, lexicon.version)` and are used only on an exact key match. Speculation is read-only, so a wrong guess costs compute and nothing else.

L is unmeasured. Estimates: median 250 ms for typing; 300–600 ms for voice, which is the ASR finalisation time [E]. §3 gives results as a function of L, so that the pilot measurement can be read straight into the tables.

---

## 3. End-to-end latency for the fast classes

### 3.1 Route L (both regimes)

Route L calls no vendor model. The numbers are identical under both regimes. The critical path is N↑, then LA/GR/CE, then the slowest of the parallel stages, then DEC, N↓ and render.

| Class | Parallel stage after LA (the maximum counts) | p50 sum | p99 sum | Target |
|---|---|---|---|---|
| C1 view | LV 15 ∥ DL denotations 60 | 15 + 6 + 25 + 1 + 15 + 50 = **112** | 35 + 25 + 60 + 5 + 35 + 90 = **250** | 500 |
| C2 navigation | LV 15 ∥ DL fetch 40 | 15 + 6 + 10 + 1 + 15 + 50 = 97 | 35 + 25 + 40 + 5 + 35 + 90 = **230** | 500 |
| C3 form, Bind-R fields | LV 15 ∥ (form stages 19 + dry run 30) | 15 + 6 + 28 + 1 + 15 + 50 = 115 | 35 + 25 + 49 + 5 + 35 + 90 = **239** | 500 |
| C4 preview, single | LV 15 ∥ WR 80 | 15 + 6 + 35 + 1 + 15 + 50 = 122 | 35 + 25 + 80 + 5 + 35 + 90 = **270** | 500 |
| C4 preview, bulk ≤ 100 | WR 160 | 177 | 35 + 25 + 160 + 5 + 35 + 90 = **350** | 500 |
| C5 workflow start | LV 15 ∥ WF 70 | 117 | 35 + 25 + 70 + 5 + 35 + 90 = **260** | 500 |
| C8 meta | LV 15 ∥ DL 40 | 97 | **230** | 500 |
| C9 refusal | LV 15 (OOS head) | 15 + 6 + 6 + 1 + 15 + 50 = 93 | 35 + 25 + 15 + 5 + 35 + 90 = **205** | 500 |

The smallest headroom is 150 ms (bulk preview). For C1 it is 250 ms. Every [E] figure on the C1 path can double and the sum stays at or below 500 ms: doubling the network, DL and render terms gives 70 + 25 + 120 + 5 + 70 + 180 = 470 ms.

With a speculation hit, analysis and denotations are in the cache at submit. The path is then N↑ + DEC + N↓ + render: 15 + 1 + 15 + 50 = 81 ms at p50 and 35 + 5 + 35 + 90 = 165 ms as a p99 sum.

How Route L latency fails, and the detector for each case:

| Failure | Effect | Detector and response |
|---|---|---|
| Client network slower than 35 ms one way | at 150 ms one way a cold C1 is 480 ms; beyond that the target is missed | client-side first-paint telemetry per tenant; speculation removes the query from the path |
| LV misses its 30 ms deadline | Route L does not hold; restatement instead of EXEC | LV latency histogram; alarm on p99 > 15 ms |
| DL slower than 60 ms | at the deadline DEN is missing, so nothing executes | replica latency alarm; see §12 |
| The DL bound is a requirement, not a measurement | the proof is conditional | benchmark before launch (§13) |

### 3.2 Route J, assumed regime

Jev starts when LA finishes, at t_submit + 35 + 25 = 60 ms as a p99 sum, in parallel with LV and DL.

`35 + 25 + max(LV 15, DL 60, JV 150) + DEC 5 + N↓ 35 + render 90 = 340 ms`

For C4 the parallel maximum is still Jev (150 > 80), so the preview is also at 340 ms. For a bulk preview the dry run dominates (160 > 150) and the total is 350 ms. Every fast class is inside 0.5 s with at least 150 ms to spare, and no speculation is needed.

A hedged second call (§10.3) that is sent 100 ms after the first returns 250 ms after the first started, at t_submit + 310 ms. That is inside the 340 ms deadline, and the response renders at 310 + 5 + 125 = 440 ms. Under the assumed regime Jev is a constant, so the hedge never fires; the figure shows only that the deadline leaves room for one.

### 3.3 Route J, measured regime: probability that Jev arrives in time

The Jev window after submit is 340 − 60 = **280 ms**. With a speculation lead L the window is 280 + L.

Only three measured sources give two quantiles. To interpolate between them I fit a log-normal distribution through the p50 and the p95 of each. The fit is an estimate [E]; the lower tail of no distribution is published. The quantiles themselves are facts.

| Jev distribution | σ of the fit | L = 0 | L = 150 ms | L = 250 ms | L = 400 ms | L = 600 ms |
|---|---|---|---|---|---|---|
| Best measured: p50 0.28 s, p95 0.397 s [F: calibration audit, Seoul] | 0.212 | 50% | 98% | > 99% | > 99% | > 99% |
| Intermediate: p50 0.37 s [E], p95 0.744 s [F: 00 CH19] | 0.425 | 26% | 64% | 80% | 92% | 98% |
| German host: p50 0.65 s, p95 0.72 s [F: JevBench v1.2] | 0.062 | ≈ 0% | ≈ 0% | ≈ 0% | 77% | > 99% |

Checks that do not depend on the fit:

- Best case, L = 0: the window (280 ms) equals the p50, so exactly half arrive. With L = 250 ms the window is 530 ms, above the p95 of 397 ms, so at least 95% arrive.
- German host: an answer arrives in time only if L ≥ 650 − 280 = 370 ms at the median and L ≥ 720 − 280 = 440 ms at the p95. With the estimated typing median of L = 250 ms, almost no answer arrives. For voice (L = 300–600 ms [E]) some do.

So under the German-host measurement the share of Route J requests that complete in 0.5 s is roughly the share of requests in which the user pauses more than about 0.4 s before Enter. That share is unmeasured.

Hedging does not help here. A hedge shortens a tail. The German-host distribution has almost no tail to shorten; its median is the problem.

### 3.4 The honest consequence under the German-host measurement

1. **Route L requests are unaffected**: 205–350 ms as p99 sums (§3.1).
2. **Every request gets a rendered paint by 470 ms**: EXEC, PREVIEW, JOIN, CLARIFY, FALLBACK, PROPOSE ("Verstanden als …?"), or the pending restatement of item 3. This holds because the server emits at t_submit + 345 ms whatever Jev does.
3. **A request that only Route J can accept misses the 0.5 s target for its result.** By 470 ms it shows a **pending restatement**: the canonical plan, its chips and "wird geprüft", with no apply button. It is a progress state, like the C7 acknowledgement, and not yet a response. The Jev answer arrives at t_submit + 60 + 650 − L at the median. The result can be shown 130 ms later (DEC 5 + N↓ 35 + render 90):
   - without speculation: 60 + 650 + 130 = **840 ms** at the median, 60 + 720 + 130 = 910 ms at the p95;
   - with L = 250 ms: **590 ms** at the median, 660 ms at the p95.

   This is "about 0.6–0.9 s". The share of requests concerned is estimated at 20% of fast-class requests at launch and 10% after six months [E] (10-decision-and-certification §12.3).
4. **What happens after the pending restatement** (04-alternatives §9.5, revised). The Route J deadline is **D_J = t_submit + 1.0 s**, the time by which the result must be rendered. The Jev answer is therefore admissible until t_submit + 870 ms.
   - The Jev veto check passes in time: the result replaces the restatement automatically. It is exactly the restated plan.
   - Jev vetoes, or no answer is present at + 870 ms: the restatement becomes a PROPOSE card with its apply button, rendered by 1.0 s. A Jev answer after that changes nothing on screen.
   - The circuit breaker is open: there is no pending state. The PROPOSE is in the first emission.

   No button exists before the outcome is known, so a late change cannot move a button under the user's finger.
5. **Arrival probability by D_J.** The Jev window is 870 − 60 = **810 ms** without speculation, and 810 + L with it.

   | Jev distribution | Window 810 ms (L = 0) | L = 250 ms |
   |---|---|---|
   | Assumed regime (0.15 s) | 100%; the answer is already in the first response at 340 ms, and no pending state is shown | 100% |
   | Best measured (p50 0.28 s, p95 0.397 s) | > 99.9% [E, fit]; ≥ 95% without the fit, because 810 > p95 | > 99.9% |
   | Intermediate (p50 0.37 s [E], p95 0.744 s) | 97% [E, fit]; ≥ 95% without the fit | 99% [E, fit] |
   | German host (p50 0.65 s, p95 0.72 s) | **99.98%** [E, fit: z = ln(810/650)/0.062 ≈ 3.55]; ≥ 95% without the fit | > 99.9% |

   The fit is thin evidence for a tail: it rests on two quantiles, and no p99 is published. What is certain is that at least 95% of the answers arrive in each measured distribution. An answer that does not arrive becomes a PROPOSE, never a guess.
6. **Tenant option `hold_restatement`.** It restores tap-to-apply and replaces the earlier option `late_commit`, which no longer exists. The emission at + 345 ms is then a PROPOSE card. A later Jev pass only pre-loads the result, so the tap renders it at once. Under this option the share of Route J requests shown without a tap is the 340 ms arrival share of §3.3: about 0% from a German host at L = 250 ms.

The design is correct in this regime. By default the cost is latency: the Route-J-only share gets its result at 0.6–0.9 s, which is a miss of the 0.5 s requirement for that share. It is reported per stratum as a latency miss and is not a clarification. Only vetoes, and the rare answer that misses D_J, count against the clarification budget (00 §1.6). Under `hold_restatement` every Route-J-only request that misses 340 ms costs a tap and counts against that budget; 10-decision-and-certification §12.3 gives both accountings.

### 3.5 Three levers that close the gap

| # | Lever | Effect on latency | Condition |
|---|---|---|---|
| 1 | **Graduate to Route L.** As certificates accumulate, ambiguity kinds, templates and binding rules move from Route J to Route L. | The request then takes 250 ms in every regime. | A Route L certificate for that stratum (10-decision-and-certification) |
| 2 | **Distil the Jev veto into LV.** Train an LV head on logged Jev verdicts and certify it as a Route L witness. Jev then runs after the response, as an auditor. | The veto costs 6–15 ms instead of 150–720 ms. | The distilled head needs its own certificate. It is no longer independent of LV's other heads, so the independence argument must be redone. |
| 3 | **A regional or dedicated Jev endpoint** that meets 0.15 s from Germany. | The measured regime becomes the assumed regime: 340 ms. | A vendor decision (04-alternatives §10, item 4). No source states that an EU endpoint exists [F: jev_quantitative_limits §7]. |

The design does not depend on any of the three for correctness.

---

## 4. C3 forms

A form response is painted in up to three steps. The binding classes are those of 08-forms-writes-workflows.

### 4.1 Bind-R at first paint

Fields that a rule alone fills are in the first paint. Path: N↑ 35 + LA/GR/CE 25 + form compile, bind, duplicate probe and serialise 19 + dry run and rules 30 + DEC 5 + N↓ 35 + render 90 = **239 ms** as a p99 sum, in both regimes. Example: "neuer Fahrer: Piotr Nowak, CE bis 03/2031" opens the driver form with name and licence class filled at first paint. Fields that no rule can fill are shown as `pending`; values that could not be assigned appear in the "Nicht zugeordnet" tray.

### 4.2 Bind-J

A Bind-J field needs a Jev confirmation of the rule's proposal. The Jev call starts at draft time (speculation) or at t_submit + 60 ms. The field is shown as `pending` until Jev confirms.

| Regime | Lead | When the Bind-J fields appear |
|---|---|---|
| Assumed (0.15 s) | L = 0 | Jev at 210 ms. First paint waits for it: 210 + 5 + 3 + 35 + 90 = **343 ms**, all fields in one paint. |
| Assumed | any L ≥ 150 ms | cached at submit: 239 ms |
| Measured, best case (p50 0.28 s) | L = 0 | Jev at 340 ms at the median, exactly at the deadline. About half arrive for the first paint (≤ 470 ms). The rest are patched. |
| Measured, German host (p50 0.65 s) | L = 0 | First paint at 239 ms with Bind-R fields only. Patch at 60 + 650 + 5 + 3 + 35 + render of the patch 50 [E] = **803 ms** at the median, 873 ms at the p95. |
| Measured, German host | L = 250 ms | patch at 553 ms at the median |
| Measured, German host | L = 400 ms | Jev at 310 ms, inside the deadline: all fields in the first paint at 310 + 5 + 3 + 35 + 90 = **443 ms** |

The first paint waits for Jev only when the circuit breaker is closed and the rolling Jev p50 predicts arrival before t_submit + 340 ms. Otherwise it paints at once. A Bind-J call has a timeout of 900 ms from its start and no retry; after that the field stays `pending` and the user fills it.

Consequence, stated plainly: under the German-host measurement the form shell and all Bind-R fields meet 0.5 s, and Bind-J fields arrive at 0.55–0.87 s unless the user's typing pause exceeds about 0.4 s. Form typing is longer than filter typing, so L may be larger here; it is unmeasured.

### 4.3 Bind-H for pasted prose

A pasted block (up to 20 kB) is zoned and scanned for spans by code. Deterministic fields are painted first: N↑ 35 + ingest and zoning 12 + analysis of the paste 40 [E; 01 A5 covers one utterance, not a document] + compile 5 + bind 12 + duplicate probe 8 + dry run 30 + DEC 5 + serialise 5 + N↓ 35 + render 100 = **287 ms**.

For the remaining prose, Haiku selects (span, field) pairs from the code-generated list, and Jev checks all type-compatible pairs. The two calls run in parallel, because Jev does not wait for Haiku's choice; extra questions are almost free (§1). Both start when zoning and span enumeration finish, at about t_submit + 90 ms. A pair is shown, marked "Vorschlag", only if Haiku and Jev agree. The output is capped at 120 tokens.

| | Assumed | Measured |
|---|---|---|
| Haiku complete | 90 + 1,400…3,000 = 1.49–3.09 s | TTFT 1.0–1.8 s + 120 tokens at 240–290 per s (0.41–0.50 s) = 1.41–2.30 s; complete at 1.50–2.39 s (median band) |
| Jev pair check complete | 0.24 s | 0.74–0.83 s (German host p50 to p95) |
| Agreement, serialise, N↓, patch render (about 0.1 s) | **1.6–3.2 s** | **about 1.6–2.5 s** at the medians |
| Deadline | 3.3 s | 3.3 s; Haiku p95 is unknown |

These times count from submit with a cold start. A paste is an event before submit, so the calls normally start at paste time and the patch arrives earlier by the time the user takes to press Enter. After the deadline, late answers are discarded and the unassigned spans go to the tray. The deadline turns the unknown Haiku tail into tray items, never into filled fields. This meets the C3 constraint of 00 §1.7: stated fields ≤ 0.5 s; derived fields ≤ 3.5 s, marked.

---

## 5. C4 previews and C5 workflow starts

**C4.** The response is a PREVIEW; the confirmation is the user's and is outside the budget. The dry run reads the record versions, runs the rule engine, computes the diff and issues the confirmation token.

- Route L: 270 ms single, 350 ms for a bulk set of up to 100 targets (§3.1). Both regimes.
- Route J, assumed: 340 ms single, 350 ms bulk (§3.2).
- Route J, measured: as §3.3 and §3.4. If Jev is not in by t_submit + 340 ms, the first paint is a pending restatement of the intended write, rendered by 470 ms. It shows only code-resolved entities, for example "Vorschau wird vorbereitet: Tour 4741 · Becker, Anna (D-110)". The preview replaces it when the Jev check passes in time for D_J (answer by + 0.87 s); a veto or the deadline gives a PROPOSE (§3.4). This is the C7 contract, not the C4 one, and it is reported as such in the monitoring.

Speculation never performs a write. A speculative dry run is a read; the confirmation token is issued only for the submitted text.

**C5.** The first step of a declared workflow must be visible. Route L: 260 ms. Route J: 340 ms assumed; pending restatement by 470 ms and the first step at 0.6–0.9 s in the measured regime (§3.4). Example: "Maier krank melden" resolves the driver, creates the instance in a dry-run state and shows step 1. Starting a workflow writes nothing irreversible before the user confirms the first step, so the start has the latency of a preview.

---

## 6. C6 open questions

The default C6 answer contains no model output. Engines compute an answer graph, and the realiser renders it with templates (09-open-questions). The "structured result" and the "complete answer" of 00 §1.7 are therefore the same paint.

### 6.1 Speculative engine runs

When LA finishes (t_submit + 60 ms, or earlier on a plausibly final prefix), the router starts the engines for the **top two interpretation hypotheses** in parallel with LV, DL and Jev. Engines are read-only, so a discarded run costs CPU only. An engine result is displayed only after DEC has accepted the interpretation that it belongs to. Under load, speculative engine runs are shed first (§11.3).

### 6.2 Budgets

| Path | Arithmetic | Result rendered |
|---|---|---|
| Route L, speculative engine | max(DEC at 125, engine done at 60 + 120 = 180) + RL 2 + 125 | **307 ms** |
| Route L, engine started after DEC | 125 + 120 + 2 + 125 | **372 ms** |
| Disruption pre-answered (§6.3) | 125 + 2 + 125 | **252 ms** |
| Route J, assumed, speculative engine | Jev at 210; DEC 215; RL 2; + 125 | **342 ms** |
| Route J, assumed, engine after DEC | 215 + 120 + 2 + 125 | **462 ms** |
| Route J, measured, Jev arrives exactly at the 700 ms deadline, speculative engine | 700 + 5 + 2 + 125 | **832 ms** |
| Route J, measured, same, engine after DEC | 700 + 5 + 120 + 2 + 125 | **952 ms** |

The engine term is the p95 budget of 01 A8. With an engine p99 of 200 ms [E] the last row becomes 1,032 ms; with speculative engines it stays 832 ms. So template answers arrive at **about 0.35 s on Route L and at most about 0.95 s on Route J**, and the 1.0 s structured target is met at p95 in both regimes.

The C6 Jev deadline is t_submit + 700 ms. It is later than the 340 ms of the fast classes because the target is 1.0 s. The Jev window is 700 − 60 = 640 ms.

| Jev distribution | P(in time), L = 0 | P(in time), L = 250 ms |
|---|---|---|
| Best measured (p95 0.397 s) | ≥ 95% [F-derived: 640 > p95] | ≥ 95% |
| Intermediate (p50 0.37 s, p95 0.744 s) | 90% [E, fit] | 98% [E, fit] |
| German host (p50 0.65 s, p95 0.72 s) | 40% [E, fit; the window is just below the p50] | ≥ 95% [F-derived: 890 > p95] |

When Jev misses the deadline and Route L does not accept, the response at ≤ 0.95 s is a PROPOSE or CLARIFY of the interpretation ("Meinst du: Ersatz für Maier, Tour 4711 heute?"). The engine result for the top hypotheses is already computed, so the user's tap shows the answer in 125 ms plus the uplink.

The deadline is a tunable. Moving it from 700 to 740 ms raises the German-host arrival rate at L = 0 from 40% to 77% [E, fit] and moves the worst rendered time to 872 ms with speculative engines and 992 ms without. The pilot measurement decides (§13).

### 6.3 Disruption pre-answering

A sick note, a delay or a workshop entry reaches the system as a data event. A background watcher then computes the replacement answer graphs for the affected tours. When the dispatcher asks "Maier ist krank, wer übernimmt?", the engine stage is a cache lookup with a version check against the snapshot τ. On a version mismatch the engine runs normally. Cost: background CPU per disruption event. Failure: a stale cache entry; the version check detects it, and the freshness rules of 09-open-questions apply.

### 6.4 The 3.5 s complete target

The complete answer is the template answer, so C6 is complete at ≤ 0.95 s, with more than 2.5 s of slack to the 3.5 s limit. No Haiku call is needed.

Generated text exists only on request, for example a message draft in slot mode. The template draft is shown as the result at the times above. A Haiku slot-mode version is offered as "andere Formulierung" only if it is complete and has passed its code checks by t_submit + 3.2 s; otherwise it is dropped. Under the assumed regime it finishes at 0.2 + 1.4…3.0 + 0.13 = 1.7–3.3 s. Under the measured medians it finishes at 0.2 + 1.0…1.8 + 150 tokens (0.52–0.63 s) + 0.13 = 1.9–2.8 s. It is never required for completeness, so its unknown p95 only affects how often the alternative wording is offered.

---

## 7. C7 unusual but in scope

A request is C7 when GR has no covering reading and the request is not out of scope. The residue path has three steps in a fixed order: LP, then Haiku, then FALLBACK (M-13). Every result on this path is a one-option PROPOSE at launch (stratum S10).

### 7.1 Deterministic acknowledgement in ≤ 0.25 s

The acknowledgement is built by code from the lattice: the parts that were understood, as chips, and "prüfe …" for the rest. It needs no model. Path: N↑ 35 + LA/GR/CE 25 + LV 15 + DEC 5 + N↓ 35 + render 90 = 205 ms as a p99 sum; the server deadline is t_submit + 125 ms, which gives a rendered acknowledgement by **250 ms**. The constraint is 0.5 s. Haiku could not provide it: its median TTFT alone is above 1 s [F: small_llm_fallback_latency].

### 7.2 LP, the local reader, at about 0.3 s

LP runs in parallel with the acknowledgement. If LP returns a plan that passes the validator and the LV pair check, the proposal is rendered at N↑ 35 + LA 25 + LP 70 + LV pair check 15 + DL 60 + DEC 5 + N↓ 35 + render 90 = **335 ms**. Both regimes. If LP misses its 250 ms deadline (CPU fallback under GPU loss), its result is ignored.

### 7.3 Haiku DSL plan

Haiku emits a plan in the mention-reference DSL. Settings: thinking disabled, effort low, structured output, cached prompt prefix, output typically ≤ 120 tokens, with `max_tokens` 250 [F for the settings being available: brief; token counts E]. The call starts at t_submit + 60 ms in parallel with LP and is cancelled if LP succeeds.

| Stage | Assumed | Measured (medians) |
|---|---|---|
| Start | 0.06 s | 0.06 s |
| Haiku complete | 0.06 + 1.4…3.0 = 1.46–3.06 s | TTFT 1.0–1.8 s + 120 tokens (0.41–0.50 s): complete at 1.47–2.36 s. At the 250-token maximum the generation term is 0.86–1.04 s. |
| Validator 20 ms, then denotation 60 ms | + 0.08 s | + 0.08 s |
| DEC, N↓, render | + 0.13 s | + 0.13 s |
| **Proposal rendered, without the Jev check** | **1.67–3.27 s** | **1.68–2.57 s** |
| With the Jev paraphrase check, S10 proposal-only (launch). The check runs in parallel with the denotation and replaces 60 ms by the Jev time. Its deadline is min(its start + 0.4 s, t_submit + 3.28 s). | Jev 0.15 s, always in time: **1.76–3.36 s** | German host: Jev misses 0.4 s and is skipped, 1.47…2.36 + 0.02 + 0.40 + 0.13 = **2.02–2.91 s**. Best measured Jev (p50 0.28 s): in time at the median, 1.90–2.79 s. |
| With the Jev check, once S10 is certified for EXEC. The deadline is t_submit + 3.28 s; a missing answer is a veto and gives a PROPOSE. | Jev 0.15 s: **1.76–3.36 s** | German host, Jev 0.65–0.72 s: 1.47…2.36 + 0.02 + 0.65…0.72 + 0.13 = **2.27–3.23 s** |

Under the assumed regime the worst case is 3.36 s against 3.5 s. Under the measured medians the proposal arrives at about 1.7–2.6 s without the Jev check and at about 2.0–2.9 s at launch, when the check is tried and skipped. After S10 is certified, the result arrives at about 2.3–3.2 s from a German host.

The Jev paraphrase check starts when the plan has passed the validator. It has two cases.

- **S10 proposal-only (launch).** The check is optional. Its deadline is min(its start + 0.4 s, t_submit + 3.28 s), so the proposal is never delayed by more than 0.4 s. If the answer is missing at the deadline, the PROPOSE is emitted without it and carries a neutral wording. The check may be skipped because a proposal is a question to the user and needs no certificate. With the breaker open, the proposal is not delayed at all.
- **S10 certified for EXEC.** The deadline is t_submit + 3.28 s. The answer is then a Route J veto, and a missing answer counts as a veto: the response stays a PROPOSE.

### 7.4 Deadlines

- Haiku output complete by **t_submit + 3.28 s**. Then validator and denotation (80 ms), DEC (5 ms), emit by 3.365 s, rendered by **3.49 s**. These values are canonical for C7; other sections refer to them.
- The Jev paraphrase answer is never admissible after t_submit + 3.28 s. While S10 is proposal-only, its deadline is the earlier of that and 0.4 s after the check starts (§7.3). A plan that completes too late for the check to return in time is proposed without it.
- No valid plan by 3.28 s: FALLBACK with the understood parts, emitted at once. A plan that arrives later is discarded.
- A plan that fails the validator: FALLBACK. There is no second attempt; a second Haiku call does not fit the budget.

### 7.5 Pre-submit start

On a typing pause of at least 300 ms with no covering reading and a stable text, the Haiku call is sent with the current text. It is used only if the text is identical at submit. The gain is the lead L of that launch (estimate 0.3–1.5 s typed; about the ASR finalisation time for voice) [E]. The cost is extra Haiku calls for texts that the user then changes; these are shed first under load.

### 7.6 Hedging

Two identical Haiku calls are sent on two warm connections, and the first valid plan wins. If the latencies of the two calls are independent, the pair is within a time t with probability 1 − (1 − q)², where q is the probability for one call. Setting this to 0.95 gives q = 1 − √0.05 = 0.776. So **the p95 of the pair equals the p77.6 of a single call**. If the latencies are positively correlated (a common slow period at the provider), the gain is smaller; in the fully correlated case it is zero. The correlation is unmeasured.

Because Haiku sampling cannot be fixed [F: brief], the two calls may return different plans. The rule is "first valid plan wins"; the system never chooses between two plans by content. Both are logged for audit.

### 7.7 What is not proven

**C7 at p95 is not proven under the measured regime.** The proof would need P(Haiku complete within 3.22 s of its start) ≥ 0.95 for a single call, or the single-call p77.6 ≤ 3.22 s with hedging and independence. No p95, and no distribution at all beyond a gateway median, is published for Haiku 5.5 [F: small_llm_fallback_latency §1, §10]. What the design does instead: the deadline converts the tail into FALLBACK, never into a guess, and §13 names the measurement. The acknowledgement at 0.25 s and the LP proposal at 0.34 s do not depend on Haiku.

---

## 8. C8 and C9

**C8 meta** ("rückgängig", "warum?", "zurück"). Meta commands are a closed set, recognised by GR. They act on the session history and the audit trace, which are local data. Route L only: **230 ms** as a p99 sum, both regimes. "Warum?" renders the stored decision trace of the previous response through RL; no model is called. Undo has two cases. Undo of a view change (an EXEC in S1–S3) is immediate: it restores the previous view state from the session history, as C8, at 230 ms. Undo of a write is always a PREVIEW of the inverse diff (INV2; 07-dialogue). The confirmation is the user's, and the latency is that of C4: 270 ms on Route L.

**C9 out of scope** ("wie wird das Wetter?"). A REFUSE needs a positive match in the out-of-scope category list and the LV OOS score. Both are local: **205 ms**. Without a category match the response is a neutral FALLBACK at the same time. Jev and Haiku are never called for a refusal. Pasted or dictated text that contains instructions is data and cannot start a model call by itself.

Clarifications of any class (CLARIFY, PROPOSE, JOIN) are built by code from the reading set and are emitted by t_submit + 345 ms at the latest, so they render by 470 ms.

---

## 9. Voice

For voice requests every budget in this section counts **from the arrival of the final transcript** at the server. This replaces t_submit; the uplink term is then zero for the transcript itself, and the other terms are unchanged.

The time between the end of speech and the final transcript (ASR end-pointing and finalisation) is **outside the budgets and unmeasured** for German streaming ASR [F: 00 CH20; research note german_slu_asr]. The estimate is 300–600 ms [E]. The user experiences it as part of the response time. The blueprint does not claim 0.5 s from end of speech.

What the design does with that time:

- LA, GR, CE and LV run on every stable partial. Chips appear while the user speaks.
- Speculative work starts on a plausibly final partial. The finalisation time is then the speculation lead L. With L = 300–600 ms the Jev window is 580–880 ms, which covers the German-host p50 from about L = 370 ms (§3.3).
- If the final transcript differs from the partial in any token, the cache key differs and the speculative results are not used.
- The ASR biasing check of 06-grounding §9.6 (a second, unbiased decoding pass or a vendor flag) has no measured latency [E]. It is not in any budget here (§13, measurement 16).

Voice strata (S8, S9) have their own certificates and stay in M0 or M1 longer (10-decision-and-certification); that affects how often the user is asked, not the latency of the response.

---

## 10. Tails and limits

### 10.1 SDK defaults are replaced

The Jev SDK defaults are a 10 s timeout per attempt, 2 retries and a backoff of 0.5–5 s, and it honours `retry-after` up to 60 s [F: jev_quantitative_limits §2, SDK retry.ts]. One retry alone breaks every interactive budget. JV therefore sets: **retries 0; timeout equal to the remaining time to the absolute deadline; no backoff**. HTTP 429 and 529 are treated as a missing answer, which is a veto. The same rule holds for the Anthropic client: retries 0 and an absolute deadline.

### 10.2 Warm HTTP/2 pools

Each application instance keeps a fixed pool of HTTP/2 connections to Jev and to Anthropic, with keep-alive pings every 20 s. A request never dials on the critical path. If no warm connection is free, Jev counts as late for that request. Reason: cold connections took **1.5–1.7 s** in the one measurement that exists (through a gateway; no direct cold-start figure is published) [F: jev_quantitative_limits §1]. The client's socket to our server is opened at login. Detector: the pool reports connection age and dial count; any dial inside a request is an alarm.

### 10.3 Hedging policy and circuit breaker

**Jev hedge.** One hedge per request at most, on a second warm connection. It is sent when the elapsed time exceeds the rolling p90 of Jev latency and the remaining window exceeds the rolling p25. Hedges are capped at 5% of calls. The first answer to arrive is used and cached; the system never chooses between two answers. The second answer is logged, which gives a free estimate of run-to-run variance. The hedge helps only where a tail exists (§3.3).

**Haiku hedge.** As §7.6: two calls from the start for C7. For Bind-H a second call is sent only if no first token has arrived 1.2 s after the start.

**Circuit breaker for Jev.** Five misses or errors in the last 20 calls open the breaker for 30 s. HTTP 429 opens it at once. While it is open, no request waits for Jev at all: DEC runs as soon as the local signals are complete, so responses get faster, and Route J is off. After 30 s, speculative calls probe the service; the breaker closes after 5 consecutive answers inside the deadline. The Haiku breaker has the same form, with the counts taken over C7 calls.

### 10.4 Caching keys

| Cache | Key | Lifetime | Purpose |
|---|---|---|---|
| Understanding (LA, GR, CE, LV, LP results) | `hash(norm(u), s.version, K.version, lexicon.version)` | session | speculation; repeated requests |
| Denotations | the key above plus snapshot τ | until τ advances past a relevant record version | pre-executed reads |
| Jev answers | hash of the request body (pinned model version, state, questions) | 10 minutes | speculation hits; removes run-to-run variance for identical requests (50 identical requests gave 15 distinct answer sets [F: jev_quantitative_limits §3]) |
| Engine answer graphs | (engine, arguments, relevant record versions) | until a version changes | speculative runs; disruption pre-answers |
| Haiku plans | hash of the normalised utterance, mention lattice and catalogue version | session | pre-submit start |

A cache entry never widens what is accepted: DEC sees the same signals whether they are fresh or cached. A denotation entry is used only if its snapshot is still valid; otherwise the read is repeated.

### 10.5 Prompt-cache warmth

The Haiku prompt prefix (instructions, DSL description, catalogue) is kept above the minimum cacheable size of **512 tokens** for Haiku 5.5 [F: small_llm_fallback_latency §3]. The cache lifetime is 5 minutes, refreshed on each use. A keep-warm request per tenant prefix is sent every 4 minutes during working hours. Tenant-specific and request-specific content comes after the last cache breakpoint, so the shared prefix is never invalidated by a request. The TTFT gain is unmeasured for prefixes of 2–8k tokens and is probably a fraction of a second [E]. No budget in this section depends on it.

### 10.6 Structured-output schema warmth

The first use of a JSON schema adds compile latency; the compiled grammar is cached for 24 hours from its last use, and a change of the schema structure invalidates it [F: small_llm_fallback_latency §2]. The size of the compile delay is not published. Each schema is therefore compiled at deploy time by a warm-up request and touched again every 12 hours. The schema structure contains no per-request and no per-tenant values. A schema change is a deployment with its own warm-up step. Detector: a TTFT outlier on the first call after a deploy.

---

## 11. Load

### 11.1 Jev calls per dispatcher and rate-limit headroom

The account limits are 1,200 requests per minute and 250,000 tokens per second, and the vendor says they change dynamically [F: jev_quantitative_limits §2].

| Quantity | Value | Label |
|---|---|---|
| Requests per dispatcher per day | 200 | [F: 00 §1.6] |
| Working minutes per day | 480 | [E] |
| Requests per dispatcher per minute | 200 ÷ 480 = 0.417 | |
| Share of requests that call Jev (Route L fails, Route J possible; includes Bind-J and C6/C7 checks) | 20% | [E] |
| Speculative calls per such request | 1.5 | [E] |
| Hedge overhead | × 1.05 | cap of §10.3 |
| Jev calls per dispatcher per minute | 0.417 × 0.20 × 1.5 × 1.05 = **0.131** | |
| Dispatchers per account, average load | 1,200 ÷ 0.131 ≈ **9,100** | |
| Dispatchers per account at a peak factor of 4 [E] | ≈ **2,300** | |
| Tokens per call | 260 fixed + 12 questions × 8 + 40 options × 8 + 300 state = 976 ≈ 1,000 | [E from F: token formula] |
| Token rate at the request limit | 20 calls/s × 1,000 = 20,000 tokens/s = 8% of 250,000 | |

The request limit binds, not the token limit. Above about 2,300 concurrent dispatchers the deployment needs an enterprise limit or one account per large tenant. Offline audit and labelling calls use a separate account, so that they cannot consume the interactive limit.

### 11.2 Haiku calls

C7 share 5% of requests [E] gives 10 requests per dispatcher per day. With the hedge (× 2) and pre-submit starts (× 1.5 [E]) that is 30 calls per day. For 10,000 dispatchers: 300,000 calls per day, which is 10.4 calls per second on average over 8 hours and about 42 per second at a peak factor of 4. The Anthropic rate limits of the account tier are a contract matter and are not in the evidence; they must be confirmed (§13).

### 11.3 Per-keystroke CPU for LA and LV

LA, GR, CE and LV run on every debounced prefix. Estimates [E]: a request takes about 5 s to type; a typing dispatcher triggers about 3 analyses per second after the 120 ms debounce.

- Share of time spent typing: 200 × 5 s ÷ 28,800 s = 3.5%. For 10,000 dispatchers that is about 350 concurrent typists on average and about 1,400 at a peak factor of 4.
- Analyses at peak: 1,400 × 3 = 4,200 per second.
- LA/GR/CE CPU: 4,200 × 4 ms (p50) = 17 cores; at the 15 ms p99 figure for every call, 63 cores.
- LV: 4,200 inferences per second on GPU with dynamic batching (2 ms batching window). The throughput per GPU must be measured; the plan is two GPUs per region plus the CPU int8 fallback [E].
- LP does not run per keystroke. It runs only on a plausibly final prefix without a covering reading.

### 11.4 Shedding order

A token bucket per account and per GPU pool sheds work in this order. Each step affects latency or the clarification rate, never correctness.

1. Speculative calls and runs: Jev bundles, Haiku pre-submit starts, engine runs for the second hypothesis, pre-executed denotations.
2. Hedges.
3. Canary and shadow calls.
4. Per-keystroke LV (chips then update on pauses of 300 ms instead of 120 ms).
5. Route J for reads: DEC stops waiting for Jev, as with an open breaker.
6. Never shed: the submitted request's LA, LV, DL, DEC and WR stages.

---

## 12. Degradation table

"Slow" means beyond the deadline of §2.2 for that stage. In every row the rule is INV8: a missing signal takes its worst value. No row leads to a guess.

| Service state | C1, C2, C8 | C3 | C4, C5 | C6 | C7 | C9 |
|---|---|---|---|---|---|---|
| **JV slow** | Route L unchanged. Route-J-only requests: pending restatement by 0.47 s, then the result or a PROPOSE by 1.0 s (§3.4). | Bind-R at first paint; Bind-J patched late or left `pending`; Bind-H pairs go to the tray at 3.3 s. | Route L previews unchanged; otherwise pending restatement by 0.47 s, then the preview or a PROPOSE by 1.0 s. | Route L unchanged; otherwise PROPOSE of the interpretation by 0.95 s. | Proposal without the Jev check. | unchanged |
| **JV down or breaker open** | As above, but no waiting: responses by about 250 ms. Strata in M2 behave as M1. | Bind-J fields `pending`; Bind-H disabled, prose stays in the tray. | as above, no waiting | as above, by about 0.37 s | as above | unchanged |
| **Haiku slow** | unaffected | Bind-H pairs to the tray at the deadline | unaffected | unaffected; "andere Formulierung" not offered | LP proposal if LP succeeded; otherwise FALLBACK at 3.37 s | unaffected |
| **Haiku down** | unaffected | Bind-H disabled | unaffected | unaffected | LP proposal at 0.34 s, otherwise FALLBACK at once | unaffected |
| **LV slow or down** | Route L is undefined: every stratum drops to M0. Restate and confirm, by about 250 ms. | Form opens; every prefilled field needs confirmation. | Preview shown as a restatement; confirmation was needed anyway. | Interpretation is restated before the answer is shown. | Acknowledgement by code; proposals lack the pair check and are worded as questions. | Neutral FALLBACK instead of REFUSE |
| **LP slow or down** | unaffected | unaffected | unaffected | unaffected | Haiku path only | unaffected |
| **GPU pool lost** (LV and LP on CPU int8) | LV 60 ms, inside its parallel stage: C1 stays 250 ms. | unaffected | unaffected | unaffected | LP at 150–250 ms; ignored beyond 250 ms | unaffected |
| **DL read replica slow or down** | No denotations, so nothing executes. CLARIFY or FALLBACK with the reading as text; navigation by exact identifier falls back to the primary with a 100 ms deadline. | Form shell opens; duplicate probe missing, so the form is marked "Dublettenprüfung ausstehend". | No preview without a version read: FALLBACK "Daten nicht erreichbar". | No answer; a status line names the missing source. | FALLBACK | unaffected |
| **EN slow** (beyond 120 ms p95) | — | — | — | The answer waits up to the 3.5 s limit behind a status line; then a partial answer with UNKNOWN verdicts, never a guessed ranking. | as C6 if the plan calls an engine | — |
| **WR or rule engine down** | reads unaffected | Form opens read-only. | No previews and no commits: FALLBACK. Nothing is queued silently. | Answers shown; offered actions disabled. | reads only | unaffected |
| **WF runtime down** | unaffected | unaffected | C5: FALLBACK; no instance is created. | unaffected | unaffected | unaffected |
| **Client network slow** | Speculation removes server stages from the path; beyond about 150 ms one way the 0.5 s target is missed and this is reported per tenant. | same | same | same | same | same |
| **Application overload** | Shedding order of §11.4. | | | | | |

Failure-injection tests exercise every row before launch and after each release. The pass criterion is that of 00 CH19: no wrong output, and a rendered response inside the class deadline.

---

## 13. What must be measured

Every [E] in this section is replaced by one of these measurements. Each row names the decision that the number drives.

| # | Measurement | Decision it drives |
|---|---|---|
| 1 | Jev p50, p95 and p99 from the production region, warm connections, at bundle sizes of 8–40 options and state sizes of 300–8,000 tokens, under realistic concurrency | The Jev deadlines (340 ms, 700 ms for C6, 870 ms for D_J); the tail beyond the p95, which the arrival figure of §3.4 depends on; the hedge trigger; whether Route J can be a 0.5 s path at all; whether lever 2 or 3 of §3.5 is built first |
| 2 | Speculation lead L: its full distribution for typing, for form drafts and for voice | The share of Route J results inside 0.5 s (§3.3); the value of pre-submit Haiku starts |
| 3 | Share of requests that need Route J, per stratum, on pilot traffic | The size of the miss in §3.4; the order of graduation to Route L |
| 4 | Haiku 5.5 TTFT and total time at p50, p95 and p99 from Germany: thinking disabled, effort low, structured output, 120 and 250 output tokens, with and without prompt cache | The C7 deadline and its FALLBACK rate; whether the C7 p95 claim can be made; the Bind-H tray rate |
| 5 | Correlation of latency between two simultaneous Haiku calls, and between two Jev calls | Whether hedging gives the p77.6 gain; whether to hedge from the start or after a delay |
| 6 | Schema compile latency on first use; TTFT with a cold and a warm prompt cache | The warm-up schedule of §10.5 and §10.6 |
| 7 | LA/GR/CE latency on the target CPU at 100k names per tenant, including worst-case lattices and 20 kB pastes | Confirms 01 A5 and 00 CH4; the paste analysis figure of §4.3 |
| 8 | LV latency for 8 pairs at sequence length 64, and LP latency, on GPU and on CPU int8, with batching under peak load | Whether LV stays inside the 60 ms parallel stage; GPU count; the LP deadline |
| 9 | DL latency for 8 parallel denotation queries, p50, p99, at tenant scale | The DEN signal's availability; whether JOIN responses fit; the 60 ms requirement |
| 10 | WR dry-run latency for single and bulk writes; WF start latency | The C4 and C5 sums; the bulk size limit of 100 |
| 11 | Engine latency p50, p95, p99 at tenant size and at five times that size; hit rate of the disruption watcher | Whether speculative engine runs are needed for the 1.0 s target; the C6 Jev deadline |
| 12 | Client network round trip and render time per tenant, from first-paint telemetry | Confirms the N and render terms; identifies tenants that miss 0.5 s for network reasons |
| 13 | ASR end-of-speech to final transcript for German streaming | The latency that voice users experience; whether a voice target can be stated at all |
| 14 | End-to-end p50, p95 and p99 per class and per route from the M0 pilot | Replaces the sums of p99s of §3 with measured values |
| 15 | Anthropic and Jev rate limits of the contracted tier; Jev cold-connect time on the direct endpoint | Accounts per tenant; the pool size; the shedding thresholds |
| 16 | Added latency of the ASR biasing check: a second, unbiased decoding pass, or a vendor flag that marks biased tokens (06-grounding §9.6) [E: unmeasured; no figure exists] | Whether the check fits before the final transcript; if not, whether biased mentions simply stay weak, with no second pass |

---

## Open issues for integration

1. **Resolved (ID-1).** Late result against the restatement: the restatement shown by 0.47 s is a pending state. The result replaces it automatically when the Jev veto passes in time for D_J = t_submit + 1.0 s; a veto or the deadline gives a PROPOSE. `late_commit` is replaced by `hold_restatement`, which restores tap-to-apply (§3.4). One point for the other sections: D_J is defined here as the *render* time of the result, so the Jev answer is admissible until t_submit + 870 ms. The 0.81 s window and z ≈ 3.55 follow from that definition.
2. **00 §1.7 and CH19 name `09-latency-proof.md`**; this file is 11-latency.md. 00 also states the regime rule as "p99 under assumptions, p95 under measured distributions". No Jev p99 and no Haiku p95 exist, so the measured-regime statements here are p95 for Jev-dependent paths and median for Haiku-dependent paths.
3. **Deadline values differ from the earlier analysis.** 04-alternatives §7.2 and §8.1 use a clarification deadline of 0.45 s and always-on duplicate Jev calls; this section uses emit by 345 ms and a conditional hedge capped at 5%. The load figure of §11.1 (0.131 calls per dispatcher-minute) replaces the "about 1.2 calls per request" of 04 §7.2.
4. **Resolved.** Bind-H band: about 1.6–2.5 s at the measured medians and 1.6–3.2 s assumed; 02-architecture and 08-forms-writes-workflows now use these values.
5. **Stage figures in 01 and 04 §8.1** differ from the stage table in §1 here, which should be the single source.
6. **Resolved.** The C6 Jev deadline of 700 ms set here is canonical. 10-decision-and-certification §3.3 refers to it.
7. **Haiku start for C7 in parallel with LP** costs Haiku calls that LP makes unnecessary. If 05-understanding specifies a strictly serial order (LP, then Haiku), the C7 figures of §7.3 grow by about 0.1 s and remain inside 3.5 s under the assumed regime (3.37 s without the Jev check, 3.46 s with it).
8. **Resolved (ID-8).** C7 deadlines of §7.4 are canonical: Haiku plan by t_submit + 3.28 s, rendered by 3.49 s; the Jev paraphrase check is optional with deadline min(start + 0.4 s, 3.28 s) while S10 is proposal-only, and has deadline 3.28 s with missing = veto once S10 is certified (§7.3). The Haiku plan is typically ≤ 120 tokens with `max_tokens` 250; 09-open-questions is aligned to that.
9. **ASR biasing check (06-grounding §9.6).** The unbiased-pass check needs a second decoding pass or a vendor flag. Its latency is unmeasured [E] and is outside every budget of §9 until measurement 16 of §13 exists. Open.
10. **Resolved.** Undo of a write is always a PREVIEW of the inverse diff; undo of a view change is immediate (§8).
