# Disruption management and driver replacement in road-freight dispatch

Status: December 2026. Partial run (about 14 tool calls). Several requested primary sources were not reachable (EUR-Lex blocked by the session network allowlist; Timefold docs root returned 404; no full-text access to the academic papers). Items labelled **[carried over]** come from the existing note `05-dispatch-domain.md` and were verified in that earlier run, not in this one. Items labelled **[inference]** are my reasoning, not sourced. Everything else is a fact with its source.

---

## 1. Academic formulations: vehicle rescheduling and disruption management

### Takeaway
The vehicle rescheduling problem (VRSP) is the closest academic match to "driver X is sick". The literature treats recovery as a real-time revision of a plan, minimising cost and deviation from the original plan. Recovery is hard because of the knock-on effects of one change, not because of the size of the single insertion. None of the sources found gives solve times for a per-request recovery at fleet scale of ~640 drivers.

### Cited Findings
- Li, Mirchandani & Borenstein, "The vehicle rescheduling problem: Model and algorithms", *Networks* 50(3), 2007, pp. 211–229, DOI 10.1002/net.20199 — [DBLP record](https://dblp.uni-trier.de/rec/journals/networks/LiMB07.html). The problem is servicing customers on a trip after a schedule change such as a breakdown or major delay — [Wikipedia, VRSP](https://en.wikipedia.org/wiki/Vehicle_rescheduling_problem). Full text was not accessed, so the model details are unconfirmed.
- A dissertation on the same problem (Jingquan Li, advisor Mirchandani) combines operating cost, fixed vehicle cost, delay cost, schedule disruption cost and trip cancellation cost in one objective — [Wikipedia, VRSP](https://en.wikipedia.org/wiki/Vehicle_rescheduling_problem) (secondary; the dissertation itself was not read).
- Li, Mirchandani & Borenstein, "A Lagrangian heuristic for the real-time vehicle rescheduling problem", *Transportation Research Part E* 45(3), 2009, pp. 419–433 — [RePEc record](https://econpapers.repec.org/RePEc:eee:transe:v:45:y:2009:i:3:p:419-433). Solve times not read.
- Eglese & Zambirinis, "Disruption management in vehicle routing and scheduling for road freight transport: a review", *TOP* 26(1), 2018, pp. 1–17, DOI 10.1007/s11750-018-0469-4 — [Springer](https://link.springer.com/article/10.1007/s11750-018-0469-4). Findings from the abstract and summary: disruption management revises the operational plan in real time once a disruption occurs, and it must produce solutions quickly without advance knowledge of the disruption. Replanning should also account for deviation costs from the original plan. The review builds on dynamic VRP surveys such as Pillac et al. (2013), which covers more than 150 references. The authors classify the literature by disruption type, objective and solution approach. The review also reports gaps specific to road freight; the authors' 2019 PhD thesis follows up on them (per [search summary](https://eprints.lancs.ac.uk/id/eprint/90146)).
- Airline disruption management, Kohl, Larsen, Larsen, Ross & Tiourine, "Airline disruption management — Perspectives, experiences and outlook", *Journal of Air Transport Management* 13(3), 2007, pp. 149–162 — [IDEAS record](https://ideas.repec.org/a/eee/jaitra/v13y2007i3p149-162.html). It lists crew sickness among the causes that force schedule revisions, alongside weather and technical faults. It describes a first prototype of a multiple-resource decision support system in an airline operations control centre. **Note:** the requested citation "Kohl, Larsen, Desrosiers, *Transportation Science*, 2007" did not match any record found. Desrosiers is not an author of the JAIT paper. Do not cite the requested version.
- Clausen, Larsen & Larsen, "Disruption management in the airline industry — concepts, models and methods", 2010 — [DTU record](https://www2.imm.dtu.dk/pubdb/pubs/3763-full.html). The abstract states that a gap remains between the reality of operations control and the decision support in commercial recovery software. Venue not confirmed in this run. A 2021 review (Hassan, Santos & Vink, cited via search) says more than 50% of later papers appeared after this 2010 review.
- Lettovský, Johnson & Nemhauser, "Airline Crew Recovery", *Transportation Science* 34(4), 2000, pp. 337–348 — [INFORMS](https://pubsonline.informs.org/doi/references/10.1287/trsc.34.4.337.12316). Abstract not read.
- Schaefer, Johnson, Kleywegt & Nemhauser, crew scheduling under uncertainty, *Transportation Science* 39(3), 2005, pp. 340–348 — [RePEc record](https://econpapers.repec.org/RePEc:inm:ortrsc:v:39:y:2005:i:3:p:340-348). Per the search summary, it reports that schedules built with disruptions in mind outperform deterministic ones when disruptions occur.

### Inferences
- The VRSP and airline recovery literature frame recovery as a constrained revision of an existing plan with a deviation penalty. A single-tour reassignment is the smallest version of that problem. The hard part is the cascade: moving one tour changes the replacement driver's own plan and may leave another tour unassigned.
- [inference] A one-step swap or ejection chain (driver B takes T, and B's tour U goes to C) is the minimum needed beyond a pure insertion. The brief's plan does not mention this.

### Gaps
- Full texts of Li et al. 2007 and Eglese & Zambirinis 2018 were not read. Their computational results and solve times are unknown.
- No source found for solve times of published recovery models at comparable size (about 640 drivers, 120 tours).
- The airline recovery literature was not read at the algorithm level. Airline recovery problems are typically solved as set-partitioning or column-generation models, and the solve times were not checked.

---

## 2. Real-time engines: Timefold, VROOM, OR-Tools

### Takeaway
VROOM's published benchmarks support whole-plan re-optimisation in hundreds of milliseconds, not a single-tour answer. Timefold's real-time planning is a pinned-entity, problem-change model that runs continuously in a background thread; it is not designed as a per-request call. No latency figure for a single-tour reassignment at this problem size was found for any engine.

### Cited Findings
- Timefold real-time planning: `ProblemChange` plus pinned planning entities; `Solver.terminateEarly()`; daemon mode, where the solver thread waits and resumes when changes arrive; `BestSolutionChangedEvent` — [Timefold docs, Real-time planning](https://docs.timefold.ai/timefold-solver/latest/responding-to-change/real-time-planning). Usually a real-time setup skips a configured termination and calls `terminateEarly()` when a result is needed.
- Timefold continuous planning: the planning window is split into stages. The history stage is immutable and holds pinned entities. The draft stage can still change. Each run publishes a fixed number of periods — [Timefold docs, Continuous planning](https://docs.timefold.ai/timefold-solver/latest/responding-to-change/continuous-planning). The docs also cover a non-disruptive replanning page, which limits how far a re-plan may move existing assignments. That page was not read.
- Timefold recommendation service (local clone, read in the earlier run, [carried over]): `VehicleRoutePlanRecommendationService` takes one unassigned visit, evaluates every vehicle position with `solutionManager.recommendAssignment`, returns the top 5 by score, and attaches a per-constraint score analysis. Local clone files confirmed present: `use-cases/vehicle-routing/.../rest/VehicleRoutePlanRecommendationResource.java` and `.../service/VehicleRoutePlanRecommendationService.java` (the `timefold-quickstarts` repo, GitHub `TimefoldAI/timefold-quickstarts`). Timefold's quickstart driving times come from its own map service, not local code.
- VROOM benchmarks (wiki, v1.12.0, `-x 5` unless noted, Intel Xeon E5-1620, 4c/8t) — [VROOM wiki, Benchmarks](https://github.com/VROOM-Project/vroom/wiki/Benchmarks) **[carried over, verified in the earlier run]**:
  - VRPTW (Solomon), about 100 jobs: median 382 ms, longest 716 ms, median gap 1.12% to best known.
  - PDPTW (Li & Lim), about 100 jobs: median 138 ms, longest 275 ms.
  - MDVRP (Cordeau), 48–360 jobs: median 451 ms, longest 4092 ms.
  - CVRP, 15–1000 jobs (avg about 240), `-x 0`: median 39 ms, longest 2.3 s, median gap 2.40%, worst gap 13.71%.
  - CVRP, same instances, `-x 5`: median 505 ms, longest 110.1 s, median gap 0.68%.
- OR-Tools CP-SAT: third-party arXiv results report that CP-SAT could not prove optimality within a reasonable time for about 51 cities (arXiv 2010.12001) and about 8–9 s on 1000-customer instances in a 2025 study with an unclear solver variant (arXiv 2510.22329) **[carried over, not re-checked in this run]**. The OR-Tools routing guide says large instances return good but not optimal solutions, with no figures — [Google OR-Tools, Routing](https://developers.google.com/optimization/routing) **[carried over]**.

### Inferences
- [inference] The VROOM numbers are for a whole-tour-set solve on a modest machine. They do not say what a one-tour insertion costs; a single insertion scan is far cheaper than a full CVRP solve, so the deterministic plan is plausibly within budget. This comparison is not measured here.
- [inference] Greedy cheapest-insertion is usually adequate when the question is one tour against a loosely constrained pool, and fails when the pool is tight (few qualified drivers, tight time windows, one-day horizon). In that case a short local search or a swap chain is needed. No source here quantifies the failure rate.

### Gaps
- No latency figure found for Timefold or OR-Tools on a single-visit recommendation. The `recommendAssignment` latency is not documented in the pages read.
- Timefold docs root returned HTTP 404 when fetched directly. The page URLs above came from search and were not fetched in full.
- Conditions under which greedy insertion is near-optimal are not sourced.

---

## 3. Driving-time compliance: EU 561/2006, tachograph data and open-source checkers

### Takeaway
The regulation text itself was not reachable (EUR-Lex blocked). The rule values in the earlier run come from German secondary summaries. The tachograph download-interval figure found here comes from the predecessor regulation, not the current one. There is no maintained open-source checker for the full regime, and no open-source tachograph data parser was found.

### Cited Findings
- Predecessor download intervals (Commission Regulation (EU) 2010/581): maximum download period 90 days for vehicle unit data and 28 days for driver card data — [legislation.gov.uk, Reg. 2010/581](https://legislation.gov.uk/eur/2010/581/data.pdf) (search excerpt). This is the predecessor; the current figure was **not** confirmed.
- Commission Implementing Regulation (EU) 2016/799 (Annex IC) defines the driver-card data set, including date and time of last card download — [legislation.gov.uk, Reg. 2016/799](https://www.legislation.gov.uk/eur/2016/799/annex/1/division/4?view=extent) (search excerpt). No download interval was found in the excerpts read. The interval may sit in Regulation (EU) 165/2014 rather than 2016/799; not checked.
- Open-source 561/2006 implementations found: `Axxiss/driving-time` on GitHub implements the core limits (9 h daily, 10 h twice a week, 56 h weekly, 11 h daily rest). Its README says it is not tested with large data and uses linear searches — [GitHub, Axxiss/driving-time](https://www.github.com/Axxiss/driving-time). `drivtime` on PyPI is a Python summary of the rules; its repository's last push was December 2021 and it has no stars — [PyPI, drivtime](https://pypi.org/project/drivtime/). Neither is a maintained, complete checker. Commercial web calculators (for example nakordoni.eu) state that they are for guidance only.
- Rule values carried over from the earlier run (German summaries via search; the consolidated text was not read): daily driving max 9 h (10 h twice a week); weekly driving 56 h; two-week driving 90 h; break 45 min after 4.5 h driving, may be split 15 + 30; regular weekly rest 45 h within six 24-hour periods; reduced weekly rest at least 24 h, with compensation attached to a rest of at least 9 h and made up by the end of the third following week; daily rest 11 h or reduced to 9 h, with at most three reduced dailies between weekly rests **[carried over: IHK Chemnitz, KomNet]**.

### Inferences
- [inference] Freshness is the main correctness risk. Driver-card data is only as current as the last download. If a card was last read two days ago, the system does not know what the driver did since. The brief's plan (fail closed on unknown or stale data) is the right direction. The threshold for "stale" is a policy decision that has to be set explicitly and cannot be taken from a source.
- [inference] A scalar "remaining daily driving" counter (the brief's step 1) is not enough for split rests, the ferry/train exception, or the reduced-rest compensation rules. These depend on the order and placement of rests across the day and the week. A per-candidate timeline check (replaying the day's drive, break and rest events from the last known state) is more robust and still cheap: O(events) per candidate. Use the counters only as a cache or a prefilter.
- [inference] A reusable, tested rule engine is a gap in the open-source landscape as far as this run found. Build or buy it, with the rule test suite checked against the regulation.

### Gaps
- Consolidated EU 561/2006 text not read (EUR-Lex blocked). Edge cases not verified: split rest, ferry/train rule, reduced weekly rest compensation, multi-manning (two drivers in one vehicle), and the interaction with national rules.
- Current download interval for driver cards under 2016/799 and 165/2014 not confirmed.
- No open-source tachograph data parser (for example for `.DDD` files) found.
- No source found for typical download intervals in practice.

---

## 4. Commercial TMS: what re-planning support they offer and how they present it

### Takeaway
The products reviewed describe AI as a planning aid or assistant that proposes choices, with a human making the decision. None of the sources found documents a sick-driver replacement feature with explained candidates. The closest published pattern is Timefold's recommendation service, which is open source.

### Cited Findings
- Soloplan CarLo: an AI "Planungsradar" supports the choice of a suitable vehicle after tour planning, and can connect freight exchanges such as Timocom or trans.eu when no own vehicle fits — [Verkehrsrundschau, "Soloplan baut KI-Funktionalitäten aus"](https://www.verkehrsrundschau.de/nachrichten/transport-logistik/soloplan-baut-ki-funktionalitaeten-aus-3665014). CarLo 3.07 announces automated resource planning and integrated driver and vehicle planning — [Soloplan product announcements, via search](https://logistik-heute.de/news/iaa-transportation-2026-ki-hilft-ressourcen-im-tms-besser-zu-planen-282260.html) (headline only was read). A chat-based "CarLo Assistant" helps dispatchers with information searches and recurring steps — [search summary, Soloplan pages](https://soloplan.de/wp-content/uploads/2024/10/Soloplan-dertransporteur-Ausgabe-9-2024.pdf). The reason presentation for suggestions was not found.
- Transporeon (Trimble): natural-language carrier search (April 2026); AI-powered TMS and planning ("NEXT", September 2025) **[carried over]**. Trimble: a dispatcher interface refresh, an MCP/API layer for agents, and an Appian Fleet Assistant that generates multi-stop plans (FreightWaves, FleetOwner) **[carried over]**. Uber Freight: AI agents embedded in its TMS; "humans make final decisions" — stated in trade press, self-reported **[carried over]**.
- Shippeo ETA: vendor states a 90% accuracy commitment for road delay predictions up to 12 hours before delivery, and a 90% accuracy commitment for ocean ETAs — [Shippeo, Data AI/ML engine](https://www.shippeo.com/en/data/data-ai-ml-engine). Vendor says it uses over 200 data parameters and that 88% of integrations go through carriers' back-end systems and telematics. Vendor guidance: raw GPS needs filtering and smoothing; telematics malfunction and "shadowing" are error sources — [Shippeo, GPS compensation](https://www.shippeo.com/blog/how-transport-visibility-platforms-compensate-for-gps-inaccuracies). Platforms that receive positions in batches at low frequency struggle with ETA accuracy — [Shippeo, "What makes a great ETA"](https://www.shippeo.com/blog/what-makes-a-great-eta). A 32% accuracy improvement (48 h horizon) is a 2022 self-reported press claim — [press release, via search](https://www.sttinfo.fi/tiedote/69939245/shippeos-shipment-tracking-eta-accuracy-leaps-forward-with-a-giant-32-improvement?publisherId=58763726). No third-party audit found.

### Inferences
- [inference] Vendor framing is consistently "AI proposes, human decides, system records". That supports the brief's "LLM narrates, deterministic code decides" split. It does not show which mechanism the vendors use for eligibility.
- [inference] Shippeo's SLA-style accuracy and its batch-ping warning suggest that a position feed's ping frequency and latency should be a stored data-quality attribute, and that the reassignment feature should show it.

### Gaps
- Not reached or not found: TimoCom, Alpega, LIS, Wanko, project44, Cargoclix, Qargo, Alltrucks. The requested CarLo documentation on reassignment, suggestions or reasons was not found.
- No vendor documentation found on how dispatch suggestions are presented (ranking, reasons, excluded candidates).

---

## 5. Data-quality failure points that make suggestions wrong

### Takeaway
The sources found address position data (GPS quality, ping frequency) and vendor ETA accuracy. None of them quantifies the failure modes the dispatch domain cares about most (missing licence data, unrecorded absences, stale tachograph data). Those come from the domain and need to be treated as design risks.

### Cited Findings
- GPS needs cleaning before ETA use; telematics malfunction and shadowing cause errors; batch or low-frequency pings reduce accuracy — [Shippeo, GPS compensation](https://www.shippeo.com/blog/how-transport-visibility-platforms-compensate-for-gps-inaccuracies); [Shippeo, What makes a great ETA](https://www.shippeo.com/blog/what-makes-a-great-eta).
- Driver-card download interval determines how fresh driving data is — predecessor rule 28 days (see section 3, not confirmed for the current regime) — [legislation.gov.uk, Reg. 2010/581](https://legislation.gov.uk/eur/2010/581/data.pdf).

### Inferences (failure modes; no source found for their frequency)
- Licence class or ADR/Code 95 expiry missing in the master data. The design rule "unknown means ineligible" prevents a wrong suggestion, but it also hides eligible drivers, so the dispatcher needs to see the count of excluded candidates and why.
- Unrecorded absences: a driver who is ill and has not been entered as absent still looks available. The only detection is an external signal (a call, a fleet-app status). The system cannot catch this by rules alone.
- Stale position: the last-known location of a driver is used as the start point of the insertion. A position hours old produces an ETA that looks feasible and is not.
- Stale tachograph data: as in section 3, the driving-time buffer is an estimate until the card is read.
- Duplicate or conflicting plan state: a tour already moved in another system, or a vehicle booked twice.
- Time-zone and day-boundary errors around midnight, for rest periods and the Sunday ban (22:00 end of the Sunday driving ban is from the earlier run).

### Gaps
- No quantified data on how often these failures occur in mid-size carriers.

---

## 6. Evaluation of the planned approach (brief's plan: deterministic filter, insertion, soft score, no solver in the request path, VROOM for background, LLM narrates)

### Takeaway
The plan's architecture holds up against the sources found: the request is a single-tour question, a solver in the request path is not needed, and the LLM should only narrate. Three things are missing or weak: the cascade effect (one change moves other tours), the scalar driving-time counters (which cannot represent split rest, ferry rule or compensation rules), and the lack of any explanation of excluded candidates beyond the first failing rule.

### Evidence against or weakening the plan
1. Cascade: the disruption literature (Eglese & Zambirinis 2018; Li et al. 2007 as summarised) treats recovery as a plan revision with a deviation cost. Plain insertion ignores the knock-on effects on the replacement driver's own tours and on tours left without a driver. A one-level swap or ejection search is needed for cases where no driver can take the tour as a pure insertion.
2. Scalar counters: the brief's "remaining daily driving" counter cannot express the placement-dependent rules in EU 561/2006 (split rest, ferry/train rule, reduced rest compensation). A timeline-replay check per candidate is more correct and still cheap (section 3).
3. Solver fit: VROOM is well suited to a whole-day background re-optimisation (median 39–505 ms on published CVRP benchmarks, section 2). Timefold's real-time model fits the same background role (pinned entities, `terminateEarly`) and gives the recommendation pattern. Neither was shown to meet a per-request latency at this size; keep them out of the request path, as planned.
4. Explanation: Timefold's `recommendAssignment` returns top-5 with per-constraint analysis (section 2). The brief's "show the decisive rules with numbers, and the first failing rule for excluded drivers" matches this pattern. Adopt it, and add a count of excluded drivers per rule so that a systematic data problem (for example, all drivers' Code 95 missing) is visible.
5. Freshness policy: "fail closed on unknown" is supported. The threshold for stale tachograph and position data has to be set as a policy and shown to the dispatcher.

### Alternatives worth comparing
- A: insertion + one-step swap (ejection chain) within the 3–4 s budget, deterministic and explainable.
- B: insertion with a timeline-replay feasibility check per candidate (recommended for the rule layer).
- C: a background solver (VROOM or Timefold) that proposes a re-plan of the whole day; the request path shows the greedy answer now and the solver's proposal when ready.
- D: mixed integer or CP-SAT for the swap search on small candidate sets only; not recommended for the 3–4 s path (CP-SAT evidence in section 2).

### Inferences on latency
- [inference] A deterministic answer under 100 ms is plausible for one tour against about 50–200 candidates with precomputed state, as the brief estimates. The 3–4 s budget is dominated by the language model, so the structured result must go to the UI first and the prose after. The LLM must not decide eligibility.

### Gaps
- No measurement of any step in this run. The latency figures in the brief are estimates and remain unverified.
- No source for greedy insertion failure rates.

---

## Sources used (all accessed December 2026)
- Li, Mirchandani & Borenstein 2007 (DBLP): https://dblp.uni-trier.de/rec/journals/networks/LiMB07.html
- VRSP overview (Wikipedia): https://en.wikipedia.org/wiki/Vehicle_rescheduling_problem
- Li et al. 2009 (RePEc): https://econpapers.repec.org/RePEc:eee:transe:v:45:y:2009:i:3:p:419-433
- Eglese & Zambirinis 2018 (Springer): https://link.springer.com/article/10.1007/s11750-018-0469-4
- Kohl et al. 2007 (IDEAS): https://ideas.repec.org/a/eee/jaitra/v13y2007i3p149-162.html
- Clausen et al. 2010 (DTU): https://www2.imm.dtu.dk/pubdb/pubs/3763-full.html
- Lettovský et al. 2000 (INFORMS): https://pubsonline.informs.org/doi/references/10.1287/trsc.34.4.337.12316
- Schaefer et al. 2005 (RePEc): https://econpapers.repec.org/RePEc:inm:ortrsc:v:39:y:2005:i:3:p:340-348
- Timefold real-time planning (2025–2026 docs): https://docs.timefold.ai/timefold-solver/latest/responding-to-change/real-time-planning
- Timefold continuous planning: https://docs.timefold.ai/timefold-solver/latest/responding-to-change/continuous-planning
- VROOM benchmarks (wiki): https://github.com/VROOM-Project/vroom/wiki/Benchmarks
- OR-Tools routing guide: https://developers.google.com/optimization/routing
- Reg. 2010/581 (legislation.gov.uk): https://legislation.gov.uk/eur/2010/581/data.pdf
- Reg. 2016/799 (legislation.gov.uk): https://www.legislation.gov.uk/eur/2016/799/annex/1/division/4?view=extent
- Axxiss/driving-time (GitHub): https://www.github.com/Axxiss/driving-time
- drivtime (PyPI): https://pypi.org/project/drivtime/
- Soloplan (Verkehrsrundschau): https://www.verkehrsrundschau.de/nachrichten/transport-logistik/soloplan-baut-ki-funktionalitaeten-aus-3665014
- Soloplan IAA 2026 headline (Logistik heute): https://logistik-heute.de/news/iaa-transportation-2026-ki-hilft-ressourcen-im-tms-besser-zu-planen-282260.html
- Shippeo data AI/ML: https://www.shippeo.com/en/data/data-ai-ml-engine
- Shippeo GPS compensation: https://www.shippeo.com/blog/how-transport-visibility-platforms-compensate-for-gps-inaccuracies
- Shippeo "What makes a great ETA": https://www.shippeo.com/blog/what-makes-a-great-eta
- Shippeo 32% press release (2022): https://www.sttinfo.fi/tiedote/69939245/shippeos-shipment-tracking-eta-accuracy-leaps-forward-with-a-giant-32-improvement?publisherId=58763726
- Carried over from `05-dispatch-domain.md` (sources listed there): EU 561/2006 summaries (IHK Chemnitz, KomNet), ArbZG § 21a, § 30 StVO, BAG 5 AS 2/21, Transporeon/Trimble/Uber Freight press.

## Access problems
- eur-lex.europa.eu did not resolve from this session (allowlist). Consolidated EU 561/2006 and 2016/799 text must be read before any rule is coded. Add the host to the session network settings if you want this done in-session.
- docs.timefold.ai root returned HTTP 404 on a direct fetch; the real-time pages were reached only via search.
- Two of the academic citations in the brief (Kohl, Larsen, Desrosiers 2007 in Transportation Science; Clausen et al. 2010 with Desrosiers) did not match any record found. Verify the author lists before citing.
