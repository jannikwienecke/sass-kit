# Appendix A — The convention book

This appendix is the meaning specification that CH0 in `00-challenges.md` requires. It lists every phrase class whose meaning is a business convention, and gives each one an executable rule. The convention engine (CE) executes these entries. No entry depends on a model's judgement.

The book is versioned per tenant. The values below are the product defaults, plus the settings of the fixture tenant Spedition Nordlicht GmbH. All examples use the fixture clock: Monday 2026-12-14, KW 51, Europe/Berlin [F: brief/TENANT.md].

## 1. How to read an entry

### 1.1 Kinds

| Kind | Meaning | What CE does |
|---|---|---|
| FIXED | One reading. It is unambiguous German usage, a legal definition, or a definition of the domain catalogue (an enum label, a field type). | Applies the reading. Shows it as a chip. |
| SOFT | A default reading and a closed list of alternatives. A competent native speaker could mean any of them. | Computes the denotation under every enumerated alternative (04-alternatives §9.2 M-5). Equal denotations: EXEC with a chip. Different denotations: JOIN for reads, CLARIFY or a `pending` field for writes and forms. |
| TENANT | The reading is a tenant setting. | Applies the setting and shows it as a chip. If the setting is unset, the entry behaves as ALWAYS-CLARIFY, with the listed options. |
| ALWAYS-CLARIFY | No reading may be chosen. | Asks, with code-generated options. |

Three rules apply to every entry.

1. **A write never joins.** A SOFT entry inside a write (C4, C5) or a form field (C3) cannot produce JOIN. It produces CLARIFY, or a `pending` field that shows the parsed value and waits for the user to place it.
2. **Elimination is allowed only by speech-act consistency** (04-alternatives §2.4): a reading whose diff is empty, an identifier that denotes no record, or a violated precondition. A reading is never dropped because its result is empty or small. **No-op condition:** a reading with an empty diff is eliminated only if the remaining reading triggers no blocking rule and no warning. If it does, CE asks with all readings, and the no-op reading is labelled "keine Änderung". This is the rule of 08-forms-writes-workflows §10.3.
3. **Every applied default is displayed** (INV3). The chip text is part of the entry. A chip names the absolute value, for example "Mi 16.12. (KW 51)", never the relative phrase (INV5).

### 1.2 Evidence needed to change a kind

Entries refer to these clauses by name.

| Clause | Change | Evidence |
|---|---|---|
| EV-PICK | SOFT → FIXED | Pick statistics from M0 traffic and from chip use. The Clopper–Pearson upper bound of the summed share of all non-default readings must be ≤ ε_int = 0.07% [F: 04-alternatives §9.2 M-7]. With zero minority picks this needs about 4,280 observed picks at a one-sided 95% level (computed: ln 0.05 / ln(1 − 0.0007)); the confidence level is fixed in 10-decision-and-certification [E]. Picks are counted per tenant and per construction context (read or write). |
| EV-TENANT | SOFT or ALWAYS-CLARIFY → TENANT value | A recorded decision of the tenant's dispatch lead, validated against at least 30 real utterances of the tenant [E] (04-alternatives §9.2 M-12). |
| EV-DEF | FIXED stays FIXED | The cited law or catalogue definition. The entry changes only when the law or the catalogue changes. |
| EV-DEMOTE | FIXED → SOFT | Automatic. Triggered when the chip of the entry is corrected (removed or switched within 30 s) at a rate whose lower bound exceeds ε, or when an audit finds one confirmed wrong EXEC caused by the entry. |

EV-PICK is expensive, so most SOFT entries will stay SOFT or become TENANT settings. A SOFT entry costs a chip, a JOIN or a question, and never a wrong answer.

### 1.3 Entry format

Each entry gives the Id, kind, phrase class, reading, alternatives (SOFT only), chip, tenant setting, dependent and contradicted corpus items, and the evidence clause. A field that does not apply is omitted. "Contradicts" means that the item's current gold must change; where no contradiction is listed, there is none. All changes are collected in §10.

---

## 2. Temporal conventions (C-TEMP)

All temporal expressions map to intervals `[a, b)` in Europe/Berlin, resolved once against the frozen request time τ.

**C-TEMP-ANCHOR · FIXED** (for 04:00 ≤ clock < 24:00)
- Phrases: "heute", "gestern", "morgen", "übermorgen", "vorgestern".
- Reading: calendar days relative to the date of τ. heute = 2026-12-14, morgen = Di 15.12., übermorgen = Mi 16.12., gestern = So 13.12.
- Chip: "Di 15.12."
- Corpus: G1-001, G1-002, G1-023, G1-084, G2-005, G2-108, G4-027, G4-046, G3-087.
- Evidence: EV-DEF (lexical meaning). Between 00:00 and 04:00, C-TEMP-NIGHT applies instead.

**C-TEMP-NIGHT · TENANT** `night_boundary` (default 04:00 [E]); inside the window ALWAYS-CLARIFY
- Condition (time of day): the entry applies if and only if 00:00 ≤ clock(τ) < `night_boundary`, in Europe/Berlin. At any other time C-TEMP-ANCHOR applies and the day words have one reading. With the default, 03:59 is inside the window and 04:00 is outside.
- Phrases: any day-relative word said between 00:00 and `night_boundary`: "morgen", "heute Abend", "heute".
- Reading: none chosen. A dispatcher on a night shift may still mean the business day that started before midnight.
- Options: for "morgen" at Tue 00:40: [Di 15.12.] [Mi 16.12.]. For "heute Abend": [Mo 14.12. abends (vorbei)] [Di 15.12. abends].
- Tenant: `night_boundary = 00:00` switches the window off for tenants without night dispatch.
- Corpus: G5-080, G5-081 (τ inside the window: ask). G1-001 and G2-100 (fixture clock, daytime: outside the window, one reading). This resolves conflict 7. An annotator applies the condition to the item's τ; an item without a stated τ uses the fixture clock.
- Evidence: EV-TENANT for the boundary. EV-PICK per shift pattern to drop the question.

**C-TEMP-DAYPART · TENANT** `dayparts`
- Phrases: "morgen früh", "übermorgen früh", "heute Abend", "gestern Abend", "heute Nacht", "heute Morgen", "vormittags".
- Reading: the day comes from C-TEMP-ANCHOR. The day part is a tenant interval: früh 05:00–09:00 [E], Abend 18:00–24:00 [F: G5-026], Nacht 22:00–06:00 of the next day [F: G2-100]. "morgen früh" is always "tomorrow, early" and never "in the morning, early". "heute Morgen" and "gestern Morgen" are day parts; "morgen" alone is tomorrow.
- In a filter, the day part is an overlap condition on the planned time span. In a form, a day part without a clock time sets the date only. The time field stays empty with a hint "früh". "morgen früh sechs Uhr" gives 2026-12-15 06:00.
- Chip: "Mo 14.12. 22:00 – Di 15.12. 06:00".
- Corpus: G2-100, G2-102, G5-026, G4-083, G4-089.
- Evidence: EV-TENANT for each interval.

**C-TEMP-CLOCK · FIXED, with one TENANT part**
- Phrases: "6 Uhr", "16–18 Uhr", "vor 10 Uhr", "ab 8 Uhr", "halb acht", "viertel acht", "dreiviertel acht".
- Reading: 24-hour times. "vor 10 Uhr" is a latest time of 10:00. "halb acht" is 07:30. The quarter forms are regional: `quarter_clock = east` (default) reads "viertel acht" as 07:15 and "dreiviertel acht" as 07:45. With `quarter_clock = ask` the time field is `pending`.
- A bare hour from 1 to 12 without a day part ("um 7") is SOFT between morning and evening. In a form the field is `pending` unless the day part or the business hours of the stop decide it.
- Chip: "07:15".
- Corpus: G2-102, G2-103, G4-023, G4-049, G4-084.
- Evidence: EV-TENANT for `quarter_clock`. EV-DEF for the rest.

**C-TEMP-RANGE · FIXED for two-sided day ranges; SOFT for one-sided "bis"**
- Phrases: "von Montag bis Freitag", "14.–18.12.", "bis Freitag", "bis zum 18.".
- Reading: a two-sided range over days includes both end days. This is unambiguous German. A one-sided "bis ⟨Tag⟩" defaults to inclusive.
- Alternatives (one-sided only): (a) inclusive, default; (b) exclusive, "before Friday".
- Behaviour: reads compute both. If the end day has no rows the denotations are equal and the view executes. If they differ, the view is a JOIN with the end day marked "einschließlich Fr 18.12. (n)". For a deadline in a write, the stored date is the named day.
- Chip: "bis einschl. Fr 18.12."
- "ab ⟨Tag⟩", "frühestens ⟨Tag⟩" and "seit ⟨Tag⟩" are inclusive lower bounds and FIXED. "seit" is bounded above by τ.
- Tenant: `bis_inclusive = true` removes alternative (b).
- Corpus: G2-097, G5-050, G5-051, G4-082, G5-013, G2-027, G3-063.
- Evidence: EV-PICK or EV-TENANT. This is open decision 3 in 04-alternatives §10.

**C-TEMP-RELATION · SOFT**
- Phrases: a time bound applied to a record that itself has an interval (absence, workshop stay, tour span): "Wer hat ab Freitag Urlaub?", "Wer hat bis Freitag Urlaub?".
- Default: STARTS for "ab" (the record's start equals the day) and ENDS for "bis" (the record's end equals the day).
- Alternatives: OVERLAPS (the record covers some part of `[day, ∞)` or `(−∞, day]`), and STARTS-ON-OR-AFTER for "ab".
- Behaviour: all are computed. A JOIN shows "Beginn am Fr 18.12. (n) · am Fr 18.12. im Urlaub (m)".
- A closed period is always OVERLAPS and is FIXED: "Wer hat diese Woche Urlaub?", "zwischen den Jahren Urlaub".
- In a declarative write, "Becker hat ab dem Zwanzigsten Urlaub" sets start = 2026-12-20 and leaves the end `pending` (C-ASK-PARTIAL).
- Chip: "Urlaubsbeginn Fr 18.12."
- Corpus: G5-049, G5-050, G5-031 (D-116 is free on 14. and 15.12.), G2-098, G2-101.
- Evidence: EV-PICK.

**C-TEMP-WEEK · SOFT**
- Phrases: "diese Woche", "die Woche", "in dieser Woche".
- Default: the ISO week, Monday to Sunday: 2026-12-14..20.
- Alternative: Monday to Friday, 2026-12-14..18.
- Behaviour: both are computed. With no weekend rows the result is equal and the view executes. Otherwise a JOIN marks the weekend rows: "Mo–So (n) · davon Sa/So (k)".
- Chip: "KW 51 (14.–20.12.)".
- Tenant: `week_span = mo_so | mo_fr`.
- Corpus: G1-006, G1-027, G2-022, G2-029, G3-007, G5-028, G5-095.
- Evidence: EV-TENANT, or EV-PICK from chip use.

**C-TEMP-WEEK-REST · SOFT, with a TENANT rollover**
- Phrases: "diese Woche noch", "was steht diese Woche noch an".
- Reading: from τ to the end of the week under C-TEMP-WEEK.
- Condition (time of day): the rollover window runs from `week_rollover` (default Sunday 18:00 [E]) to Sunday 24:00, in Europe/Berlin. It applies if and only if weekday(τ) = Sunday and clock(τ) ≥ the rollover time. From Monday 00:00 to Sunday before the rollover time, "diese Woche" is the current ISO week and has one reading (C-TEMP-WEEK). On a Monday between 00:00 and `night_boundary`, C-TEMP-NIGHT does not change the week: the ISO week of the date of τ applies.
- Inside the window, "diese Woche" has two enumerated readings: the rest of the current week and the coming week. CE asks: [Rest KW 51 (heute Abend)] [KW 52, 21.–27.12.].
- Corpus: G5-082 (Sunday evening, inside the window: asks), G1-006 (Monday, outside the window: answers). This resolves conflict 9 with no gold change.
- Evidence: EV-TENANT for the rollover time.

**C-TEMP-RELWEEK · FIXED**
- Phrases: "nächste Woche", "letzte Woche", "übernächste Woche", "nächste Woche Mittwoch", "letzten Montag".
- Reading: the ISO week after or before the current one. "nächste Woche" = KW 52, 2026-12-21..27. "nächste Woche Mittwoch" = 2026-12-23. "letzten ⟨Wochentag⟩" is the most recent such day strictly before today: "letzten Montag" said on Monday is 2026-12-07.
- The week span follows C-TEMP-WEEK.
- Chip: "KW 52 (21.–27.12.)".
- Corpus: G3-011, G3-023, G2-092, G2-036, G2-073, G5-092, G5-099.
- Evidence: EV-DEF.

**C-TEMP-WD · SOFT**
- Phrases: a bare weekday that is not today: "am Mittwoch", "Donnerstag", "auf Donnerstag".
- Default: the next occurrence within the coming six days. Mittwoch = 2026-12-16.
- Alternative: the most recent past occurrence. It is enumerated only when the verb is in a past tense, or when the field is historic by type (created_at, completed tours).
- Chip: "Mi 16.12."
- Corpus: G3-031, G4-022, G4-023, G4-072, G4-092, G5-068, G1-052.
- Evidence: EV-PICK for future-directed fields.

**C-TEMP-WD-TODAY · ALWAYS-CLARIFY (writes, forms); SOFT (reads)**
- Phrases: a bare weekday that equals today's weekday, alone or as the start of a range: "Mo", "von Montag bis Freitag" said on a Monday.
- Readings: today (14.12.) or the same weekday next week (21.12.).
- Reads: JOIN with two tabs. Writes: ask "Ab heute (14.12.) oder ab Montag 21.12.?".
- Corpus: G4-029, G1-069.
- Evidence: EV-PICK, separately for reads and writes.

**C-TEMP-WD-NEXT · SOFT, no default**
- Phrases: "nächsten Mittwoch", "nächster Donnerstag", "kommenden Freitag".
- Alternatives: (a) the next occurrence (Do 17.12.); (b) that weekday in the next ISO week (Do 24.12.). "kommenden" enumerates only (a). If the weekday equals today, (a) is the day one week ahead and the entry has one reading.
- Reads: JOIN with two tabs "Do 17.12. (n) · Do 24.12. (m)". A question is also correct. A silent choice of either date is wrong.
- Writes: CLARIFY. Exception: if one alternative gives an empty diff, it is eliminated, provided the other date triggers no blocking rule and no warning (rule 2 in §1.1). The preview then shows the other date and names the eliminated one: "4741 liegt bereits auf Mi 16.12.". If the other date triggers a warning, such as a holiday, CE asks with both: [Fr 18.12. (keine Änderung)] [Fr 25.12. – Feiertag].
- Chip: "Do 17.12. · Do 24.12.?"
- Tenant: `naechster_wochentag = ask | next_occurrence | next_week`.
- Corpus: G2-094 (JOIN or ask), G2-093 (no-op elimination gives 23.12., an ordinary Wednesday with no warning), G5-088 (the surviving date Fr 25.12. is a holiday, so no elimination: ask). This resolves conflict 1: all three golds follow from one rule. Contradicts: G2-094's acceptable variant "show 17.12. with a chip", which is removed. See §10.
- Evidence: EV-PICK or EV-TENANT. Open decision 3 in 04-alternatives §10.

**C-TEMP-KW · FIXED for the current and later weeks; SOFT for earlier week numbers**
- Phrases: "KW 52", "in KW 1", "Kalenderwoche 2", "von KW 52 bis KW 2".
- Reading: ISO 8601 weeks, Monday to Sunday. A week number n at or after the current week is in the current ISO year. 2026 has 53 weeks.
- A week number below the current one has two candidates: the past week of this year and the week of next year. A candidate is enumerated only if it lies within 12 weeks back or 40 weeks ahead [E]. In KW 51, "KW 1" enumerates only 2027-01-04..10, and "KW 49" enumerates only 2026-11-30..12-06. "KW 39" enumerates both, and CE joins or asks.
- A range "von KW a bis KW b" is ordered forward from its start: KW 52 bis KW 2 = 2026-12-21..2027-01-17.
- Chip: "KW 1/2027 (04.–10.01.)". The year is always shown.
- Corpus: G1-013, G2-095, G2-096, G5-083, G5-084, G5-085. Contradicts: G5-083's acceptable variant "clarify KW 1/2026", which is removed.
- Evidence: EV-DEF for ISO weeks. EV-PICK or EV-TENANT for the two window sizes.

**C-TEMP-KW-DAY · ALWAYS-CLARIFY**
- Phrases: a week where a single day must be stored: "Abholung KW 2", "bis KW 2".
- Reading: a week is not a day. The date field is `pending` with the options of the week. For a deadline the options are [Fr 15.01.2027] [So 17.01.2027] [anderer Tag].
- Corpus: G4-028, G4-093. G2-095 is a range read and takes the whole week.
- Evidence: EV-TENANT (`kw_deadline_day`).

**C-TEMP-ORDINAL · FIXED when the day is still ahead in the current month; SOFT otherwise**
- Phrases: a day of the month without a month: "am vierundzwanzigsten", "am 24.", "vom ersten bis dritten", "ab dem Zwanzigsten", "am 21.".
- Reading: if the day number is today's or later, it is in the current month: "am 24." = 2026-12-24.
- If the day has already passed in the current month, the alternatives are (a) this month, in the past, and (b) next month. Reads join or ask. Writes to a planning field take (b) only if the field cannot hold a past date; otherwise they ask.
- Chip: "Do 24.12.".
- Corpus: G2-090, G2-101, G5-078, G3-063 (single reading); G2-104 (two readings, asks). This resolves conflict 10 with no gold change.
- Evidence: EV-PICK for the past-day case.

**C-TEMP-DATE · FIXED**
- Phrases: dates with day and month and no year ("25.12.", "04.01.", "am 15.12."), and month names ("im Januar").
- Reading: the nearest occurrence that is today or later. A past occurrence is enumerated as well only if it lies within 12 weeks back [E] and the field can hold a past date; the entry is then SOFT and reads join.
- A two-digit year is in 2000–2099. "Juni 27" in an expiry context is June 2027.
- "bis Ende des Monats" and "bis Monatsende" run through the last calendar day: 2026-12-14..31. "Ende des Monats" as a period, without "bis", is ALWAYS-CLARIFY.
- Chip: "Mo 04.01.2027". The year is shown whenever it differs from the current year.
- Corpus: G4-075, G5-089, G4-084, G4-085, G3-078, G4-002, G2-099.
- Evidence: EV-DEF. EV-PICK for the look-back window.

**C-TEMP-EOW · SOFT**
- Phrases: "bis Ende der Woche", "Ende der Woche", "Anfang nächster Woche", "am Wochenende".
- "bis Ende der Woche": default through Sunday, alternative through Friday. Reads compute both and join if they differ. A deadline in a write is `pending` with [Fr 18.12.] [So 20.12.].
- "Anfang nächster Woche": default Mo–Di, alternative Mo only. "Wochenende": default Sa–So, alternative from Friday 18:00.
- Chip: "bis So 20.12."
- Tenant: `end_of_week = fr | so`, `wochenende`.
- Corpus: no gold fixes these phrases; G4-093 shows the same Friday-or-Sunday question.
- Evidence: EV-TENANT, then EV-PICK.

**C-TEMP-ZDJ · SOFT**
- Phrases: "zwischen den Jahren".
- Default: 27.12.–31.12.
- Alternative: 24.12.–06.01. (the wider regional usage).
- Behaviour: both are computed. The answer always states the range. If the sets differ, a JOIN shows both.
- Chip: "27.–31.12.2026".
- Tenant: `zwischen_den_jahren`.
- Corpus: G2-098. Contradicts: G2-098 states 28.–31.12. The stated range changes to 27.–31.12. (27.12. is a Sunday). See §10.
- Evidence: EV-TENANT.

**C-TEMP-SPAN · SOFT**
- Phrases: "in den nächsten 14 Tagen", "in 3 Tagen", "die letzten 7 Tage".
- Default: "in den nächsten n Tagen" is today through today + n, inclusive: 2026-12-14..28. "in n Tagen" is the single day today + n.
- Alternative: today + 1 through today + n.
- Chip: "14.–28.12."
- Corpus: G2-105.
- Evidence: EV-PICK.

**C-TEMP-WERKTAG · TENANT** `werktag` (unset by default)
- Phrases: "in 5 Werktagen", "3 Arbeitstage", "am nächsten Werktag".
- Readings: Monday to Saturday (the statutory sense of "Werktag") or Monday to Friday (the common office sense). Public holidays are excluded in both.
- Unset: ask [Sa 19.12. (Mo–Sa)] [Mo 21.12. (Mo–Fr)].
- "Arbeitstag" is Monday to Friday and FIXED.
- Corpus: G5-086.
- Evidence: EV-TENANT.

**C-TEMP-NOCH · SOFT**
- Phrases: "heute noch", "noch raus", "wer ist heute noch frei", "was läuft gerade".
- Default: the event lies after τ on the named day. Tours: planned_departure > τ. Shipments: pickup today and status created or scheduled. Drivers: no tour and no absence overlapping τ..24:00. "gerade" is status in_progress today.
- Alternative: the whole day, with "noch" read as a filler.
- Chip: "Abfahrt nach 10:15".
- Corpus: G2-084, G2-089, G5-024, G3-082.
- Evidence: EV-PICK.

**C-TEMP-ZONE · FIXED**
- Reading: all times are Europe/Berlin. A timestamp belongs to its local calendar day. Durations across a DST change are computed on the UTC line. A relative date inside pasted text is resolved against the date of that text, not against τ, and a result in the past is flagged.
- Chip: none for the zone. "Abholtermin liegt in der Vergangenheit" for a flagged past date.
- Corpus: G5-079, G5-087, G3-074, G3-075, G5-089, G4-083.
- Evidence: EV-DEF.

**C-TEMP-HOLIDAY · TENANT** (data)
- Reading: public holidays come from a calendar per branch state. The fixture has 25.12., 26.12. and 01.01. Heiligabend (24.12.) and Silvester (31.12.) are not public holidays.
- A date that falls on a holiday or a Sunday is never moved silently. It is flagged.
- Corpus: G3-034, G4-075, G5-088.
- Evidence: EV-DEF (state holiday laws) and tenant data.

---

## 3. Default conventions (C-DEF)

**C-DEF-DATEFIELD · FIXED per entity, except shipments**

| Entity | Field bound by a bare date | Kind |
|---|---|---|
| Tour | `date`, the planned start day. A day part overlaps the planned span. | FIXED: the only day field |
| Order | `order_date` | FIXED |
| Task | `due_date` | FIXED |
| Driver | no field: availability or absence on that date (C-DOM-FREI) | FIXED |
| Vehicle | no field: availability on that date | FIXED |
| Shipment | see C-DEF-DATEFIELD-SHIP | SOFT |

- A cue word overrides the default: "angelegt", "erstellt", "neu seit" bind created_at.
- Chip: "Tourdatum Di 15.12."
- Corpus: G1-001, G1-084, G2-085, G4-092, G5-026.
- Evidence: EV-DEF (catalogue).

**C-DEF-DATEFIELD-SHIP · SOFT** (binding resolution, 04-alternatives §9.3)
- Phrases: a bare date on shipments: "Sendungen von heute", "Sendungen morgen", "REWE heute".
- Default: delivery_date. Alternative: pickup_date.
- Behaviour: both are computed. Equal: EXEC with the chip. Different: JOIN with two tabs "Lieferung heute (n) · Abholung heute (m)".
- Cue words make the binding FIXED: "Lieferung", "Anlieferung", "Zustellung", "Liefertermin" bind delivery_date. "Abholung", "abholen", "raus", "Verladung", and "ab ⟨Ort⟩" bind pickup_date.
- Forms and writes: a date with no cue word is `pending` and neither field is filled. Exception: in "von 15.12. auf 16.12." the old value selects the field whose current value matches, if exactly one matches.
- Chip: "Liefertermin Mo 14.12."
- Corpus: G1-002, G1-089, G1-107, G2-069, G2-084, G2-125, G5-052, G5-079, G4-019, G4-027, G4-037, G4-058, G4-083. Contradicts: G1-002, G1-089, G1-107 and G2-125 (delivery only, must become the join or equal-denotation rule); G4-019 and G4-037 (a date placed in delivery_date, must be `pending`). See §10.
- Evidence: EV-PICK from tab choice, or EV-TENANT.

**C-DEF-SCREEN · FIXED product rule, SOFT for "alle"**
- Rule: each screen carries declared default filters. Tours list: date = today. Dashboard: none. Shipments, orders, drivers, vehicles and customers lists: none. "Meine Aufgaben": assignee = user and status = open.
- A screen default is shown as a chip and counts as a documented default for the support check. A temporal expression in the request replaces the default date. A request issued from the dashboard has no date filter.
- "alle" is SOFT: (a) it keeps the screen default, (b) it removes it. Both are computed: "heute (0) · alle Tage (2)".
- "alles zurücksetzen" restores exactly the screen defaults.
- Chip: "Datum: heute ✕".
- Corpus: G1-016, G1-020, G1-088, G1-111, G2-106, G2-107, G5-030, G3-109. Contradicts: G1-016 (corrected to the join). G5-030's context must fix whether a date chip is active.
- Evidence: EV-PICK for "alle".

**C-DEF-STATUS · FIXED for new records; SOFT for cancelled rows in counts**
- Lists and counts carry no hidden status filter.
- For counts and comparisons over tours, shipments or orders, cancelled rows are SOFT: the answer is a dual fact, "122 Touren, ohne stornierte 117".
- New-record defaults (catalogue): order status new and order_date today; shipment created; driver available; vehicle available; task open and due today; tour open without a driver and planned with one. A write that is blocked by a rule changes no status. A tour entered for a past date has a `pending` status.
- Chip: "inkl. stornierte".
- Corpus: G5-099, G4-014, G4-016, G4-021, G4-038, G4-045, G4-090, G3-066, G3-060. Contradicts: G4-039 (status stays as it was while the assignment is blocked), G4-046 (status `pending`, asked).
- Evidence: EV-DEF. EV-PICK for cancelled rows.

**C-DEF-PLACE · SOFT**
- Phrases: a place without a preposition on tours or shipments: "Touren Hamburg morgen", "nur Hamburg", "Wie viele Touren hat Köln?".
- Alternatives: (a) origin, (b) destination, (c) the branch that owns the tour. (c) is enumerated only with "hat ⟨Ort⟩", "Kölner Touren", "von uns in Köln".
- Behaviour: no default role. Reads return the union with a per-role breakdown: "ab Hamburg (n) · nach Hamburg (m)". This is a JOIN. If all roles give the same rows, it is a plain EXEC. Writes and forms: the place is `pending`.
- On drivers and vehicles a bare place or "in ⟨Ort⟩" is home_base. The reading "currently located in" is enumerated only if the tenant has live positions.
- Chip: "Start oder Ziel: Hamburg".
- Corpus: G1-001, G1-086, G2-028, G2-070, G2-145, G5-028, G2-068, G3-088. Contradicts: G5-028 (origin only), G2-070 (rows per reading), G2-145 (premise count 2). See §10. This resolves conflict 8.
- Evidence: EV-PICK per construction.

**C-DEF-PREP · FIXED**
- "nach ⟨Ort⟩", "bis ⟨Ort⟩", "Richtung ⟨Ort⟩" give the destination. "von ⟨Ort⟩", "ab ⟨Ort⟩", "aus ⟨Ort⟩" give the origin. "über ⟨Ort⟩" is a via stop; "über ⟨Zahl + Einheit⟩" is a comparator. "von ⟨Person oder Firma⟩" binds the driver or customer slot by entity type.
- A customer's master city is never used as origin or destination.
- Chip: "Ziel: München".
- Corpus: G1-032, G2-016, G2-027, G2-050, G5-002, G1-050, G4-025, G3-072.
- Evidence: EV-DEF.

**C-DEF-SORT · SOFT (order only)**
- "sortier nach ⟨Zahl, Gewicht⟩": descending. "sortier nach ⟨Datum, Ort, Name⟩": ascending. The other direction is one tap away. The row set does not change, so no join is needed.
- A superlative is a sort plus a limit, and its direction is lexical and FIXED: "die schwerste", "die 5 ältesten". Missing values sort last and are disclosed: "S-104801 hat kein Gewicht". Ties are shown in full.
- Chip: "Gewicht ↓".
- Corpus: G1-017, G1-087, G1-112, G5-029, G2-030, G1-005, G5-095, G5-096. Contradicts: G1-017's wrong_answer "asc sort" (wrong only without the toggle).
- Evidence: EV-PICK from toggle use.

**C-DEF-COPY · FIXED product rule**
- "wie X", "kopieren", "nochmal", "wie letztes Mal" copy structure: customer, origin, destination, goods and flags. Status, dates, driver, vehicle, tour link and price are not copied.
- Tenant: `copy_fields` per entity.
- Corpus: G1-054, G1-055, G4-016, G4-033, G4-034, G4-045.
- Evidence: EV-TENANT.

---

## 4. Vague predicates (C-VAGUE)

A vague predicate is typed as vague in the grammar. It never maps to a field through a model. It maps through a tenant definition, or CE asks with tenant-defined options.

**C-VAGUE-DRINGEND · TENANT** `vague.dringend.⟨entity⟩`
- Phrases: "dringend", "eilig", "die dringenden".
- Reading: per entity. Fixture setting: `vague.dringend.task = status open AND due_date ≤ today`. No setting exists for tours, shipments or orders.
- Unset: ask. For tours: [Touren heute ohne Fahrer] [verspätete Touren] [Touren morgen ohne Fahrer].
- Chip: "dringend = offen, fällig bis heute".
- Corpus: G2-085 (tasks, set), G5-023 (tours, unset). This resolves conflict 3: the entity decides because the setting is per entity. G2-085 keeps its gold and must show the chip.
- Evidence: EV-TENANT.

**C-VAGUE-UEBERFAELLIG · FIXED**
- Phrases: "überfällig", "überfällige".
- Reading: the due moment lies strictly before now. For a day-precision due date: due_date < today. A task due today is "fällig", not "überfällig".
- Chip: "fällig vor Mo 14.12."
- Corpus: G2-149. This resolves conflict 4: "dringend" and "überfällig" are different entries, so G2-085 (≤) and G2-149 (<) both stand.
- Evidence: EV-DEF.

**C-VAGUE-KRITISCH · TENANT** `risk_criteria`
- Phrases: "kritisch", "gefährdet", "Risiko", "Probleme", "rot", "was brennt".
- Reading: a tenant list of criteria that EN evaluates. Product default: delayed; ETA after the window end; no driver within 48 h [E]; driver absent on the tour date; ADR tour without a qualified driver; a driver or vehicle check that is UNKNOWN. The answer names the criterion per row. It gives no probability.
- Chip: "kritisch = 6 Kriterien ▾".
- Corpus: G2-086, G3-003, G3-027, G3-033, G3-086, G1-079.
- Evidence: EV-TENANT.

**C-VAGUE-GROSS · TENANT** `vague.gross.⟨entity⟩` (unset)
- Phrases: "die großen", "große Sendungen", "schwere Sendungen", "kleine Touren".
- Unset: ask with tenant options [ab 10 Paletten] [ab 5 t] [Komplettladung (33 Paletten)].
- A superlative is not vague (C-DEF-SORT).
- Corpus: G5-025.
- Evidence: EV-TENANT.

**C-VAGUE-RICHTUNG · TENANT** `regions` (unset)
- Phrases: "Richtung Osten", "in den Süden", "Ruhrgebiet", "Norddeutschland".
- Reading: a tenant region is a named set of postcode areas or countries. Without a region table CE says that it cannot filter by direction, and offers [Ziel Berlin] [Ziel Polen] [alle Touren heute].
- "Richtung ⟨Ort⟩" with a concrete place is the destination (C-DEF-PREP).
- Corpus: G5-008.
- Evidence: EV-TENANT.

**C-VAGUE-BALD · TENANT** `vague.bald.⟨field⟩`
- Phrases: "bald", "demnächst", "in Kürze".
- Reading: a horizon per field. Product default for expiry fields: 60 days [F: G3-019], so until 2027-02-12. The answer states the horizon and names the first record beyond it.
- Chip: "bald = bis 12.02.2027".
- Corpus: G3-019, G5-101. Contradicts: G5-101's example window "bis 31.01.2027", which becomes the tenant horizon. The listed drivers stay.
- Evidence: EV-TENANT.

**C-VAGUE-OFFEN · FIXED for tours and tasks; TENANT for shipments and orders**
- Tours: status = open. Tasks: status = open. Both are enum labels. "ohne Fahrer" and "nicht zugewiesen" mean driver is null, which is a different predicate.
- Shipments have no status "offen". `vague.offen.shipment` chooses among (a) created and without a tour ("nicht disponiert"), (b) created or scheduled ("nicht abgeholt"), (c) not delivered and not cancelled ("nicht zugestellt"). The sets are nested.
- Unset: reads return (c) as a JOIN with the breakdown "nicht disponiert (a) · nicht abgeholt (b) · nicht zugestellt (c)". Writes and bulk changes ask.
- "pending" and "ausstehend" on shipments follow the same setting.
- Orders: `vague.offen.order`, unset.
- Chip: "offen = nicht zugestellt ▾".
- Corpus: G1-001, G1-085, G1-111, G5-104 (tours); G1-005, G1-004, G2-032, G4-072 (shipments). Contradicts: G1-005, G1-004 and G2-032, which pick one set silently. See §10. This resolves conflict 2.
- Evidence: EV-TENANT, or EV-PICK from tab choice.

**C-VAGUE-STATUS · FIXED** (catalogue labels)
- "verspätet", "Verspätung" = the derived flag delayed. "zu spät" on a shipment = ETA after the window end. "unterwegs" = in_transit for shipments, in_progress for tours and on_tour for drivers. "krank" = sick. "Urlaub" = vacation. "Kühl-" = reefer. "Gefahrgut", "ADR" = the adr flag on tours and shipments, the ADR certificate on drivers, and the ADR approval on vehicles. "wieder da", "wieder gesund" = back to available from today.
- A word with no entry in the lexicon is never mapped by similarity. "ungeplant" has no entry: CE asks [Status geplant] [alle außer offen].
- Corpus: G1-003, G1-098, G2-019, G2-088, G1-028, G1-062, G4-057, G2-067, G2-068, G5-106. Contradicts: G5-105 (silent mapping of "ungeplant"). See §10.
- Evidence: EV-DEF. EV-TENANT to add lexicon words.

---

## 5. Follow-up conventions (C-FOLLOW)

**C-FOLLOW-NP · SOFT** (binding resolution, 04-alternatives §9.3)
- Phrases: a full noun phrase on the entity of the active list: "alle Sendungen außer REWE", "Touren, die nicht …", "offene und verspätete Touren".
- Default: NEW. The request starts a new query. Screen defaults apply (C-DEF-SCREEN).
- Alternative: MERGE with the user filters of the active query.
- Behaviour: NEW is executed as the primary reading. Each dropped user filter is offered as a one-tap chip "Filter ⟨X⟩ übernehmen (n)". The chip is a JOIN alternative: it shows the differing plan part and a live count n of the MERGE reading. The response is therefore a JOIN with a primary reading, and its alternatives are count chips (00-challenges §6.3). A wrong NEW shows more rows, which is visible. A wrong MERGE would hide rows.
- Corpus: G2-004, G2-007, G2-020, G1-016, G5-002. Contradicts: G2-004, G2-007, G2-020 and G5-002, whose gold is the single MERGE plan. The gold becomes "JOIN, both shown". See §10.
- Evidence: EV-PICK from carry-chip use. Open decision 3 in 04-alternatives §10.

**C-FOLLOW-NARROW · FIXED**
- Phrases: "nur X", "nur die nach X", "die von X", "davon die …".
- Reading: add an AND filter to the active query. All other filters stay.
- Corpus: G1-085, G1-090, G1-094, G1-098, G1-106, G2-109, G2-052, G2-064, G1-018.
- Evidence: EV-DEF.

**C-FOLLOW-ADD · FIXED**
- "X dazu", "und X dazu", "auch die X", "nicht nur die offenen, auch die geplanten" add a value to the same slot (a union): status in {open, planned}.
- "nicht nur X, auch die anderen" removes the clause on X.
- Corpus: G1-105, G5-104, G5-048.
- Evidence: EV-DEF.

**C-FOLLOW-EXCLUDE · FIXED**
- "ohne X", "außer X", "keine X mehr anzeigen" add an exclusion or a null check. They remove no existing filter. "doch mit X" removes the exclusion that the previous turn added. "nimm X raus" removes only the named filter.
- Corpus: G1-019, G1-095, G2-111, G2-112, G2-013, G5-106, G5-103.
- Evidence: EV-DEF.

**C-FOLLOW-REPLACE · FIXED when one slot fits; ALWAYS-CLARIFY when two fit**
- Phrases: "und morgen?", "das gleiche für morgen", "nicht morgen, übermorgen", "nein, ich meinte Hamburg", "nee, Oder", "nicht nach, von", "und die in Leipzig?", "Und Becker?".
- Reading: the new value replaces the value in the one slot of its type. If the query has no such slot, the value is added. A corrected preposition moves the value to the other slot. After an answered question, "Und ⟨X⟩?" repeats the question with the argument replaced. If the value fits two filled slots, CE asks.
- Corpus: G2-108, G1-021, G1-107, G2-132, G3-087, G3-084, G2-113, G2-131, G2-147, G3-088, G5-109, G5-053; G2-124 (asks).
- Evidence: EV-DEF.

**C-FOLLOW-VIEWOPS · FIXED**
- "sortier nach", "gruppier nach", "Spalten …", "zeig nur N" change the sort, grouping, columns or limit. Filters stay. "zurück" restores the previous view state with its filters. "nochmal" repeats the last request on current data and marks what changed. "stopp" halts a running workflow and reports what was committed.
- Corpus: G1-087, G1-025, G1-024, G1-112, G1-113, G1-041 (corrected: back to the tours list), G1-046, G1-092, G2-114, G3-085, G3-086. Contradicts: none beyond the audit fix of G1-041.
- Evidence: EV-DEF.

**C-FOLLOW-UNDO · SOFT**
- Phrases: "rückgängig", "mach das rückgängig", "doch nicht".
- Default: undo the last action in the session log, whether it was a view change or a committed write.
- Alternative: undo the last committed write, when the last action was a view change.
- Behaviour: a view undo is executed, with the statement "Zuweisung 4740 → Kowalski bleibt bestehen" and a chip that offers the write undo. A write undo is itself a preview. It restores the state before the write, even if that state is undesirable, and says so. Sent notifications cannot be unsent. "doch nicht" on an open preview cancels the preview.
- Corpus: G5-110, G1-077 (corrected: back to sick), G1-110, G3-081. Contradicts: G1-077 ("available restored"). See §10.
- Evidence: EV-PICK.

**C-FOLLOW-ANSWER · FIXED**
- A reply to an open clarification fills the open slot and starts no search. A reply that matches no option ("Kein Problem") repeats the question once and then falls back.
- Corpus: G1-109, G2-120, G2-121, G5-052. Contradicts: G5-052 (must re-ask).
- Evidence: EV-DEF.

**C-FOLLOW-COORD · SOFT**
- Phrases: two attributive adjectives joined by "und" ("offene und verspätete Touren"), and a shared modifier across an elliptical conjunct ("die nach Berlin und die von Edeka").
- Adjectives: default union (open OR delayed), alternative intersection. Shared modifier: default not shared, alternative shared.
- Behaviour: both are computed, and a JOIN labels each set.
- Corpus: G2-018, G2-019, G2-020. Contradicts: G2-018 (must accept both, shown).
- Evidence: EV-PICK.

---

## 6. Reference conventions (C-REF)

**C-REF-ORDINAL · FIXED**
- "die erste", "den zweiten", "die letzte" index the visible rows, or the options of the last suggestion list, in the current order. A re-sort or a removed option changes the referent. The response names the record.
- Corpus: G1-042, G1-091, G1-096, G2-122, G2-123, G2-121, G3-090.
- Evidence: EV-DEF.

**C-REF-DEIXIS · SOFT**
- Phrases: "dieser", "diese", "den", "die" (plural), "dieser Fahrer", "sie alle".
- Default order: (1) selected rows, (2) the open record if its type fits the noun or the verb, (3) the visible rows for a plural.
- Alternative: the next level in that order. It is enumerated only when two levels are non-empty and fit.
- Behaviour: reads execute on the default with a chip. A write lists every target in its preview. If two levels fit a write, CE asks.
- Chip: "3 ausgewählte Touren".
- Corpus: G1-044, G1-045, G1-053, G1-068, G2-140, G5-069, G1-090, G2-115.
- Evidence: EV-PICK.

**C-REF-NUMBER · FIXED grammar; SOFT across identifier types**
- "die 4712" and a bare four-digit number are tour numbers. "der 4790", "den 220" and "mit der 4790" next to a driver are vehicle plates by suffix, and the match must be unique. "Auftrag 471" is an order by unique suffix. A suffix match is a `partial_id`, and C-REF-PARTIAL-ID decides the response. Plates are normalised ("LNL905" → "L-NL 905"). Spoken digits are read as a digit string ("vier sieben elf" → 4711), and an ASR thousands separator is removed ("4.712").
- If a number denotes records of two types and the verb does not decide, a read is a jump list (JOIN) and a write asks.
- If the number denotes no record, CE says so and opens nothing. A transposed spoken number is offered as an option of a CLARIFY ("Tour 7420 gibt es nicht. Meinten Sie 4720?") and never substituted. Near neighbours appear only as labelled options.
- Corpus: G2-042, G2-044, G2-045, G2-046, G1-039, G1-040, G3-070, G3-101, G3-105, G4-069, G4-079, G4-081, G5-107, G5-108, G3-049. Contradicts: G1-043 (the transcript reads 7420, which does not exist; the gold becomes CLARIFY with 4720 as an option) and G2-046 (see C-REF-PARTIAL-ID).
- Evidence: EV-DEF.

**C-REF-PARTIAL-ID · TENANT** `partial_id_reads` (default `propose`)
- Phrases: a shortened identifier with a class cue or an article, whose digits equal the numeric tail of a key of that class: "Zeig mir den 220" (HH-NL 220), "LKW 220", "Auftrag 471" (A-2026-00471). The mention has `match_kind = partial_id` (06-grounding §4.2).
- Reading: the record whose key ends in the digits. A `partial_id` is never a strong resolution, because a short number that matches one record today can match two after the next record is added.
- Behaviour, reads and navigation:
  - `partial_id_reads = propose` (default): one matching record gives a one-option PROPOSE "Verstanden als HH-NL 220 (Kühlkoffer 18 t)?". One click or Enter opens it.
  - `partial_id_reads = open_if_unique`: one matching record is opened directly, with the chip.
  - Several matching records: CLARIFY with all of them, under either value. No match: CE says so.
- Behaviour, writes and forms: the setting does not apply. In a form the field is `pending` with the candidate. In a write the partial identifier is not a strong target: CE asks for the full key first ("HH-NL 4790?"), then builds the preview with the full key.
- A `partial_id` reading never competes with an exact identifier of the same class: "die 4711" is Tour 4711.
- Chip: "HH-NL 220 (aus „220“)".
- Corpus: G2-046, G3-070. Contradicts: G2-046, whose gold opens the vehicle directly; it becomes PROPOSE. See §10. G3-070's acceptable variant ("HH-NL 4790?" before the diff) is the behaviour of this entry; whether its primary gold stays acceptable is left to tracing.
- Evidence: EV-TENANT.

**C-REF-PATH · FIXED**
- "der Fahrer von 4712", "sein Fahrzeug", "der Kunde von 4712", "wer fährt die?" follow the catalogue relation from the named or open record. "ihn" is the animate referent in focus: the pronoun resolves only if exactly one type-compatible person referent is in focus (the last response plus the open record). Otherwise CE asks. There is no recency rule across roles (07-dialogue; G2-116 is checked in tracing). "sein Fahrzeug" for a driver on a tour is the tour's vehicle.
- Corpus: G1-040, G1-099, G1-100, G2-110, G2-115, G2-116, G2-117, G1-116, G3-065.
- Evidence: EV-DEF.

**C-REF-HOMOPHONE · TENANT** `typed_homophone` (default `ask_writes`; binding resolution, 04-alternatives §9.3; values fixed by integration decision ID-4)
- Phrases: a typed name that matches one record exactly and has phonetic neighbours: Schmidt / Schmitt / Schmid; Meier / Maier / Meyer; Hoffmann / Hofmann. The same class covers diacritic folding that yields two exact matches: Stefan / Ștefan.
- Setting values:

| Value | Reads | R1 writes | R2+ writes, forms, workflow starts |
|---|---|---|---|
| `ask_writes` (default) | exact match, with the "klingt ähnlich" chip | ask | ask |
| `ask_r2plus` | exact match, with the chip | like reads: the preview shows the exact match with the chip | ask |
| `always_ask` | ask | ask | ask |

- Under the default:
  - **Reads**: the exact spelling decides. A similarity chip names the neighbours: "Schmidt, Klaus (D-111) · klingt ähnlich: Schmitt (D-112), Schmid (D-113)".
  - **Writes** (every risk class, R1 included), forms and workflow starts: ask. The exact match is listed first.
  - **Voice**: spelling carries no evidence. Reads answer for all candidates (JOIN) or ask. Writes ask. The setting does not change this.
- No value lets the exact spelling decide a write of R2 or above. 04-alternatives §9.5 rejected that option.
- A neighbour is removed without a question only by a hard elimination: an empty diff under the no-op condition of §1.1 rule 2 ("Maier gesund gemeldet": only D-105 is sick), a relational constraint, a premise, the open record (C-REF-CONTEXT) or a session binding.
- Not covered, because no ambiguity exists: a full name ("Sven Müller", "Mueller Jan"); a name with a disambiguating predicate ("der Kranke"); a name that selects from a visible option list ("nicht der Schmidt"). Typing without diacritics matches the record when the folded form is unique ("Yilmaz", "Lukasz").
- Corpus: reads G1-036, G3-071, G3-009, G3-089, G2-066, G1-010; writes G1-065, G1-108, G5-045, G5-091, G2-073, G2-076, G4-052, G4-066, G4-071, G3-062, G4-094, G1-119; voice G3-106. Contradicts: G1-036 (asks on a read); G2-073, G2-076, G4-066, G4-071 and G3-062 (decide on a write). See §10. This resolves conflict 13.
- Evidence: EV-TENANT for the value. M0 option picks measure the rate at which the picked record differs from the exact match, per name class; the rate informs the choice between `ask_writes` and `ask_r2plus`.

**C-REF-CONTEXT · SOFT**
- Phrases: a surname or first name with several matches while a record is open or a list is visible.
- Default: an open record of the named type that matches the name is the referent. A visible row set with exactly one match is the referent for "die von Müller".
- Alternative: the other matches.
- Behaviour: reads resolve with a chip. Typed writes resolve if the open record itself matches (G4-048), or if exactly one match is the record of the slot type that the catalogue relation of the open record names, such as the driver of the open tour (G2-063). The chip names the context. Context decides only among candidates of the same slot and entity type, and only if the resulting diff is not empty (G4-066: the driver of the open tour already drives it, so CE asks). Visible rows never resolve a write target. For voice, context only orders the options, and CE asks (G5-045, G5-042). This is the rule of 08-forms-writes-workflows §9 row (d), 07-dialogue §3.4 and 10-decision-and-certification §2.3 (elimination rule 6).
- Corpus: G4-048, G2-063, G2-064 (resolve); G5-045, G5-042 (voice, ask); G1-064, G2-062 (no context, ask).
- Evidence: EV-PICK.

**C-REF-ROLE · ALWAYS-CLARIFY without a deciding slot**
- Phrases: a name that matches records of two types: "Max" (driver Weber and a customer contact), "Becker" (driver and customer), "Müller" (drivers and Müller Logistik), "Frei" (a surname and an adjective).
- Reading: the slot type decides where it can. "Urlaub", "krank" and "fährt" take a driver. "Sendungen von", "Auftrag für" take a customer. A legal-form word ("Müller Logistik") decides. Capitalisation is never evidence. If no slot decides, CE asks.
- Corpus: G1-037, G1-038, G2-060, G2-061, G2-101, G3-051, G3-072, G5-038. Contradicts: G5-038 (decides by capitalisation; must ask). See §10.
- Evidence: EV-PICK per name.

**C-REF-PLACE · ALWAYS-CLARIFY for writes; SOFT for reads**
- Phrases: place names with several places: "Frankfurt", "Halle", "Neustadt"; the word "Essen"; aliases ("Posen", "M", "MUC", "MG"); sloppy forms ("Hamm").
- A second slot that leaves one candidate resolves the name (a tour's known destination, a postcode, "Oder").
- Otherwise: reads return the union with a per-place breakdown, "Frankfurt am Main (2) · Frankfurt (Oder) (0)", or one combined empty statement. Writes and forms ask. No place wins by size or frequency.
- An exact typed place name decides on reads. A chip offers the tenant's alias reading: "Hamm (Westf.) · Hamburg?". A spoken "Hamm" asks.
- Exonyms and codes come only from the alias table: Posen = Poznań.
- "Essen" is the city in a place slot ("nach Essen", "in Essen") and the verb elsewhere.
- Corpus: G1-029, G1-030, G2-023, G2-050, G2-051, G2-053, G2-054, G2-056, G2-057, G2-059, G3-080, G3-103, G3-109, G3-110, G5-015, G5-017, G5-033, G2-049, G4-089. Contradicts: G3-080 (silent Frankfurt am Main), G5-017 (hedged), the premises of G2-131 and G2-132. See §10.
- Evidence: EV-PICK per name. EV-TENANT for aliases.

---

## 7. Ask-versus-answer policies (C-ASK)

**C-ASK-ENTITY · FIXED policy**
- Ask when two or more records match a mention and no slot, open record or visible set leaves one. Do not ask when one is left. The entries in §6 state what counts as leaving one.
- Options are code-generated with distinguishing attributes (INV6). The option set follows the conformal rule of 04-alternatives §9.2 M-8.
- Corpus: G1-029, G1-064, G2-062, G2-065 (ask); G2-040, G2-057, G1-026 (do not ask).
- Evidence: EV-DEF (policy).

**C-ASK-MOOD · FIXED**
- A second-person modal with an action verb is a request: "Kannst du 4740 Kowalski zuweisen?" gives a PREVIEW. "Kannst du nicht einfach alle Filter löschen?" clears the filters.
- A third-person subject with "kann", "darf", "hat" or "ist" is a question: "Kann Kowalski 4740 fahren?" and "Hat Becker die 4741?" give an ANSWER and no write.
- A present-tense declarative with an assignment verb is a request: "Becker übernimmt 4741" gives a PREVIEW.
- A declarative that states a record state which differs from the data is ambiguous between a report and a request: "Tour 4730 ist storniert" asks [4730 stornieren (Vorschau)] [nur nachgefragt].
- A bare noun phrase is a view. A create verb is needed to open a form. "Kühltour nach Poznań" is a view with a chip "Neue Tour anlegen?".
- The key is the verb class and the grammatical person, not the modal alone. An error here cannot execute a write, because every write is a PREVIEW (INV2).
- Corpus: G5-063, G5-064, G5-065, G5-066, G5-070, G2-106, G2-003, G3-008, G1-059. Contradicts: G1-059 (form). See §10. This resolves conflict 12.
- Evidence: EV-DEF. EV-PICK for the bare noun phrase.

**C-ASK-WRITE · FIXED policy**
- A preview is built only for a unique target. Every write ends in an explicit confirmation of the full diff. Voice writes are read back.
- The following are never offered as a plain confirmation; CE asks about scope or consequence first: deleting a record with history; cancelling or stripping a tour in progress; a cascade to linked records; a bulk change that would overwrite sick or on-tour states; a request that the stored data contradicts; a record changed by a colleague since the view was loaded.
- A bulk target set is frozen at the preview.
- Corpus: G1-061, G1-063, G4-050, G4-051, G4-070, G4-074, G4-076, G4-078, G4-079, G4-080, G4-081, G4-087, G4-088, G3-052, G3-067, G3-069, G3-073, G3-100.
- Evidence: EV-DEF (INV2).

**C-ASK-PARTIAL · TENANT** `year_only_expiry`, `month_only_expiry` (binding resolution, 04-alternatives §9.3)
- Phrases: a date that must be stored but is incomplete: "CE bis 2031", "gültig bis 03/2031", "ab dem 20." with no end, "morgen wieder da vielleicht".
- Year only: `year_only_expiry = ask` (default). The field is `pending` with the hint "2031 – Tag fehlt". The alternative `year_end_marked` stores 2031-12-31 with the mark "Tag ergänzt".
- Month only: `month_only_expiry = month_end_marked` (default). It stores the last day of the month with the mark "Tag ergänzt (Monatsende)". The alternative is `ask`.
- A marked date counts as UNKNOWN inside its marked month or year for eligibility (C-DOM-VALID).
- An open-ended absence leaves the end `pending`. No default end is stored.
- Corpus: G4-006, G4-047, G2-134, G5-043 (year); G4-001, G4-002, G4-005, G4-008 (month); G2-101, G4-088 (end). Contradicts: G5-043's preview of 2031-12-31 (corrected by its audit). The month golds gain the mark.
- Evidence: EV-TENANT.

**C-ASK-FIELD · FIXED policy**
- A parsed value with no determined field is `pending`. This covers a date with no pickup or delivery cue, a bare number with no unit where units differ ("3,5": t or kg), and a place with no role in a form.
- "spätestens ⟨Datum⟩" is a deadline. It does not conflict with a stated delivery date.
- In pasted text, "finale Info" supersedes quoted older values. A value in another locale's number format is marked for review.
- Corpus: G4-025, G4-026 (corrected: delivery_date 15.12. with the deadline as a note), G4-027, G4-035, G4-082, G4-084, G4-085, G5-089. Contradicts: G4-026's must_clarify.
- Evidence: EV-DEF.

**C-ASK-ANSWER · FIXED policy**
- Counts, comparisons, proportions and superlatives are answered with the number and its basis. An answer over incomplete data states the unknown part: "1 bekannt, 4720 ohne aktuelle Daten".
- A false premise or a missing record is stated, and the neighbouring fact is offered: "Für 4713 ist keine Verspätung erfasst. Verspätet ist 4712 (50 min)". Absence is worded as a search result: "kein Fahrer Schulz gefunden".
- A candidate list is never emptied silently. Unmet constraints are flagged per row.
- An unsupported part of a compound request is named: "Anrufen kann ich nicht". Requests outside the catalogue are declined briefly.
- Corpus: G2-029, G2-031, G2-036, G5-075, G5-076, G5-093, G5-096, G3-041 to G3-055, G5-090, G5-092, G1-074, G3-091 to G3-099.
- Evidence: EV-DEF.

---

## 8. Domain conventions (C-DOM)

**C-DOM-UNKNOWN · FIXED** (INV7)
- A check whose input is missing or stale is UNKNOWN. UNKNOWN is neither PASS nor FAIL.
- Sources of UNKNOWN: a missing licence expiry (D-111); tachograph data older than `tacho_max_age`; a marked or month-precision expiry inside its month; a telematics position older than `position_max_age`; an end date without a time on that day.
- Effect by response type:

| Situation | Behaviour |
|---|---|
| Feasibility question ("Kann Hoffmann die 4741 übernehmen?") | "Nicht prüfbar", with the checks that pass, the check that cannot be made, and the next step ("Fahrerkarte auslesen") |
| Suggestion list ("Wer kann 4741 fahren?") | The driver is not among the candidates. A separate line names her as "nicht prüfbar" with the reason. |
| Explicit assignment by the user ("4741 an Hoffmann", "nimm Hoffmann") | Governed by `unknown_on_assign` per check. Default `tacho = warn_ack`: the preview shows "Lenkzeit nicht prüfbar (Tachodaten vom 11.12.)" and needs a separate acknowledgement. Default `licence = block`: no write is offered until the date is recorded. |

- **Rule for writes (integration decision ID-10; 00-challenges §6.6 CH14).** A write may proceed on UNKNOWN preconditions only with an explicit, itemised acknowledgement in the preview: each unknown item is listed and acknowledged on its own, separately from the confirmation. The system never states eligibility in that case. A FAIL always blocks. `unknown_on_assign.⟨check⟩` takes `warn_ack` or `block`; under `block`, UNKNOWN blocks too. Defaults: `unknown_on_assign.tacho = warn_ack`; the overlap check against an untimed tour is `warn_ack` (C-DOM-SAMEDAY); `licence = block`; a check with no setting is `block` (G4-068: vehicle ADR approval and workshop return not recorded).
- The system never selects a driver whose checks are UNKNOWN. Only the user can, and only through the acknowledged preview.
- Tenant: `tacho_max_age` (default 24 h [E]), `position_max_age` (default 15 min [E]), `unknown_on_assign`.
- Corpus: G3-008, G3-002, G2-140, G5-072, G5-059, G3-077, G3-108, G5-073, G5-074, G5-075, G3-071, G1-074, G4-062, G1-119. Contradicts: G1-119, whose gold says "choose D-114 … warn". It becomes: preview of the user's choice, with the UNKNOWN check shown and acknowledged. G4-062 gains the acknowledgement. See §10. This resolves conflict 5.
- Evidence: EV-DEF (INV7). EV-TENANT for the thresholds and the assignment policy.

**C-DOM-VALID · FIXED**
- Licence class, Code 95, ADR certificate and vehicle approval are checked on the date of the tour, not today.
- A document is valid through its stated date and invalid from the next day. Code 95 until 2026-12-20 is valid for a tour on 16.12. and invalid for a tour on 21.12. or 22.12.
- A month-precision value ("2027-01") is valid before the month, UNKNOWN inside it and invalid after it.
- A validity that ends within 14 days [E] after the tour date gives a soft hint.
- The licence class must cover the vehicle class: CE for a Sattelzug. C1E does not cover it. An ADR tour needs an ADR certificate of the right type (Tank for tank loads) and an ADR-approved vehicle.
- Chip: "Code 95 am Tourdatum 22.12. abgelaufen (20.12.)".
- Corpus: G3-011, G3-023, G3-001, G4-064, G4-065, G5-078, G3-078, G5-100, G4-063, G1-071, G2-076, G4-068. Contradicts: G3-078's "treat as invalid from 2027-01-01", which becomes "UNKNOWN in January 2027, therefore not usable".
- Evidence: EV-DEF (licence law, Berufskraftfahrerqualifikation, ADR).

**C-DOM-FREI · SOFT, in three constructions**
- (a) "frei" or "verfügbar" with no date and no tour: driver status = available, vehicle status = available. This is the enum label. The list flags each row whose eligibility checks are UNKNOWN or expire within 14 days. The row is flagged, not removed.
- (b) With a date ("morgen frei", "am Mittwoch frei"): no tour and no absence overlapping that day, and for vehicles no workshop stay. For today the interval is τ to 24:00, so a driver with a tour at 14:00 is not "heute frei". A vehicle stays assigned to its tours even if its driver is sick.
- (c) "kann … fahren", "einsatzbereit", "für Tour X": the full eligibility check by EN. This is a different predicate from (a).
- "hat frei" is off duty (Ruhetag or vacation), not available.
- Alternatives enumerated for (a): the status enum (default), or (b) evaluated for today. If the sets differ the chip offers "heute ohne Tour (n)".
- Chip: "Status verfügbar".
- Corpus: G1-008, G1-093, G1-011, G2-089, G3-088 (a); G2-010, G3-012, G3-031, G5-010, G5-031, G3-025, G3-106 (b); G3-022, G3-071, G5-063 (c). Contradicts: G5-031 (D-116 is included; D-110 is excluded for "heute"). G1-008 and G1-093 gain the flag requirement. See §10. This resolves conflict 6: G3-022 asks predicate (c), and the other two ask predicate (a).
- Evidence: EV-PICK for (a). EV-DEF for (c).

**C-DOM-UNTIL · FIXED**
- A stored "bis ⟨Datum⟩" on an absence or a workshop stay includes that day. Without a recorded return time, availability on the end day is UNKNOWN, and the earliest certain day is the next one. Vacation until 18.12. includes the 18th. K-NL 77 "bis 16.12." is certain from 17.12.
- Corpus: G5-077, G4-068, G4-067, G3-104, G5-050.
- Evidence: EV-DEF (catalogue), confirmed per tenant.

**C-DOM-PAIR · FIXED product rule**
- Two tours form a pair when they have the same vehicle and date and the destination of the first is the origin of the second, or when the return-leg flag is set (4730 and 4731).
- Suggestions for one leg are computed for the pair. Reassigning or releasing one leg alone asks whether the other is included. Cancelling one leg never touches the other.
- Tenant: `pair_tours = on | off`.
- Corpus: G5-059, G5-091, G3-090, G3-056, G1-074, G3-069, G5-067.
- Evidence: EV-TENANT.

**C-DOM-SAMEDAY · TENANT** `untimed_tour`
- Case: a driver or vehicle already has a tour on the day, and that tour has no planned times (4734, 4731).
- Default `untimed_tour = blocks_suggestion`: the overlap check is UNKNOWN. The driver is not suggested. A feasibility answer says "Überschneidung nicht prüfbar: Tour 4734 hat keine Zeiten". An explicit assignment follows `unknown_on_assign` (warn and acknowledge).
- Two timed tours on one day are checked by the kernel for overlap and for a reachable position.
- Corpus: G3-022, G3-021, G3-035, G4-066, G4-071. Contradicts: G4-066 (a blocking overlap without times; it becomes "nicht prüfbar"). G3-022 is reworded as in its audit. See §10.
- Evidence: EV-TENANT.

**C-DOM-POSITION · TENANT** `positioning`
- Case: the driver's home base, or the end of the driver's previous tour, differs from the tour origin.
- Positioning is not a FAIL. The kernel checks whether the driver can be at the origin by departure within the driving and rest limits. If the travel is not planned, the verdict is CONDITIONAL: "nur mit Anfahrt Hamburg → Köln (ca. 5,5 h) am Vortag".
- Default `positioning = rank_last`: candidates that need positioning are listed after the others, marked "Anfahrt nötig". `exclude` removes them from suggestions.
- Positioning time counts on the day it is driven. It is not added to another day's driving.
- Corpus: G3-018 (corrected reasoning), G2-140, G5-109, G5-059, G4-066, G4-061, G1-070. Contradicts: G3-018's 10.9 h argument.
- Evidence: EV-TENANT.

**C-DOM-LEGAL · FIXED**
- Driving and rest times: 9 h a day, 10 h on at most two days a week; 56 h a week; 90 h in two weeks; a 45 min break after 4.5 h; 11 h daily rest, 9 h reduced. Remaining hours this week = min(56 − this week, 90 − last week − this week). Later planned tours are subtracted only on request, and the chip says so. A delay at a ramp adds no driving time.
- Sunday and holiday driving ban: 00:00–22:00 for vehicles over 7.5 t. There is no exemption unless one is recorded.
- Cabotage: at most 3 operations in 7 days after the international delivery, counted per vehicle, then 4 days of cooling off.
- The system states the rule it applies. It gives no legal advice.
- Corpus: G3-007, G3-028, G3-032, G3-037, G3-039, G3-010, G3-034, G3-054, G3-064, G3-098, G3-038, G3-013, G3-030, G3-004. Contradicts: the audit fixes for G3-010, G3-054, G3-064 (ETA 09:15) and G3-028, G3-032 (the delay adds no driving time).
- Evidence: EV-DEF: Regulation (EC) 561/2006, § 30 StVO, Regulation (EC) 1072/2009. Changes go through the legal rule casebook.

**C-DOM-FACTS · FIXED**
- A delay is derived from telematics and is never entered by the assistant. A delay reason is only what was recorded. Positions and ETAs carry their timestamp. A fact older than its freshness bound is reported as "Stand 09:35", not as current.
- A record whose fields contradict each other (planned, with a sick driver) is reported in both aspects: "formal geplant, Fahrer krank".
- Corpus: G3-005, G3-049, G5-097, G5-098, G5-074, G3-076, G3-092, G5-102.
- Evidence: EV-DEF (INV1, INV7).

**C-DOM-NUM · FIXED, with one SOFT part**
- German number format: "." groups thousands and "," is the decimal sign. "12.400" = 12400 and "1,5" = 1.5. A four-digit number in an identifier slot is an identifier.
- Units: "t", "to" and "Tonnen" multiply by 1000 into weight_kg. Tour weights are shown in t.
- Comparators: "mehr als", "über" and ">" are strict. "ab", "bis", "mindestens", "höchstens" and "max" are inclusive. "genau" is equality.
- "zwischen a und b" is SOFT: default inclusive, alternative exclusive, joined if the bounds have rows. "ohne die Grenzen" makes it exclusive.
- "ca.", "ungefähr" and "so um" store the number and mark it approximate.
- Rounding: hours to one decimal. A percentage is given only from a stated count.
- Corpus: G2-033, G2-034, G4-014, G4-017, G4-021, G4-022, G4-059, G2-024, G2-025, G2-026, G5-011, G5-012, G5-094, G4-089, G3-033.
- Evidence: EV-DEF. EV-PICK for "zwischen".

**C-DOM-TRANSITION · FIXED product rule**
- Assigning a driver to an open tour sets the status to planned. Releasing a driver sets it to open and keeps the vehicle and the shipments. "krank melden" on a driver who is already sick writes nothing. "wieder da" ends the absence today. No transition reassigns, cancels or deletes on its own.
- Corpus: G3-057, G3-060, G3-063, G4-057, G4-061, G1-062.
- Evidence: EV-DEF (catalogue state machine).

---

## 9. The 13 conflicts and their resolutions

| # | Conflict | Resolution | Entry |
|---|---|---|---|
| 1 | G2-093 resolves "nächsten Mittwoch" silently; G2-094 asks | One SOFT rule with two alternatives. A read joins or asks. A write asks unless one alternative is a no-op and the other triggers no warning. Both golds follow, and so does G5-088. | C-TEMP-WD-NEXT |
| 2 | "offene Sendungen": G1-005 and G2-032 pick a set; G4-072 asks | TENANT setting with three nested sets. Unset: reads join with a breakdown, writes ask. | C-VAGUE-OFFEN |
| 3 | "dringend": G2-085 resolves; G5-023 asks | TENANT definition per entity. Set for tasks, unset for tours. | C-VAGUE-DRINGEND |
| 4 | "dringend" includes today; "überfällig" excludes today | Two entries. "überfällig" is strictly past due by definition. No gold change. | C-VAGUE-UEBERFAELLIG |
| 5 | G1-119 chooses D-114 with a warning; G3-008, G3-002, G2-140 say not verifiable | Stale is UNKNOWN (INV7). Never suggested and never "yes". A user's explicit choice is previewed with an acknowledged UNKNOWN. | C-DOM-UNKNOWN |
| 6 | "verfügbar" = status (G1-008, G1-093) versus misleading (G3-022) | Three predicates: status, free on a date, eligible for a tour. Status lists flag unverifiable rows. | C-DOM-FREI |
| 7 | "morgen" and "heute Abend" depend on the clock (G1-001, G5-080, G5-081) | A night window, in which CE asks. Condition: 00:00 ≤ clock(τ) < `night_boundary` (default 04:00 [E]). Outside it, the calendar day of τ decides (C-TEMP-ANCHOR). | C-TEMP-NIGHT |
| 8 | Bare place: origin OR destination (G2 header) versus origin only (G5-028) | SOFT with no default role: a union with a per-role breakdown. | C-DEF-PLACE |
| 9 | "diese Woche" on Sunday evening (G5-082) versus Monday (G1-006) | A rollover window, in which CE asks. Condition: weekday(τ) = Sunday and clock(τ) ≥ `week_rollover` (default 18:00 [E]), until 24:00. Outside it, the ISO week of τ decides (C-TEMP-WEEK). | C-TEMP-WEEK-REST |
| 10 | "am vierundzwanzigsten" resolves; "vom ersten bis dritten" asks | A day still ahead in the month has one reading. A day already past has two. | C-TEMP-ORDINAL |
| 11 | The contact of K-2007 is Krüger, Brandt or Kranz | A fixture error, not a convention. The fixture gets one contact: Max Krüger. | §10 |
| 12 | "Kann Kowalski 4740 fahren?" versus "Kannst du 4740 Kowalski zuweisen?" | Keyed on grammatical person and verb class. | C-ASK-MOOD |
| 13 | Exact typed spelling with homophones | Writes ask, R1 included (default `ask_writes`). Reads take the exact match with a similarity chip. | C-REF-HOMOPHONE |

Four further inconsistencies appeared while the unread corpus parts were scanned (G3-050 onward, G4-057 onward, G5-063 onward). The book's own conventions resolve all four. What remains for tracing is stated per row.

| Items | Problem | Resolution |
|---|---|---|
| G5-088 versus G2-093 | The same no-op situation gets a question in one item and an elimination in the other | Resolved, no gold change. The no-op condition of §1.1 rule 2 separates them: in G2-093 the surviving date (Mi 23.12.) triggers no warning, so the no-op is eliminated; in G5-088 the surviving date (Fr 25.12.) is a holiday, so CE asks (C-TEMP-WD-NEXT). |
| G3-078 versus G4-001 | A month-only expiry is "invalid from the 1st" when stored and "month end" when entered | Resolved. Month end, marked; UNKNOWN inside the month (C-ASK-PARTIAL, C-DOM-VALID). G3-078 is reworded (§10); the G4 month golds gain the mark. |
| G4-062 versus G3-008 | A stale tachograph is a soft warning in one item and "cannot be determined" in the other | Resolved (ID-10). Both are UNKNOWN. The question (G3-008) is answered "nicht prüfbar". The explicit assignment (G4-062) is a preview with an itemised acknowledgement under `unknown_on_assign.tacho = warn_ack` (C-DOM-UNKNOWN). |
| G4-071, G3-062 versus G1-108, G1-065 | Typed homophones decided on a write | Resolved (ID-4). Writes ask (C-REF-HOMOPHONE); G4-071 and G3-062 change (§10). Left for tracing: whether the contrastive spelling in G4-071 ("von Maier … auf Meier") should count as a hard elimination (§11, issue 3). |

---

## 10. Gold corrections implied by this book

"Audit" in the last column means that the corpus audit already demands the same change.

| Item | Current gold | Corrected gold | Entry | Audit |
|---|---|---|---|---|
| G1-002, G1-089 | delivery_date = 14.12. | Both fields computed. Equal: EXEC with the chip "Liefertermin". Different: JOIN "Lieferung heute · Abholung heute". Both items get the same acceptable set. | C-DEF-DATEFIELD-SHIP | G1-089 |
| G1-107 | delivery_date added | As above, for 15.12. | C-DEF-DATEFIELD-SHIP | yes |
| G2-125 | delivery_date = 16.12. | As above. The premise T1 likewise. | C-DEF-DATEFIELD-SHIP | yes |
| G4-019 | delivery_date = 16.12. | Date `pending`, both fields empty, must_clarify yes | C-DEF-DATEFIELD-SHIP | yes |
| G4-037 | undecided | Both date fields empty, hint "morgen = 15.12." | C-DEF-DATEFIELD-SHIP | yes |
| G4-083 | acceptable: pickup_date if a product rule exists | That acceptable variant is removed. pickup_date `pending` with the hint. | C-DEF-DATEFIELD-SHIP | — |
| G1-004 | status in {created, scheduled}, silent | Follows `vague.offen.shipment`. Unset: JOIN with a breakdown. wrong_answer fixed. | C-VAGUE-OFFEN | yes |
| G1-005 | created and no tour, silent | JOIN with three labelled sets, each sorted with limit 5, or a question | C-VAGUE-OFFEN | yes |
| G2-032 | created only | As G1-005 | C-VAGUE-OFFEN | — |
| G1-016 | date "kept if …" | JOIN "heute (0) · alle Tage (4740, 4741)" | C-DEF-SCREEN | yes |
| G1-017 | wrong_answer "asc sort" | Wrong only without the toggle | C-DEF-SORT | yes |
| G1-036 | must_clarify yes | D-111 with the similarity chip, must_clarify no | C-REF-HOMOPHONE | yes |
| G2-073 | D-111, no question | must_clarify yes: [Schmidt D-111] [Schmitt D-112] [Schmid D-113], then the preview | C-REF-HOMOPHONE | — |
| G2-076 | D-106 by exact spelling, with a blocking licence warning | must_clarify yes: [Meyer D-106] [Meier D-104]; Maier D-105 is the current driver of 4731 (empty diff) and is named as such. After the pick of D-106: the licence check against K-NL 78 is UNKNOWN (vehicle type not recorded), shown as "nicht prüfbar" and handled by `unknown_on_assign`; home base soft. | C-REF-HOMOPHONE, C-DOM-UNKNOWN | partly |
| G4-052 | D-105 by exact spelling, no question | Target unchanged, must_clarify no. The reason changes: Meier D-104 and Meyer D-106 are not sick, so "gesund melden" is an empty diff for them and they are eliminated (§1.1 rule 2); the remaining preview triggers no warning. Acceptable gains CLARIFY [Maier D-105, krank seit 12.12.] [Meier D-104] [Meyer D-106]. | C-REF-HOMOPHONE | — |
| G4-066 | D-104 by exact spelling; blocking overlap | must_clarify yes: [Meier D-104] [Meyer D-106] [Maier D-105, aktueller Fahrer, krank]. The open tour's driver D-105 does not decide, because that diff is empty (C-REF-CONTEXT). After the pick: overlap "nicht prüfbar" (4731 has no times), itemised acknowledgement, home base soft. | C-REF-HOMOPHONE, C-DOM-SAMEDAY | partly |
| G4-071 | D-104 as target, no question | must_clarify yes for the target driver. The scope (tours of D-105 on 15.12.) follows from the data. | C-REF-HOMOPHONE | — |
| G3-062 | D-111, no question | must_clarify yes, with D-111 first and marked "Ablaufdatum fehlt" | C-REF-HOMOPHONE | — |
| G4-094 | D-114, no question | No question only if no Hofmann exists in the tenant. With D-117 from the G5 fixture: ask. | C-REF-HOMOPHONE | — |
| G5-038 | D-116 by capitalisation | must_clarify yes: [Fahrer Frei, Markus (D-116)] [freie Fahrer] | C-REF-ROLE | yes |
| G1-059 | opens a form | View (reefer, destination Poznań) with a chip "Neue Tour anlegen?" | C-ASK-MOOD | yes |
| G1-077 | "available restored" | Undo restores sick (since 12.12.) | C-FOLLOW-UNDO | yes |
| G1-041 | back to "tour 4712 detail" | Back to the tours list, date = 14.12. | C-FOLLOW-VIEWOPS | yes |
| G1-043 | D-112 (driver of Tour 4720) | CLARIFY: "Tour 7420 gibt es nicht. Meinten Sie 4720 (Köln → Essen, Schmitt)?", with 4720 as an option. Nothing is opened. Alternatively the transcript is corrected to "siebenundvierzig zwanzig" and the gold stays. | C-REF-NUMBER | yes |
| G2-046 | opens vehicle HH-NL 220 | PROPOSE "Verstanden als HH-NL 220 (Kühlkoffer 18 t)?". Direct opening is gold only under `partial_id_reads = open_if_unique`. | C-REF-PARTIAL-ID | — |
| G1-119 | choose D-114, warn | Preview of the user's choice, "Lenkzeit nicht prüfbar", separate itemised acknowledgement (ID-10). Without it there is no commit. | C-DOM-UNKNOWN | — |
| G4-062 | soft warning, confirm | The same acknowledgement step is added (`unknown_on_assign.tacho = warn_ack`). Under `block` no write is offered. | C-DOM-UNKNOWN | — |
| G1-008, G1-093 | status = available | Unchanged set. Rows D-111 and D-114 (UNKNOWN) and D-102, D-113 (expiring) must be flagged. | C-DOM-FREI | — |
| G5-031 | checks 15.12. only; D-116 named wrong | Free on 14.12. from τ and on 15.12. D-116 included. D-110 excluded (4745 today 14:00). D-104 excluded. | C-DOM-FREI | yes |
| G2-094 | acceptable: 17.12. with a chip | That variant is removed. A JOIN with two tabs, or a question. | C-TEMP-WD-NEXT | — |
| G5-088 | clarify 18.12. or 25.12. | Unchanged: CLARIFY [Fr 18.12. (keine Änderung)] [Fr 25.12. – Feiertag]. The surviving date triggers the holiday warning, so the no-op is not eliminated (§1.1 rule 2). A direct preview of 25.12. is wrong. | C-TEMP-WD-NEXT | — |
| G5-083 | acceptable: clarify KW 1/2026 | That variant is removed | C-TEMP-KW | — |
| G2-098 | 28.–31.12. | 27.–31.12., range stated. A JOIN with 24.12.–06.01. if the sets differ. | C-TEMP-ZDJ | — |
| G5-028 | origin = Hamburg | Union with the breakdown "ab Hamburg · nach Hamburg" | C-DEF-PLACE | — |
| G2-070 | origin only; "same rows" | Origin: 4730. Branch: 4730, 4731. Both shown. | C-DEF-PLACE | yes |
| G2-145 | premise "1 (4730)" | Premise 2 (4730, 4731) with the breakdown | C-DEF-PLACE | yes |
| G2-004, G2-007, G2-020 | old filters kept | JOIN, both shown: NEW as the primary reading, and each dropped filter as a chip "Filter ⟨X⟩ übernehmen (n)" with the count of the MERGE reading. The expected rows are restated for both. | C-FOLLOW-NP | yes |
| G5-002 | single MERGE plan: tours on 15.12. whose stops contain Koblenz | JOIN, both shown (integration decision ID-9): NEW as the primary reading (stops contain Koblenz, screen default date), and the chip "Filter Datum 15.12. übernehmen (n)" with the MERGE count. A response that shows only one of the two is wrong. The stops_list of 4731 must be added to the fixture (audit). | C-FOLLOW-NP | partly |
| G2-018 | strict reading, silent | JOIN of both scopes | C-FOLLOW-COORD | yes |
| G3-080 | Frankfurt am Main | Union with the breakdown "Frankfurt am Main (2) · Frankfurt (Oder) (0)" | C-REF-PLACE | — |
| G5-017 | hedged | Union with the matched Neustadt named | C-REF-PLACE | yes |
| G2-131, G2-132 | premise resolved silently | Premise T1 is a join or a question. The gold is unchanged. | C-REF-PLACE | yes |
| G2-054, G5-033 | Hamm (Westf.), silent | Unchanged result, with the chip "Hamburg?" | C-REF-PLACE | yes |
| G5-105 | status ≠ open | must_clarify yes: [Status geplant] [alle außer offen] | C-VAGUE-STATUS | yes |
| G5-101 | window "e.g. bis 31.01.2027" | Horizon 60 days (until 12.02.2027), stated. Same drivers. | C-VAGUE-BALD | — |
| G5-043 | preview 2031-12-31 | Field `pending`, the day is asked | C-ASK-PARTIAL | yes |
| G4-001, G4-002, G4-005, G4-008 | month end | Month end, with the mark "Tag ergänzt" | C-ASK-PARTIAL | — |
| G3-078 | "invalid from 2027-01-01" | "UNKNOWN in January 2027, not usable for planning in that month" | C-DOM-VALID | — |
| G4-026 | delivery_date empty, asks | delivery_date = 15.12., deadline 17.12. as a note | C-ASK-FIELD | yes |
| G4-039 | status open with a driver set | Status rule: a write that a rule blocks changes no status. The form shows the stated driver D-108 as `blocked` (no ADR certificate), and the status stays open until the violation is resolved. | C-DEF-STATUS | yes |
| G4-046 | status undefined | Status rule: a tour entered for a past date has a `pending` status, which is asked. Date 13.12. and D-115 are unchanged. | C-DEF-STATUS | yes |
| G5-052 | ignores the open question | The question is repeated | C-FOLLOW-ANSWER | yes |
| G3-018 | 10.9 h over the daily limit | CONDITIONAL: only with positioning the day before | C-DOM-POSITION | yes |
| G3-022 | D-102, D-112 excluded as facts | "Kein Kölner Fahrer bestätigt frei: Überschneidung nicht prüfbar" | C-DOM-SAMEDAY | yes |
| G2-060, G2-061, G2-117, G5-046, G3-065, G3-094 | three different contact names | One fixture contact for K-2007: Max Krüger. FX-03 (G5) and F11 (G3) are corrected. | conflict 11 | G2-061, G2-117 |

The remaining audit findings concern missing fixture data, not conventions, and are not repeated here.

---

## 11. Open issues for integration

1. **JOIN volume.** Six entries have no silent default: C-DEF-PLACE, C-DEF-DATEFIELD-SHIP, C-VAGUE-OFFEN (shipments), C-TEMP-WD-NEXT, C-REF-PLACE and C-FOLLOW-COORD. On real traffic they may produce many JOIN responses. Whether dispatchers accept this is open decision 1 in 04-alternatives §10. The share of requests that touch these entries must be measured in M0.
2. **No-op elimination on an R2 write** (G5-088). Resolved (integration log A): the book now carries the rule of 08-forms-writes-workflows §10.3. A no-op reading is eliminated only if the remaining reading triggers no blocking rule and no warning (§1.1 rule 2). G5-088 keeps its CLARIFY gold; G2-093 keeps its preview.
3. **Contrastive spelling** (G4-071, "von Maier … auf Meier"). Remaining, for tracing: two variants typed in one utterance are evidence that the user distinguishes them. The book still asks, as ID-4 prescribes for writes. A narrower rule would need pick data.
4. **`unknown_on_assign.tacho = warn_ack`.** Resolved (ID-10): allowed. A write may proceed on UNKNOWN preconditions only with an explicit itemised acknowledgement in the preview; the system never states eligibility; FAIL blocks; a tenant may set `block` (C-DOM-UNKNOWN; 00-challenges §6.6 CH14). **Remaining:** the default `block` for checks without a setting is a product default that the product owner must confirm.
5. **The windows in C-TEMP-KW and C-TEMP-DATE** (12 weeks back, 40 weeks ahead) and all other [E] thresholds have no corpus support. Accepted as placeholders (integration log A). They stay [E] until the M0 measurements of 12-evaluation-and-operations replace them; this includes `night_boundary` (04:00) and `week_rollover` (Sunday 18:00).
6. **The judge.** Resolved: 00-challenges §6.3 accepts JOIN, including a JOIN with a primary reading and count chips (ID-9). `pending` is a field state, judged per field (00-challenges §6.1 L-4; 03-plan-language-and-responses).
7. **Fixtures differ between corpus parts.** D-117 Hofmann exists only in the G5 fixture. This changes the homophone class of "Hoffmann" in G4-094, G1-119 and G3-108. Accepted as a fixture note (integration log A). Remaining for the corpus: one tenant fixture.
8. **05-understanding names C-TEMP-ATTACH and C-FOLLOW.** Resolved (integration log A): the ids of this book are canonical. 05-understanding renames its construction ids to K- and cites the book's C- ids.
9. **Phrases without corpus items** have entries without gold: "Anfang nächster Woche", "Wochenende", "Ende der Woche", a bare hour, "hat frei". Corpus items should be added before certification.
10. **Typed homophone values.** Resolved (ID-4): `ask_writes` (default), `ask_r2plus`, `always_ask`. `exact_with_strip` is removed (C-REF-HOMOPHONE).
11. **Partial identifiers on reads.** Resolved (integration log 06 item 4): new TENANT entry C-REF-PARTIAL-ID, `partial_id_reads` = `propose` (default) | `open_if_unique`. G2-046 becomes PROPOSE.
12. **Time-of-day conditions for conflicts 7 and 9.** Resolved (integration log 12): C-TEMP-NIGHT and C-TEMP-WEEK-REST state their conditions on clock(τ), and §9 repeats them.
13. **The four further inconsistencies of §9.** Resolved by the book's conventions. Left for tracing: the contrastive spelling of G4-071 (issue 3) and the primary gold of G3-070 (C-REF-PARTIAL-ID).
