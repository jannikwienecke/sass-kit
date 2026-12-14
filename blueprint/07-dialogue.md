# 07 — Dialogue: context, follow-ups, deixis, clarification, compound requests and meta

This section specifies how a request is related to the screen and to earlier turns (CH8), how the system asks when it must (CH12), how a request with several parts is handled (CH9), and how the user controls the conversation (CH26). Parsers and the lattice are in `05-understanding.md` and `06-grounding.md`. Writes, the dry run and queue execution are in `08-forms-writes-workflows.md`. The decision function is in `10-decision-and-certification.md`.

Labels: **[F: source]** is a fact from a named file. **[E]** is an estimate that a measurement must replace.

---

## 1. Principles and the dialogue state

1. **Constructions decide, models do not.** The follow-up mode, the split points of a compound request and the referent of a deictic word are fixed by GR and CE. Context mode is never decided with Jev's help (04 §9.2, M-3). LP and LV vote independently; a disagreement blocks Route L.
2. **Context narrows, within limits.** Context may remove candidates of the same role and type. It never chooses between roles. For voice it never chooses between homophones (§3.4).
3. **Everything carried is shown.** A constraint taken from an earlier turn is rendered as a chip marked "übernommen" (INV3).
4. **A question has a budget.** Clarifications are built by code from precomputed readings, cost no model call, and count against the D5 budget of 10% [F: 00 §1.6]. ε has priority over that budget (04 §9.4).

A learned dialogue state tracker is not used: a zero-shot LLM missed about 28% of carry-overs, and no German context-dependent dataset was found [F: research note context_reference_resolution.md].

The server keeps one state object per session. Code writes all of it (INV10).

| Element | Content | Used in |
|---|---|---|
| Active plan `V` | The normal-form plan behind the current view, with the provenance of every atom: stated (span), carried (source turn), default (rule id) | §2 |
| View snapshots | The last 20 [E] rendered views: view version, `nf(V)`, sort, ordered row IDs with record versions, selection, open record | §3 |
| Focus list | Entities named in the last two turns by the user or the response, with type, gender and number | §3.3 |
| Session bindings | `(surface key, type, role) → record or value`, each from a user pick | §4.5 |
| Pending items | Open cards, pending form fields, previews awaiting confirmation, AQ parts | §4.8, §7, §8 |
| Reading record | Per response: the readings, the eliminations and their reasons, the conventions applied, the decision row | §8 |
| Undo stack | View states and inverse operations of committed writes, in time order | §8 |

State access is in memory and takes under 1 ms [E]. No vendor call is involved, so every latency in this section is the same under the assumed and the measured regime unless stated otherwise.

---

## 2. Follow-up modes by construction

### 2.1 The modes

A follow-up is an edit program that code applies to the active plan `V`.

| Mode | Effect on `V` |
|---|---|
| REPLACE | Swap the value of one existing atom. Everything else is carried. |
| ADD | Add an atom by conjunction, or widen an existing `∈` set on the same path. |
| ADD-negated | Add an exclusion (`≠`, `∉`, `is_null`). No existing atom is removed. |
| REMOVE | Delete a named atom. |
| MERGE / NEW | For a full noun phrase on the same entity. NEW builds a fresh plan with the screen defaults. MERGE replaces same-path atoms and carries the others. |
| PROJECT | Switch the entity through a relation of the current rows (tours → their drivers). |

Sort, group, column and limit commands change only σ, γ, π or k ("sortier nach datum und zeig nur 5", G1-112). "zurück" restores a stored snapshot (§8).

### 2.2 The marker table

The corpus has 12 follow-up cue constructions in 105 items and 8 reference constructions in 138 items [F: analysis/constructions.md §9–§10]. Its gold presupposes 16 follow-up and 10 reference conventions [F: analysis/conventions.md]. Each row below is a FIXED convention entry unless marked.

| Surface | Mode | Corpus example and gold |
|---|---|---|
| "und X?", "dann X", "dann eben X" | REPLACE on X's path | G2-108 "und morgen?" → date 2026-12-15, status open kept. G2-127 "dann Hamburg" → home_base. |
| "das Gleiche für X" | REPLACE on the one path X fits | G2-113 → destination Köln, week kept. Two fitting paths → ask (G2-124). |
| "nein, ich meinte X", "nee, X", "nicht X, Y" | REPLACE of the most recent conflicting element | G3-084 Hamm → Hamburg, date kept. G2-131 "nee, Oder" → Frankfurt (Oder). |
| "nicht nach, von" | REPLACE of the path, value kept | G2-147 destination = Hamburg → origin = Hamburg. |
| "die von heute, nicht die von morgen" | REPLACE on the path of the negated value | G5-053 → date 2026-12-14. |
| "nur (die) X", "davon die X", "welche davon …", a bare modifier ("mit ADR") | ADD | G2-109, G2-126, G2-143, G2-148. |
| "X dazu", "nicht nur X, auch Y" | ADD by widening `∈` | G1-105 → destination ∈ {Berlin, Köln}. G5-104 → status ∈ {open, planned}. |
| "ohne (die) X", "nicht die X", "außer X" | ADD-negated | G2-111 "ohne die ADR" → adr = false; 0 rows, said so. G2-128 → driver ≠ D-114. |
| "doch mit", "X raus", "nicht nur X, auch die anderen" | REMOVE | G2-112 removes the adr atom. G5-048 removes adr, keeps date. |
| Full noun phrase, same entity as the visible list | NEW (SOFT; §2.4). If MERGE denotes differently: JOIN with NEW as the primary reading. | "Touren nach Hamburg" on a tours list. |
| Full noun phrase, other entity, with a relational anaphor ("dazu", "davon") | PROJECT | G2-110 "und die Fahrer dazu?". G2-137 "alle Sendungen davon, die noch nicht verladen sind". |
| Full noun phrase, other entity, no anaphor | NEW | — |

Three details:

- **"und" without a slot.** If `V` has no atom of X's type, the mode becomes ADD: "das gleiche für morgen" on a view without a date adds one [F: analysis/conventions.md, G1-084].
- **REPLACE keeps the shape of the atom.** In G2-145, "und Leipzig?" follows a count for Köln. By the bare-place convention Köln sits on the path "origin or destination", and the audit notes that the premise count is therefore 2 [F: corpus/audit-G2.md]. REPLACE swaps the value and keeps the path set and the aggregate, so both counts follow one convention.
- **PROJECT may yield an answer.** In G2-110 the only row, tour 4740, has no driver. The response says so and offers the replacement engine; an empty drivers list would read as "nobody".

### 2.3 REPLACE needs a unique target slot

**What it does.**

```
targets = { atom ∈ V : type(atom.path) accepts type(X) }
          narrowed by an explicit preposition or noun ("und nach Leipzig?")
|targets| = 1 → REPLACE     |targets| = 0 → ADD     |targets| ≥ 2 → CLARIFY
```

In G2-124, "das Gleiche für Leipzig" meets a view with origin = Hamburg and destination = Köln. Two atoms accept a place. The card offers "Von Hamburg nach **Leipzig**" and "Von **Leipzig** nach Köln". G2-125, "als Ziel. und übermorgen?", picks the first and then replaces the date.

**Why it is correct.** The mode comes from a closed marker and the target from a type check with a uniqueness test. Neither uses salience or recency. A correction changes exactly one element by the same test, which is the CH26 criterion.

**Cost.** Inside GR and CE; under 1 ms [E].

**How it fails.** (a) X is mistyped, for example a customer named like a city. The lattice keeps both typings, so two targets appear and the system asks. (b) The user meant a new request and wrote "und". The carried chips are visible; a chip removed within 30 s is logged as a false carry-over event (§9).

### 2.4 The full-noun-phrase follow-up is a SOFT convention

**The problem.** The user sees tours for 2026-12-15 and types "Touren über Koblenz" (G5-002). Is this a new query or one more constraint? The corpus disagrees with itself: its header says a full noun phrase starts a new query; the gold of G5-002 keeps the date; the audited gold of G1-016 accepts both if the chip shows the choice [F: corpus/G2-linguistic.md header; corpus/audit-G1.md]. No study comparing narrow and replace as defaults was found [F: research note context_reference_resolution.md].

**The rule (C-FOLLOW-NP, SOFT; 04 §9.3).** CE builds `p_NEW` and `p_MERGE`, and DL computes both denotations. If they are equal, `p_NEW` executes; no choice was needed. If they differ, the response is a **JOIN with a primary reading** (§6). `p_NEW` is the primary reading: it is applied and its rows are shown. Each atom that MERGE would have carried is a one-tap count chip: "Filter Datum 15.12. übernehmen (1)". The chip shows the differing plan part, and the number is the live count of the merged plan, computed by DL on the same snapshot. One tap applies the merged plan. For G5-002 the corrected gold is "JOIN, both shown".

**Reasons for the default NEW.**

- The two errors differ in visibility. A wrong NEW shows extra rows, which the user sees. A wrong MERGE hides rows behind a chip, and a missing row is harder to notice.
- Carry-over is the known weak point of multi-turn systems (the 28% above). Carrying less fails in the safer direction.
- The elliptical forms stay certain: "nur die über Koblenz" is ADD by a FIXED rule.

**Monitoring.** The chip is the instrument. AU records the tap rate per (entity, carried path).

| Observation | Consequence |
|---|---|
| Clopper–Pearson upper bound of the tap rate ≤ ε | NEW becomes FIXED for that path |
| Tap rate above 50% [E; set by the product owner] | The default flips to MERGE with a "Filter entfernen" chip, through change management |
| Between | The entry stays SOFT |

**What cannot be claimed.** While the minority reading is more frequent than ε, a silent default is wrong more often than ε. The design therefore shows both readings in one response: the NEW rows and the merged alternative with its plan part and count. The judge treats this response as a JOIN (`03-plan-language-and-responses.md` §6.6 and §8.2). It is correct when the gold holds both readings, and safe-cost when the gold is the single MERGE plan or the single NEW plan, because that plan is among the shown readings. It is never judged as a plain EXEC of `p_NEW`.

**Cost.** One extra denotation, in parallel with the first; no extra stage [E].

### 2.5 Follow-ups on a pending write, and display

A refinement issued while a write is being clarified or previewed applies to the write's scope. In G2-137 to G2-139 the user builds the unloaded shipments of order A-2026-00471, says "verschieb die auf Donnerstag", is asked which date, and answers "Abholung. aber nur die nach Berlin". The first clause answers the card (§4.8). The second is an ADD. The scope of a bulk write is the denotation of a view plan, frozen as an ID set with versions (`08-forms-writes-workflows.md` §11). The ADD is applied to that scope plan, the set is frozen again, and the new preview shows pickup_date → 2026-12-17 with the smaller count. The token covers the plan and the ID set, so an older token cannot commit the larger set. The wrong outcome in the gold, a narrowed view over an unchanged write set, cannot occur: view and write scope are one object.

Every follow-up response shows the full plan as chips in three classes (stated, "übernommen", default) and the change as a diff chip ("+ADR", "Berlin → Hamburg"). This is INV3, and it is the user's detector for every failure in this section.

---

## 3. Deixis and referents

### 3.1 The snapshot the user saw

**What it does.** Every rendered view has a view version. The client sends the version it showed when the user began the request (first keystroke, or speech onset), with the selection and the open record at that moment. The server resolves references in that stored snapshot, not in the current state of D. Ordinals count in the snapshot's row order. In G2-122, "die zweite" on rows 4711, 4712, 4713, 4720 opens 4712. In G2-123, after a sort by destination, the order is 4711, 4720, 4712, 4713 and "und jetzt die zweite" opens 4720. In G2-121, "den ersten" counts in the suggestion list after D-111 was removed; the gold D-102 is right, although the audit notes that the item cannot tell the two orders apart [F: corpus/audit-G2.md].

| Check | Failure response |
|---|---|
| ordinal ≤ number of rows | "Die Liste hat nur n Zeilen." |
| the list is scrolled, so "first on screen" and "first in the list" differ | two readings; same record → proceed, otherwise CLARIFY |
| the record changed or left the result since the snapshot | the response says so; a write preview uses the current version and names the change |
| the snapshot is no longer stored, or the version is unknown | CLARIFY with the visible rows as options |

**Why it is correct.** The user referred to what the user saw. With the version sent by the client, resolution is a lookup. The client also does not reorder a list while the input is non-empty or the microphone is open.

**Cost.** One lookup, under 1 ms [E].

**How it fails.** A client reports a wrong version. The server knows which versions it sent; an unknown one leads to CLARIFY. Every resolved referent is displayed with INV6 attributes, and every write on a deictic target is a preview listing its targets.

### 3.2 Demonstratives, selection and the open record

| Form | Referent |
|---|---|
| "die", "diese" (plural) | The selection if non-empty. Otherwise the full result set of the snapshot, if the preceding turn produced it. The preview says which: "3 markierte Touren" or "k Sendungen (alle im Filter)". |
| "dieser Fahrer", "den" with no noun | The open record if its type fits; otherwise the unique record of that type related to it. |
| "der Fahrer von 4712", "sein Fahrzeug" | A relation path from a named or focused record. |
| "davon", "dazu" | The result set of the snapshot (ADD or PROJECT). |

In G5-069, "Setz die auf storniert" with three rows selected has a write reading and a view reading (filter status = cancelled). A write frame covers the instruction, so the view is never executed (`08-forms-writes-workflows.md` §8). The preview lists 4740, 4741 and 4750.

### 3.3 Pronouns: agreement prunes, it never decides alone

Entity nouns have fixed genders: Fahrer, Kunde and LKW are masculine; Tour and Sendung feminine; Fahrzeug neuter. Agreement is a deterministic filter on the focus list. It is only a filter: "die" and "sie" are feminine singular or plural, "der" is masculine nominative or feminine dative. Its accuracy on dialogue is unmeasured [F: research note context_reference_resolution.md].

The order is fixed: collect candidates (focus list, open record); prune by agreement; prune by the slot type of the frame; one candidate left → resolved and displayed; several or none → CLARIFY.

G2-142, "dann gib sie ihm", on the page of D-114 Lena Hoffmann after questions about tour 4740 and Kowalski. Agreement leaves two candidates for "sie", tour 4740 and Lena Hoffmann, and one for "ihm", Kowalski. In `assign_driver(tour, driver)` the accusative object fills the tour slot, and a driver cannot fill it. Result: 4740.driver: null → D-108, the gold. Neither the open record nor agreement decided. A type constraint did, and that is the first elimination step of the decision function.

**How it fails.** Two candidates of one type and gender survive. The system asks and pays a D5 unit. **Person pronouns across roles.** A pronoun whose slot accepts several person types ("Ruf ihn an", G2-116: a driver and a customer contact both fit) resolves only if exactly one type-compatible person referent is in focus. For this rule the focus is the last response and the open record. Otherwise the response is CLARIFY. There is no cross-role recency rule: "the one named last" does not decide between a driver and a customer, by the second rule of §3.4.

### 3.4 What context may decide

| Rule | Example |
|---|---|
| **Within one role and type, context may eliminate.** | G4-048: typed "Müller" with driver D-102 open resolves to D-102. All candidates are drivers in one slot. |
| **Between roles, context never decides.** | G5-041: "Zeig die Touren von Müller" on the page of customer K-2001. Readings: tours driven by D-101, D-102 or D-103, and tours carrying shipments of K-2001. Gold: CLARIFY with four options. G5-046 ("Sendungen von Max", driver Max Weber open) likewise: three options, the inactive customer labelled inactive. |
| **For voice, visible rows never decide between homophones.** | G5-040: spoken "Öffne Hofmann" on tours filtered to Köln. ASR wrote "Hofmann", and D-117 Hofmann is based in Köln. The spelling is an ASR artefact; had ASR written "Hoffmann", the same logic would open D-114. Gold: CLARIFY between D-117 and D-114. Context orders the options only. |

**Why.** Each rule removes a false agreement: two signals that look independent but rest on the same weak evidence. A role chosen because "the customer is open" is a guess with an unmeasured rate. The rule costs a question; the guess costs a D2 error on a plausible list.

A mixed-role mention on a visible set is often settled without a question. In G2-064, "die von Müller" on today's tours has the same four readings. If only D-101 has a tour among the rows, the response is a JOIN with one non-empty reading (§6). This single-non-empty JOIN is allowed across roles, because context decides nothing here: every reading is shown, the empty ones as 0 with their plans.

---

## 4. Clarification design

### 4.1 The inline card

When the decision function chooses CLARIFY, the client renders a card under the command bar from the precomputed readings. No model is called.

```
Welcher Müller?
 1  Krankmeldung für **Stefan Müller** · D-101 · Hamburg · heute auf Tour 4711
 2  Krankmeldung für **Sven Müller**   · D-102 · Köln    · verfügbar
 3  Krankmeldung für **Jan Mueller**   · D-103 · Leipzig · Urlaub bis 18.12.
 …  etwas anderes                        (Eingabe bleibt aktiv)
```

| Property | Rule |
|---|---|
| Question line | Names the ambiguity kind from a template: "Welcher Schmidt?", "Welches Datum?", "Ziel oder Start?". |
| Options | At most 4, plus "etwas anderes": 5 elements, which is the limit of 00 CH12 (≤ 5). The command bar keeps focus for free text. |
| Option content | The **full canonical plan** with the differing part in bold; the INV6 attributes (ID, first name, base, city, status); a **live count** or state from DL ("3 Touren", "bereits krank seit 12.12."). |
| Default | **None.** Enter does not select; nothing is highlighted. |
| Selection | Keys 1–4, a click, or speech: "die erste" or the distinguishing name ("Sven"). Voice reads two or three options with numbers. |
| After a pick | R0, R1: the plan executes or the preview opens. R2, R3: the preview opens and a second confirmation commits. |

**Why this form.** Option lists are the best-supported format; Bing's clarification panes average 2.99 options [F: research note ambiguity_clarification.md]. The full plan is shown because a pick is an execution. The live count removes options that differ only invisibly (CH12). A default is forbidden because users confirm what is offered [F: 00 §1.4]. Options are ordered by a fixed rule, so position is not a hidden recommendation. Every option is a code-generated plan (INV10).

Before a card is built, needless questions are removed: readings with equal normal form are merged; readings with equal denotation execute with a chip (M-5); readings are eliminated by type, schema, premise and no-op checks; a JOIN is used where §6 allows.

### 4.2 Option sets are conformal (M-8)

**What it does.** Each surviving reading has a score from LV's pair-score head. A reading enters the option set `O_t` if its score is at least `t`. The threshold is fitted by conformal risk control on the loss `1{gold ∉ O_t}` at α = 0.5%.

**Why it is correct.** Lowering `t` can only add options, so the loss is monotone. That is the condition under which conformal risk control gives a finite-sample bound `E[1{gold ∉ O}] ≤ α` for exchangeable data. It matches the CH12 criterion of option recall ≥ 99.5%. With n calibration items the empirical loss must satisfy `(n·R̂ + 1)/(n + 1) ≤ α`, so n ≥ 199 even with zero misses; a useful threshold needs several thousand labelled ambiguous requests [E].

**Limits.** The bound is marginal, not per ambiguity kind. It covers only readings that the enumerator produced; candidate recall is the hard limit of every one-click design [F: research note ambiguity_clarification.md] and is measured as an oracle metric (`05-understanding.md`). The "etwas anderes" share is the online detector (§9).

**Cost.** The scores exist already.

### 4.3 More than four options

The card never truncates silently.

| Rule, in order | Example |
|---|---|
| Ask the most informative dimension first: role before referent, region before place. | 17 places called Neustadt: ask the region; the second card holds at most four. |
| Keep referents with rows under the rest of the plan, and add "alle (n)", which opens a searchable list. | "Touren nach Neustadt morgen": the Neustadts with tours tomorrow, plus "alle (17)". |
| Records on screen or open come first. | |

### 4.4 At most two consecutive clarifications, then FALLBACK

One part of a request gets at most two clarification rounds, that is, two cards in a row; the first narrowing rule above needs two. This limit supersedes the single round of the earlier analysis in `04-alternatives.md` §3.4. If the second answer still leaves no unique, supported reading, the response is FALLBACK: the manual path, pre-filled with the stated and covered elements. The limit counts cards per part. Two parts of a compound request may each hold one open card (§7.5).

### 4.5 Session bindings: the same question is never asked twice

A pick creates a binding `(surface key, type, role) → record`. The key is the normalised spelling for typed input and the phonetic class for voice. When the mention recurs in the same role and type, the binding eliminates the other candidates. The response carries the chip "wie zuvor: Stefan Müller"; a tap reopens the card.

- A binding applies only within its role and type (§3.4).
- A more specific mention ("Sven Müller") overrides it.
- It ends with the session, on chip removal, or when the record becomes inactive.
- For R2 and R3 writes the bound target always appears in the preview.
- A binding is not an alias. Learning across sessions goes through the admission pipeline of AL (`06-grounding.md`).

The CH12 criterion holds by construction: the binding is checked before a card is built. **Failure:** the user means the other Müller the second time. The chip shows the name on every use; the detector is the reopen rate (§9).

### 4.6 "immer so": user conventions

For SOFT conventions the card offers "immer so". "nächsten Donnerstag" on a Monday is asked as "Do 17.12. oder Do 24.12.?"; the corpus itself resolves this construction two ways [F: analysis/conventions.md, conflict 1]. With "immer so" the pick is stored as a convention entry at user scope.

- It is offered only for value conventions: weekday reading, date field, role of a bare place. It is never offered for entity identity, ALWAYS-CLARIFY entries or write targets of R2 and above.
- It is visible in the settings and revocable. Every use shows the chip "deine Regel: …".
- Revocations are monitored like chip removals.

### 4.7 Cost

A card is rendered in 2 ms or less [E] with no vendor call. A CLARIFY is therefore inside 0.5 s in both regimes, at about 250 ms p99 on the local route [E, from 04 §9.4]. Under the measured Jev latency, a request that waits for a Jev veto on Route J shows a **pending restatement** by 0.47 s instead [F: 04 §9.4, §9.5]. It consists of the canonical plan, its chips and the note "wird geprüft". It has no apply button and shows no result.

| Outcome | What the user sees | Counted as |
|---|---|---|
| The Jev veto passes in time for D_J = t_submit + 1.0 s (answer by + 0.87 s; D_J is the render deadline) | The result replaces the restatement on its own. It is exactly the restated plan. | Not a clarification. A stated miss of the 0.5 s target; the result arrives at about 0.6–0.9 s [E; `11-latency.md` §3.4]. |
| Jev vetoes, or no answer by + 0.87 s | The restatement becomes a one-option PROPOSE card with its button. | D5 |

No button exists until the outcome is known, so the user cannot tap a control that a late answer then changes. The tenant option `hold_restatement` restores tap-to-apply: the PROPOSE card is shown at once and a Jev pass only pre-loads the result (`02-architecture.md` §4.3).

### 4.8 Pending clarifications

A card stays pending until it is answered, dismissed or stale. GR classifies the next utterance against it.

| The next utterance … | Handling | Example |
|---|---|---|
| is a key, an ordinal, or matches the distinguishing attribute of exactly one option | The answer. | G1-109: "Thomas" after "Meier krank" completes the open slot. |
| answers and continues | The answer is applied; the rest is a follow-up on the resulting plan. | G2-139 "Abholung. aber nur die nach Berlin". G2-125. |
| answers a warning and continues | The same. | G2-134 "nein, das ist ein anderer. Führerschein CE bis 2031": "nein" answers the duplicate warning for D-103, not the form. Then license_class = CE. The year-only expiry stays a pending field with "Genaues Ablaufdatum?"; no day is invented. |
| is a complete new request matching no option | It is handled as new. The card is neither answered nor discarded; it collapses to "offen: Welcher Müller?" and is listed by "was ist offen?". | |
| is "abbrechen", "egal", "lass" | Dismissed. For a write the response says nothing was changed. | |
| matches an option and is also a complete request | The answer reading wins only for a bare fragment. Otherwise a card asks, counted under §4.4. | |
| arrives after the data changed | The card is rebuilt with current counts. | |

"Matches exactly one option" is strict. In G5-052 the system had asked a yes/no question and the user wrote "Kein Problem, dann zeig mir die Sendungen von heute". The audit marks "Kein Problem" as ambiguous [F: corpus/audit-G5.md]. It matches neither option, so it is not an answer. The second clause is handled as a request and the card stays open. Consent is never read into a polite phrase.

G2-136, "speichern, das Datum reich ich nach", closes the form sequence. The second clause mentions a domain object that matches the pending field, so it is not an aside (§7.4). It matches the deferral construction. The driver is created with license_expiry empty and flagged, neither blocked nor filled.

---

## 5. The pre-submit inline picker (M-1)

**What it does.** LA, GR and CE run on every debounced text change (40 ms debounce, 15 ms p99 [E]) and show the reading as chips under the input. If one mention is ambiguous in referent, place or date field, its chip becomes a picker before Enter:

```
Touren von [ Müller ▾ ] morgen
   Stefan · D-101 · Hamburg | Sven · D-102 · Köln | Jan Mueller · D-103 · Leipzig | Kunde Müller Logistik · K-2001
```

The picker follows the card's rules: at most four entries plus search, INV6 attributes, no default. It opens only after the mention has been stable for 120 ms [E] and a token boundary follows, so it does not flicker while a name is typed. A pick becomes a session binding. Structural ambiguities, such as negation scope, need whole plans and go to the card. Enter with an open picker does not take the first entry: the request is submitted unresolved and the normal decision applies. Voice has no pre-submit pick; selection after the utterance is a CLARIFY.

**Why it is correct.** The picker is the card moved earlier. The same code generates the same options and the user chooses. Nothing is shown or executed before the pick, so no new error class arises.

**How it counts against D5.** D5 is the share of in-scope requests whose response is CLARIFY [F: 00 §1.6].

| Event | Counted as |
|---|---|
| Pick before submit; the response is EXEC or PREVIEW | Not D5. Counted as **D5-pre**, the pre-submit disambiguation rate. |
| Enter with the picker ignored, then a card | D5 |
| Any card or PROPOSE after submit, including voice | D5 |
| Pending restatement that ends in the result (§4.7) | Not D5, not D5-pre |

AU reports D5, D5-pre and their sum, the **ambiguity touch rate**, per stratum. D5-pre is reported separately, next to D5, and is not inside the 10% budget; whether it should count against the budget is product-owner decision 6 in `04-alternatives.md` §10. They are separated because a pre-submit pick replaces typing a first name and adds no round trip, while a card interrupts. This accounting makes the budget easier to meet, and the report must not hide it: 6% D5 with 9% D5-pre means the user is asked in 15% of requests. How far the picker moves the budget is unknown until the pilot.

**Cost.** None after submit. **Failure:** the picker opens on a mention the user was still completing ("Müller" on the way to "Müller Logistik"). The measure is the share of pickers closed by further typing.

---

## 6. JOIN responses

A JOIN is one response that is correct under several readings and shows each (M-4). It replaces a question where the user can see every reading at once.

| Ambiguity | Form | Example |
|---|---|---|
| Date field (SOFT) | Tabs with counts: "Lieferung heute (n) · Abholung heute (m)" | "Sendungen von heute": delivery in G1-002 and G5-052, pickup or delivery in G2-069 [F: 04 §9.3]. Equal denotations → EXEC with a chip. Different → the tabs. The same rule covers the date of sequence G2-124/125, which the audit calls unresolved [F: corpus/audit-G2.md]. |
| Referent, exactly one reading with rows | That result, plus a line naming every other reading with its zero count | G2-064: tour 4711 of Stefan Müller; "Sven Müller: 0 · Jan Mueller: 0 · Kunde Müller Logistik: 0". |
| Referent, several readings with rows | One list grouped by referent, with a count per group | Tenant option; condition 6. |
| Identifier matching two record types | Jump list | G2-044 accepts a jump list for a bare "4711". |
| SOFT convention with a default (full-noun-phrase follow-up, §2.4) | **Primary reading with count chips**: the default plan is applied and shown; each alternative is a chip with its differing plan part and a live count | G5-002: the NEW rows plus "Filter Datum 15.12. übernehmen (1)". Gold: "JOIN, both shown". |

**When a JOIN is allowed.** All conditions hold.

1. **Read-only.** A view, a navigation list or an answer. Never a write, a form or a workflow start; those go to CLARIFY.
2. **One dimension.** The readings differ in the referent of one slot, in the field a date binds to, or in the alternatives of one SOFT convention. The referent readings may belong to different roles when exactly one of them has rows (G2-064); the empty readings are then shown as 0 with their plans.
3. **Each reading is shown separately**, as a tab, a group, a named count, or a count chip beside a primary reading. A primary reading is allowed only where the convention book names a default. A merged list without attribution is wrong under every reading.
4. **At most four readings.**
5. **Zero counts are facts** computed by DL on the snapshot (INV1).
6. **Several non-empty referent readings** are joined by default only for places and customers. For persons the default is CLARIFY, because a grouped list of two drivers' tours invites action on the wrong group. The grouped form is a tenant option pending 04 §10, item 1.
7. **Voice homophones in a navigation** are asked (G5-040); one record must be opened.

**Why it is correct.** The amended judge accepts a JOIN that is correct under every surviving reading and shows each (`03-plan-language-and-responses.md`). Conditions 2 and 3 make "shows each" checkable: the renderer must emit one labelled part per reading. The remaining risk is that the reading set misses the gold, which is the enumerator's recall, the same limit as for cards.

**Cost.** One denotation per reading, in parallel. Two readings fit the view budget [E; four readings on large sets must be measured].

**How it fails.** The user reads only the first tab, or overlooks the count chip. Detectors: the tab-switch rate, the chip tap rate and follow-ups that restate the field. A JOIN that shows a reading the gold did not need is a cost, not an error; the surplus rate is monitored, with a target of ≤ 5% of views [E] (`12-evaluation-and-operations.md`).

**A case that cannot be joined: G2-144.** "pack die auf die Tour von Müller morgen", after two turns about customer Müller. "die" is shipment S-104800. The target must be one tour. The readings are the tours on 2026-12-15 driven by D-101, D-102 or D-103, and a tour carrying shipments of K-2001. It is a write, so no JOIN; and the earlier turns do not select the customer role (§3.4). The gold as written asserts that no Müller drives tomorrow; the audit requires that this come from a query, not from the fixture excerpt [F: corpus/audit-G2.md]. DL counts each reading. If every driver reading is empty, the response states that as a computed fact, offers the readings and nearby targets that have rows, and builds no preview. That is the outcome the gold lists as acceptable. No write happens without a target (INV2).

---

## 7. Compound requests

The corpus has 6 compound constructions in 88 items [F: analysis/constructions.md §13].

### 7.1 Segmentation on the instruction only

The input is first zoned into instruction and payload (`08-forms-writes-workflows.md` §3). Segmentation runs on the instruction only. In G5-058 the pasted mail contains "setzen Sie Tour 4711 auf storniert". It is payload: it can fill form fields, and it cannot create a part (INV9). The gold is one order form and nothing else.

A split point is a comma, a semicolon, "und", "dann", "danach" or "außerdem" **where both sides have their own predicate**: a finite verb, an infinitive, or an action noun such as "Krankmeldung". The right side may instead be a frame with an anaphor bound to the left side ("… und seine Touren freigeben").

### 7.2 Value coordination stays in one frame

An "und" between two values of one slot is not a split point, because a bare value is not a frame. "Touren nach Berlin und Hamburg" is one view. In G5-091, "auf Sven Müller und Hofmann" is one slot with two values. "Sendungen von Hamburg nach Köln und zurück" (G5-054) is one view with two routes. Where a string allows both analyses, both are enumerated. Splitting on conjunctions alone was rejected for this reason (04 §3.3). LV's part-boundary tags are an independent witness; a different part count blocks Route L.

### 7.3 Shared arguments and the coverage partition

Possessives and pronouns bind to entities of earlier parts by §3.3. An elided argument is inherited only when the later frame requires a slot of that type and exactly one earlier entity fits. An inherited argument is shown as "übernommen aus Schritt i".

The content tokens of the instruction are **partitioned** over the parts: every content token belongs to exactly one part. A clause that matches no frame becomes a part of kind *unsupported* or *aside*. The response is assembled by iterating over the partition.

**Why no part can disappear.** A part could be dropped silently only if the response were built from the list of recognised actions. It is built from the token partition. A missing part would need a missing content token, which the coverage rule of CH10 forbids. This is a property of the data structure, not of a detector.

### 7.4 Asides, unsupported parts, conditionals, meta tokens

| Kind | Rule | Example |
|---|---|---|
| **Aside** | A first-person statement with no catalogue action and no domain mention. Shown greyed: "nicht als Auftrag gewertet: «…»". | G2-058 "Ich geh kurz essen, erinner mich in 30 min an die 4712": the aside, plus a preview of a task linked to tour 4712, due 2026-12-14 12:10. No place preposition governs "essen", so no place reading has support. G3-109 (voice) "zeig mir die touren nach essen und dann geh ich erstmal essen": a view with destination = Essen, licensed by "nach", plus an aside. ASR gives no capitals, and capitalisation is never evidence. |
| **Unsupported** | A recognised but unsupported frame is named, with the nearest supported offer. A clause with a domain mention and no frame gets "Für «…» habe ich keine Aktion gefunden", which does not claim impossibility. | G5-090 "… und ruf den Kunden an" → "Anrufen kann ich nicht"; offer "Aufgabe anlegen?". |
| **Conditional** | "A, und wenn das nicht geht B": the rule engine evaluates A. No blocking result → preview A and state that B was not needed. Blocking → preview B with A's failed rules. Other conditionals go to the long tail. | G3-068 "setz Popescu auf 4740, und wenn das nicht geht Kowalski": Popescu passes. The preview 4740.driver → D-109 carries the dry run's non-blocking warning about tour 4742. |
| **Meta token** | "nicht ausführen", "nur ein Test", "noch nicht", "vielleicht" in any clause **block all previews** of the request → CLARIFY. | G5-061 "4711, 4712, 4713 bitte stornieren – nur ein Test, NICHT ausführen": no preview. Card: "Der Text sagt «nicht ausführen». Soll ich trotzdem eine Stornierung für 4711, 4712, 4713 vorbereiten?" with "Nein" and "Vorschau zeigen". |

"nur ein Test" withdraws the whole instruction, so the rule blocks every part.

### 7.5 Ordering, dependency and the action queue

Parts keep utterance order. Part j depends on part i if j's targets or preconditions are computed from i's effect. Its preview is then a **chained dry run** on the hypothetical state after i, labelled "setzt Schritt i voraus". R0 parts execute at once. R1–R3 parts wait in AQ, each with its own confirmation. **There is no "confirm all" across different actions.** A batch confirmation would let one glance approve several diffs, which is the automation-bias pattern that INV2 exists to prevent.

Statuses: ausgeführt (geprüft) · wartet auf Bestätigung · wartet auf Rückfrage · blockiert (Regel) · abhängig von Schritt i · fehlgeschlagen · verworfen · nicht unterstützt. If part i is rejected or fails, its dependents become "verworfen" with the reason. The summary line is generated from the statuses; "alles erledigt" exists only if every part is "ausgeführt". Execution is specified in `08-forms-writes-workflows.md` §14.

**G5-090** (voice), "Zeig offene Touren für morgen, weise 4740 Kowalski zu und ruf den Kunden an": the view executes (status = open, 2026-12-15 → 4740); the assignment 4740.driver → D-108 is previewed with read-back; "Anrufen kann ich nicht" stays in the queue as "nicht unterstützt".

**G5-091** (typed, D-105 Maier open): "Maier ist die ganze Woche krank, verteil seine Touren auf Sven Müller und Hofmann und sag mir, ob Hoffmann noch Stunden hat".

| Part | Handling | Status |
|---|---|---|
| Maier ist die ganze Woche krank | A stated reportable fact is a command. Maier has a phonetic neighbour, but D-105 is open and decides within one role and type. The dry run finds the absence since 12.12. and previews the end date 2026-12-20. | wartet auf Bestätigung |
| verteil seine Touren auf Sven Müller und Hofmann | "seine" binds to D-105. Distribution over two targets has no rule, and 4730 and 4731 share a vehicle. Card: "beide an Sven Müller" · "beide an Hofmann" · "4730 Müller, 4731 Hofmann". | wartet auf Rückfrage |
| sag mir, ob Hoffmann noch Stunden hat | Two names in one utterance share a phonetic class and resolve to different records. Card: D-114 Hoffmann, Lena or D-117 Hofmann, Leon. For D-114 the answer reports stale tachograph data (INV7). | wartet auf Rückfrage |

No part proceeds on a guess. The wrong outcome in the gold needs two rules the design lacks: a round-robin default, and an exact-spelling shortcut inside one utterance.

**Cost.** Segmentation about 3 ms [E]. Each write part adds a dry run of about 40 ms [E], parallel when independent and sequential when chained. Three chained writes spend about 120 ms [E] and fit 0.5 s on the local route in both regimes. Longer chains show previews as they complete; this must be measured.

**How it fails.** (a) A wrong split: detected by the part count of LV and by the visible queue. (b) An instruction read as an aside: it is displayed verbatim, so the drop is never silent; the rate of asides followed by a rephrase is monitored.

---

## 8. Meta

Meta commands are matched exactly against a closed list (first row of the decision table). Inside a longer utterance they are ordinary constructions ("doch nicht, rückgängig", G1-110). All meta responses are code-computed and complete within 0.5 s in both regimes.

| Command | Behaviour | Example |
|---|---|---|
| **rückgängig** | Pops the newest entry of the undo stack. A view change is restored exactly from its snapshot. A committed write is undone by its stored inverse: the response is a PREVIEW of the inverse diff, a version-checked write that needs its own confirmation (INV2). An undo of a write is never executed directly (G1-110). If the newest entry is a view change and a write preceded it, the response names the write as untouched and offers it. | G5-110: the Leipzig filter is removed; "Zuweisung 4740 → Kowalski bleibt bestehen", with the option. G3-081: the diff back to D-105 is shown, with the notes that this restores a sick driver and that the notification already sent cannot be unsent. |
| **wiederholen** | Re-applies the last undone entry; for a write, with a fresh dry run and confirmation. | |
| **zurück** | Restores the previous snapshot with its filters; may combine with a follow-up. | G2-114 "zurück zu den Sendungen, nur die nach Berlin": restore customer = K-2002, then ADD destination = Berlin. |
| **stopp** | Cancels everything pending: queued parts, open previews, a workflow before its next commit. Nothing committed is touched. The response lists the state per step. | G3-085: 4730 has Schmitt (committed); 4731 still has D-105; offer to continue or to undo 4730. |
| **nein, ich meinte X** | REPLACE of the most recent conflicting element by §2.3. Exactly one element changes. Two possible targets → ask. A self-repair inside one utterance follows the same rule before execution. | G3-084. G5-030 "Touren ab Köln, äh, nee, ab Leipzig": origin = Leipzig with no date filter; by the corrected gold the result is all Leipzig tours, not only 4740 and 4751 [F: corpus/audit-G5.md]. |
| **nein** (bare) | With a pending card or warning, it answers that item. With nothing pending it is no command; the response is PROPOSE "Letzten Schritt rückgängig?". | |
| **warum?** | Rendered from the stored reading record: which span produced which element, what was carried or defaulted and by which rule, which readings were eliminated and why, which decision row fired. For an ANSWER it is rendered from the answer graph: facts, source records, certificates. | G3-082: "«was läuft gerade» → Touren · Datum heute 14.12. (Standard) · Status unterwegs (aus «läuft»)", with offers to change. G2-107: the date filter is the screen default; offer the tours of 2026-12-13. |
| **was ist offen?** | Lists every pending item: AQ parts by status, open cards, pending form fields, running workflows, previews with remaining token time. | After G5-091: one preview, two cards. |

**Why "warum?" cannot rationalise.** A rationalisation is an explanation produced after the fact by something other than the deciding process. Here the explanation renders the record that the decision function wrote when it decided. RL fills templates from that record and has no other input. No model is called. If the record is gone, the response says the explanation is no longer available. It does not reconstruct one.

**Why undo is exact.** A snapshot stores the normal form, the sort and the selection, so restoring it is a replacement. Write inverses are stored with the post-versions; if the record changed since, the undo fails visibly.

**How meta fails.** The user says "rückgängig" and means the write, not the last filter. The response names what was undone and what was not, with a one-tap option. Detector: a second undo within 10 s.

---

## 9. Measurements and failure detectors

Nothing here is proven by argument. The mechanisms make failures visible and cheap to correct; the rates must be measured in the M0 pilot and monitored afterwards (`12-evaluation-and-operations.md`).

| Measure | Definition | Target or use |
|---|---|---|
| **False carry-over rate** | Among accepted follow-ups with a carried atom: the share where the user meant to drop it. Offline: blind labels on audited samples. Online proxy: a carried chip removed within 30 s, an undo within 10 s, a rephrase within 30 s. | ≤ 0.1% among accepted [F: 00 CH8]; about 3,000 accepted labelled follow-ups with zero errors [F: 00 §1.6]. |
| **Chip removal** | Removals and reopen taps per display, per chip class (carried, default, "wie zuvor", "deine Regel") and path. | Audit sampling is weighted to these events (M-11). Detects wrong conventions and stale bindings. |
| **"Filter übernehmen" tap rate** | Per (entity, path) after a NEW default. | Decides FIXED, flip or SOFT (§2.4). |
| **"etwas anderes" share** | Cards answered by free text or "etwas anderes", per ambiguity kind. | Must stay consistent with α = 0.5%. A rise is a recall alarm for the enumerator and triggers a refit of the threshold. |
| **Pick distribution per ambiguity kind** | Counts per option for each kind: role of a bare place, date field, "nächster ⟨Wochentag⟩", spelling variant, slot of "das Gleiche für". Clopper–Pearson upper bound on the minority options. | A minority bound ≤ ε is the evidence M-5 requires to make an entry **FIXED**. Until then the kind is asked or joined. |
| **D5, D5-pre and ambiguity touch rates** | §5, per stratum. | D5 ≤ 10% [F: 00 §1.6]. D5-pre is reported next to it. |
| **Pending restatements** | Share of requests that show one; share that end in the result by D_J; share that end in PROPOSE (§4.7). | The second share is the Route J latency miss; the third is D5. |
| **Surplus JOIN rate** | JOIN responses whose gold held one plan, over views (audited sample). | ≤ 5% of views [E]. |
| **Second-card rate; FALLBACK after two cards; abandoned cards** | §4.4, §4.8. | Diagnostic for narrowing rules and question quality. |
| **Part-count disagreement; asides followed by a rephrase** | §7. | Blocks Route L per request; the rate is a drift signal. |
| **Shadow-teacher disagreement on follow-ups** | The offline teacher re-interprets every executed follow-up with the full history (M-11). | Human review queue. |

**Budget.** The corpus marks 79 of 583 items as must-clarify, 13.6% [F: counted in corpus G1–G5]. The corpus is adversarial, so this is not a traffic estimate. The steady-state D5 rate is estimated at 6–12% [E]. In M0 it is 100% by design. The levers that lower D5 without touching ε are, in order: eliminations, equal-denotation execution, JOIN, the picker, session bindings, user conventions, and FIXED conventions from pick statistics.

**What stays uncovered.** A follow-up that was meant as a new request, produced a plausible list, and was neither corrected nor undone leaves no online trace. Only the labelled audit and the shadow teacher find it. The carry-over bound is a property of the certificate and its audit rate, not of the chips.

---

## 10. Open issues for integration

1. **Full-noun-phrase follow-up and the judge.** Resolved (ID-9): the chip "Filter X übernehmen (n)" is a JOIN alternative, so the response is a JOIN with a primary reading (§2.4, §6). G5-002 gold becomes "JOIN, both shown".
2. **D5 accounting of pre-submit picks.** Resolved (integration log 07 item 2): reported separately as D5-pre, next to D5 (§5). Whether it counts against the budget is product-owner decision 6 in `04-alternatives.md` §10.
3. **Clarification rounds.** Resolved (integration log 07 item 3): two rounds at most (§4.4); 04 §3.4 is superseded.
4. **Pronouns across types.** Resolved (integration log 07 item 4): no cross-role recency rule. "Ruf ihn an" resolves only with exactly one type-compatible person referent in focus; otherwise CLARIFY (§3.3). The gold of G2-116 must be checked against this rule in the gold tracing.
5. **Single-non-empty JOIN across roles** (G2-064). Resolved (integration log 07 item 5): allowed; empty readings are shown as 0 with their plans (§3.4, §6). For G5-041 a card is shown only if more than one reading has rows; its gold is checked in the gold tracing.
6. **Telephony.** Open. G5-090 expects "Anrufen kann ich nicht"; G2-116 expects a call. The golds are checked in the gold tracing; the corpus must fix one catalogue.
7. **Option count.** Resolved (integration log 07 item 7): 4 options plus "etwas anderes" are 5 elements, within 00 CH12 (≤ 5) (§4.1).
8. **Undo of writes.** Resolved (integration log 07 item 8): an undo of a write is a PREVIEW of the inverse diff (§8). G1-110's gold is corrected where it reads as a direct undo of a write.
9. **Late Route J results.** Resolved (ID-1): pending restatement, result on a Jev pass in time for D_J = t_submit + 1.0 s, PROPOSE on veto or deadline, tenant option `hold_restatement` (§4.7).
10. **Placeholders.** All latencies here are estimates. The snapshot count (20), the picker delay (120 ms), the flip threshold (50%) and the conformal calibration size must be set from pilot data.
