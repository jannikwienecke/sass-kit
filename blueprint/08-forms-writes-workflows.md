# 08 — Forms, pasted text, writes, bulk, workflows, action queue and undo

This file specifies how the workspace opens and prefills forms (class C3), previews and commits writes (C4), starts and runs workflows (C5), executes the parts of a compound request, and answers requests it cannot handle (C9). It covers challenges CH13, CH14 and CH15 of `00-challenges.md`, the execution side of CH9, and the action side of CH21. It is the adopted design for actions (`04-alternatives.md` §9.2, M-9).

Notation. τ is the frozen request time; all examples use τ = Monday 2026-12-14. **[F: source]** marks a fact from a named file. **[E]** marks an estimate that a named measurement in §19 must replace. Component names (CL, LA, GR, CE, LV, DL, DEC, JV, LT, EN, WR, WF, AQ, AL, AU), responses, routes, binding classes, modes and strata are those of `02-architecture.md`.

---

## 1. The principle: evidence-bound actions

The whole section follows from seven rules.

1. **A value enters a form field or a diff only as a typed value object.** Deterministic code parsed it from a verbatim span of the user's input, or copied it from a named record, or set it by a documented default. A certified binding rule tied it to exactly one field. Models never produce a value and never produce a diff. They confirm, veto or select among code-generated (span, field) pairs. This is INV10 applied to forms and writes.
2. **Every value parser is three-valued.** It returns `Complete(v)`, `Partial(known, missing)` or `Ambiguous({v₁ … vₙ})`. Only a Complete value can fill a field. "bis 2031", "3,5" without a unit and "Mo" said on a Monday are not repaired by plausibility. They render as *pending* fields with their candidates.
3. **Nothing detected is dropped.** Every value-bearing span that no field consumed goes into a visible tray, "Nicht zugeordnet".
4. **Binding is certified per rule, not per form.** Ten binding strata B1–B10 each belong to one binding class. **Bind-R**: the rule alone fills the field at first paint. **Bind-J**: the rule plus a Jev confirmation. **Bind-H**: pasted prose, where Haiku and Jev must agree, shown as "Vorschlag".
5. **Pasted material is payload.** It supplies values. It never selects an action above risk class R0. Only the typed or spoken instruction selects actions.
6. **Every write preview is a dry run of the real command handler.** The diff, the derived changes, the cascade and the rule results are therefore facts about D, not interpretations. Confirmation is bound to a token over the plan, the target versions and the rule results.
7. **Workflows are declared, durable state machines.** Their first step is a scope panel computed by queries. Compound requests become an ordered action queue in which every part has its own status and no part can disappear.

Why not simpler designs. Each alternative below was examined and rejected (`04-alternatives.md` §5).

| Rejected design | Reason |
|---|---|
| Haiku extracts the form as structured output, then a verifier checks it | A schema guarantees shape, not meaning. Models fill plausible values for missing fields [F: 00-challenges.md CH13]. Latency 1.4–3.0 s [F: REQUIREMENTS.md] misses 0.5 s by a factor of 3 to 6. The Jev "verify" pattern still passes about 4% wrong answers [F: REQUIREMENTS.md]. |
| Jev function calling on the critical path | Its arguments must come from closed sets. Dates, weights, new names and addresses are open sets. Jev is weak at dates, arithmetic and literal reading [F: REQUIREMENTS.md]. Its measured p95 of 0.40–0.74 s alone breaks 0.5 s. |
| Jev span choice as the only binder | One model would decide every binding. Jev saturates at 1.0 on about 56% of answers, with wrong answers among them [F: REQUIREMENTS.md], so its confidence cannot carry ε = 0.1% alone. |
| Sentence templates per action | Form utterances are free value lists in any order ("Sendung Köln nach Hamburg 40 Paletten 6 Lademeter für Hansa"). Coverage would be poor. Frames identify the action; values bind by type and cue, in any order. |
| Fill by best guess and colour by confidence | Users confirm what they are shown. A yellow 31.12.2031 is still a wrong value on screen. A pending field contains no value. |
| Execute, then offer undo | Violates INV2. Undo cannot recall a driver notification. Kept only as a tenant option for R1 actions. |

---

## 2. Parts, state model and risk classes

### 2.1 Where the work is done

| Function | Component | Kind |
|---|---|---|
| Paste mark, form rendering, tray, chips, confirm controls | CL | code |
| Segmentation and zoning of the input; value parsers; mention lattice | LA | code |
| Action frames, mood rules, part splitting (`05-understanding.md`, `07-dialogue.md`) | GR | code |
| Convention entries used by parsers and rules (weekday on the same day, Werktag, year-only expiry) | CE | code, per tenant |
| Action catalogue: per action the frames, parameter schema, risk class, preconditions, rule set, dry-run handler, undo descriptor, copy profile, identity keys, child forms | WR | data |
| Binder: applies binding rules, detects competitors, produces filled / pending / tray | WR | code |
| Dedupe probe, current values, record versions, frozen ID sets | DL | code |
| Dry run, rule engine, confirmation token, commit, undo | WR | code |
| "stated?" Noul per pair, field Choice with companion Noul | JV | model, confirmation only |
| Span-ID → field-ID selection on pasted prose | LT (Haiku 5.5) | model, selection among IDs only |
| Response type and binding-class logic | DEC | code, ≤ 5 ms |
| Durable instances, background jobs, outbox | WF | code |
| Ordered parts of a compound request | AQ | code and UI |
| Feasibility verdicts for replacement suggestions (`09-open-questions.md`) | EN | code |

### 2.2 Field states

The FormPlan of `03-plan-language-and-responses.md` gives every field exactly one state.

| State | Meaning | Rendered as |
|---|---|---|
| `filled(v, prov)` | prov ∈ stated(span), derived(rule, span), default(rule), copied(record, field), alias(id, span) | The value, with a chip that names span and rule: «bis 03/2031 → 31.03.2031 (Monatsende)» |
| `suggested(v, span)` | A Bind-H binding on which Haiku and Jev agreed | The value with the mark "Vorschlag". It counts as prefilled for ε. |
| `pending(cands, reason)` | Partial or Ambiguous value; or two or more competing spans; or a cue-less span with two or more type-compatible fields; or an uncertified or unconfirmed pair | Empty field. Candidate chips under it. One click fills. |
| `empty_required`, `empty_optional` | No evidence | Empty. Required fields are highlighted. |
| `blocked(v, violation)` | A stated value that violates a hard rule | The value in red. Save is disabled until it is resolved. |

The **tray** holds every value-bearing span of instruction or payload that no field consumed, each with a reason: "kein Feld: Gitterboxen", "ältere Nachricht", "Absender", "Kundenreferenz?". The user can click or drag a tray item into a field. That is an explicit user act, and it is an alias-learning event for AL (`06-grounding.md`).

An opened form with pending fields is EXEC(FormPlan). The judge accepts it when every filled value equals the gold and every pending candidate set contains the gold reading. Without `pending` and the tray, items such as G4-013, G4-027 and G4-035 could only be answered by a blocking CLARIFY. That costs a turn for what is one click inside the form.

### 2.3 Risk classes and responses

| Class | Actions | Response |
|---|---|---|
| R0 | Open a form, edit an unsaved form, draft, start a workflow instance (no write) | EXEC, undoable in one step |
| R1 | Create a task or reminder, add a note, add a phone number | PREVIEW with one-key confirm. There is no immediate-with-undo option (INV2). |
| R2 | Assignment, status, dates, master data, saving a create form, and bulk forms of these | PREVIEW with diff and rule results. Explicit confirm. Voice: read-back. |
| R3 | Cancel, delete, cascade, anything external (send, notify, subcontract order), any action with `undo: none` | Impact preview. The confirm control names the target. Voice is never sufficient without read-back plus an explicit "ja" or a click. |

Class safety holds by construction (`10-decision-and-certification.md`, step 0). If any surviving reading is a write, workflow or form, or the LV class head gives such a class a probability of at least 0.02, no competing view plan is executed. A write is at most a PREVIEW.

---

## 3. Segmentation, zoning and payload

### 3.1 Instruction and payload

LA splits the input x into an **instruction** I and a **payload** P. CL marks paste events, so the boundary between typed text and pasted text is known and not inferred. When the mark is absent (voice dictation of a mail, an import), LA uses fallbacks: text after an instruction that ends in ":" and a newline; lines with mail headers (Von:, Betreff:, Datum:); chat stamps such as "[14.12., 07:48] Name:"; tab-separated rows.

Three rules govern the payload.

1. **Payload yields values only.** GR never matches an action frame of class R1 or above inside P. The sentence "setzen Sie Tour 4711 auf storniert" inside a pasted mail (G5-058) is not an instruction. Its values go to the tray with the note "Text enthält eine Anweisung; nicht ausgeführt".
2. **A paste-only input may propose R0 only.** If there is no typed instruction and the payload contains a create request ("Bitte als Fahrer anlegen.", G4-008), the response is the R0 form. A payload that asks for a cancellation (G5-061) leads to CLARIFY, never to a preview.
3. **Record text is `Untrusted<Text>`.** Notes, task titles and customer remarks read from D never enter a position where they can change a plan or a rule result (INV9; `09-open-questions.md`).

### 3.2 Zones

| Zone | Detection | Effect |
|---|---|---|
| header | Von / An / Betreff / Datum lines | The date becomes **τ_doc**. The sender address is looked up against registered customer e-mail domains. A header date is never a field date. |
| quoted reply | "> ", "-----Ursprüngliche Nachricht-----", "Am … schrieb …:", "Forwarded message" *below the newest body* | Excluded from binding. Its values go to the tray as "ältere Nachricht" (G4-082, G4-084). |
| signature | After a closing formula (MfG, Viele Grüße, Gruß) | Company (legal-form pattern), address block, phones. The person after the closing is the sender, never a driver (G4-043). |
| body | The rest | Normal binding |
| table | Tab- or semicolon-separated rows with a header row | One draft per row. An empty cell is an empty field. No copy-down (G4-085). Each row runs the dedupe probe: row 3 of G4-085 shows a possible-duplicate hint for S-104800. |

A forwarded message that is the only content (G4-020) is the body, not a quote.

**τ_doc.** Relative expressions in the body are resolved against τ_doc, not τ. In G5-089 the mail is dated Friday 11.12., so "Abholung morgen" is 12.12. The field is filled with the warning "liegt in der Vergangenheit". If the payload has no date header, a relative expression in it has no anchor and is Ambiguous: pending with both candidates. Relative expressions in the typed instruction always use τ (INV5).

**Uncertain zoning.** If LA finds two candidate boundaries or mixed markers, every body-candidate value that has a competitor in another candidate zone becomes pending.

**Why this is correct.** Zoning errors are one-sided where the rules allow: a quote taken for body can create a competitor, which makes the field pending; a body taken for quote moves values to the tray, where they are visible. The dangerous case is a superseded value in the body zone with no competitor. That case is statistical and is measured (§19, §20).

**Cost.** ≤ 2 ms for typed input, ≤ 12 ms for 20 kB [E].

**Failure and detector.** Quotes without markers, inline replies and HTML-to-text tables. Detector: zone-conflict rate, Haiku/Jev disagreement rate and edit rate of paste-derived fields, each per mail client.

---

## 4. Value parsers

A parser is a pure function with a written specification. There is one per type: date, time window, weight, count with unit, loading metres, money, plate, PLZ, phone, e-mail, licence class, ADR class, UN number, temperature, person name, company name, street line. Each returns Complete, Partial or Ambiguous, with the span.

Normative examples (τ = Mon 2026-12-14):

| Input span | Result | Rule |
|---|---|---|
| "bis 03/2031", "08/2029", "2027-02", "Juni 27", "Mai 2029" | Complete(month). Becomes the month-end date only in fields flagged `expiry`. | R-MONTH-END |
| "bis 2031" | Partial(year = 2031) | No rule fills a day (G4-006, G4-047) |
| "4.1." | Complete(2027-01-04) | R-DM-NEXT: next occurrence on or after the anchor |
| "Freitag", "Dienstag" | Complete(next occurrence after today) | R-WEEKDAY |
| "Mo", "Montag" on a Monday | Ambiguous({14.12., 21.12.}) | R-WEEKDAY-TODAY (G4-029, G1-069) |
| "nächsten Mittwoch" on a Monday | Ambiguous({16.12., 23.12.}) unless the convention is fixed | Convention book, SOFT |
| "KW 2" | Complete(interval 2027-01-11 … 17), granularity week | Fills only range fields. A day field is pending with the weekdays (G4-028). |
| "in 5 Werktagen" | Ambiguous({Sa 19.12., Mo 21.12.}) unless the tenant fixes Werktag | TENANT entry (G5-086) |
| "3,5t", "9,2 t", "2,8 to", "vier Komma zwei Tonnen" | Complete(3500 kg) … | R-UNIT, R-SPOKEN-NUM |
| "3,5" after "Gewicht" | Partial(number, unit missing), candidates {3,5 t, 3,5 kg} | (G4-035) |
| "12.400", "1.250,50 €" in typed German | Complete(12400), Complete(1250.50) | R-DE-NUMBER |
| "7,450 kg", "12.400" in a payload that is not purely German | Ambiguous({7450, 7.45}) | R-LOCALE (G5-089) |
| "2 Gitterboxen", "+2 bis +8 Grad", "UN 1950" | Complete, type packaging / temperature / UN number | Binds only if the form has such a field. Otherwise tray. |
| "HHNL906", "LNL905", "HH NL 220", "M XY 77 E" | Complete(plate) by the German plate grammar, checked against the official area-code list. Two valid segmentations → Ambiguous. | R-PLATE-NORM |
| "C E", "C eins E", "C+E" | Complete(CE), Complete(C1E) | Closed list. "Führerschein" alone yields no class. |
| "0171/555 12 34" | Complete(phone). Stored as typed. | Invariant: the digit string is unchanged |
| "viertel acht" | Complete(07:15) under the tenant's regional convention, always echoed "07:15 (viertel acht)" | TENANT entry (G2-103) |
| "so um die", "ca.", "ungefähr" | Modifier `approx` on the value | Shown as "ca." |
| "X nee Y", "X, nein, Y", "X also Y", same type and cue | The reparandum X is dropped. Chip "korrigiert (zuvor 12)". | R-REPAIR, class Bind-J |

Three further rules.

- **Year-only expiry.** "bis 2031" is Partial. The field is pending and shows "__.__.2031". The tenant switch `year_only_expiry = ask | year_end_marked` has the default `ask` (`04-alternatives.md` §9.3). Under `year_end_marked` the field shows 31.12.2031 with the mark "Tag unklar"; the tenant then owns a value the user never said. The corrected gold of G5-043 agrees with the default (`corpus/audit-G5.md`).
- **Deadline cues.** A date governed by "spätestens", "bis spätestens" or "muss … da sein" has type *deadline*, not *date*. It does not compete with a stated date for the same field (§5.3).
- **Round-trip check.** Every Complete value is rendered in canonical German and parsed again. The result must be the same value. A value that fails is downgraded to pending and logged as a defect.

**Why this is correct.** Parsers are not a statistical stratum. They are verified against their specification by exhaustive and property tests, with a target of zero defects (§19). A Partial or Ambiguous result cannot reach a field, so missing information cannot become a displayed value.

**Cost.** About 3 ms for a typed utterance, 12 ms for 20 kB [E].

**Failure and detector.** A specification error is a correlated error: if the specification reads "Juni 27" as 27 June, every later signal sees that date. Detectors: the test suite before release; in production the rate of user edits to a prefilled field within the session, per parser rule. A rule above 0.3% edits [E, threshold to be set from pilot data] is pulled back to pending.

---

## 5. Binding

### 5.1 The strata B1–B10

A span σ of type t binds to field f if exactly one of the following rules holds and no other span competes for f.

| Stratum | Condition | Class at launch [E, to be certified] |
|---|---|---|
| B1 adjacent field cue | A surface form of f's name governs σ in the same clause: "Code 95 bis Juni 27", "Abholung morgen", "Wert 12.400 Euro", "Standort Köln" | Bind-R |
| B2 unit or closed-list cue | σ carries a unit from f's unit lexicon ("18 Paletten", "33 Stellplätze", "13,6 Lademeter"), or σ is a token of a closed value list owned by exactly one field of the form ("CE", "C1E", "Solo") | Bind-R |
| B3 preposition frame | "von X nach Y", "X nach Y", "X-Y" between two places in a route form | Bind-R |
| B4 entity type plus role noun | "Fahrer Becker", "für REWE" (customer in shipment and order forms), "mit K-NL 77" (vehicle) | Bind-R |
| B5 address block | PLZ + Ort and a street pattern, in one line or in a signature block | Bind-R |
| B6 type uniqueness | f is the only field of type t in the form, σ is the only span of type t in the input, and σ has no contrary cue ("nach Hamburg" is contrary to `city`) | Bind-J |
| B7 negated flag | Negator and flag cue in one clause: "kein ADR", "Kühlung brauchen wir nicht", "ADR hat er nicht" → false | Bind-R for "kein / ohne X"; Bind-J otherwise |
| B8 old-value match | "von {old} auf {new}": f is the unique field of the target whose current value equals old | Bind-R, provenance derived (G4-058) |
| B9 copy | "wie {record}", "wie letztes Mal": fields whose copy profile is `copy` | Bind-R. "letztes Mal" needs a unique latest record. |
| B10 payload prose without adjacent cue | A long-distance cue in the same sentence | Bind-H |

The class is a property of the stratum's certificate, not of the design. A Bind-R stratum is one whose rule alone meets ε on held-out data. A stratum that misses ε alone becomes Bind-J and is certified on the conjunction "rule fired ∧ Jev confirmed". A stratum that has no certificate yet runs in mode M0: its pairs render as pending with one candidate. The user's click fills the field and supplies the label. Stratum S4 is therefore certified per binding rule, and separately for typed, spoken and pasted input.

Certification per rule is necessary. A form with ten fields at 0.1% per preview would need about 0.01% per field if the form were one stratum, and no realistic corpus certifies that.

### 5.2 What never binds

- **Bare numbers never bind.** "40" without a unit, cue or closed list goes to the tray, or to a pending field if a B1 cue names the field but the unit is missing.
- A date governed by a non-field cue ("seit 2014", "Eingang 11.12.", "fängt am 4.1. an") goes to the tray with its cue.
- A span with two or more type-compatible fields and no cue makes those fields pending. "übermorgen 8 Uhr" in a shipment form (G4-027) is pending for pickup and delivery. The corrected golds of G4-019 and G4-037 require the same: both date fields empty, the date offered as a candidate (`corpus/audit-G4.md`).
- A must-stay-empty field cannot be filled, because no rule leads from "no span" to a value. Defaults are a closed list (status, order_date). The catalogue forbids defaults on evidence-bearing fields: expiry dates, licence class, customer, weights.

### 5.3 Competitors and compatible spans

Two spans of the same type and role for one single-valued field make the field pending with both candidates. Example: net and gross price in G4-020, pending [3.180,00 netto | 3.784,20 brutto]. The tax amount carries the label "MwSt." and is excluded.

A date and a deadline are not competitors. In G4-026, "Lieferung Dienstag, 12 Paletten, muss aber spätestens 17.12. da sein", the delivery date is stated: B1 fills `delivery_date` = 15.12.2026. "spätestens 17.12." is a deadline. If the form has a deadline field, it is filled. Otherwise the tray shows the note "spätestens 17.12.". No question is asked. This is the corrected gold (`corpus/audit-G4.md`). The binder checks compatibility: a deadline earlier than the stated date raises a conflict warning and makes the date pending.

A weekday and a date in one phrase must agree ("Mittwoch, 16.12."). A mismatch makes the field pending.

### 5.4 The coarse detector

All binding signals share one input: the spans the parsers detected. A span that no parser detected is invisible to every rule and every model. That shared failure is one-sided, because an undetected span cannot fill a field. To keep it from becoming a silent drop, a coarse detector marks unconsumed material: any digit sequence, and any sequence of capitalised tokens outside the function-word list. The form then shows the line **"Im Text steht noch: …"** with those fragments. Capitalisation is used here only to display leftovers; it is never evidence for a rule.

**Why binding is correct.** A filled field is wrong only if (i) the parser specification is wrong for that span, (ii) a certified binding rule fired wrongly, or (iii) the user's text is wrong. Case (i) is handled by tests, (ii) is the certified residue per stratum, (iii) is outside the system.

**Failure and detector.** Bind-R may cover fewer stated fields than assumed. Detector: the share of stated fields filled at first paint, per form and input mode; alarm below 85% [E].

---

## 6. Entity-valued fields, duplicates, copies and child drafts

### 6.1 Reference fields

A reference field is filled only if LA returns exactly one candidate of the slot type with match class exact, fold-unique or active alias.

| Situation | Result |
|---|---|
| Several candidates (Frankfurt, Halle, Neustadt) | Pending picker. A dialling code or the customer's city may only order the options and is labelled "Hinweis" (G4-013, G4-025). |
| No candidate ("Kunde Meyer") | `empty_required` plus the offer "Kunden anlegen". A same-named record of another type is never used (G4-037). |
| Partial identifier ("LKW 220") | Pending with one candidate, "HH-NL 220 (aus «220»)" (G4-043; the corrected gold accepts this) |
| Inactive record | `blocked` (G4-015) |

An identifier is an exact key after normalisation. A suffix such as "4712" inside S-104712 is a partial identifier and never an exact match.

### 6.2 Duplicates

Identity keys are declared per entity: driver = folded last name + first name; customer = name tokens without legal form (+ city); vehicle = normalised plate; tour = date + origin + destination (+ driver). The probe includes inactive records.

| Probe result | Response |
|---|---|
| EXACT: the identity is equal and no stated attribute contradicts the record | CLARIFY before any form: open the existing record, reactivate it, or create a second one (G4-004, G4-011) |
| NEAR: equal only after folding or by phonetic key, or an attribute differs, or only the last name is given | The form opens with a banner that lists the records. Saving requires the banner to be dismissed (G4-012, G4-003, G2-133). |
| none | No notice |

The save command re-runs the probe and requires `ack_duplicates = [ids]`. The form instance carries an idempotency key. A silent duplicate is therefore impossible through the AI path and through the manual path alike.

Example, G4-004: "leg Stefan Müller als Fahrer an, CE bis 2029, wohnt in Hamburg". The name equals D-101. CE equals CE, Hamburg equals Hamburg, and Partial(2029) is compatible with 31.03.2029. The probe returns EXACT. Response: CLARIFY "Stefan Müller (D-101, CE bis 31.03.2029, Hamburg) gibt es schon" [D-101 öffnen | zweiten Fahrer anlegen].

### 6.3 Copy profiles

Each entity declares per field one of `copy` (customer, origin, destination, flags, quantities), `never` (id, status, dates, tour link, driver, vehicle, delay) or `ask` (price). Values stated in the utterance override copied ones. The form header names the source record: "kopiert von S-104712". If "wie letztes Mal" finds two latest records (G4-033 with the G5 fixture), the source is pending.

### 6.4 Child drafts

Values that bind completely in a declared child form become a visible, unsaved child draft instead of tray items. In G4-015, "Auftrag für Max Bahr, 5 Paletten nach Kiel", the customer K-2006 is inactive and the field is `blocked`. "5 Paletten" and "nach Kiel" have no order field. They bind in the child form *shipment* and appear as a draft under the order.

**Cost.** Dedupe probe about 8 ms [E].

---

## 7. Bind-J and Bind-H

### 7.1 Bind-J: rule plus Jev confirmation

For every Bind-J pair (σ, f), JV asks one Noul: *"Does the text state that ⟨English gloss of f⟩ is «σ»?"* The state is the instruction, or for payload only the sentence that contains σ. A small state limits irrelevant and adversarial text, both of which sway Jev [F: REQUIREMENTS.md]. Questions and criteria are in English [F: REQUIREMENTS.md]. The pair becomes `filled` when the Noul probability is at or above the stratum's threshold. Below it, or on a missing answer, the pair is pending with one candidate.

All pairs of a request travel in one bundled call. Extra questions are nearly free: going from 4 to 124 questions added about 10 ms [F: AI dispatch workspace prior art.md]. The call starts at draft time (CL sends the draft on a typing pause of ≥ 150 ms, and on each stable ASR partial) or, at the latest, when LA finishes, about 60 ms after submit. Its timeout is 900 ms from its start, with no retry; without a lead that is about t_submit + 0.96 s (`11-latency.md` §4.2, which owns these figures). The SDK defaults of 10 s and 2 retries are overridden [F: 00-challenges.md CH19].

### 7.2 Bind-H: Haiku and Jev must agree

Bind-H applies to pasted prose where a span has no adjacent cue (B10). Two calls run **in parallel, not in series**.

- **Haiku.** It receives the enumerated spans S1 … Sn, each with its sentence and zone, and the field list. It returns `{span_id → field_id | none}` under a strict schema whose values are enumerated IDs. Thinking is disabled, effort is low, and schema and instructions sit in the cached prefix. Haiku cannot output a value: it has no field of free type.
- **Jev.** From the start, for every span it answers a **field Choice** over the type-compatible fields, with a **companion Noul "does any of these fields fit?"**. A companion Noul works better than a "none" option [F: REQUIREMENTS.md]. It also answers the "stated?" Noul for every type-compatible pair. Jev does not wait for Haiku's selection.

A pair becomes `suggested` if and only if all of these hold: Haiku selected f for σ; Jev's Choice is f, its companion Noul and its "stated?" Noul pass their thresholds; the type fits; no competitor exists; and the zone is body or signature. Disagreement makes the field pending with the candidates. The deadline is 3.3 s after submit. A late answer is discarded and the span stays in the tray. Nothing is guessed (INV8).

Jev alone never selects a field. The Choice is one half of an agreement test, over options that code generated (INV10). This is consistent with `04-alternatives.md` §9.3, which keeps Jev as a "veto or confirmation of a code-generated option, never as a selector": Haiku's selection is the proposal, Jev's Choice confirms or vetoes it, and the outcome is only a `suggested` state ("Vorschlag"), which is never saved without an explicit accept. The Choice is used nowhere else in this file.

### 7.3 Cost and failure

| | Tokens | Price |
|---|---|---|
| Jev call | about 260 + 8 per question + 8 per option ≈ 600–900 [F: REQUIREMENTS.md for the formula; total E] | about $0.00004 |
| Haiku call | about 2–3 k input, mostly cached; 60–120 output [E] | about $0.0003 [E] |

Failure modes: Jev's German calibration is unknown, because no German evaluation exists [F: REQUIREMENTS.md]. If the "stated?" Noul cannot be calibrated to the stratum's ε, Bind-J strata stay pending-only. Haiku and Jev can agree on the same wrong plausible reading of truly ambiguous text. That is why ambiguity is detected structurally, by competing spans and type counts, and not by model disagreement. Detector: edit rate of `suggested` fields, and agreement rate per mail client.

---

## 8. Mood rules and the view/write collision rule

GR matches action frames on the mention lattice, not on strings. A frame is a lemma pattern with typed slots, for example for `assign_driver(tour, driver)`: "{tour} an {driver}", "{tour} bekommt {driver}", "{driver} übernimmt {tour}", "{tours} auf {driver} umsortieren". Slot types filter candidates: in "4741 bekommt Becker" (G4-050) the customer K-2004 Becker Baustoffe is not a candidate, because the slot takes a driver. Frames identify the action; they do not carry values.

Mood rules are deterministic and one-sided toward the preview.

| Surface | Reading |
|---|---|
| Imperative, infinitive, verbless telegraphic ("4741 an Hoffmann") | command |
| "kannst / könntest du", "bitte", "würdest du" + action verb | command (G5-064) |
| "kann / darf {driver} {tour} übernehmen?" (the subject is not the system) | question → C6, with a button "Zuweisung vorbereiten" |
| Declarative assertion of a reportable fact (whitelist: krank, gesund, Urlaub, wieder da, neuer Führerschein, wohnt jetzt in, Kennzeichen ist jetzt, übernimmt) | command → PREVIEW |
| Declarative assertion of an R3 state that contradicts D ("4730 ist storniert") | CLARIFY [Vorschau \| nur nachgefragt] (G5-070) |
| Assertion already true in D | ANSWER "bereits so", from the dry run's empty diff (G2-118) |
| Meta tokens in the instruction ("nicht ausführen", "nur ein Test", "noch nicht", "vielleicht") | block every preview of the request → CLARIFY (G5-061) |

**Collision rule.** If any write frame covers the instruction, the response is PREVIEW or CLARIFY, never EXEC of a competing view plan. If the view plan is also fully covered, the response is CLARIFY with both (G5-069). In G5-067, "Sortier Maiers Touren auf Sven Müller um", the sort reading leaves "auf Sven Müller" uncovered and the write frame covers every token. The response is a PREVIEW over the tours of D-105 on the filtered date, with the date shown as a carried constraint.

**Why.** A needless preview costs one click. A view shown instead of a write is a silent non-write (G5-067, G5-068). **Cost:** frame matching about 5 ms [E]. **Failure:** an assertion outside the whitelist is read as a question or falls to §16. Detector: the offline shadow teacher and rephrase-within-30-s audits (`10-decision-and-certification.md`).

---

## 9. Write targets

A target is accepted without a question only in these cases.

| Case | Typed | Voice |
|---|---|---|
| (a) Exact identifier after normalisation | accept | accept if the n-best list yields one existing identifier; two → CLARIFY |
| (b) Unique exact-spelling name of the slot type, and its phonetic class holds one record of that type | accept | accept |
| (c) Unique referent from context ("die", "den ersten", selection; `07-dialogue.md`) | accept | accept |
| (d) Several exact-spelling or same-class matches, one of which is the open record or the driver of the open tour | accept that one, with a chip naming the context, unless its diff is empty (then row (e) applies) | CLARIFY; context only orders the options (G4-056, G5-042, G5-045) |
| (e) Exact-spelling name whose phonetic class holds further records of the slot type, no context | **Every write, R1 included: CLARIFY** (default `ask_writes`). R0 (reads, opening a form): accept, with a "klingt ähnlich" chip. | CLARIFY |

Row (e) is the resolution of `04-alternatives.md` §9.3. "Meier krank" (G1-108), typed on the dashboard, gives CLARIFY among the three records of the class: Meier, Thomas (D-104), Maier, Tobias (D-105, krank seit 12.12.) and Meyer, Andreas (D-106), with the exact spelling first. The tenant setting `typed_homophone` has three values (integration decision ID-4 (`04-alternatives.md` §11); C-REF-HOMOPHONE in `A-convention-book.md`; `06-grounding.md` §5.6). `ask_writes` is the default: every write target asks, R1 included, and reads take the exact match with the "klingt ähnlich" chip. `ask_r2plus`: R1 writes behave like reads, so the preview shows the exact match with the chip, and R2 and above ask. `always_ask`: reads ask too. No value lets the exact spelling decide a write of R2 or above; `04-alternatives.md` §9.5 rejected that option. The reason: the rate at which a dispatcher who heard "Maier" on the phone types "Meier" is unknown and plausibly above ε, and a wrong target in a preview looks right. The cost: G4-066, G2-073 and G2-076 have golds that decide on the exact spelling; they now cost one question each (D5, not an error). Their corrected golds are in the gold correction table of `A-convention-book.md` §10. G4-052 ("Maier gesund gemeldet ab morgen") keeps its gold: only D-105 is sick, so the neighbours give an empty diff and are eliminated (§10.3); a question stays acceptable. Pick data from mode M0 inform the tenant's choice between `ask_writes` and `ask_r2plus`. With live analysis the question is usually an inline picker answered before Enter (`07-dialogue.md`).

Further rules. Two names in one utterance that fall in one phonetic class but resolve to different records lead to CLARIFY (G5-091: Hofmann D-117, Hoffmann D-114). An alias never upgrades a write target to an exact match (`00-challenges.md` §6.6 CH23); the preview shows the full record name and the alias chip. Every target is displayed with disambiguating attributes (INV6).

In G2-063, "Müller ist krank" with tour 4711 open, the exact matches are D-101 and D-102. Row (d) selects D-101, the driver of the open tour. The open record decides here: this is the integration decision for typed R2 targets with context. It agrees with `06-grounding.md` §5.4 (the open record is a hard elimination for typed persons), with `07-dialogue.md` §3.4 (within one role and type, context may eliminate; G4-048) and with elimination rule 6 of `10-decision-and-certification.md` (same slot and same entity type only). C-REF-CONTEXT in `A-convention-book.md` states the same rule. Row (d) does not apply when the context candidate gives an empty diff: in G4-066, "4731 auf Meier" with tour 4731 open, the driver of the open tour is D-105 Maier, who already drives it, so context does not decide and row (e) asks. In G4-047, the same surname with no open record gives CLARIFY with three options (D-101, D-102, D-103 Mueller).

**Bound.** Target precision for drivers must reach 99.95% [F: 00-challenges.md CH4], certified separately for typed and voice (S5, S9). **Detector:** undo of sick and assign actions within a day, per name class; picks in the clarification that differ from the exact spelling.

---

## 10. The preview is a dry run

### 10.1 Mechanism

`dryRun(action, targets, values)` executes the production command handler inside a transaction that is rolled back. It returns, per target: the before and after of every changed field, including derived ones (status open → planned); the cascade of linked records; the outbox messages that would be created; and the result of every rule in the action's rule set. WR renders the preview card from this result and from nothing else.

Rules are all evaluated, without short-circuit, at the target's **effective date**. Code 95 is checked against the tour date, not against today (G4-065). Rules are three-valued: PASS, FAIL, UNKNOWN. A FAIL on a hard rule blocks. An UNKNOWN precondition is never treated as passed (INV7′). It renders as "nicht prüfbar", with the missing fact named, and the preview never states that the target is eligible.

**Rule for UNKNOWN preconditions (decision ID-10; `00-challenges.md` §6.6 CH14; C-DOM-UNKNOWN in `A-convention-book.md`).** A write may proceed on UNKNOWN preconditions only with an explicit, itemised acknowledgement in the preview. The preview lists each unknown item on its own line ("Lenkzeit nicht prüfbar (Tachodaten vom 11.12.)"), each item is acknowledged separately from the confirmation, and the confirmation token (§12) includes the acknowledged items. Without every acknowledgement there is no confirm control. The tenant setting `unknown_on_assign.⟨check⟩` ∈ {`warn_ack`, `block`} decides per check. Under `block`, UNKNOWN blocks like FAIL. Defaults: `unknown_on_assign.tacho = warn_ack`; the untimed-tour overlap check is `warn_ack` (C-DOM-SAMEDAY); `licence = block`; a check with no setting is `block`. The system itself never selects or suggests a record whose checks are UNKNOWN.

A preview with a blocking result (a FAIL, or an UNKNOWN under `block`) has no confirm control. It offers cancel, alternatives labelled as suggestions and, for authorised roles, override with a reason.

Example, G4-068: "K-NL 77 auf Tour 4741". The plate is exact. At 16.12. the workshop entry ends "2026-12-16" with no return time, so availability is unknown. The vehicle's ADR approval is not recorded, so that rule is unknown too. Neither check has a `warn_ack` setting, so both block. HH-NL 4711 is offered, labelled as a suggestion. In G4-066 the overlap rule needs the times of tour 4731. Where they are missing, the result is UNKNOWN, not "fail" (`corpus/audit-G4.md` flags the gold's blocking claim as unverifiable). After the target question of §9 row (e), the preview shows "Überschneidung nicht prüfbar: Tour 4731 hat keine Zeiten" and needs the itemised acknowledgement (corrected gold in `A-convention-book.md` §10). In G4-062, "4741 an Hoffmann", the stale tachograph data give the same acknowledgement step.

### 10.2 Preconditions, empty diffs, false premises

| Situation | Response |
|---|---|
| Empty diff | ANSWER "bereits so". No preview, no record written (G2-118, G3-057). |
| False premise ("nochmal schicken" when nothing was sent, G3-052) | CLARIFY with the facts |
| Declared state conflict (unassign the driver of an in-progress tour, G4-070; delete an in-transit shipment, G4-078; sick report for a driver who is `on_tour`, G4-088) | CLARIFY with the allowed alternatives |
| Status of a blocked or retroactive write | C-DEF-STATUS in `A-convention-book.md`: a write that a rule blocks changes no status (G4-039: the form shows the stated driver as `blocked`, and the status stays open); a tour entered for a past date has a `pending` status that is asked (G4-046). |
| No target exists | ANSWER from the query. In G2-144 the tour lookup for drivers named Müller on 15.12. is run against D; an empty result is stated as such. The offered targets come from EN, not from WR: the near-miss search of `09-open-questions.md` §6.2 and the *shipment insertion* engine of its catalogue (§5.3). They are labelled as suggestions. |
| Value Partial after the target is fixed | The preview is not built. An inline input asks for the missing part ("gültig bis wann in 2031?", G4-047, G5-043). |

### 10.3 No-op elimination

If a value is Ambiguous and all readings but one give an empty diff, the remaining reading is previewed, **provided it triggers no blocking rule and no warning**. Otherwise the response is CLARIFY with all readings.

- G2-093, "Verschieb die 4741 auf nächsten Mittwoch": Ambiguous {16.12., 23.12.}. The tour is on 16.12., so that reading is empty. 23.12. is an ordinary Wednesday with no rule result. PREVIEW 16.12. → 23.12.
- G5-088, voice, "Leg 4750 auf nächsten Freitag", tour on 18.12.: Ambiguous {18.12., 25.12.}. 18.12. is a no-op, but 25.12. triggers the holiday rule. No elimination. CLARIFY [Fr 18.12. (keine Änderung) | Fr 25.12. – Feiertag].

The condition matters because a warning is evidence that the surviving reading may not be the intended one. C-TEMP-WD-NEXT and rule 2 of §1.1 in `A-convention-book.md` state the same condition, so the gold of G5-088 (CLARIFY) stands. The same elimination applies to targets: a candidate record for which the action gives an empty diff is removed (G4-052, §9).

**Why the preview is correct.** The diff is computed by the code that will commit it, on the data it will commit to. Preview correctness then reduces to plan correctness: action, targets and values (§5, §8, §9). **Cost:** about 40 ms p99 for one target, about 120 ms for 100 rows [E]; the replacement engine itself is assumed at 120 ms p95 [F: 00-challenges.md Assumption A8]. **Failure:** side effects outside the transaction (telematics push, driver app, EDI) are not in the rolled-back run. Detector: §19, dry-run fidelity.

---

## 11. Bulk writes

The scope of a bulk write is the denotation of a view plan, frozen as an ID set T with versions. The preview lists the rows (virtualised above 50, with counts by from-state), per-row rule results, and excluded rows with reasons. Confirmation applies to exactly T. The scope of a write is never "the view" implicitly: in G2-139, "Abholung. aber nur die nach Berlin", the refinement produces a new view plan, T is frozen again, and the preview shows the new count.

| Guard | Rule |
|---|---|
| Heterogeneous from-states | If the change would overwrite a state with operational meaning (sick, on_tour, in_transit, in_progress), the response is CLARIFY with subset options and counts. G4-074, "setz alle Fahrer in Köln auf verfügbar": [nur Ruhetag/Urlaub (n) \| alle außer krank und unterwegs (m) \| abbrechen], naming D-105 and D-112 as examples. |
| Distribution over several target values | "verteil seine Touren auf Sven Müller und Hofmann" (G5-091) has no rule. CLARIFY with code-generated options: [beide an Sven Müller \| beide an Hofmann \| 4730 Müller, 4731 Hofmann]. |
| Blocked rows | Never applied. The user chooses "alle oder keine" or "blockierte auslassen". |
| Version skips at commit | A row whose version changed since the preview is skipped and reported. Records that newly match the predicate are reported, not included. |
| Paired tours | The pair 4730/4731 is grouped by the convention book. A change to one member shows the other and offers the same change; it is never applied silently (G2-071). |

**Why.** The user confirms a displayed set, and exactly that set is written. **Failure:** very large sets make the synchronous dry run slow. Detector and limit: §19, measurement of the bulk dry run; above the measured row limit the preview shows a progress state.

---

## 12. Confirmation, concurrency, undo and voice

**Token.** `token = H(nf(plan), {(id, version)}, digest(rule results), effective dates)`, valid 10 minutes. The commit endpoint accepts only a valid token, and tokens are issued only with a rendered preview. Commit re-runs the dry run inside the transaction. If any version or rule result differs, nothing is written. A conflict card shows who changed what and when. In G3-073 the preview for Popescu on tour 4740 was built at version 17; J. Brandt committed Kowalski at 09:41:12. Confirm fails the token check and the card offers [Kowalski lassen | durch Popescu ersetzen | abbrechen].

**Forms on existing records** use a field-level three-way merge between the base version, the user's edits and the current record. Disjoint fields merge with a notice. The same field changed on both sides is a conflict that the user resolves.

**Saving a create form.** The visible form is the preview and "speichern" is the confirmation (G2-134, G2-136). Saving with a pending soft-required field needs an explicit acknowledgement ("das Datum reich ich nach") and flags the field as missing.

**Undo.** Each catalogue entry declares `undo ∈ {inverse_diff, compensate(action), none}`. A commit stores the inverse with the post-versions. Undo is itself a version-checked write; it fails visibly if someone changed the record since. `none` is printed on the preview: "nicht rückgängig zu machen". Messages already delivered are never reported as undone.

**Voice read-back.** R2 and R3 previews from voice are read back with disambiguating attributes, "Tour 4740, 15.12., Leipzig nach Poznań, stornieren?", and need an explicit "ja" or a click (G4-081). Spoken digit strings are parsed by identifier grammars per class (`06-grounding.md`).

**Bound.** D3 is excluded by construction: there is no commit path without a token. **Cost:** token check and commit re-run about 40 ms [E], after the user's click and outside the 0.5 s budget.

---

## 13. Workflows

A workflow is a declared state machine: `states`, per state `{panel query, inputs, engine calls, write steps}`, transitions and compensations. `start` creates an instance row (id, parameters, definition version) and renders step 1. Starting is R0.

**Step 1 is always a scope panel computed by queries only.** For "krank melden" it shows the driver with attributes, the existing absence record if any, the affected tours in the period, and an empty slot "Ersatzvorschläge werden berechnet". It needs no engine and no model, so it fits 0.5 s. The replacement verdicts (feasible, infeasible, unknown per tour) come from the feasibility kernel in EN and stream in (`09-open-questions.md`). If the workflow's driver falls under §9 row (e), the CLARIFY comes before the panel.

| Rule | Content |
|---|---|
| Per-step previews | Every write step is a §10 preview with its own confirmation. A step whose input is a suggestion is disabled until the user accepts the suggestion. |
| Background jobs | States queued → running → succeeded \| failed \| cancelled. `succeeded` is set only after a **postcondition check** that re-reads D. Wording is generated from the state: "läuft", "3 von 5 geprüft", "abgeschlossen und geprüft". No template contains "erledigt" outside `succeeded`. |
| Outbox | External effects go through an outbox. "gesendet" appears only on provider acknowledgement, "zugestellt" only on a delivery receipt, otherwise "Versand ausstehend". |
| Paired tours | As in §11: the partner is shown and offered, never changed silently. |
| Instance log | The log is the source of truth. An instance is resumable after reload and inspectable ("Was ist offen?"). |
| Cancel and compensation | Cancel stops open steps. Declared compensations for committed steps run only on request, each as a previewed write, and each is reported. |

Example, G3-057: "Fahrer Maier krank melden und Touren freigeben", D-105 open. Part 1 has an empty diff (sick since 12.12.): "bereits krank gemeldet". Part 2 freezes the tours of D-105 in the absence period and previews driver → none, status → open. Nothing is cancelled or reassigned.

**Correctness.** D4 is excluded by construction: status words are functions of job states. **Cost:** instance insert about 5 ms, scope queries about 30 ms [E]. **Failure:** a postcondition that is weaker than the claim. Detector: the definition review requires one postcondition per status word; AU samples succeeded jobs against D.

---

## 14. Compound requests through the action queue

Splitting, shared arguments and coverage per part are specified in `07-dialogue.md`. Splitting works on the instruction only. This section fixes execution.

- **Order and dependency.** Parts keep utterance order. Part j depends on part i if j's targets or preconditions are computed from i's effect. The preview of j is a chained dry run on the hypothetical state after i, labelled "setzt Schritt i voraus".
- **Execution.** R0 parts execute at once. R1–R3 parts wait in AQ, each with its own confirm. There is no "confirm all" across different actions.
- **Status per part:** ausgeführt (geprüft) · wartet auf Bestätigung · wartet auf Rückfrage · blockiert (Regel) · abhängig von Schritt i · fehlgeschlagen · verworfen · nicht unterstützt. If part i is rejected or fails, its dependents become verworfen with the reason.
- **Summary.** The summary line is generated from the statuses. "alles erledigt" exists only when every part is ausgeführt. "Alle rückgängig" runs the inverses in reverse order and reports each.
- **Conditional pairs.** For "A, und wenn das nicht geht B", the rule engine evaluates A. No blocking result → preview A and state that B was not needed. Blocking → preview B with A's failed rules (G3-068).
- **Asides.** A first-person clause with no catalogue action ("Ich geh kurz essen", G2-058) is shown greyed as "nicht als Auftrag gewertet". The reminder part becomes a task due 12:10 linked to tour 4712.

Example, G5-090 (voice, three parts): the view part executes; the assignment 4740/Kowalski is previewed with read-back; "ruf den Kunden an" matches the known-unsupported catalogue and stays in the queue as "nicht unterstützt: Anrufen". No part is dropped, because the response is assembled from the partition of the content tokens.

**Cost.** Each further part adds its own dry run, about 40 ms [E], in parallel when independent.

---

## 15. C9: requests without an action

A deterministic "no frame matched" cannot distinguish "unsupported" from "phrasing unknown". A refusal within 0.5 s therefore needs positive evidence.

| Stage | Condition | Response |
|---|---|---|
| ≤ 0.25 s | The part matches the curated **known-unsupported catalogue** (weather, traffic, telephony when not installed, food, general knowledge), or the LV out-of-scope head agrees with it | REFUSE naming the capability, with the nearest supported offer ("Aufgabe anlegen?") |
| ≤ 0.25 s | No frame and no view plan covers the part, and the catalogue does not match | FALLBACK with the true, checkable statement "Für «…» habe ich **keine Aktion gefunden**", with the understood entities as links. It does not say "nicht möglich". |
| ≤ 3.5 s | The long-tail path of `09-open-questions.md` produced a valid plan | PROPOSE "Verstanden als …?". A click leads to the normal preview. It is never a direct preview (S10 is proposal-only at launch). |

**Why.** "keine Aktion gefunden" is a statement about the system and is true whenever it is shown. **Cost:** about 30 ms server, about 150 ms end to end [E]. **Failure:** an in-scope request with unknown phrasing lands here (D6). Detector: FALLBACK rate against the 5% budget and frame coverage on logged write utterances.

---

## 16. Latency

Stage budgets are p99 targets in milliseconds. All are [E] unless a source is given. `11-latency.md` is authoritative for the shared stages.

| Stage | C3 typed | C3 paste 20 kB | C4 single | C4 bulk 100 | C5 start |
|---|---|---|---|---|---|
| Ingest, segment, zone (LA) | 2 | 12 | 2 | 2 | 2 |
| Mention lattice (LA) | 15 | 25 | 15 | 15 | 15 |
| Frames, parts, compile (GR) | 5 | 5 | 5 | 5 | 5 |
| Entity resolution, parallel; 10 ms per mention [F: 00-challenges.md CH4] | 10 | 15 | 10 | 10 | 10 |
| Parse and bind | 3 | 12 | 3 | 3 | 3 |
| Dedupe probe | 8 | 8 | – | – | – |
| Dry run and rules; C5: instance and scope queries | 30 | 30 | 40 | 120 | 35 |
| DEC; 5 ms [F: 00-challenges.md CH11] | 5 | 5 | 5 | 5 | 5 |
| Serialise | 3 | 5 | 3 | 6 | 3 |
| **Server** | **81** | **117** | **83** | **166** | **78** |
| Network, both ways | 40 | 45 | 40 | 40 | 40 |
| Client render, pre-mounted shells | 80 | 100 | 60 | 90 | 80 |
| **End to end, Route L and Bind-R** | **201** | **262** | **183** | **296** | **198** |

The LV witness of Route L runs in parallel with entity resolution, binding and the dry run. At its estimated 5–40 ms it adds nothing to the path; at 70 ms it adds at most 30 ms.

**Route L and Bind-R.** No vendor model is on this path. The figures are the same under the assumed and the measured regime. Headroom to 0.5 s is 200–300 ms, which absorbs a twofold error in every estimate except client render. The form shell, Bind-R fields, pending fields, tray, Route L previews and workflow scope panels meet 0.5 s in both regimes.

**Route J (action or target accepted only with a Jev veto check).** Assumed regime: about 340 ms p99 [F: 04-alternatives.md §9.4]. Measured regime, German host: a pending restatement with the resolved entities ("Vorschau wird vorbereitet: Tour 4741 · Becker, Anna (D-110)") within 0.47 s. The preview replaces it automatically at about 0.6–0.9 s if the Jev veto passes in time for D_J = t_submit + 1.0 s, the render deadline; the Jev answer must arrive by t_submit + 0.87 s [F: 11-latency.md §3.4]. That is the C7 contract, not the C4 one. A veto, or a miss of that deadline, gives PROPOSE. A late or missing Jev answer counts as a veto. The tenant option `hold_restatement` keeps tap-to-apply.

**Bind-J fields.** First paint waits for Jev only when the circuit breaker is closed and the rolling Jev p50 predicts arrival before t_submit + 340 ms; otherwise it paints at once. Jev fields are patched in place, additively. Figures from `11-latency.md` §4.2.

| Jev latency | No typing lead | With 400 ms lead [E] |
|---|---|---|
| Assumed 0.15 s | All fields in first paint at 343 ms | Already cached; 239 ms |
| Measured, best case (p50 0.28 s) | About half in first paint (≤ 470 ms), the rest patched | Cached; 239 ms |
| Measured p50 0.65 s (German host) | First paint 239 ms with Bind-R; **Bind-J patch at about 0.80 s** | All fields in first paint at about 0.44 s |
| Measured p95 0.72 s (German host) | Patch at about 0.87 s | Patch at about 0.47 s |
| Timeout 900 ms from the call's start, no retry | The pairs stay pending | Same |

Stated plainly: **under measured Jev latency and without a typing lead, Bind-J fields arrive after 0.5 s**, at about 0.80–0.87 s, late by about 0.30–0.37 s. The 0.5 s claim for forms therefore covers the shell and Bind-R fields in both regimes, and Bind-J fields only under the assumed regime or with a lead. In G4-089 (dictation) the pallet count after a repair and the negated reefer flag are Bind-J; they arrive at about 0.34 s assumed and about 0.8–0.9 s measured without lead. Closing levers, in order: pre-submit calls from live analysis; moving strata from Bind-J to Bind-R as certification data accumulate; distilling the "stated?" check into an LV head once that certifies; a regional Jev endpoint.

**Bind-H.** First paint 262 ms with deterministic fields. Haiku starts at about 60 ms.

| | Assumed (Haiku 1.4–3.0 s, Jev 0.15 s) | Measured (TTFT ≈ 1.0–1.8 s, 240–290 tokens/s, Jev p95 0.74 s) |
|---|---|---|
| Haiku complete, ≤ 120 output tokens | 1.46–3.06 s | 1.0–1.8 + 0.41–0.50 ≈ 1.5–2.3 s, median band |
| Jev pair checks, parallel from 60 ms | 0.21 s | about 0.8 s |
| Agreement and patch | 1.5–3.1 s | 1.6–2.5 s (`11-latency.md` §4.3) |
| Deadline 3.3 s | Later answers discarded | Haiku p95 is unknown; the deadline turns the tail into tray items |

In G4-082 (Edeka mail with a quoted reply) the body sentence places "bis Freitag, den 18.12." twelve tokens after "Anlieferung". That is B10. `delivery_date` arrives as a marked suggestion at 1.6–3.1 s; all other fields are in the first paint. The values of the quote (15.12., 17.12., 24 Paletten) are in the tray as "ältere Nachricht".

**Load [E].** 50 dispatchers × 3 requests per minute × 2.5 calls, 40% with Bind-J pairs ≈ 150 Jev requests per minute: 12% of the 1,200 requests per minute limit [F: REQUIREMENTS.md]. Under pressure, pre-submit calls are throttled first. That affects latency only. A 429 counts as a timeout.

---

## 17. Correctness per error class

| Class | Mechanism | Kind |
|---|---|---|
| D1 false fact | Diffs, cascades, rule results, counts and "bereits so" come from the dry run over D. Form values are parser outputs of user spans or copies of named records, with provenance. Models output only IDs of code-generated options. | By construction, given parser correctness, which is tested |
| D2 misinterpretation | Action: frame, type signature and Route L or J (`10-decision-and-certification.md`). Binding: certified strata; uncertain → pending. Target: §9. Scope: frozen ID set, displayed. | Bounded by ε per stratum (S4 per rule, S5, S6, S9) |
| D3 unconfirmed wrong write | Commit needs a valid token; tokens need a rendered preview; payload cannot create R1+ parts; save re-checks duplicates. | By construction |
| D4 overclaiming | Status words come from job and part states. `succeeded` needs the postcondition check. "kein Verstoß" appears only when every rule passed; unknown renders as "nicht prüfbar". | By construction |
| D5 clarification | Pending fields replace most blocking questions in forms. No-op elimination and context row (d) remove others. Row (e) adds questions, for R1 writes too under the default `ask_writes`. | Cost, measured |
| D6 coverage | Frames grow from logs. The long tail offers PROPOSE. | Cost, measured |

What is not proven: that the user reads the preview. Confirmation is not counted toward ε.

---

## 18. Signal independence

| Signal | Depends on | Independent of |
|---|---|---|
| Value parser | Parser specification, span | All models |
| Binding rule (cue, unit, frame) | Lexicon, clause segmentation | All models |
| Jev "stated?" Noul and field Choice | Jev weights, English gloss, the sentence | Rule lexicon; Haiku |
| Haiku span → field selection | Haiku weights, field list, payload | Jev; rule lexicon |
| Type compatibility | Catalogue | Models |
| Data: dry run, preconditions, dedupe, old-value match | D only | The whole language pipeline |
| User confirmation | The human | Weakly independent (automation bias); not counted |

Treated as **one** signal:

- Two Jev questions about the same pair. Noul and Choice are not comparable and re-asking adds nothing [F: REQUIREMENTS.md].
- Jev and Haiku on truly ambiguous text. Both follow the same plausible reading.
- All signals with respect to candidate generation (§5.4).

The value parser is a single point of failure for wrong values. If it reads "12.400" as 12.4, every later signal sees 12.4. This is why parsers are tested exhaustively and are not given a rate.

---

## 19. What must be tested or measured

| # | Test or measurement | Target or decision |
|---|---|---|
| 1 | **Parsers, exhaustively.** Property tests against the written specification: every date form × every τ in two years (KW 53, year rollover, DST); every number format × unit; the plate grammar × the official area-code list; round trip for each. | 0 failures. A defect is a specification bug, not a rate. |
| 2 | **Binding strata B1–B10.** Precision per stratum on held-out labelled field instances, reported separately for typed, voice and paste. At the planning target ε_int = 0.07%, 4,279 fired instances with 0 errors per rule [F: 00-challenges.md §6.5], that is 10 × 4,279 = 42,790, about **43,000 labelled field instances** over the ten rules. (At ε = 0.1% the figure would be 10 × 2,995 ≈ 30,000.) The 43,000 are pooled over typed, voice and paste; a rule certified separately per input mode needs 4,279 per mode, up to three times the total [F: 12-evaluation-and-operations.md]. | Decides Bind-R, Bind-J or Bind-H per stratum |
| 3 | **Must-stay-empty.** ≥ 3,000 items [F: 00-challenges.md CH13], stratified by temptation: year-only, missing unit, customer default, copy-down, quoted mail. | 0 fills |
| 4 | **Zoning.** Boundary accuracy on real mails and chats, per mail client and export format. | Conflict detection ≥ 99%. Sources below target start with all payload values pending. |
| 5 | Jev "stated?" Noul on German sentences with English glosses: calibration and threshold, fitted on a split separate from the certification split. | Whether Bind-J can exist. If not, those strata stay pending-only. |
| 6 | Haiku span → field accuracy and p95/p99 latency (thinking disabled, effort low, cached prefix). | Bind-H deadline; whether Haiku ∧ Jev meets 99.5% per field |
| 7 | Share of stated fields filled by Bind-R at first paint, on real utterances. | Whether the 0.5 s claim is meaningful; alarm below 85% [E] |
| 8 | Jev latency from the production region, and the typing lead before submit. | The 300 ms wait window and the pre-submit policy |
| 9 | Target resolution for writes, typed and voice; rate at which the typed spelling differs from the intended driver. | ≥ 99.95% for drivers; the tenant's choice between `ask_writes` and `ask_r2plus` for `typed_homophone` |
| 10 | **Dry-run fidelity as a production assertion.** For every commit, preview diff + outbox list = committed change set + emitted events. | 100%. Any mismatch is a priority-1 alarm. |
| 11 | Dry-run p99 for one target and for 100 rows on production data. | Row limit for the synchronous bulk preview |
| 12 | Pending rate per form, tray size per paste, clarification rate. | Which SOFT conventions the tenant should fix |

---

## 20. Weakest points and their detectors

1. **Bind-R covers less than assumed.** If only 60% of stated fields bind by rule alone, forms open fast but half-pending, and the experienced latency is that of Bind-J. Detector: measurement 7.
2. **A parser specification error is a correlated error.** Detectors: test 1 before release; per-rule edit rate in production; the offline shadow teacher of AU on parsed values.
3. **Zoning of pasted mail.** A superseded value in the body zone with no competitor. This is where the first violation of a certified ε is expected. Detectors: measurement 4; zone conflicts; Haiku/Jev disagreement and edit rate per mail client.
4. **Typed spelling is not always what the user knows.** Row (e) asks for every write by default, but row (d) lets context decide in typed input, reads use the exact spelling, and so do R1 writes under `ask_r2plus`. Detectors: strip clicks, non-exact picks, undo within a day per name class.
5. **Side effects outside the dry-run transaction.** Detector: assertion 10.
6. **Unknown Jev calibration in German.** Bind-J may not certify at all. Detector: measurement 5. The fallback is pending fields, which are correct but cost clicks.
7. **Elided verbs in compound requests** ("Maier krank, Touren neu verteilen") can misattribute a shared argument. Detector: part-count disagreement between GR and the LV sketch head (`07-dialogue.md`).

---

## 21. Open issues for integration

1. **Jev field Choice versus `04-alternatives.md` §9.3 ("never as a selector").** Resolved (integration log 08 item 1): acceptable. The Choice is used only inside Bind-H, as one half of an agreement test with Haiku over code-generated options, and the result is a "Vorschlag" (`suggested`) only. That is a confirmation role in the sense of §9.3 (§7.2).
2. **Context row (d) for typed R2 targets** (G2-063, G4-048). Resolved (integration log 08 item 2): the open record decides in typed input. This agrees with `06-grounding.md` §5.4, `07-dialogue.md` §3.4 and elimination rule 6 of `10-decision-and-certification.md` (§9).
3. **Setting values of `typed_homophone`.** Resolved (ID-4): `ask_writes` (default; every write target asks, R1 included), `ask_r2plus`, `always_ask`. `exact_with_strip` is removed (§9).
4. **Corpus golds affected by row (e).** Resolved: the corrected golds of G4-066, G2-073 and G2-076 are in the gold correction table of `A-convention-book.md` §10. G4-052 keeps its gold by no-op elimination of the neighbours and gains CLARIFY as acceptable.
5. **FormPlan and judge.** Resolved: `00-challenges.md` §6.1 L-4 defines the field states and the tray, and §6.6 CH13 states the latency claim for Bind-R. `03-plan-language-and-responses.md` §3 carries the same states and the tray.
6. **Action identification.** Resolved (integration log 08 item 6): the Jev action Choice is dropped in favour of Route L and Route J. Frame coverage for writes stays an obligation of `05-understanding.md`.
7. **Status of a blocked assignment** (G4-039) and the status of retroactive tours (G4-046). Resolved: C-DEF-STATUS in `A-convention-book.md` gives both rules, and its §10 corrects both golds (§10.2).
8. **Suggestion engine for "no target" answers** (G2-144). Resolved by cross-reference: the near-miss search of `09-open-questions.md` §6.2 and the *shipment insertion* engine of its catalogue (§5.3) produce the offered tours (§10.2). **Remaining:** 09 does not yet describe shipment insertion beyond its catalogue row, and "assign D-102 to a tour" has no listed generator. Under `00-challenges.md` §6.3 a gold may not demand an option that no generator produces; that part of the G2-144 gold is a catalogue gap until 09 specifies it.
9. **Unknown preconditions.** Resolved (ID-10): §10.1 states the rule. A write proceeds on UNKNOWN only with an itemised acknowledgement; FAIL blocks; a tenant may set `block`.
10. **Binding-rule sample size.** Resolved (integration log 12): about 43,000 field instances (10 × 4,279 at ε_int = 0.07%), pooled over input modes (§19, row 2).
11. **Bind-H latency.** Resolved (integration log 11): 1.6–2.5 s under the measured regime (§16).
