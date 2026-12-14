# 06 — Grounding: the live analyser LA

This section specifies the live analyser LA. LA ties the words of a request to records, identifiers, places, times, numbers and units. It covers challenges CH3, CH4, CH7, CH20 and CH23 of `00-challenges.md`, and the admission side of the alias store AL.

LA does not decide what a request means. It reports what each span *could* be. The grammar reader GR and the learned readers build readings from these reports (05-understanding). The decision function DEC decides what is shown (10-decision-and-certification). LA is deterministic code over in-memory indexes. It contains no learned model and makes no remote call.

Labels: **[F: source]** is a fact from a named file. **[E]** is an estimate that a measurement in §13 must replace. Examples use the fixture tenant and τ = Monday 2026-12-14, 10:15, KW 51, unless stated otherwise.

---

## 1. Contract

### 1.1 Input and output

LA takes the utterance u (typed text, an ASR n-best list or pasted material), the catalogues K, the name and identifier indexes built from the snapshot D, the alias store, the frozen τ and the user ι. It does not read free-text fields of records (INV9).

```
Analysis {
  tau, input_mode: typed | voice | paste
  original: u0                        # unchanged input
  tokens:   [{id, span(u0), norm, keys}]
  mentions: [Mention]                 # the lattice; overlaps allowed
  flags:    {unknown_content_span[], polarity_unstable, lattice_truncated,
             tau_night_window, tau_doc?}
}
Mention {
  span        # code-point offsets into u0; for voice, lattice edge ids
  type:       identifier | entity | place | time | quantity | enum | field | closed_class
  sense       # e.g. more_than, via, origin, from_date
  value:      Complete(v) | Partial(known, missing) | Ambiguous([v1, v2, …])
  candidates: [{record | value, match_kind, confusables[]}]
  provenance: {rule_ids[], convention_ids[], edit_cost, source: typed | asr(hyp_ids) | alias(id)}
}
```

`match_kind` ∈ {`id_exact`, `partial_id`, `exact_unique`, `exact_multi`, `fold_exact`, `alias_curated`, `alias_learned`, `compound_split`, `edit1`, `edit2`, `prefix`, `phonetic`, `asr_alt`, `context_open`, `context_visible`, `session_binding`}. The last three are set by the dialogue layer (07-dialogue).

### 1.2 Three value states

Every value parser returns one of three states and nothing else.

| State | Meaning | Consequence |
|---|---|---|
| Complete(v) | The span fixes one value under FIXED and TENANT conventions only. | May be used. |
| Partial(known, missing) | Part of the value is stated, part is not: "3,5" without a unit; "bis 2031" for a day field. | No rule completes it. In a form the field is `pending`. In a view the user is asked. |
| Ambiguous([v…]) | The span admits several values. All are listed. | DEC eliminates, joins or asks (M-4, M-5 in `04-alternatives.md` §9.2). |

### 1.3 Rules that hold everywhere in LA

1. **Over-generation.** LA returns every typed reading of every span. A reading is removed only by a rule whose id appears in the trace.
2. **Exact evidence ends the search.** A span with an exact hit in any index gets no corrected variant.
3. **Phonetic and fuzzy evidence widens, never selects** (§5.4).
4. **Identifiers are exact keys.** After format normalisation a key exists or it does not.
5. **Arithmetic only in code.** No model computes or supplies a value (INV5, INV10).
6. **Nothing is dropped silently.** A span with no reading is an `unknown_content_span`. It blocks every reading that would skip it (05-understanding).

LA runs on every debounced keystroke and every stable ASR partial (M-1). It drives the chips and inline pickers of the client CL. τ is frozen at submit, and time values are recomputed then.

---

## 2. Normalisation

**What it does.** Normalisation produces tokens and comparison keys. It is lossless: the original string u0 is kept unchanged, and every token carries its code-point span in u0. Everything downstream refers to text by these offsets only.

| Step | Operation |
|---|---|
| N1 | Unicode NFC. Typographic quotes, dashes and non-breaking spaces are mapped to ASCII in the `norm` field only. |
| N2 | Tokenisation. Hyphens, slashes, dots and commas inside possible identifiers, numbers, dates and times become sub-tokens with a `glued` flag, so "HH-NL 4711", "03/2031", "3,5t" and "16–18" can be read as one unit or as parts. |
| N3 | Keys per token, as additional fields: `lower` (case fold); `fold` (ü → ue and u, ß → ss, diacritics stripped, ı → i, ł → l, ș → s); `phon` (Kölner Phonetik code). |
| N4 | Paste marks from CL: instruction segment, payload segment and zones (08-forms-writes-workflows). |

**Why it is correct.** No step changes u0. Two properties are tested on the corpus and on random Unicode strings, and asserted at run time: token and separator spans concatenate to u0, and every mention span is a union of whole tokens. Offsets carry coverage (which characters no reading uses), chips, and INV10 (a model may point at a span that code then parses). Capitalisation is kept, but no rule uses it as evidence (`04-alternatives.md` §9.5).

**Cost.** 0.1–0.3 ms for a typed request [E]; ≤ 12 ms for a 20 kB paste [E].

**Failure and detector.** An offset bug would mis-attribute coverage. A failed run-time assertion returns FALLBACK (INV8).

---

## 3. The mention lattice

### 3.1 Content

The lattice holds every typed reading of every span. Overlaps are normal. "Müller Logistik" gives a customer mention over two tokens and a driver-surname mention over the first. Mentions come from the identifier grammars (§4), the tenant name indexes (§5), the gazetteer (§6), the temporal grammar (§7), the quantity parsers (§8), the catalogue lexicon (entity nouns, field names, enum forms such as "unterwegs" → in_progress), the closed-class table (§3.2), the alias store (§10), correction edges (§5.5) and the compound splitter (§3.3).

### 3.2 Closed-class words carry all their senses

| Surface | Senses emitted | Examples |
|---|---|---|
| über | `more_than` (quantity follows); `via` (place follows) | "über 20 t"; "über Hannover" |
| ab | `from_date`; `origin`; `at_least` | "ab Montag"; "ab Hamburg"; "ab 5 Tonnen" |
| von | `origin`; `agent_driver`; `owner_customer`; `from_date`; `old_value` (in "von X auf Y") | "von Köln"; "Touren von Müller"; "die von gestern" |
| max | `at_most`; first name (driver D-115 Weber, Max; a customer contact); token of customer K-2006 Max Bahr (inactive) | "max 5 Paletten"; "touren von max" |
| essen | place Essen; verb "to eat" | "was fährt heut nach essen" (G1-031) |
| frei | status `available`; name token if D holds one | "Kühler frei" |
| halle | Halle (Saale); Halle (Westf.); storage-location prefix | "Sendungen in Halle 3" (G5-022) |
| nicht, kein, ohne, außer | negators; in voice also the polarity flag (§9.5) | |

LA never picks a sense. A sense is fixed later by what builds a complete reading: "über" before a quantity cannot be `via`, because no reading types a quantity as a place. If two complete readings survive, the request is ambiguous and DEC handles it. A name sense is emitted only if the tenant's data holds such a name, so common words cause no ambiguity in tenants without a matching record.

**Why it is correct.** All senses are emitted and none removed, so for known vocabulary the gold mention is in the lattice by construction. Unknown vocabulary is flagged and cannot reach EXEC. The target of ≥ 99.9% mention recall [F: 00-challenges.md CH3] is measured (§13).

### 3.3 Compounds

"Kühltouren", "Rewesendungen", "Berlintouren" and "ADR-Fahrer" join an attribute and an entity noun. Statistical decompounders are wrong on 5–10% of compounds [F: 00-challenges.md CH3]. LA uses none.

**Rule.** A token is split only if every part is an entry of the lexicon, a tenant index or the gazetteer, joined by nothing or by a linking element from a closed list (-s-, -n-, -en-, -e-, hyphen). All valid splits are emitted with `match_kind = compound_split`. A token that is itself an entry is never split.

| Token | Split | Mentions |
|---|---|---|
| Kühltouren | kühl + touren | enum reefer + entity tour |
| Rewesendungen | rewe + sendungen | customer K-2002 + entity shipment |
| Berlintouren | berlin + touren | place (role left open) + entity tour |
| ADR-Fahrer | adr + fahrer | flag + entity driver |

**Failure and detector.** A compound with an unknown part has no split and becomes an unknown span: a coverage cost (D6), not an error. The unknown-span log feeds the lexicon. Proper names are not split falsely, because exact entries are never split and the gazetteer is complete (§6.1).

**Cost of the lattice.** 2–4 ms [E]. Bounds: 64 mentions per request, 32 candidates per mention. Beyond them `lattice_truncated` is set and EXEC is blocked.

---

## 4. Identifier grammars

### 4.1 One grammar per class, exact keys only

Each class has a regular grammar for surface variants and one canonical key form.

| Class | Canonical form | Accepted variants (examples) | Check |
|---|---|---|---|
| Tour | 4 digits (length per tenant) | "4711", "Tour 4711", "die 4711", "Tour 4.712" | must exist |
| Shipment | S-dddddd | "S-104711", "S104711", "s 104711" | must exist |
| Order | A-yyyy-ddddd | "A-2026-00471" | must exist |
| Driver, Customer | D-ddd, K-dddd | "D109", "K 2002" | must exist |
| Plate | area code + 1–2 letters + 1–4 digits + optional E or H | "HH-NL 4711", "HHNL906", "LNL905", "M XY 77 E" | area code in the official list; must exist when used as a reference |
| PLZ | 5 digits | "04109", "PLZ 04109" | in the PLZ table |
| Phone, external reference | string as typed | "0171/555 12 34" | values, never keys |

LA normalises format only: case, separators, missing hyphens, class-defined leading zeros. It never substitutes or transposes a digit and never accepts a near key. A string that normalises to a non-existent key gives no reference reading. It gives a `no_such_id` mention whose `confusables` are existing keys at Damerau distance 1, the swap neighbours for voice (§9.3) and visible rows of the class. These can only become options: "Tour 4714 gibt es nicht. Meinten Sie 4711, 4712, 4741?" This is the "reference must refer" filter of `04-alternatives.md` §2.4. It is type consistency, not a preference for non-empty results.

**Plates without separators** are segmented against the official area-code list: "HHNL906" is HH-NL 906. Two valid segmentations give Ambiguous. If exactly one exists as a vehicle, only that one is a reference reading.

**A bare number is several things.** "4711" yields Tour 4711 (`id_exact`), vehicle HH-NL 4711 (`partial_id`) and the number 4711. The convention "a bare four-digit number is a tour" [F: analysis/conventions.md §5; G2-044] belongs to the convention book. Articles narrow the set in GR: "die 4711" fits Tour, "den 220" a vehicle (G2-046; a `partial_id`, so a PROPOSE by default, §4.2).

### 4.2 `partial_id`

Dispatchers shorten identifiers: "LKW 220" (HH-NL 220), "Auftrag 471" (A-2026-00471). A `partial_id` mention is produced when a class cue or article is present and the digits equal the numeric tail of a key of that class, ignoring leading zeros.

1. `partial_id` is never a strong resolution (§5.4).
2. One matching record: a one-option proposal for reads (PROPOSE "Verstanden als HH-NL 220?"); a `pending` field with one candidate in forms; an option, never a strong target, for writes. Several matches: all are options.
3. A `partial_id` reading never competes with an `id_exact` reading of the same span and class.
4. Digits inside an identifier of another class are offered only with that class's cue: "Sendung 4711" proposes S-104711; bare "4711" does not.

The proposal is the default because a short number that matches one vehicle today can match two after the next vehicle is added. A tenant may relax rule 2 for reads: the TENANT entry C-REF-PARTIAL-ID of `A-convention-book.md` has the setting `partial_id_reads` = `propose` (default) | `open_if_unique`. Under `open_if_unique` a read with exactly one matching record opens it, with a chip that names the full key. The corrected gold of G2-046 ("Zeig mir den 220") is PROPOSE.

### 4.3 Correctness, cost, failure

**Why correct.** The grammars are regular and tested exhaustively (§12). Existence is a hash lookup. If the user's own digits are a different existing key, LA cannot know; the chip "Tour 4712 · Hamburg → Köln · Yılmaz" (INV6) lets the user see it.

**Cost.** < 0.2 ms [E].

**Failure and detector.** The in-memory index lags D. On `no_such_id`, LA does one direct lookup on the read replica (≤ 5 ms [E]) before reporting non-existence. The index carries the snapshot version, and DL rejects a plan built on an older version than the record it touches.

---

## 5. Entity resolution

### 5.1 Tiers T0–T4

| Tier | Match | `match_kind` |
|---|---|---|
| T0 | Exact after case folding | `exact_unique`, `exact_multi` |
| T1 | Fold: ü = ue = u, ß = ss, ı = i, ł = l, ș = s | `fold_exact` |
| T2 | Damerau distance ≤ 1 (length 4–7) or ≤ 2 (length ≥ 8), into a closed vocabulary; typed prefix of ≥ 4 characters | `edit1`, `edit2`, `prefix` |
| T3 | Same Kölner Phonetik code | `phonetic` |
| T4 | Alias and exonym table: curated ("HH", "MUC", "Posen") and learned (§10) | `alias_curated`, `alias_learned` |

T4 is a lookup that runs alongside T0; its number is only a name. For every name span LA computes two sets:

- **Candidates:** the records at T0, T1 and T4. If there are none, the records at T2. If there are none, the records at T3.
- **Confusables:** all records of any type, inactive ones included, that share the phonetic key or lie within Damerau distance 1. The set is complete by construction, because both indexes are exact lookups over all records.

T3 is therefore always computed. When T0 answers, T3 changes nothing in the candidates. It only fills `confusables`.

### 5.2 Why phonetic keys only widen

A phonetic key is many-to-one. Meier, Maier and Meyer share the Kölner Phonetik code 67 [F: research note german_slu_asr.md §4; the note's own derivation, to be verified against a reference implementation]. In the tenant, Maier (D-105) is sick and Meier (D-104) is available. Schmidt (D-111), Schmitt (D-112) and Schmid (D-113) collide likewise [E: same derivation]. No empirical source supports phonetic keys as a resolver for German names [F: german_slu_asr.md §4]. A phonetic candidate may be an option, and it may block the strong resolution of another candidate. It never becomes strong.

### 5.3 Rules by situation

| Situation | Rule | Corpus |
|---|---|---|
| One record of the expected type at T0 or T1 | Resolved. Confusables are listed in the chip ("klingt ähnlich: Schmitt, Schmid"). Writes: §5.6. | G1-036 (corrected gold: hint chip, no question [F: corpus/audit-G1.md]) |
| Several records at T0 or T1 | All are candidates. "Müller": D-101, D-102 at T0, D-103 (Mueller) at T1. | G1-064, G2-062 |
| ASCII typing of a diacritic name | T1: "yilmaz" → Yılmaz (D-107). "stefan" → Stefan Müller (T0) and Ștefan Popescu (T1): both are kept. | G1-035, G5-045 |
| No hit at T0, T1, T4 | T2 (§5.5), then T3. Neither is strong. | "Beker" → Becker |

What several candidates lead to (a name filter, elimination by a relational constraint such as "Müller, der die 4711 fährt" → D-101, or a clarification) is decided in GR and DEC. LA guarantees that candidates and confusables are complete.

### 5.4 When a resolution is strong

DEC requires every mention to be strong before a plan is executed or previewed without a question (10-decision-and-certification, predicate RES). This table is normative.

| Mention | Typed | Voice |
|---|---|---|
| **Identifier** | `id_exact` and the record exists. | The digit grouping is unique for the class, the record exists, and every n-best hypothesis with a mention for this slot gives the same key. R2+ writes add a read-back (§9.6). |
| **Place or customer** | `exact_unique`, `fold_exact` or `alias_curated`, with one record or one gazetteer entry in scope (§6.3). Edit-distance neighbours do not weaken an exact hit. | The same, and no homophone exists among the places and customers the tenant uses. |
| **Person** | `exact_unique` or `fold_exact`, and no active record of the same type shares the phonetic key, or all such neighbours were removed by a hard elimination (relational constraint, premise, open record). Reads are the exception: a read with phonetic neighbours of an exact typed surname proceeds with a similarity chip; writes follow `typed_homophone` (§5.6, integration decision ID-4 (`04-alternatives.md` §11)). | No record of the same type shares the phonetic key, or all neighbours were removed by the open record, a premise or a session binding. Visible rows never decide between homophones. |
| **Any** | `edit1`, `edit2`, `prefix`, `phonetic`, `asr_alt`, `partial_id` and `alias_learned` on probation are never strong. | The same. |

A unique `edit1` candidate still becomes a correction chip or a one-option proposal. The person row is stricter because the specification sets driver precision at ≥ 99.95% [F: 00-challenges.md CH4].

### 5.5 Spelling correction

**Closed vocabulary.** A correction target is always an entry of the catalogue lexicon, the tenant's names, or the places the tenant uses. LA never corrects into the open German word list or into the full gazetteer. The word list (a hunspell de_DE dictionary; its licence must be checked [F: 04-alternatives.md §2.2]) serves only to recognise that a token is a valid word and so not a typo.

**Exact hits are never corrected.** A token with a T0, T1 or T4 hit in any index, the complete gazetteer included, gets no correction edge. This protects rare correct names from being "fixed" into common ones, the main trade-off of production spell correction [F: 00-challenges.md CH4].

| Input | Outcome | Why |
|---|---|---|
| "Sendungen nach Hamm" (G5-033) | Hamm (Westf.), not Hamburg | exact gazetteer hit |
| "Was geht nach Lahr?" (G5-036) | Lahr, not Lohr am Main | exact gazetteer hit |
| "Touren nach Wedel" (G5-037) | Wedel, not Wesel | exact gazetteer hit |
| "Bremer" | not corrected to Bremen | valid German word |
| "hambrug", "Berln" | Hamburg, Berlin, each with a chip | no exact hit; unique target |

**Uniqueness is judged on complete readings.** A correction is an extra lattice edge with an edit cost. LA does not choose per token. GR builds complete readings, and a corrected reading is acceptable only if (1) it is the only complete reading at the minimum total edit cost, (2) that cost is ≤ 2, and (3) no complete reading at cost + 1 differs in a corrected token. Example: "fahere" is near "fahre" (verb) and "Fahrer" (noun). In "alle fahere in köln" the edge to "fahre" builds no complete reading and the edge to "Fahrer" builds one. "Tuoren" → "Touren" works the same way. A unique correction of a non-entity token (a noun or function word of the catalogue lexicon) does not block EXEC. The correction is displayed as a chip. Corrections of entity names follow §5.4 instead: `edit1` and `edit2` are never strong.

**Cost.** Delete-index lookups take microseconds [F: 04-alternatives.md §2.2]; ≤ 1 ms per mention [E], against a limit of 10 ms p99 [F: 00-challenges.md CH4].

**Failure and detector.** A typo that is itself another existing name ("Maier" for "Meier") is an exact hit and is not corrected: see §5.6. A wrong shown correction is detected by chip removal and by undo within 10 s, which weight the audit sample.

### 5.6 Typed homophones: the binding resolution

The dispatcher types "Meier krank" (G1-108). "Meier" is the exact spelling of D-104 only, and Maier and Meyer share its key. The exact match may be right, or the dispatcher typed the common spelling of a name heard on the phone. The corpus gold was inconsistent here [F: analysis/conventions.md, conflict 13]. `04-alternatives.md` §9.3 resolves it, with the setting values fixed by integration decision ID-4 (`04-alternatives.md` §11):

| Request | Behaviour |
|---|---|
| **Write** (every risk class, R1 included), surname-only target with phonetic neighbours of the same type | Ask. CLARIFY lists the exact match first, then the neighbours, each with first name, base and status (INV6). With the inline picker of M-1 the usual cost is one tap before Enter. |
| **Read** (view, navigation, open question) | The exact match decides. The result carries a chip: "Meier, Thomas (D-104) · klingt ähnlich: Maier, Tobias · Meyer, Andreas". One tap switches. |
| Either, when a full name, a relational constraint, the open record or a session binding removes the neighbours | Strong by §5.4. No question. |

Tenant setting `typed_homophone` (C-REF-HOMOPHONE in `A-convention-book.md`), with three values:

| Value | Reads | R1 writes | R2+ writes |
|---|---|---|---|
| `ask_writes` (default) | exact match plus the "klingt ähnlich" chip | ask | ask |
| `ask_r2plus` | exact match plus chip | like reads: the preview shows the exact match with the chip | ask |
| `always_ask` | ask | ask | ask |

No value lets the exact spelling decide an R2+ write. `04-alternatives.md` §9.5 rejected that option. The pilot measures the confusion rate (§13, item 2); it informs the choice between `ask_writes` and `ask_r2plus`.

**Why correct.** A wrong write target is an R2 error that users confirm out of habit, and a PREVIEW with a wrong diff counts as wrong (00 §1.4). The rate of typing the wrong variant is unknown and plausibly above ε [F: 04-alternatives.md §9.3]. A read with a visible chip is cheap to correct. The pilot measures the rate (§13, item 2).

---

## 6. Places

### 6.1 A complete gazetteer with exonyms

The place index is not derived from tenant data. It is a complete gazetteer of localities in Germany, Austria, Switzerland and the EU, with PLZ, official qualifiers ("am Main", "(Oder)", "(Saale)", "in Holstein") and administrative parents.

Completeness is a correctness requirement. A tenant-derived index would lack Lahr, which would then be one edit from Lohr am Main (customer K-2008) and be corrected wrongly (G5-036). In a complete gazetteer "Lahr" is an exact hit.

| Layer | Content | `match_kind` |
|---|---|---|
| Exonyms | Posen → Poznań, Breslau → Wrocław, Mailand → Milano, Prag → Praha | `alias_curated` |
| Fold forms | "Poznan", "Wroclaw", "Koeln" | `fold_exact` |
| Codes | "HH", "MUC", "MG"; single letters ("M", "B") only where the convention book lists them (G2-049, G1-058) | `alias_curated` |
| Qualifier forms | "Frankfurt/Main", "Frankfurt a. M.", "Frankfurt Oder", "Halle/Saale" | `exact_unique` |
| Countries and regions | "Polen", "Bayern" as region objects | `exact_unique` |

Exonyms ship in the versioned global lexicon and pass the release gates of change management, not the alias pipeline. An exonym is displayed in both forms: "Posen (Poznań)" (G5-021, G3-110). A country is a region, never a city. "Touren nach Polen" with an empty result is answered as empty. It is never reinterpreted as Poznań (G5-032; the empty-result filter is forbidden by `04-alternatives.md` §2.4).

### 6.2 Collisions with words and other objects

"Halle 3" is matched by the storage-location index as one mention if the tenant has such locations; the place sense stays on the first token (G5-022). "Hamm" is an exact hit for Hamm (Westf.). If the tenant has an alias "Hamm" → Hamburg, both senses are kept and the request is ambiguous (§10.1); without one, a read takes Hamm (Westf.) [F: corpus/audit-G5.md, G5-033].

### 6.3 Namesakes

Halle, Frankfurt and about 17 Neustadts denote several places [F: brief/TENANT.md]. The gazetteer returns all as `exact_multi`. Seventeen options would be useless, so the data shortens the list.

**Rule.** For a namesake in a new query, LA asks DL for the row count of each namesake under the rest of the plan, for the entity and role of the reading. Only namesakes with rows in scope are offered, each with its count, plus "alle".

| Rows in scope | Response |
|---|---|
| Two or more namesakes have rows | CLARIFY or JOIN: "Frankfurt am Main (12) · Frankfurt (Oder) (3) · alle" |
| Exactly one has rows | The view over that namesake, named in full, with a mandatory chip that names the others as having 0 rows. This is a JOIN response: correct under every reading, and it says so. The JOIN row of the judge covers it (`00-challenges.md` §6.3). |
| None has rows | The empty result, with the namesakes named. No reinterpretation. |
| Qualifier or PLZ given ("Frankfurt (Oder)") | `exact_unique`, no question (G5-014, G4-044) |

Row counts shorten a list of options that are all shown or accounted for. They never pick a reading silently; hence the mandatory chip. In a **form** a namesake place is always a `pending` picker, because a new shipment may go to a place without rows; hints such as the customer's city only order the options and are labelled "Hinweis" (G4-013, G4-025). Voice follows the same rule (G5-017).

**Cost.** One grouped count per namesake mention, 25 ms p50 [E], in parallel with DEC's own queries.

**Failure and detector.** A missing gazetteer entry makes a real place an unknown span or a correction candidate. Unknown spans after a place preposition are logged with their T2 candidates and reviewed weekly. The gazetteer is compared with the official locality and PLZ lists at each release.

---

## 7. The temporal grammar

### 7.1 Why an own grammar

The open German rule grammars that were inspected have no rule for calendar weeks, "zwischen den Jahren" or "heute Nacht" across midnight [F: research note german_temporal_expressions.md KQ2]. The best published German tagger reaches 79.1 F1 for extraction plus normalisation, on narrative text [F: same note, KQ1]. No documented convention exists for "nächsten Mittwoch" or "bis Freitag" [F: same note, KQ3]. Date arithmetic is a listed Jev weakness [F: brief/REQUIREMENTS.md]. So the grammar is LA's own, conventions come from the convention book, and no model computes a date.

### 7.2 Output and frozen τ

For each time expression the grammar returns **all** candidate values. Each is a half-open interval `[a, b)` of instants in Europe/Berlin with a precision (minute, day, week, month, year), wrapped as Complete, Partial or Ambiguous, with the rule and convention ids. The convention engine CE then applies entry kinds: FIXED and TENANT entries reduce the set; a SOFT entry keeps all candidates; ALWAYS-CLARIFY keeps Ambiguous.

τ is read once, at submit, and passed to every rule. No rule reads a clock. Arithmetic is integer arithmetic on local calendar dates; conversion to instants happens once at the end (§7.8). A relative date carried over from an earlier turn is carried as the absolute interval it resolved to. Every result is displayed as an absolute date with weekday and, for weeks, ISO week and year: "Mi 23.12.2026", "KW 2/2027 (11.–17.01.)" (INV5).

### 7.3 Rule table

"C" Complete, "A" Ambiguous, "P" Partial. τ = Mon 2026-12-14.

| Expression | Result | Rule, kind, corpus |
|---|---|---|
| heute, morgen, übermorgen, gestern | C: 14.12., 15.12., 16.12., 13.12. (outside the night window, §7.6) | T-DAY, FIXED |
| diese / nächste / letzte Woche | C: ISO weeks Monday to Sunday: KW 51, KW 52 (21.–27.12.), KW 50 | T-WEEK, FIXED (G1-006, G3-011) |
| nächste Woche Mittwoch | C: 23.12. | T-WEEK-DAY, FIXED (G2-092) |
| bare weekday, not today ("Freitag") | C: next occurrence, 18.12. | T-WEEKDAY, FIXED (G3-031, G4-023) |
| **bare weekday equal to today** ("Mo", "Montag") | A: {14.12., 21.12.} | T-WEEKDAY-TODAY, ALWAYS-CLARIFY (G4-029, G1-069) |
| **nächsten ⟨weekday⟩**, weekday still ahead this week | A: {16.12., 23.12.} for Mittwoch | T-NEXT-WD, SOFT without default (§7.4) |
| nächsten ⟨weekday⟩, weekday is today or past this week | C: "nächsten Montag" = 21.12. | T-NEXT-WD-PAST, FIXED |
| **bis ⟨day⟩; von ⟨a⟩ bis ⟨b⟩** | C: ends inclusive: "bis Freitag" = […, Sa 19.12. 00:00) | T-RANGE-INCL, FIXED (G2-097, G5-051) |
| ab ⟨day⟩, frühestens ⟨day⟩ | C: lower bound inclusive, open end. Whether the field relation is "starts" or "overlaps" is a SOFT convention outside LA. | T-FROM (G5-013, G5-049) |
| **KW n**, n ≥ current week | C: "KW 52" = 21.–27.12.2026; "KW 53" = 28.12.2026–03.01.2027 | T-KW, FIXED (G1-013, G2-096, G5-084) |
| KW n, n < current week | C: next year: "KW 2" = 11.–17.01.2027; "KW 1" = 04.–10.01.2027 | T-KW-NEXT, FIXED (G2-095, G5-083) |
| am 24. (day ≥ today's day) | C: 24.12.2026 | T-DOM, FIXED (G2-090) |
| vom ersten bis dritten (day already past, no month) | A: {01.–03.12.2026, 01.–03.01.2027} | T-DOM-PAST, ALWAYS-CLARIFY (G2-104) |
| Mai 2029, 03/2031, Juni 27; 2031 | C at month or year precision (§7.7) | T-MONTH, T-YEAR |
| zwischen den Jahren | §7.5 | C-TEMP-ZDJ, SOFT |
| heute Nacht; heute Abend | C: [14.12. 22:00, 15.12. 06:00); 18:00–24:00 | TENANT windows (G2-100, G5-026) |
| viertel acht | C: 07:15 under the tenant's regional setting, shown as "07:15 (viertel acht)" | T-QUARTER, TENANT (G2-103) |

**ISO weeks.** Weeks follow ISO 8601: Monday to Sunday, week 1 contains the first Thursday. 2026 has 53 weeks; KW 53 runs from 2026-12-28 to 2027-01-03, and 2027-01-01 belongs to it [F: german_temporal_expressions.md KQ3]. "KW 53" asked for a year that has none returns no interval, and the response says so. A week is never "the week starting on 1 January".

### 7.4 "nächsten ⟨weekday⟩"

"Touren nächsten Donnerstag" on a Monday (G2-094) means 17.12. to some speakers and 24.12. to others. The grammar returns both. Then:

1. A TENANT decision, if one exists, reduces the set. A tenant may fix this entry only with evidence: the Clopper–Pearson upper bound of the minority reading in the pick statistics is ≤ ε, or an explicit decision (M-5).
2. Otherwise, for a write, DEC applies the no-op filter. "Verschieb die 4741 auf nächsten Mittwoch" (G2-093): Tour 4741 is already on 16.12., so that reading has an empty diff and only 23.12. remains. It is previewed only if it triggers no blocking rule or warning (08-forms-writes-workflows).
3. For a read, the denotations under both dates are computed. Equal → EXEC with a chip. Different → JOIN with two tabs, or CLARIFY.

One rule thus explains both G2-093 and G2-094, which the corpus analysis lists as a conflict [F: analysis/conventions.md, conflict 1].

### 7.5 "zwischen den Jahren"

No source defines the span [F: german_temporal_expressions.md KQ3]. The corpus gold accepts 28.–31.12., or 24.12.–06.01. if stated [F: analysis/conventions.md §1]. The convention book decides: C-TEMP-ZDJ in `A-convention-book.md` is SOFT, with the default 27.–31.12. and the alternative 24.12.–06.01. (the wider regional usage). A tenant may fix one of them (`zwischen_den_jahren`). LA returns both intervals, the default marked `soft_default`. For "Wer hat zwischen den Jahren Urlaub?" (G2-098) the result is computed under both spans. If the sets agree, the answer is shown with the default span stated. If they differ, the response is a JOIN that shows both. The span is always in the header. The corrected gold of G2-098 states 27.–31.12.

### 7.6 After midnight, and the end of the week

Between 00:00 and 04:00 (TENANT boundary `night_boundary`, C-TEMP-NIGHT; default 04:00 [E], measured in the pilot per `12-evaluation-and-operations.md`) a night-shift dispatcher may still mean the previous business day by "heute". LA sets `tau_night_window`. At τ = Tue 15.12. 00:40:

| Expression | Result |
|---|---|
| heute | A: {14.12., 15.12.} |
| morgen, morgen früh | A: {15.12., 16.12.} (G5-081) |
| heute Abend | A: {evening of 14.12., just past; evening of 15.12.} (G5-080) |
| heute Nacht | A: {the running night from 14.12. 22:00; the night from 15.12. 22:00} |
| explicit dates, KW, weekday with date | unaffected |

Outside the window the day words are Complete. The clock dependence is deliberate and settles the corpus conflict between G1-001 and G5-081 [F: analysis/conventions.md, conflict 7]. Likewise "diese Woche noch" on Sunday from 18:00 is Ambiguous between this week and the next (G5-082). A tenant without night shifts sets the boundary to 00:00.

### 7.7 Month and year precision are intervals

"Mai 2029" is `[2029-05-01, 2029-06-01)`. The grammar never turns it into a day.

- In a filter the interval is used as an interval: "läuft Schmitts Code 95 im Januar ab?" tests whether the expiry lies in January 2027.
- A date field needs a day. The step is a separate named rule: R-MONTH-END gives the last day of the month and applies only to catalogue fields flagged `expiry`. "CE bis 03/2031" → "31.03.2031 (aus 03/2031)".
- A year for a day field is Partial. "bis 2031" states no day and no rule fills 31.12. The field is `pending`. The tenant switch `year_only_expiry = ask | year_end_marked` defaults to `ask` [F: 04-alternatives.md §9.3; G4-047, G5-043].
- A week for a day field is Partial too: "Abholung KW 2" fills a range field; a day field is `pending` with the days of that week (G4-028).

### 7.8 DST, and durations on instants

Local dates become instants through the IANA time-zone database. A local day has 23 hours on the last Sunday of March and 25 on the last Sunday of October [E: EU rule; the research note marks it as unsourced].

| Case | Rule |
|---|---|
| Duration between two local times ("fährt um 1:30 los und ist um 4:30 da, sind das drei Stunden?", G3-074) | Convert both to instants, then subtract. The result is 2 h on 28.03.2027, 4 h on 31.10.2027, otherwise 3 h. |
| Local time that does not exist (02:30 on 28.03.2027) | No value; the response says the time does not exist. |
| Local time that exists twice (02:30 on 31.10.2027) | Ambiguous: "02:30 MESZ", "02:30 MEZ". |

### 7.9 Pasted documents: τ_doc

A relative expression in a pasted mail refers to when the mail was written. "Lieferung morgen" in a mail dated 11.12. means 12.12.

- A parsable date in the payload's header zone is τ_doc. Relative expressions in the body resolve against τ_doc and show the anchor: "12.12. (‚morgen' in Mail vom 11.12.)" (G5-089).
- No date in the payload: relative expressions there are Partial (anchor missing). They are offered with τ as a labelled assumption and stay `pending`.
- The typed instruction segment always uses τ.

### 7.10 Field binding by table

A time expression is bound to a date field by a catalogue table keyed by entity and marker. Binding is never inferred.

| Entity | Marker in the clause | Field | Kind |
|---|---|---|---|
| Tour | none, "am", "für" | `date` | FIXED |
| Shipment | "Lieferung", "Zustellung" | `delivery_date` | FIXED |
| Shipment | "Abholung", "abholen" | `pickup_date` | FIXED |
| Shipment | none ("Sendungen von heute") | {`delivery_date`, `pickup_date`} | SOFT, default delivery |
| Driver | "Urlaub", "krank" + time | absence interval, relation overlaps | FIXED for filters |
| Driver | "CE", "Code 95", "ADR" + "bis" | the named expiry field | FIXED |

For the SOFT row, "Sendungen von heute" (G1-002, G2-069) executes only if both bindings give the same rows. Otherwise the response is a JOIN, "Lieferung heute (n) · Abholung heute (m)" [F: 04-alternatives.md §9.3]. The bound field is always named in the chip ("Liefertermin: Mo 14.12."). An expression with no table row for the reading's entity leaves the reading incomplete.

### 7.11 Correctness, cost, failure

**Why correct.** Each rule is a pure function of (expression, τ, tenant settings) and is tested exhaustively against an independent oracle (§12). The grammar cannot show a wrong date *under its conventions*. It cannot guarantee that a FIXED convention is what this user meant. That risk is carried by the convention book and M-5: FIXED needs evidence, and everything else is enumerated.

**Cost.** < 0.5 ms per request [E].

**Failure and detector.** An expression outside the grammar ("Anfang nächster Woche", "Wochenende"; no gold item fixes them [F: analysis/conventions.md]) is an unknown span and blocks EXEC. A wrong FIXED convention shows in the chip-removal and undo rate per convention id and in disagreements of the offline shadow teacher (M-11). "Werktag" stays a TENANT entry because no source defines it [F: german_temporal_expressions.md KQ4].

---

## 8. Numbers and units

### 8.1 German number formats and R-LOCALE

| Input | Result | Rule |
|---|---|---|
| "3,5", "9,2" | C: 3.5, 9.2 | R-DE-NUMBER: comma is the decimal separator |
| "12.400", "3.500 kg" | C: 12400, 3500 kg | R-DE-NUMBER: a dot before exactly three digits separates thousands |
| "1.250,50 €" | C: 1250.50 EUR | both separators present |
| "Tour 4.712" | C: identifier 4712, with a chip | the class forbids decimals |
| "7,450 kg", "12.400" in a payload that is not purely German | A: {7450, 7.45}; {12400, 12.4} | R-LOCALE (G5-089) |

**R-LOCALE.** The German reading is FIXED for the typed instruction. For a pasted payload LA computes a locale signal per document: language of the surrounding text (function-word lists), currency and unit style, and any number that is unambiguous in one locale ("1,250.50" is English). If every signal is German, R-DE-NUMBER applies. If any signal is not, every number whose value differs between the locales is Ambiguous. The signal is one-sided on purpose. 7.45 kg and 7,450 kg differ by a factor of 1,000, and a plausibility rule that chose between them would be a guess.

### 8.2 Units; a missing unit gives Partial

Units come from a closed lexicon per quantity type: t, to, Tonnen; kg, Kilo; Pal, Paletten, Stellplätze; ldm, Lademeter; m³, cbm; €, Euro; km; h, Std, min; °C, Grad. "3,5t", "2,8 to" and "vier Komma zwei Tonnen" are Complete (3500 kg, 2800 kg, 4200 kg). Plans hold base units. The display keeps the user's unit and span.

"Gewicht 3,5" states a number and no unit. The result is Partial(3.5, unit missing) with the candidates {3,5 t, 3,5 kg} from the field's unit lexicon (G4-035). In a form the field is `pending`. In a filter ("Sendungen über 20") the user is asked, unless the field's lexicon has exactly one unit. LA never infers a unit from magnitude. A bare number with neither unit nor field cue binds to nothing.

### 8.3 Spoken and written-out numbers

R-SPOKEN-NUM is a finite-state transducer for German number words: cardinals ("zwölf", "zweitausendfünfhundert"), ordinals ("vierundzwanzigsten"), decimals ("drei Komma fünf"), "anderthalb" and clock forms such as "viertel acht". German says units before tens ("vierundsiebzig" = 74), which causes the digit swap of §9.3. For a quantity the transducer returns a value; for an identifier slot it returns digit strings. "vier sieben elf" is 4, 7, 11 as quantities and 4711 as an identifier.

**Correctness, cost, failure.** Every Complete value must pass the round-trip check: its canonical German rendering parses to the same value. The transducers are tested exhaustively (§12). Cost < 0.2 ms [E]. Failures are one-sided: an unknown unit leaves a Partial and a German document misread as mixed gives an extra question. Both are costs.

---

## 9. Voice

### 9.1 What the evidence allows

Published German word error rates of about 3–8% are for read speech; no source reports error rates for names, numbers or alphanumeric strings [F: research note german_slu_asr.md §1]. Biasing reduces misses on listed words and causes false insertions: a boosted word can appear without having been said [F: same note §2]. Vendor phrase lists hold 500–2,000 phrases [F: same note §2], against 640 drivers, 4,800 customers and 410 vehicles [F: brief/TENANT.md]. N-best input helps when the correct form is among the alternatives; reranking struggles when the correct parts are spread over several hypotheses [F: same note §5]. No German n-best figure exists.

Consequences: LA uses the whole n-best list, ignores the spelling of a transcribed name, normalises identifiers itself, and confirms whatever rests on sound alone.

### 9.2 N-best into a word lattice

The ASR returns up to N hypotheses with probabilities (N = 10 [E]). LA aligns them into one word lattice. Positions where the hypotheses agree become single edges. Positions where they differ become parallel edges with hypothesis ids and summed probability. §3–§8 then run over the lattice. Each mention records its supporting hypotheses; a mention absent from the 1-best gets `asr_alt`.

A lattice recovers an identifier whose parts are right in different hypotheses. It also over-generates combinations no hypothesis contained. That is safe: an identifier must exist and pass the agreement rule of §5.4, and a spoken name is never strong by spelling. DEC further requires the plan's normal form to be identical across n-best mass ≥ 0.95 (predicate STAB).

### 9.3 Identifier digit groupings

Each identifier grammar enumerates every digit string a spoken word sequence can denote and keeps those that match the class pattern.

| Spoken | Digit string | Key check | Result |
|---|---|---|---|
| "Tour vier sieben elf" (G3-101) | 4·7·11 → 4711 | exists | Tour 4711 |
| "vier sieben vier null" (G4-081) | 4740 | exists | Tour 4740; cancel is R2+, so read-back |
| "siebenundvierzig zwanzig" | 47·20 → 4720 | exists | Tour 4720 |
| "vierundsiebzig zwanzig" (G1-043) | 74·20 → **7420** | does not exist | no reference; question |
| "vierundsiebzig vierzig" (G3-105) | 74·40 → 7440 | does not exist | no reference; question |
| "ka en el siebenundsiebzig" (G3-104) | K, N, L; 77 | plate K-NL 77 exists | vehicle K-NL 77 |

**G1-043 corrected.** The corpus records the transcript "Tour vierundsiebzig zwanzig Fahrer" with the gold "driver of Tour 4720". The audit marks this wrong: "vierundsiebzig zwanzig" is 74 20, that is 7420; Tour 4720 is "siebenundvierzig zwanzig" [F: corpus/audit-G1.md]. LA follows the corrected reading. Tour 7420 does not exist, so nothing is opened. The corrected gold is CLARIFY with 4720 as an option (gold correction table of `A-convention-book.md` §10): "Tour 7420 gibt es nicht. Meinten Sie 4720 (Köln → Essen, Schmitt)?"

The option 4720 comes from the **swap rule**. Because German says units before tens, speakers and recognisers transpose the digits of a pair (74 ↔ 47). For a non-existent key LA generates neighbours by swapping within each pair, by Damerau distance 1 and from visible rows. A neighbour is only ever an option, even if it is the only one and is on screen, because what was said was a well-formed different number. This meets the criterion "identifier errors auto-accepted: 0" [F: 00-challenges.md CH20].

If groupings or hypotheses yield two existing identifiers of the class, the mention is Ambiguous and the user is asked. Plate letters are read through closed tables: letter names ("ka", "en"), the spelling alphabet ("Köln Nordpol Ludwig") and area-code city names.

### 9.4 Names: a phonetic class with more than one record always asks

In a transcript the spelling of a name is the recogniser's choice. "Meier ist krank" by voice (G5-042) may have been Maier.

1. The candidates of a spoken name are the union of T0–T3 over all lattice edges at that position, for the expected type.
2. If the phonetic class holds **more than one record** of the slot type, the response is always a clarification. Context (open tour, visible rows, recency) may order the options but not choose (G4-056, G5-040, G2-074). Only a hard elimination removes a neighbour: the open record as referent of a deictic expression, a premise, or a session binding.
3. If the class holds exactly one record, it is resolved with a prominent chip "verstanden als: Kowalski, Łukasz (D-108)". R2+ writes add the read-back.
4. First names follow the same rule: "Stefan hat sich krank gemeldet" (G5-045) has Stefan Müller and Ștefan Popescu in one class and asks.

### 9.5 The polarity flag for nicht and kein

A recogniser can insert or drop a negator. "Licht an" transcribed as "Nicht an" is a reported case [F: research note intent_engines_llm_fallback.md, issue report, snippet]. A dropped "nicht", or "kein" heard as "ein", inverts the plan while every entity stays right, so entity agreement across the n-best does not detect it.

LA sets `polarity_unstable` when (a) hypotheses within n-best mass ≥ 0.95 differ in the presence of a negator (nicht, kein-, ohne, außer, nie) at an aligned position; or (b) an aligned position holds a negator in one hypothesis and a word from its confusion table in another (kein/ein, nicht/noch, nicht/Licht, ohne/oder); or (c) the word confidence of a negator, or of a confusion-table word, is below a calibrated threshold.

A set flag blocks EXEC and PREVIEW. The response offers both polarities, written out ("ohne ADR" / "mit ADR"). The flag cannot catch a negator dropped in every hypothesis with high confidence. That residual is measured (§13, item 8) and is one reason the voice strata S8 and S9 are certified separately.

### 9.6 Biasing as candidates only; read-back for writes

**Biasing.** Tenant vocabulary may be passed to the recogniser within vendor limits, selected by context (names on screen, drivers of today's tours). A mention whose surface is in the active biasing list is flagged `biased`. A biased mention is a candidate only. It can become strong only with independent support: an unbiased decoding pass also contains it. Without a second pass, biased identifiers and places are never strong; biased names fall under §9.4, which already ignores spelling. Biasing thus raises recall and cannot raise the rate of wrong automatic resolutions.

**Read-back.** Every R2+ write from voice ends in a PREVIEW that is read back with disambiguating attributes ("Tour 4740, 15.12., Leipzig nach Poznań, stornieren?") and needs an explicit "ja" or a click (G4-081). Digits are read singly ("vier sieben vier null"), not in the speaker's grouping, so a swap is audible.

### 9.7 Correctness, cost, failure

**Why correct.** An identifier is accepted only if it exists, its grouping is unique and all hypotheses agree. A name is accepted only if its phonetic class holds one record. A polarity-unstable request is not executed. Each rule turns a known ASR failure into a question.

**Cost.** 5–8 ms for LA over 10 hypotheses [E]. The 0.5 s budget counts from the final transcript. Streaming latency and endpointing are outside it and unmeasured for German [F: german_slu_asr.md §6]; 11-latency states them separately.

**Failure and detector.** (a) The right word is in no hypothesis. No rule recovers it; the system asks about what it heard. Detector: n-best recall per token class (§13, item 1). (b) The vendor returns no n-best or no word confidences. Then nothing from voice is strong, and S8 and S9 stay in mode M0. (c) A sound-alike pair that the phonetic code separates. The mutation suite (M-11) includes pairs from ASR confusion logs.

---

## 10. The alias pipeline

Tenants and users have their own words: "Kühler" for reefer tours, "Nordtour", a nickname for a customer.

Alias record: `(surface, scope ∈ {user, tenant}, target = enum value | record | region | action frame, status ∈ {candidate, active, suspended, revoked}, evidence[])`. Curated aliases are entered by an administrator or shipped in the global lexicon. Learned aliases pass this pipeline:

| Step | Rule |
|---|---|
| 1. Kept events only | Evidence is a clarification pick in which the span was the only unresolved element, a tray item placed in a field, or an explicit teaching sentence ("Kühler heißt bei uns Kühltour"). The event counts only if its outcome was *kept*: no undo, correction or rephrase within 10 minutes, and for forms the record was saved with that value. |
| 2. Collision gate | The surface must not equal, fold-equal or share a phonetic key with any record name token, enum form, field name, action trigger, function word, number word or identifier pattern. The gate runs again nightly and on every record creation. A new customer "Kühler GmbH" suspends the alias "Kühler". |
| 3. Promotion | User scope after 2 consistent kept events by that user. Tenant scope after ≥ 3 consistent kept events by ≥ 2 users, or one administrator confirmation [F: 00-challenges.md CH23]. A contradicting kept event resets the count and sends the alias to review. |
| 4. Shadow gate | The alias is replayed against the regression corpus and the tenant's accepted requests of the last 30 days. It must change no accepted interpretation. |
| 5. Use with a chip | An alias-resolved element carries its alias id and a chip "gelernt: Kühler = Kühltour". A candidate alias only reorders clarification options. |
| 6. Suspension on correction | One correction attributed to the alias suspends it at once. All aliases are listed in settings with their evidence. Revocation is immediate. |

### 10.1 Limits

1. **No upgrade to exact for write targets.** For a write a learned alias never makes a target strong. The preview shows the full record name with the alias chip. During probation (20 kept uses without correction [E]; the length is set from measurement 9 of §13, per `12-evaluation-and-operations.md`) a learned alias is not strong for anything.
2. **No replacement.** If an alias collides with an entry, it is suspended. If an administrator keeps both, both senses stay in the lattice and the request is ambiguous, not remapped.
3. **Scope.** A user alias applies to that user only. Identifiers, dates and numbers cannot have aliases.

**Why correct.** An active tenant alias has three kept confirmations from two users, collides with nothing, changed nothing in replay, is shown at each use and is suspended on the first correction. **Cost.** One hash lookup per request. **Failure and detector.** Kept-but-wrong events: the audit sample over-weights alias-resolved requests.

---

## 11. Cost of each step

LA is local and calls no vendor model. Its latency is identical in the assumed regime (Jev 0.15 s, Haiku 1.4–3.0 s) and the measured regime (Jev p50 0.26–0.65 s, Haiku TTFT ≈ 1.0–1.8 s). All figures are estimates [E] for one core. The limits are ≤ 15 ms p99 for analysis and ≤ 10 ms p99 per mention [F: 00-challenges.md CH3, CH4].

| Step | Typed, typical | Typed, p99 | Voice, 10 hypotheses |
|---|---|---|---|
| Normalisation | 0.1–0.3 ms | 0.5 ms | 0.5 ms |
| Lattice, closed-class senses, compounds | 2–4 ms | 6 ms | 4–6 ms |
| Identifier grammars and key checks | < 0.2 ms | 0.5 ms | 1 ms |
| Entity resolution T0–T4 with confusables | ≤ 1 ms per mention | 3 ms | 3–4 ms |
| Temporal grammar | < 0.5 ms | 1 ms | 1 ms |
| Numbers and units; alias lookup | < 0.3 ms | 0.6 ms | 0.6 ms |
| **LA total** | **4–7 ms** | **≤ 12 ms** | **5–8 ms typical, ≤ 15 ms p99** |
| Namesake counts (only with a namesake) | 25 ms p50, parallel to DEC's queries | | |
| Direct lookup on `no_such_id` | ≤ 5 ms | | |

---

## 12. Exhaustive property tests (target: zero defects)

Grammars and value parsers are not strata and get no statistical certificate. They are deterministic functions with written specifications, verified by exhaustive and differential tests. The target is zero known defects. A defect found in production blocks the release and adds a permanent test.

| Component | Test space | Property or oracle |
|---|---|---|
| Temporal grammar | Every rule of §7.3 with every parameter (7 weekdays, KW 1–53, days 1–31, 12 months) × every day from 2026-01-01 to 2033-12-31 × times {00:00, 00:40, 03:59, 04:00, 10:15, 18:00, 23:59}. This covers the 53-week years 2026 and 2032, leap years and every DST change. About 10⁷ cases [E]. | Differential: a second implementation written separately from the convention book with another date library. Any difference is a defect or a gap in the book. |
| Intervals and states | All outputs of the sweep | Half-open and non-empty; inclusive ranges contain their end day; a local day is 23 or 25 hours only on DST days; Ambiguous has ≥ 2 distinct values; no Partial has a filled missing part; day words are Ambiguous exactly inside the night window. |
| Round trip | Every Complete time, number and quantity | Canonical rendering re-parses to the same value. |
| Identifier grammars | Per class: all 10⁴ tour numbers, all keys in the tenant's ranges, every tenant plate and 10⁷ syntactically valid plates [E] × every accepted surface variant | Each variant maps to its key; no variant of key A maps to key B. Every string at Damerau distance 1 from a key is `no_such_id` unless it is itself a key. Plate segmentations equal brute force. |
| Number words | Every integer 0–999,999; decimals to three places | words(n) parses to n; one value per string. |
| Digit groupings | Every 4- to 6-digit identifier × every spoken grouping | The enumerated strings contain the identifier. The table of groupings that denote two existing keys is recomputed nightly per tenant. |
| Number formats, units | Every string d{1,3}([.,]d{1,3}){0,3} × every unit surface | Value equals the brute-force specification; locale-dependent values are Ambiguous under a mixed signal; no unit-less number is Complete for a unit-bearing field. |
| Tiers and strong table | Every record name of a tenant snapshot and every single-edit corruption of it; one fixture per table cell | T0 and T1 find the name; a corruption is corrected unless it is an exact hit elsewhere, in which case no correction exists; confusables equal brute force; no never-strong kind is reported strong. |
| Gazetteer, phonetic code | Official locality and PLZ lists; a German surname list | Equality at each release; each exonym maps to one place; the code agrees with a reference Kölner Phonetik implementation. |
| Corpus regression | All grounding items of G1–G5 against the corrected gold | Exact match. |

The tests show that the code implements its specification. Whether the specification is what dispatchers mean is the task of the convention book, its validation with dispatchers (M-12) and the measurements below.

---

## 13. Measurements needed

Most come from the M0 pilot, where every request is restated and confirmed, so picks and corrections are labels.

| # | Quantity | Use |
|---|---|---|
| 1 | **N-best recall per token class** (names, tour numbers, plates, PLZ, places) at N = 1, 5, 10, with and without biasing, on tenant-like speech [F: german_slu_asr.md, next steps] | Upper bound on voice grounding; fixes N. If identifier recall at N = 10 is below about 98% [E], voice identifiers stay in read-back mode. |
| 2 | **Typed-homophone confusion rate**: how often a dispatcher types an existing variant other than the intended record | Informs the tenant's choice of `typed_homophone` (`ask_writes`, `ask_r2plus` or `always_ask`). No measured rate lets the exact spelling decide an R2+ write. |
| 3 | Mention recall of the lattice against blind gold | Target ≥ 99.9% [F: 00 CH3]. |
| 4 | Auto-resolution precision per type and `match_kind`; gold in top 5; auto-resolution rate | Targets ≥ 99.9% (drivers ≥ 99.95%), ≥ 99.5%, ≥ 95% [F: 00 CH4]. |
| 5 | Share of drivers, customers and used places with a phonetic neighbour, per tenant; namesake rate | Predicts the clarification cost of §5.6, §6.3 and §9.4 against the D5 budget. |
| 6 | Unknown-span rate by cause (compound part, unit, time expression, name) | Lexicon growth; D6 budget. |
| 7 | Pick distributions for SOFT and TENANT conventions: "nächsten ⟨weekday⟩", bare date on shipments, "zwischen den Jahren", night window (replaces the 04:00 boundary [E]) | Evidence before any entry becomes FIXED (M-5). |
| 8 | Polarity flip rate of the ASR and the share caught by the flag; biased-insertion rate | Residual must fit in ε of S8 and S9; biasing kept only if recall gain exceeds added questions. |
| 9 | Alias wrong-admission rate; time to suspension | Target: detectable within a day [F: 00 CH23]; sets the probation length (20 uses [E]). |
| 10 | LA latency p50 and p99 per step on production hardware; streaming ASR end-of-speech latency | Replaces every [E] of §11; input to 11-latency. |

**What LA cannot guard against.** A user who types an existing identifier other than the intended one, and an ASR that is consistently wrong on a word that yields an existing, unambiguous record. The defences are display (INV3, INV6) and, for writes, preview and read-back (INV2). Their rate is part of the measured stratum risk.

---

## Open issues for integration

1. **`typed_homophone` values.** Resolved (ID-4): the values are `ask_writes` (default: every write target asks, R1 included; reads take the exact match with the "klingt ähnlich" chip), `ask_r2plus` (R1 writes behave like reads in the preview; R2+ ask) and `always_ask`. `exact_decides` is removed, because `04-alternatives.md` §9.5 rejected it for writes. §5.6 and §13 carry the final values.
2. **Predicate RES for reads.** Resolved (ID-4, integration log 06 item 2): the read exception of §5.4 and §5.6 stands. `10-decision-and-certification.md` states it in predicate RES.
3. **Corrected non-entity tokens.** Resolved (integration log 06 item 3): accepted. A unique correction of a non-entity token ("Tuoren") does not block EXEC, and the correction is displayed (§5.5).
4. **`partial_id` for reads.** Resolved (integration log 06 item 4): the default is a one-option PROPOSE. `A-convention-book.md` has the TENANT entry C-REF-PARTIAL-ID (`partial_id_reads`: `propose` (default) | `open_if_unique`). The gold of G2-046 becomes PROPOSE.
5. **G1-043.** Resolved (integration log 06 item 5): Tour 7420 does not exist, so the corrected gold is CLARIFY with 4720 as an option. The gold correction table of `A-convention-book.md` and 13-traces-and-gaps carry it.
6. **"zwischen den Jahren".** Resolved (integration log 06 item 6): C-TEMP-ZDJ is SOFT, with the default 27.–31.12., the alternative 24.12.–06.01. and a JOIN if the sets differ (§7.5). **Remaining:** the night boundary (04:00) and the alias probation (20 uses) stay [E] until measured (§13 items 7 and 9; measurement table of `12-evaluation-and-operations.md`).
7. **One namesake with rows.** Resolved: the JOIN row of the judge in `00-challenges.md` §6.3 covers the response of §6.3 with its mandatory chip.
8. **Biasing support.** Remaining: the unbiased-pass check needs a second decoding pass or a vendor flag. Its latency is unmeasured. It is an open issue of `11-latency.md` and a row of the measurement table of `12-evaluation-and-operations.md`.
9. **Unverified facts.** Resolved in the register: `B-evidence-register.md` marks the Kölner Phonetik collisions (E-204) and the "Licht an / Nicht an" case (E-143) as unverified until the reference test of §12 has run. **Remaining:** the test itself.
