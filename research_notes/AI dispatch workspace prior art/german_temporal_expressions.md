# German temporal expressions: taggers, rule sets, ambiguity, business-time semantics

Research date: 2026-12-13 (today is Sunday 2026-12-13; example dates below were computed with Python's `datetime`/`isocalendar()`).

Access limits in this session: `gh api` to HeidelTime/heideltime returned HTTP 403 (repo not enabled for the session), so HeidelTime's `resources/german` files were not read. Guessed raw.githubusercontent.com paths returned 404; that does not prove the files are absent. arxiv.org and www.gesetze-im-internet.de did not resolve. Local clones of facebook/duckling and wanasit/chrono were read with grep/sed only, never built or run. "Search" below means a WebSearch snippet that was not opened in full.

---

## KQ1. HeidelTime German resources (coverage and accuracy)

### Takeaway
HeidelTime's German rule files could not be inspected in this session, so their coverage list is unverified. The only accuracy numbers available are from narrative, pre-news corpora, and they are 80–94 F1 at best. Those numbers do not transfer to dispatcher chat, and no published HeidelTime figure on KRAUTS was found.

### Cited Findings
- HeidelTime's own evaluation page (v2.2, TreeTagger tokenisation, tables undated) reports on WikiWarsDE: extraction lenient P 98.7 / R 89.3 / F1 93.8; extraction strict P 92.6 / R 83.8 / F1 88.0; normalisation (value) 88.5; extraction+normalisation strict+VAL P 83.2 / R 75.3 / F1 79.1; lenient+VAL F1 83.0. Source: [HeidelTime wiki, Evaluation Results](https://github.com/HeidelTime/heideltime/wiki/Evaluation-Results) (fetched via a summarising model; figures reproduced from its table).
- Same page, AncientTimes German: extraction strict F1 78.68, relaxed F1 86.49, attribute value F1 81.08, attribute type F1 85.89. Source: same wiki page.
- Conflict: a search snippet attributes to Strötgen et al. (2014) F1 87.7 (WikiWarsDE) and 78.0 (AncientTimes). The wiki table gives 88.0 and 78.68 for strict extraction. These are not reconciled; the wiki table is the more specific source. Source: [HeidelTime wiki](https://github.com/HeidelTime/heideltime/wiki/Evaluation-Results) (search snippet).
- WikiWarsDE: 22 documents, 95,604 tokens, 2,240 temporal expressions, annotated with TIDES TIMEX2 guidelines; narrative (historical) text. Source: [Strötgen & Gertz, Springer 2013 (Language Resources and Evaluation, 10.1007/s10579-012-9179-y)](https://link.springer.com/content/pdf/10.1007%2Fs10579-012-9179-y.pdf) (search snippet only, not opened).
- KRAUTS (Strötgen, Minard, Lange, Speranza, Magnini; LREC 2018): 192 news documents, 1,140 temporal expressions, two subsets (DOLOMITEN daily, DIE ZEIT weekly); guidelines based on It-TimeML with a German annex; publicly available. Source: [KRAUTS, ACL Anthology L18-1085](https://aclanthology.org/L18-1085/). No HeidelTime result on KRAUTS was found in search (gap).
- HeidelTime-EXT: "I still have Time(s): Extending HeidelTime for German Texts", LREC 2022 (Lücking et al., per the search summary), arXiv 2204.08848. Source: [ACL Anthology 2022.lrec-1.505](https://aclanthology.org/2022.lrec-1.505) (search listing only; arXiv not reachable, so its German coverage and F1 numbers were not read).
- A paper summarised in search notes that HeidelTime uses "negative rules" to remove matches and avoid overgeneration. Source identity not confirmed (search summary only).

### Inferences
- Published German figures are on formal narrative text with TIMEX2 guidelines. Even the best configuration (88 F1 extraction, 79 F1 with normalisation) implies a substantial miss rate on the target domain. Under a "never wrong" requirement, HeidelTime cannot be the resolver; at most it is a candidate generator.
- Negative rules that suppress false positives are exactly the kind of rule that would also suppress "Mo", "Di", "So" (abbreviations that are also ordinary words). Any grammar must test these.

### Gaps
- Contents of `resources/german` (rule files, normalisation tables) not read.
- No German-specific error analysis on informal or chat text found.
- HeidelTime-EXT numbers not obtained (arXiv blocked).

---

## KQ2. Other tools: Duckling DE, chrono de, dateparser, SUTime, NER, LLM benchmarks

### Takeaway
Duckling (Haskell, MIT) and chrono (TypeScript, MIT) are the two open German rule grammars I could read. Neither has a KW/Kalenderwoche rule. Neither covers "zwischen den Jahren", "heute Nacht" crossing midnight, or "übermorgen früh" as far as grep shows. dateparser's German phrase list could not be confirmed. LLM date-resolution studies show errors concentrated on underspecified expressions and month/anchor confusion, which argues against letting a model pick or compute dates.

### Cited Findings: Duckling DE (local clone of facebook/duckling; `Duckling/Time/DE/Rules.hs` 1937 lines, `Duckling/Time/DE/Corpus.hs` 663 examples)
- Lexical rules present: `now` ("(genau)? ?jetzt|diesen moment|in diesem moment|gerade eben"); `today` ("heute|um diese zeit|zu dieser zeit ..."); `tomorrow` ("morgen"); `yesterday` ("gestern"); `after tomorrow` ("(ü)bermorgen"); `before yesterday` ("vorgestern"); `vorvorgestern`; `EOM` ("(das )?ende des monats?"); `EOY` ("(das )?(jahr(es)? ?ende|ende (des )?jahr(es)?)"); weekday regexes with abbreviations, e.g. Montag `montags?|mo\.?`, Dienstag `die?nstags?|di\.?`, Mittwoch `mittwochs?|mi\.?`, Donnerstag `donn?erstags?|do\.?`, Freitag `freitags?|fr\.?`, Samstag `samstags?|sonnabends?|sa\.?`, Sonntag `sonntags?|so\.?`. Source: [duckling Rules.hs (local clone of github.com/facebook/duckling, read only)](https://github.com/facebook/duckling/blob/main/Duckling/Time/DE/Rules.hs).
- Holiday regexes include Weihnachten, Silvester, Karfreitag, Ostermontag, Fronleichnam, Allerheiligen, Schweizer Bundesfeiertag, Tag der Deutschen Einheit, Nikolaus, Heiligabend, Muttertag, Vatertag and others. Same file.
- Structural rules: `this|next <day-of-week>` (`ruleThisnextDayofweek`), `next <cycle>` (`ruleNextCycle`), `between <time-of-day> and <time-of-day>` (`ruleBetweenTimeofdayAndTimeofdayInterval`, Closed interval), quarter rules, `<ordinal> quarter <year>`, relative modifiers `letzte(r|n|s)?|vergangene(r|n|s)?`, `vorletzten?`, `bis (zum)? ende (von)?|(noch)? vor`, `mitternacht|EOD|tagesende|ende (des)? tag(es)?`, `wochen ?ende?`, `nachts?`.
- Corpus inputs present (inputs only; I did not run the resolver or check expected values): "kommende woche", "nächste woche", "übernächste woche", "letzte woche im september 2014", "diese woche", "dieses wochenende", "mittwoch in 2 wochen", "mittwoch vor zwei wochen", "übermorgen", "vorgestern", "letzten monat", "nächstes quartal", "dritter dienstag nach weihnachten 2014", "um 4 in der früh", "3:18 früh", "morgen abend", "montag morgens", "15. februar morgens", "letzte 2 tage", "nächsten drei tage", "letzte zwei wochen", "in 7 tagen", "vor drei monaten", "bis zum ende des monats", "bis zum ende des tages", "bis 11 uhr", "13 bis 15 Juli", "14.10. bis 15.10.2018", "vom 14.10. bis zum 15.10.2018", "Donnerstag von 9:30 bis 11:00".
- Grep of Rules.hs and Corpus.hs found no entry for "KW", "Kalenderwoche", "ISO-Woche", "zwischen den Jahren", "seit", "heute nacht", "übermorgen früh", "Mo–Mi", "Werktag", "Arbeitstag". Source: same clone.

### Cited Findings: chrono de (local clone, package version 2.10.3, HEAD commit dated 2026-11-03; `src/locales/de/`)
- `DECasualDateParser.ts`: keywords `jetzt|heute|morgen|übermorgen|uebermorgen|gestern|vorgestern|letzte\s*nacht` with optional time suffix `(morgen|vormittag|mittags?|nachmittag|abend|nacht|mitternacht)`. Special case for "letzte Nacht". Source: [chrono de locale (github.com/wanasit/chrono)](https://github.com/wanasit/chrono/tree/master/src/locales/de).
- `DECasualTimeParser.ts`: regex `(diesen)?\s*(morgen|vormittag|mittags?|nachmittag|abend|nacht|mitternacht)` treats "morgen" as a time-of-day word as well as "tomorrow". Same source. This is an explicit collision in the rule set.
- `DETimeUnitRelativeFormatParser.ts`: modifiers `nächste|kommende|folgende|letzte|vergangene|vorige|vorher/vorangegangene` plus `vor|in`. `DEWeekdayParser.ts` handles `letzte` as a weekday modifier. Same source.
- No KW/Kalenderwoche, Wochenende, or holiday-name hits in `src/locales/de` (grep). Same source.
- `DEMergeDateRangeRefiner.ts` and `DEMergeDateTimeRefiner.ts` exist (range and date+time merging), not read in detail.

### Cited Findings: other tools
- dateparser (scrapinghub/dateparser) lists German among supported languages (per search summary). I could not confirm whether "nächste Woche" or "übermorgen früh" is in its German data file. Source: [dateparser on GitHub](https://github.com/scrapinghub/dateparser) (search only). Gap.
- Date::Manip (Perl) German language file has "next occurrence" modifiers "nächste/nächsten" and "previous occurrence" modifiers, but full-phrase support was not shown. Source: [Date::Manip::Lang::german](https://metacpan.org/pod/Date::Manip::Lang::german) (search snippet only).
- In-context LLM temporal normalisation (2024, arXiv 2404.07775): tests prompted LLMs (e.g. Zephyr-7B) on English domains; no German. Source: [arXiv 2404.07775](https://arxiv.org/abs/2404.07775) (search snippet).
- "Multilingual Normalization of Temporal Expressions with Masked Language Models" (arXiv 2205.10399): states that relative expressions need an anchor; example: anchor 1 May 2022, "yesterday" → 2022-04-30. Source: [arXiv 2205.10399](https://arxiv.org/pdf/2205.10399) (search snippet).
- Japanese temporal-expression reproduction (2026, arXiv 2609.09569): GPT-4o and 4o-mini strong normalisers when target spans are known; errors concentrate on ambiguous, underspecified expressions; day-only expressions often get the wrong month. Source: [arXiv 2609.09569](https://arxiv.org/pdf/2609.09569) (search snippet).
- "Date Fragments: A Hidden Bottleneck of Tokenization for Temporal Reasoning" (2025, arXiv 2505.16088): fragmentation correlates with accuracy drops of up to ~10 points on uncommon dates; DateAugBench has 6,500 examples across 21 date formats. Source: [arXiv 2505.16088](https://arxiv.org/abs/2505.16088) (search snippet).
- TimeBench (ACL 2024; arXiv 2311.17667, Chu et al., HIT): symbolic, commonsense and event temporal reasoning; 10 datasets, 16 subtasks; significant gap to humans; open models weaker. English only. Source: [ACL Anthology 2024.acl-long.66](https://aclanthology.org/2024.acl-long.66) (search snippet).
- Clinical text (PMC9638055): all systems degrade on relative temporal-expression normalisation, especially type disambiguation and anchor-time identification. Source: [PMC9638055](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9638055/) (search snippet, older study).
- SUTime (English, Stanford): not searched in this session (gap).
- spaCy / German NER date tagging: not searched (gap). Standard German NER models tag DATE spans but do not normalise to intervals; I did not verify this against a source.

### Inferences
- No off-the-shelf German tool covers the dispatch set. Duckling and chrono give a useful starting grammar for the common lexical items (heute, morgen, übermorgen, weekdays, holidays, "nächste/letzte/diese Woche"), but the dispatch-specific items (KW, "zwischen den Jahren", "heute Nacht", "übermorgen früh", "seit gestern", "Mo–Mi", "bis Freitag") must be written from scratch.
- chrono's dual use of "morgen" (tomorrow vs. morning) is a concrete ambiguity that the dispatch grammar must resolve explicitly, not by rule order.

### Gaps
- Duckling resolved values for corpus examples and its ranking logic were not read.
- dateparser German phrase list, SUTime German (none), spaCy/German NER date models not checked.
- No benchmark measures LLM resolution of German "KW", "heute Nacht", or "bis Freitag".

---

## KQ3. Ambiguity rules: documented conventions

### Takeaway
I found no documented German convention (guideline, user study or library rule) for any of the listed ambiguous readings. The dispatch system must define each one itself. Below are concrete calendar facts for today (Sunday 2026-12-13) so the readings can be tested.

### Cited Findings
- About 30% of time expressions in a German news corpus are vague time expressions; the DFKI study proposes an annotation scheme for them. Source: [DFKI, KONVENS 2021 (11980_2021.konvens-1.10)](https://www.dfki.de/fileadmin/user_upload/import/11980_2021.konvens-1.10.pdf) (search snippet).
- KRAUTS guidelines (It-TimeML based) define anchor and value but the search did not surface their rules for "nächsten Mittwoch", "bis Freitag", or "am 1.". Source: [KRAUTS](https://aclanthology.org/L18-1085/) (gap for the specific rules).
- Calendar facts (computed, Python `datetime`, Europe/Berlin not relevant for these dates):
  - 2026-12-13 Sun (ISO 2026-W50, weekday 7). 2026-12-14 Mon (W51). 2026-12-16 Wed (W51). 2026-12-23 Wed (W52). 2026-12-24 Thu (W52).
  - 2027-01-01 Fri belongs to ISO 2026-W53. ISO 2026 has 53 weeks, so **KW 53 exists in 2026** (Mon 2026-12-28 to Sun 2027-01-03).
  - ISO 2027-W01 = Mon 2027-01-04 to Sun 2027-01-10. ISO 2027-W02 = Mon 2027-01-11 to Sun 2027-01-17.
- DST (EU rule, not sourced in this session): 2026 DST starts Sun 2026-03-29 and ends Sun 2026-10-25 (both last Sunday of the month). Both are outside the current window; the rule is inference-only here.

### Inferences (readings the grammar must enumerate; defaults are proposals, not sourced)
- **"nächsten Mittwoch" said Sunday 2026-12-13**: reading A = Wed 2026-12-16 (first Wednesday after today); reading B = Wed 2026-12-23 (Wednesday of "next week" if the week is Mon-based and today's week is already partly past). Two readings, so clarify or pick a documented default.
- **"nächsten Mittwoch" said Monday 2026-12-14 vs Tuesday 2026-12-15**: Monday gives 16.12 (2 days) or 23.12; Tuesday gives 16.12 (1 day) or 23.12. The rule "next = the Wednesday of the next ISO week" gives 23.12 on both days; the rule "next = first Wednesday strictly after today" gives 16.12 on both days. Duckling's `this|next <day-of-week>` logic was not read to see which it uses (gap).
- **"nächste Woche Mittwoch" said Sunday**: ISO next week = Mon 2026-12-14..Sun 12-20; Wednesday = 2026-12-16 (one reading); the alternative is "Mittwoch in der nächsten Woche" meaning the same. Low ambiguity, but state the rule.
- **"diese Woche" said Sunday 2026-12-13**: ISO current week = Mon 2026-12-07..Sun 12-13 (already past) vs. "rest of the week" = today only. Define explicitly; "diese Woche" on a Sunday is a known edge case in business tools (inference).
- **"KW 2"**: in December, the next occurrence is ISO 2027-W02 = 2027-01-11..01-17. "KW 1" → 2027-W01 = 2027-01-04..01-10 (not Jan 1). "KW 53" exists only in 2026 (2026-12-28..2027-01-03). Use ISO 8601 week-based year, never calendar-week "Kalenderwoche starting 1 Jan".
- **"bis Freitag"**: inclusive end of Friday (23:59:59 Berlin) vs exclusive (Friday 00:00). Default for a dispatch deadline should be inclusive end-of-day, and the UI must show the resolved end timestamp (inference; no source).
- **"Wochenende"**: Sat+Sun of the upcoming weekend. On Friday, "Wochenende" can mean the coming one or the current one (Fri evening); on Sunday, it can mean today or next weekend. Two readings for Friday/Sunday (inference).
- **"heute Nacht"** said at 2026-12-13 22:00: reading A = tonight, 13.12. 22:00 to 14.12 06:00 (crosses midnight); reading B = the night of the current business day; reading C = 00:00–06:00 on 13.12 (already past at 22:00). Define the night window (e.g. 22:00–06:00 Berlin) and the crossing rule (inference).
- **"morgen früh" said after midnight (e.g. 2026-12-14 00:30)**: "morgen" = calendar tomorrow (15.12) vs. business day "today's morning" (14.12, 06:00). Define business-day boundary (e.g. shift day ends at 04:00) (inference).
- **"am 1."**: next future 1st of the month (inference). Threshold for "already past" must be explicit ("am 1." said on 2026-12-13 → 2027-01-01 or 2026-12-01 past?). No source.
- **"am 24."** on 2026-12-13: next future 24th = 2026-12-24 (Thu). Confirm with user if the month is not given and the day is within N days (inference).
- **Two-digit years** ("12.03.24"): no documented convention found. Define a pivot (inference).
- **"letzte Woche"**: previous ISO week (Mon–Sun) vs. last 7 days. Define; the UI must show which (inference).
- **"seit gestern"**: open interval from start of yesterday to now (inference; no source).
- **"zwischen den Jahren"**: no definition found in any source. Holiday-based: commonly the days between Christmas and New Year (2026-12-26..2027-01-01 or 12-27..12-31); must be a dispatch-defined interval with a business calendar (inference).
- **"Ende des Monats"**: last calendar day (2026-12-31) vs last Werktag (Thu 2026-12-31 is a working day; not a holiday). Define; Duckling EOM is calendar-day (inference from its regex only).

### Gaps
- No user study or guideline for the listed ambiguities in German was found.
- Duckling and chrono tie-break rules for "nächste" weekdays not read.

---

## KQ4. German business calendars and libraries

### Takeaway
Sonn- und Feiertagsfahrverbot (StVO §30) makes "Feiertag" a legal, state-dependent input for truck dispatch. The official text could not be fetched; the IHK summaries are secondary. The library `holidays` covers German states (Bundesländer) with public, Catholic and school categories. "Werktag" and "Arbeitstag" are not defined in anything I read.

### Cited Findings
- Sunday/holiday truck ban (search snippet from IHK pages): applies to Nutzfahrzeuge with permitted total weight over 7.5 t carrying goods, on the whole network, 0–22 h, on Sundays and public holidays; covers trailers; exemptions in §30 Abs. 3 (e.g. perishables, recovery/towing vehicles); individual exemptions under §46 StVO. Sources: [IHK Köln, Sonn- und Feiertagsfahrverbot](https://www.ihk.de/koeln/hauptnavigation/mobilitaet/sonn-und-feiertagsfahrverbot-5042482); [IHK Rheinhessen](https://www.ihk.de/rheinhessen/gruendung/gewerberechtliche-vorschriften/gueterkraftverkehr/sonn-und-feiertagsregelung-4034404) (search snippets, not opened in full).
- Holiday list (one IHK snippet): New Year, Good Friday, Easter Monday, 1 May, Ascension, Whit Monday, and 25/26 December; 1 November only in Baden-Württemberg, Bayern, Rheinland-Pfalz, Saarland. The snippet itself says to verify the list against the official text. Unverified; 3 October and 6 January were not checked (gap).
- Ferienreiseverordnung summer truck bans are separate from §30 (one snippet: July and August bans on selected motorway sections). Source: [IHK pages](https://www.ihk.de/meo/produktmarken/branchen/verkehr/strassenverkehrsrecht/lkw-fahrverbote-4998404) (search snippet).
- Official text: [gesetze-im-internet.de, StVO §30](https://www.gesetze-im-internet.de/stvo_2013/__30.html). Not reachable in this session; the holiday rules could not be checked against the primary source.
- `holidays` (vacanza/holidays, MIT licence): `pip install holidays`; Germany has 16 Bundesländer subdivisions (codes e.g. BY, NW) plus the city of Augsburg; categories PUBLIC (default), CATHOLIC, SCHOOL; holiday-name languages de (default), en_US, th, uk. README: "Some holidays may be only present in parts of a country." Source: [github.com/vacanza/holidays](https://github.com/vacanza/holidays) (fetched via a summarising model; the README's exact wording on subdivisions was quoted by the model, so verify before relying on it).
- Not checked: python-holidays coverage for specific dates; date-holidays (npm); other Bundesland-specific school holidays (Ferien) data.

### Inferences
- `holidays` gives the public-holiday input for the Berlin/Bundesland calendar, but the §30 StVO list is a legal subset and must be encoded as a separate, versioned rule table. Do not infer it from the general holiday calendar.
- Recommended dispatch calendar layers (inference): (a) federal/state public holidays from `holidays`, (b) a dispatch-maintained "Werktag" definition (Mon–Sat excluding public holidays, or Mon–Fri only), (c) a separate StVO §30 table with its own effective dates.

### Gaps
- No source found for "Werktag" vs "Arbeitstag" definitions in German law or business usage in this session.
- Official §30 text not read; exemption list and holiday list unverified.
- School holidays (Ferien) not researched.

---

## KQ5. Typical error rates of temporal taggers on informal text

### Takeaway
No published error rate for German temporal taggers on informal dispatcher-style text was found. Published rates are on formal or narrative text and are not directly comparable.

### Cited Findings
- HeidelTime WikiWarsDE (narrative): extraction F1 88.0 strict, 93.8 lenient; with normalisation 79.1 (strict+VAL). Source: [HeidelTime wiki](https://github.com/HeidelTime/heideltime/wiki/Evaluation-Results).
- ~30% vague time expressions in German news. Source: [DFKI KONVENS 2021](https://www.dfki.de/fileadmin/user_upload/import/11980_2021.konvens-1.10.pdf) (search snippet).
- Day-only expressions get the wrong month often in LLM normalisation (Japanese news, 2026). Source: [arXiv 2609.09569](https://arxiv.org/pdf/2609.09569) (search snippet).
- Relative expression normalisation degrades on clinical text. Source: [PMC9638055](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9638055/) (search snippet).

### Inferences
- Expect the error rate on dispatcher chat to be worse than the narrative numbers, because abbreviations, missing months and non-standard word order are more common. Any "never wrong" target must therefore rest on abstention (clarify), not on accuracy.

### Gaps
- No measurement on German transport or logistics text.

---

## KQ6. Evidence against the planned approach, and better alternatives

### Takeaway
The deterministic grammar with explicit clarification fits the evidence. The weak point is the proposed "calibrated multiple-choice model picks among readings" step: it turns an ambiguity into a silent choice, which conflicts with "never wrong". Keep the model out of date computation entirely, and let it at most present candidate readings.

### Cited Findings
- LLM normalisation errors concentrate on underspecified expressions (arXiv 2609.09569; see KQ2). Date-fragment tokenisation hurts date accuracy by up to ~10 points on uncommon dates (arXiv 2505.16088). Both are against letting a model produce absolute dates.
- TimeBench (ACL 2024) reports a large gap between LLMs and humans on temporal reasoning; English only ([ACL Anthology](https://aclanthology.org/2024.acl-long.66)).
- Published German taggers lose 6–20 F1 points between lenient and strict or normalised configurations (HeidelTime wiki).

### Inferences
1. **Keep the grammar, but make it enumerate readings.** Each parse returns the set of candidate intervals (Europe/Berlin, half-open) with its rule ID. One reading → resolve. Two or more → clarify. Zero → clarify. This is more conservative than a tagger that returns a single value.
2. **Do not let the multiple-choice model choose a date.** "Calibrated" on a training corpus does not guarantee calibration on dispatcher phrases (distribution shift). If a model is used, restrict it to ranking enumerated readings already validated by the grammar, and require user confirmation whenever the top reading is not dominant. The user, not the model, makes the final choice for any ambiguous reading.
3. **Show the resolution.** Display the resolved interval with weekday and ISO week (e.g. "Mi 16.12.2026, KW 51, 00:00–23:59 Berlin"). This turns silent errors into visible ones, which is what "never wrong" needs in practice.
4. **Test by property, not by corpus alone.** Run the grammar across all days of a year, the year boundary (KW 53), DST days (2026-03-29, 2026-10-25), Sunday and Monday anchors, and "heute Nacht" at 23:59 and 00:01. Build a golden corpus of dispatcher phrases from the list in the brief.
5. **Latency:** a deterministic regex/grammar over a few hundred rules is far below 0.5 s (inference; not measured).
6. **Alternatives not evaluated in this session:** a Duckling-based resolver (Haskell, would need a service boundary); chrono (TypeScript, MIT) as a reference for test cases; dateparser (Python) as a fallback for absolute dates only. None of these covers KW or the business-time semantics, so the custom grammar stays necessary.

### Gaps
- No head-to-head evaluation of Duckling, chrono or dateparser on the dispatch phrase list.
- No measurement of a calibrated model's error rate on German dispatcher text.

---

## Business-time semantics the dispatch system must define itself (inference; no source for the defaults)

| Expression | Candidate readings | Proposed default (to be confirmed by user study) |
|---|---|---|
| morgen | calendar tomorrow; business-day morning | calendar tomorrow, 00:00–23:59 Berlin |
| übermorgen früh | day+2, morning window | day+2, 06:00–12:00 (window must be defined) |
| heute Nacht | tonight crossing midnight; current night | 22:00 today to 06:00 next day, Berlin |
| morgen früh after midnight | calendar tomorrow vs. current business day | business-day boundary at 04:00 (to be set) |
| nächsten Mittwoch | first Wed after today; Wed of next ISO week | first Wed strictly after today (clarify when ambiguous) |
| nächste Woche Mittwoch | Wed of next ISO week | Wed of next ISO week |
| diese Woche (Sun) | ISO current week (Mon–Sun, mostly past) vs. remaining days | clarify |
| KW N | current or next occurrence of ISO week N | next occurrence; KW 53 valid only in 2026 |
| bis Freitag | inclusive / exclusive end | inclusive, Fri 23:59:59 Berlin |
| seit gestern | start of yesterday to now | 00:00 yesterday to now (open-ended) |
| in 3 Tagen | calendar +3 days | calendar date +3, same time of day |
| letzte Woche | previous ISO week vs. last 7 days | previous ISO week (Mon–Sun) |
| Wochenende | upcoming Sat–Sun; current | clarify on Fri/Sat/Sun |
| Ende des Monats | last calendar day vs last Werktag | last calendar day (flag if the business calendar is needed) |
| zwischen den Jahren | holiday-based interval; undefined | dispatch-defined interval (must be configured) |
| Mo–Mi | Mon–Wed in next occurrence; in current week | next occurrence (clarify if current week is partly past) |
| am 24. | next future 24th; same month | next future 24th, clarify if >N days ahead |
| am 1. | next future 1st | next future 1st |
| 12.03.24 (two-digit year) | pivot year | pivot (to be set, e.g. ±50 years) |

Also define: interval type (half-open [start, end) stored as UTC, displayed in Europe/Berlin); business-day boundary; Werktag definition; StVO §30 calendar as a separate versioned table.

---

## Pattern list for the deterministic grammar (starting point, from the sources above and the brief)

Lexical (from Duckling DE and chrono DE, verified by reading the local clones):
- Relative day: `heute|jetzt`, `morgen`, `übermorgen|uebermorgen`, `gestern`, `vorgestern`, `vorvorgestern`, `letzte\s*nacht`
- Time-of-day modifiers: `morgens|vormittags?|mittags?|nachmittags?|abends?|nachts?|mitternacht|in der früh|früh`
- Week: `diese(n|r|s)? woche`, `nächste(n|r|s)? woche`, `kommende woche`, `übernächste(n)? woche`, `letzte(n|r|s)? woche`, `(ende|mitte|anfang) der woche`
- Weekday: `mo\.?|montags?`, `di\.?|dienstags?`, `mi\.?|mittwochs?`, `do\.?|donnerstags?`, `fr\.?|freitags?`, `sa\.?|samstags?|sonnabends?`, `so\.?|sonntags?`
- Modifiers: `nächste|kommende|folgende|letzte|vergangene|vorige|übernächste`
- Month/quarter/year: `ende des monats`, `ende des jahres|jahresende`, `dieses quartal`, `nächstes quartal`, `nächstes jahr`
- Offsets: `in (\d+|eine|zwei|drei) (tage?|wochen?|monate?|jahre?)`, `vor (\d+|...) (tage?|...)`, `in \d+ tagen`
- Ranges: `bis (zum)? ende (des|der)? \w+`, `von .+ bis .+`, `zwischen .+ und .+`, `\d+\.?\s*bis\s*\d+\.?\s*(monat)?`, `\d+\.\d+\.? bis \d+\.\d+\.?\s*\d{4}?`, `seit .+`, `ab .+`
- ISO week: `kw\s*\d{1,2}` and `kalenderwoche\s*\d{1,2}` (no rule in Duckling or chrono; must be written; year-boundary rule per KQ3)
- Calendar/holidays: names per Duckling DE holiday list (Weihnachten, Silvester, Karfreitag, Ostermontag, Fronleichnam, Heiligabend, etc.) plus `zwischen den jahren` (undefined; configure)
- Dates: `am \d{1,2}\.?`, `\d{1,2}\.\d{1,2}\.?(\d{2}|\d{4})?`, `\d{1,2}\.? (januar|februar|...|dezember)`

Each pattern must map to an interval function with an explicit tie-break rule and a test case in the golden corpus.

---

## Source list (with year)
- HeidelTime wiki, Evaluation Results (page, tables undated; HeidelTime v2.2) — https://github.com/HeidelTime/heideltime/wiki/Evaluation-Results
- Strötgen & Gertz, WikiWarsDE multilingual/cross-domain tagging, Language Resources and Evaluation (2013) — https://link.springer.com/content/pdf/10.1007%2Fs10579-012-9179-y.pdf (snippet)
- KRAUTS, LREC 2018 — https://aclanthology.org/L18-1085/
- HeidelTime-EXT, LREC 2022 — https://aclanthology.org/2022.lrec-1.505 (listing only)
- DFKI, KONVENS 2021 — https://www.dfki.de/fileadmin/user_upload/import/11980_2021.konvens-1.10.pdf (snippet)
- Duckling (facebook/duckling, local clone, read only) — Duckling/Time/DE/Rules.hs, Corpus.hs
- chrono (wanasit/chrono, local clone, v2.10.3, commit dated 2026-11-03) — src/locales/de
- arXiv 2404.07775 (2024, in-context TE normalisation) — https://arxiv.org/abs/2404.07775 (snippet)
- arXiv 2205.10399 (2022, multilingual TE normalisation with MLMs) — https://arxiv.org/pdf/2205.10399 (snippet)
- arXiv 2505.16088 (2025, Date Fragments) — https://arxiv.org/abs/2505.16088 (snippet)
- arXiv 2609.09569 (2026, Japanese TE reproduction) — https://arxiv.org/pdf/2609.09569 (snippet)
- TimeBench, ACL 2024 — https://aclanthology.org/2024.acl-long.66
- PMC9638055 (clinical TE disambiguation, older) — https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9638055/ (snippet)
- IHK pages on Sonn- und Feiertagsfahrverbot (undated search snippets, current pages) — https://www.ihk.de/koeln/hauptnavigation/mobilitaet/sonn-und-feiertagsfahrverbot-5042482
- StVO §30 official text (2013 edition; not reachable) — https://www.gesetze-im-internet.de/stvo_2013/__30.html
- vacanza/holidays (MIT; current) — https://github.com/vacanza/holidays

## Overall gaps
1. HeidelTime `resources/german` rule files not read (GitHub access blocked).
2. HeidelTime-EXT 2022 numbers and arXiv content not obtained (arXiv blocked).
3. No German-specific user study or guideline for the listed ambiguous readings.
4. Duckling corpus expected values and tie-break logic not read.
5. dateparser German phrase list unconfirmed; SUTime German and spaCy/NER date tooling not researched.
6. StVO §30 holiday list and exemptions unverified against the official text.
7. "Werktag" / "Arbeitstag" definitions not sourced.
8. No error-rate measurement on German dispatcher text, for any tool or LLM.
