# 05 — Understanding

Status: v1. It replaces the in-house v0 and applies merge decisions M-1, M-2, M-3, M-5, M-13 and M-14 of `04-alternatives.md` §9.

This file specifies how an utterance becomes a set of readings in the plan language L, and what the decision function DEC receives. It covers the grammar reader GR, the convention engine CE and the local learned witnesses LP and LV. It answers CH1, CH2, CH5, CH6 and CH10 of `00-challenges.md` and the reading side of CH11 and CH18.

Three neighbours own what this file only uses. `06-grounding.md` (LA) owns mentions, names, places, identifiers, the time grammar, numbers, voice and aliases; this file takes the mention lattice from it (§2). `07-dialogue.md` owns follow-up modes, deixis, compound splitting and clarification wording; this file takes the context record. `10-decision-and-certification.md` (DEC) owns routes, modes, thresholds and certification; this file delivers to it (§13).

Labels: **[F: source]** is a fact with its file. **[E]** is an estimate that a measurement must replace. `RN:` is a note in `research_notes/AI dispatch workspace prior art/`. Corpus items are quoted against the corrected gold of the audits. The clock is Monday 2026-12-14 unless stated.

---

## 1. The idea and the pipeline

### 1.1 The idea

1. **Readings are enumerated, not guessed.** A deterministic grammar builds every complete typed reading of the request. A reading is a plan in L with an alignment to the tokens and a provenance for each element.
2. **A result is shown without a question only when the reading is unique and stays unique under every open convention.** Ambiguity is found by counting readings, not by a confidence number, as in the "semantically tractable class" of PRECISE [F: RN: nl_to_filter_nlidb.md].
3. **A default must not hide an alternative.** Where a convention prefers one of several type-compatible readings, the others are generated and tagged, and the data layer computes each one's result. Equal results are shown; different results are joined or asked (§6).
4. **Two local learned models watch the grammar.** LV tags which tokens carry meaning, the class, and whether a rendering matches the text. LP writes a plan with pointers into the text. Neither supplies a value (INV10).
5. **No vendor model is on this path.** Stages UP0–UP5 run on our own hosts, so their latency is the same in both latency regimes. Jev appears only as a veto in Route J (`10-decision-and-certification.md`); Haiku only in UP6.

### 1.2 Stages

| Stage | Component | Input → output | p50 / p99 |
|---|---|---|---|
| UP0 analyse | LA | text or ASR n-best → tokens, mention lattice | 3 [E] / 15 ms (constraint of `00` CH3) |
| UP1 enumerate | GR | lattice + context → every complete reading, with alignment, provenance, rule tags | 2 / 5 ms [E] |
| UP2 conventions | CE | readings → normal forms; FIXED applied; SOFT alternatives tagged; ALWAYS-CLARIFY marked; duplicates merged | < 1 / 1 ms [E] |
| UP3 witness | LV ∥ LP | raw text + context features → tags, class, OOS score, sketch, pair scores; an LP plan | LV 6 / 25 ms CPU int8; LP 40 / 70 ms GPU [E] |
| UP4 certify | code + DL | readings + witness outputs + denotations → certificate T1–T7, or a residue profile | code < 1 ms; DL 25 / 60 ms per denotation, in parallel [E] |
| UP5 residue | LP + code | profile → a checked LP reading, options, or a named gap | first response ≈ 0.3 s [E] (§10.3) |
| UP6 long tail | LT | no usable reading → Haiku 5.5 plan in the mention-reference DSL | `09-open-questions.md` |

UP0–UP2 and UP4 are deterministic. LV and LP are learned, with frozen, versioned weights. Their latencies are extrapolated from one public figure, 2.76 ms per sample for an int8 DistilBERT at length 32 on CPU [F: RN: local_low_latency_nlu.md], and must be measured (§15).

### 1.3 What runs when (M-1)

Understanding runs while the user types or speaks, not only at submit.

**Typed.** After each text change, debounced by 40 ms [E]:

1. UP0–UP2 run. The reading set is shown as chips under the input box: `Touren · Ziel: Berlin · Datum: Di 15.12.`
2. An ambiguous mention or role shows an inline picker in its chip: `Müller ▾ Stefan | Sven | Jan`. A pick before Enter answers the question with no extra round trip. This is the strongest lever on the 10% clarification budget (`04` §9.2).
3. UP3 runs in parallel.
4. When the reading set has been stable for 120 ms [E] and holds a complete read-only reading, DL pre-computes the denotations (UP4). Writes are never speculated; only the preview diff is pre-computed.
5. Results are cached under a hash of the normalised text and the versions of screen, catalogue, lexicon and convention book.

**Voice and submit.** The same steps run on each stable ASR partial and on the final n-best list. At submit, DEC decides from the cache if the text is unchanged; otherwise the stages run in sequence, inside the budget (§14).

Nothing is executed before submit. Chips come from the canonical renderer (§3.2), so a chip cannot say something the plan does not contain.

*Failure and detector.* A stale cache entry would show the reading of an older text; the submit handler compares the full key, not the time. An analysis that exceeds 25 ms on a long paste is cut, and submit takes the sequential path.

---

## 2. Inputs from other layers

**The mention lattice (LA).** GR reads mentions, not strings. A mention has a span, a type, candidates (record ids, enum members, intervals, numbers; never free text), a `match_kind`, confusable records and an edit cost. `06-grounding.md` guarantees three properties:

- **All senses are present.** "über" is more-than and via; "ab" is from-date, origin and at-least; "von" is origin, driver, customer, date and old value; "max" is at-most and a first name; "essen" is a verb and a city; "frei" and "neu" are statuses and names.
- **Time expressions arrive as absolute intervals, with every candidate.** GR does no date arithmetic.
- **A span with no sense is a mention of type UNKNOWN.** It is never dropped.

**The context record (`07-dialogue.md`).** Screen entity, active plan in normal form, open record, selection, snapshot version of the visible rows, pending question, the last two turns and session bindings. Which cue means which follow-up mode is specified there. This file requires only that each candidate mode is a separate reading and that carried elements have provenance `carried` (§5.2).

---

## 3. The single-source grammar (GR)

### 3.1 Lexicon

Entry types are entity nouns, field words, enum values, book-defined predicates ("frei", "überfällig"), relations, prepositions, operators, negators, coordinators, quantifiers, frames, particles and fillers. Two further types let a word be known without being executable:

| Type | Meaning | Examples |
|---|---|---|
| VAGUE(term) | no field behind it; blocks and names itself | dringend (on tours), kritisch, die großen |
| UNSUPPORTED(concept) | a known concept with no field or action | anrufen, Stau, Richtung Osten, Palettentausch |

A particle has an effect per construction and is never neutral by itself. A filler is neutral only at listed positions (§5.1).

The system lexicon is authored by linguists, with full forms generated from lemmas. Tenant values and aliases reach GR only as typed mentions. Every entry carries its meaning in L, its constructions, its provenance, its certification state (§7.4) and a positive and a negative test utterance.

**Capitalisation is evidence for no rule**, because dispatchers type lower case: 269 of the 583 corpus utterances begin so [F: analysis/constructions.md]. LV may learn from case.

### 3.2 One source, four artefacts, and the round-trip property

The grammar is written once, with L as abstract syntax and German as concrete syntax, following Grammatical Framework [F: RN: german_syntax_scope.md]. The build derives four artefacts from it: the reading enumerator (UP1); the canonical renderer, which gives one German rendering per normal form for chips, options, previews, "Verstanden als …" and the LV pair head; a plan sampler for tests; and property tests.

**Round-trip property.** For every plan p in normal form that the grammar can express, with the same context record:

```
enumerate(render(p)) = { p }
```

*What it gives.* An option, a chip or a restatement means exactly the plan it stands for. A rendering that parsed to two plans would be an ambiguous option. A rendering that parsed to another plan would be a false restatement.

*How it is established.* Testing cannot prove it for an infinite language. The renderer gives each element one fixed surface with an explicit marker ("Ziel: Berlin", "Status: offen ODER verspätet"), so the canonical sublanguage is unambiguous by design. The build then checks all construction pairs to depth 3 over a small catalogue, and 10⁶ sampled plans over the real catalogue [E for the size]. A failure blocks the release.

*Cost and failure.* No cost at request time. A new construction can make an old rendering ambiguous; the detector is the property test on every grammar or catalogue change (CH24). A plan from LP or LT that the grammar cannot express has no canonical rendering and can only be proposed (§10).

### 3.3 Construction inventory

This is the launch set. It extends the v0 list against the construction analysis of the corpus, which found 185 patterns in 583 utterances and 207 hard cases [F: analysis/constructions.md]. Item counts are from that file. The corpus was built to be hard, so the counts show what must exist, not traffic shares. Rows marked **new** were missing in v0. Construction ids carry the prefix K-. Ids with the prefix C- are entries of `A-convention-book.md`.

**Frames and noun phrase**

| Id | Construction | Example | Items |
|---|---|---|---|
| K-BARE | bare noun phrase or fragment → view, or the frame the screen implies | "offene touren morgen hh", "4711" | 245 |
| K-CMD | command frame with free word order; also sort, group, columns, limit, copy | "Tour 4712 stornieren", "sortier nach ziel" | 388 over 22 frames |
| K-ASSIGN (new) | assignment with no verb or a declarative verb | "4731 auf Meier", "Becker übernimmt 4741" | 22 |
| K-Q | question frames by question word and verb position (§9.1) | "wer ist krank", "Hat Becker die 4741?" | 160 |
| K-POLREQ (new) | polite or negated polar request, addressee as subject | "Kannst du nicht einfach alle Filter löschen?" | 15 |
| K-META | closed meta commands | "rückgängig", "zurück", "stopp" | 12 |
| K-SEQ | several frames at "und", "dann", comma (`07-dialogue.md`) | "sortier nach datum und zeig nur 5" | 14 |
| K-NP | `[QUANT\|DET]? [NEG? ADJ]* HEAD [POSTMOD]*`; state predicates | "die verspäteten Touren", "wer ist krank" | 174 |
| K-COMPOUND | compound whose parts are all lexicon entries. No statistical decompounder: those err on 5–10% of compounds [F: `00` CH3] | "ADR-Touren", "Rewesendungen" | 138 |
| K-DEMONYM (new) | place adjective in -er → a place with an open role | "Kölner Touren morgen" | G2-070 |
| K-PP | prepositional modifier, read by the role table (§3.4); fused forms (vom, im, zur) are split first | "nach Berlin", "vom 15." | 9 prepositions |
| K-REL | relative clause, one verb frame per lemma, may nest; genitives (new); ∃ / ∄ over a relation path | "Fahrer, die morgen eine Tour haben", "Maiers Touren", "Fahrer ohne Tour morgen" | 65 |

**Logic**

| Id | Construction | Reading | Items |
|---|---|---|---|
| K-NEG | "nicht" + adjective, participle or PP; "kein-" + noun; "ohne X"; "außer X"; "weder A noch B" | negated atom; flag false or is_null by head type; ∉. NOT(A AND B) is not a construction | 62 |
| K-NEG-DBL (new) | "nicht die ohne X", "außer die nicht X-ten" | the negations cancel; listed patterns only | 5 |
| K-NEG-UN (new) | prefix un- | lexicon-listed forms only; no productive rule | 4 |
| K-NEG-TEMP (new) | "noch nicht", "nicht mehr", "keine … mehr" | state negation, or a removing follow-up | 12 |
| K-NEG-CONTR | "nicht A, sondern B", "nicht nur A, auch B" | replace, or remove the restriction | 9 |
| K-NEG-META (new) | a negated instruction about the request itself | "NICHT ausführen" blocks the frame | 2 |
| K-HEDGE (new) | "nicht unbedingt", "vielleicht", "ca." | one lexicon token each; not a negator | 4 |
| K-COORD-VAL | values of one path, or identifiers, joined by "und", "oder", comma; "mit A und B" on one individual | ∈ {…}; a target set; AND | 17 |
| K-COORD-ATTR | attributive adjectives on different paths before a plural head; elliptical "Kühl- und ADR-Touren" | OR or AND, per C-FOLLOW-COORD (§6) | 6 |
| K-COORD-NP | "A nach X und die von B"; "und zurück" | distributed and non-distributed reading; pair of legs | 4 |
| K-CMP | operator + number + unit; "ADJ-er als"; symbols; "genau"; "zwischen …"; durations ("seit mehr als zwei Tagen") | comparison, strict or inclusive per C-DOM-NUM; derived field τ − timestamp | 121 |
| K-CMP-REF (new) | comparison with a record's value or another field | "mehr Paletten als S-104800" → RecordValue; "nicht aus derselben Niederlassung" → FieldRef | 3 |
| K-SUP, K-AGG | superlative, "die letzten N"; "wie viele", "Summe" | sort + limit; aggregate | 21 |

**Time, particles, repair**

| Id | Construction | Reading | Items |
|---|---|---|---|
| K-TEMP-BIND | an interval attaches to a date field of the head | every type-compatible date field is generated (§4) | 238 with a time expression |
| K-TEMP-EVENT (new) | status participle + "von ⟨date⟩" | the status-change timestamp joins the candidates | G5-016 |
| K-INTERVAL (new) | "ab D", "bis D", "seit D" + a state with an interval (Urlaub, krank, Werkstatt) | relation of D to the interval, per C-TEMP-RELATION | G5-049, G5-050 |
| K-ASPECT (new) | "heute noch raus", "noch frei", "schon geliefert" | a named macro per C-TEMP-NOCH; the particle is content | 32 with noch/jetzt |
| K-REPAIR | `X (äh)? (nee\|nein\|ich meine) Y`, Y of X's type | Y replaces X; X is shown as "verworfen" | 4 |
| K-METALING (new) | marker or qualifier correction with no value | "nicht nach, von"; "nee, Oder" | 2 |
| K-AFFIRM (new) | answer phrase while a yes/no question is pending | "Kein Problem", "passt" | G5-052 |
| K-FOLLOW | follow-up operators on the active plan | each candidate mode is a reading; conventions C-FOLLOW-* | 105 |

Two rules hold for every construction. It has a fixed meaning or a fixed, listed set of meanings, and no meaning depends on the size of a result. And a negator, operator or coordinator that no construction consumes leaves the analysis incomplete (§5.1): the grammar cannot skip a "nicht".

Negation and scope stay in the grammar because models are unreliable there: German negation scope was exact in 54% of cases in one clinical study [F: RN: german_syntax_scope.md], and Jev lists double negatives among its weak spots [F: RN: jev_quantitative_limits.md]. No model in this design decides polarity.

### 3.4 The role table

The reading of a prepositional or bare value depends on (head entity, marker, value type). The table is generated from the catalogue and edited in `A-convention-book.md`. Excerpt for tours:

| Marker | Value type | Licensed roles (all are generated) | Entry kind |
|---|---|---|---|
| nach | PLACE | destination | FIXED |
| von, ab, aus | PLACE | origin | FIXED |
| über | PLACE / NUMBER + UNIT | via / comparison > | FIXED |
| von, mit / von, für | PERSON (driver) / CUSTOMER | driver / ∃ shipment.customer | FIXED |
| für | a name typed PERSON and CUSTOMER | driver; customer | ALWAYS-CLARIFY (C-REF-ROLE) |
| (none) | PLACE | origin; destination | SOFT, no default (C-DEF-PLACE) |
| -er demonym, "hat ⟨Ort⟩" | PLACE | origin; destination; branch | SOFT, no default (C-DEF-PLACE) |
| any | TIME | the entity's date field (C-DEF-DATEFIELD); on shipments each date field | FIXED; SOFT on shipments (C-DEF-DATEFIELD-SHIP) |

Pruning is by type only. "Aufträge von Becker" keeps only the customer, because orders have no driver path. No role is pruned because it has no rows (§4.3).

### 3.5 Algorithm, cost, failure

1. **Chunking.** Local patterns of at most 6 tokens produce typed constituents. Cost O(n · 6 · w) with n ≤ 30 tokens and lattice width w ≤ 5.
2. **Attachment and scope.** Each modifier attaches to each type-compatible head; each operator takes each scope its construction lists. The bound for 8 modifiers and 3 heads is 3⁸ = 6,561; type pruning leaves about 10 in the typical case [E]. Combinations are not scored. They are enumerated and merged on normal form.

The reading set is capped at 32. Hitting the cap sets the flag `truncated`, and the request cannot be tractable, so a blow-up on long input becomes a residue and never a truncated set that looks complete. Estimated cost 2 ms p50, 5 ms p99 [E]. The other failure, a missing sense or construction, is §11.

---

## 4. Reading enumeration with over-generation (UP1)

### 4.1 The rule

> **Over-generation rule.** GR returns every type-compatible reading: one for every date field a time expression could bind to, every role a marker or bare value admits, every slot a replacing follow-up could target, every mode a follow-up cue admits, and every scope a construction lists. A convention that prefers one of these does not remove the others. The preferred reading is tagged `soft_default`, the others `soft_alternative`, each with the id of the convention entry. Only an entry that the convention book marks FIXED (or TENANT) removes alternatives.

The rule answers one failure. A default written into the grammar as if it were the only meaning yields a single, complete, supported and wrong reading. No later check sees it, because nothing exists to compare it with. The corpus has the case repeatedly: G5-016 (the gold is the cancellation date, the default would be the delivery date), G5-026 (the gold is the creation time), G2-070, G5-049.

### 4.2 Entry kinds as GR and CE use them

| Kind | Effect on the reading set | What makes an entry this kind |
|---|---|---|
| FIXED | alternatives are removed | evidence that the minority reading's 95% Clopper–Pearson upper bound in the pick statistics is ≤ ε; or a definitional truth (unit arithmetic, "nach" = destination) (`04` §9.2, M-5) |
| TENANT | as FIXED, per tenant | a visible, versioned tenant setting |
| SOFT | all alternatives are kept and tagged | the starting kind of every new entry |
| ALWAYS-CLARIFY | all are kept; T7 fails by rule | the book says the question must be asked ("Touren für Becker", C-REF-ROLE) |

A new entry starts SOFT: a needless JOIN is cheap, and a FIXED entry that is wrong for some users is not.

### 4.3 What may remove a reading

| Filter | Example | Allowed |
|---|---|---|
| Type incompatibility | orders have no driver path | yes |
| FIXED or TENANT entry | "von Montag bis Freitag" includes both days (C-TEMP-RANGE) | yes |
| No-op write; an identifier reading that denotes no record | G2-093 "Verschieb die 4741 auf nächsten Mittwoch": 4741 is already on 16.12., so only 23.12. changes anything | yes |
| Context impossibility in a refinement | G2-052 "nur die nach Halle" on a list where only Halle (Saale) occurs | yes, shown as a chip |
| Empty or small result | prefer the reading with rows | **never** (G5-032, G2-020) |
| A model's preference | LV or LP ranks one reading higher | **never**; it orders options only |

Each removal is recorded with its filter and goes to DEC and the audit log.

### 4.4 Cost, correctness, failure

*Cost.* The reading count is multiplied by the open alternatives: up to four for a bare date on shipments. The cap bounds it. Denotations run in parallel (§6), so the added latency is the slowest query, not the sum.

*Correctness.* The rule makes no reading right. It guarantees that a default never executes unseen when it matters.

*Failure.* A convention is coded into a construction with no book entry, so no alternatives appear. Detector: the **over-generation conformance test**. For every (construction, entity, marker, value type) cell it derives the type-compatible bindings from the catalogue alone, and asserts that GR returns each one or that a FIXED entry names its removal. A new date field extends the test automatically.

---

## 5. Completeness and support (CH10)

### 5.1 Completeness

A reading is **complete** when every content token is consumed by one of its elements. Every token is content unless the non-content list licenses it **at its position**. The list is a versioned convention-book artefact of pairs (form, position condition), not a list of words:

| Form | Non-content when | Otherwise |
|---|---|---|
| Moin, Hallo, danke | at the utterance edge or as its own clause | UNKNOWN content |
| bitte, mal, halt, einfach | inside a command or polar-request frame | content |
| **nicht** | inside K-POLREQ, between the addressee subject and the verb phrase: "Kannst du **nicht** einfach alle Filter löschen?" (G2-106) | a negator, always content |
| Kein Problem | a yes/no question is pending (K-AFFIRM) | "kein" is a negator, "Problem" a status word |
| a reparandum X | a repair cue lies between X and a later Y of the same type | content |

Aspect and focus particles are never on the list: noch, schon, erst, nur, auch, mehr, wieder, gerade. A reading that treats "noch" as empty exists only as the listed alternative of C-TEMP-NOCH, which is computed and shown (§6.2). The reason is G5-024. In "Welche Touren gehen heute noch raus?" the word "noch" carries "not yet departed". A list that strips it leaves "Touren heute", which passes every other check and shows all 122 tours of the day.

When GR cannot consume a content token, it emits no complete reading. It emits a **partial reading**: the largest consistent plan plus the uncovered spans, each with a reason (`unknown_word`, `vague_term`, `unsupported_concept`, `unconsumed_operator`, `no_construction`). A partial reading can never be tractable.

### 5.2 Support

A reading is **supported** when every plan element has exactly one provenance:

| Provenance | Meaning | Shown as |
|---|---|---|
| `stated(span)` | built from these tokens by this lexicon entry and construction | plain chip |
| `carried(mode, turn, element)` | taken from the active plan by a follow-up mode | chip marked "übernommen" |
| `derived(rule)` | computed by code from stated values | chip with the absolute value ("Di 15.12.", "20.000 kg") |
| `convention(entry, kind)` | added or chosen by a book entry; SOFT entries say `soft_default` or `soft_alternative` | chip, with a toggle when SOFT |

For a plan that GR did not build (from LP or LT), each element must cite a span, and the citation must **re-derive**: the lexicon and the role table, applied to that span in that slot, must yield the same element. An element that does not re-derive is `unsupported`, and the plan cannot be shown as a result. Screen defaults are conventions too: the tours list default `date = today` (C-DEF-SCREEN) has provenance `convention` and is displayed (INV3).

### 5.3 The coverage union rule

The list can be wrong: an entry may declare a word neutral where it is not. LV therefore tags content independently, and the two are combined on the safe side (`04` §9.3):

> An unconsumed token **blocks** if it is outside the position-dependent non-content list **or** LV tags it as content above the head's threshold.

- LV can only add to the blocking set. It can never release a token.
- A token that the list licenses but LV calls content yields a PROPOSE that names it, and the pair (form, position) goes to lexicon review.
- A silently dropped token must be missed by a hand-written list and by a learned tagger together. Their error sources differ.

*Cost.* The content head shares LV's single pass (§8.2).

*Failure.* LV tags too much: needless proposals; detector: the rate of LV-only blocks per form. LV tags too little: the rule degrades to the list alone; detector: the mutation operator "drop a constraint" (§11.2).

---

## 6. Convention-robust denotation (M-5)

### 6.1 The algorithm

Readings that share tokens and structure and differ only in SOFT choices form a **convention family**.

```
robust(family F, D, τ):
  1. if a member uses an ALWAYS-CLARIFY entry:      return CLARIFY(options = F)
  2. A := every member of F                          # soft_default, if the entry has one, and all soft_alternatives
     if truncated:                                   return RESIDUE
  3. for each a in A, in parallel, on one MVCC snapshot at τ:
         d[a] := digest(⟦a⟧(D, τ))      # ordered ids + aggregates; for writes: targets + diff
     if any d[a] is late (60 ms [E]) or failed:      return RESTATE(options = A)
  4. if all d[a] are equal:
         return EXEC_OK(any member, chip = the open convention, watch = A)
  5. if the entry declares a join shape that fits:
         return JOIN(shape, members = A, breakdown per alternative)
  6. return CLARIFY(one option per distinct digest, rendered canonically, with counts)
```

- **Step 3.** One snapshot, so a concurrent write cannot disturb the comparison.
- **Step 4, `watch`.** The view keeps the family. A refresh or follow-up on which the members diverge re-runs the algorithm.
- **Step 5.** Join shapes are declared per entry in `A-convention-book.md`: a union view with a per-reading breakdown, tabs with counts, an answer plus a note, or a **primary reading with alternative chips**. In the last shape the rows of the default are shown, and each alternative is a chip that states its differing plan part and its live count. A JOIN must be correct under every member and show each (`03-plan-language-and-responses.md`).
- **Writes.** The denotation is the target set and the diff. Writes have no JOIN: different previews are asked, or the field stays `pending` (C-ASK-FIELD).

There is no step in which different denotations lead to a plain EXEC. The function returns a recommendation with its evidence; DEC chooses the response.

### 6.2 Where it applies at launch

| Book entry (SOFT) | Alternatives | Join shape | Corpus items |
|---|---|---|---|
| C-DEF-DATEFIELD-SHIP: bare or "von" date on shipments | delivery_date; pickup_date; created_at or the status-change time when K-TEMP-EVENT or the context adds it | tabs: "Lieferung heute (n) · Abholung heute (m)" | G2-069, G5-016, G5-026 |
| C-TEMP-RELATION: "ab D" / "bis D" on a record with an interval | STARTS (ENDS); OVERLAPS; for "ab" also STARTS-ON-OR-AFTER | answer plus note | G5-049, G5-050 |
| C-DEF-PLACE: place with no preposition, or a demonym | origin; destination; branch when a branch cue is present. No default | union with breakdown | G1-001, G2-070, G5-028 |
| C-FOLLOW-COORD: attributive adjectives joined by "und"; shared modifier across a conjunct | union / intersection; not shared / shared | each set labelled | G2-020, G2-018 |
| C-FOLLOW-NP: full noun phrase on the entity of the active list | NEW (default); MERGE | primary reading NEW with chips "Filter X übernehmen (n)" | G2-007, G5-002 |
| C-DEF-SCREEN: "alle" on a screen with a default date | keeps the default; removes it | "heute (n) · alle Tage (m)" | G5-103 |
| C-TEMP-NOCH: "heute noch", "noch raus" | the event lies after τ (default); the whole day | primary reading with chip | G5-024, G2-084 |
| C-TEMP-WD-NEXT: "nächsten ⟨Wochentag⟩" | next occurrence; that weekday in the next ISO week. No default | tabs; none if the no-op filter leaves one (G2-093) | G2-094 |

### 6.3 Correctness, cost, failure

*Correctness.* Let the intended reading g be a member of A. In step 4 the rows shown equal ⟦g⟧ at τ, and the chip names the open convention. In steps 5 and 6 the user sees g among the alternatives, with its count. The primary-reading shape is the weakest JOIN: g may be behind a chip, so chip use is monitored per entry. In no step does a SOFT default appear alone and unmarked when an alternative gives other rows. **The guarantee needs g ∈ A**, that is, the over-generation rule and a book that lists the convention at all (§11).

*Latency.* The stage costs the slowest of at most 32 parallel queries: 25 ms p50, 60 ms p99 [E, a requirement on DL]. With live analysis it is usually done before submit. Both regimes give the same figure.

*Failure and detectors.* Equal today, different tomorrow: the `watch` set. Too many JOINs: the JOIN rate per entry is reported, and an entry whose minority pick rate has an upper bound ≤ ε is promoted to FIXED. A deadline miss: the restatement with options, which is safe.

---

## 7. The tractability certificate (UP4)

### 7.1 Conditions

A request is **TRACTABLE** with plan p iff all seven hold.

| # | Condition | Checked on |
|---|---|---|
| T1 Uniqueness | After UP2 and the filters of §4.3, one normal form or one convention family remains; the set is not truncated | GR, CE |
| T2 Completeness | No token blocks under the union rule (§5.3) | GR, LV |
| T3 Support | Every element has a provenance (§5.2) | GR |
| T4 Resolution | Every mention is resolved at a grade that `06-grounding.md` lets decide for this role and risk. Identifiers are exact keys. A write target with confusables fails | LA's `match_kind` |
| T5 Input stability | Typed: total edit cost ≤ 2, each correction unique among complete readings. Voice: one normal form across the hypotheses holding ≥ 95% of ASR mass; no value from biasing alone | LA |
| T6 Certified elements | Every lexicon entry, construction, alias and convention entry used is `certified` (§7.4) | registry |
| T7 Convention robustness | No ALWAYS-CLARIFY entry; `robust(F)` returns EXEC_OK (equal denotations) | CE, DL |

The certificate is necessary for Route L, not sufficient. Route L also needs the witness signals of §8.

### 7.2 Conditional soundness theorem

| | Premise | Says |
|---|---|---|
| P1 | Lexicon senses | for each content token, the sense the user intends is in the lattice |
| P2 | Constructions | the way the user combined the tokens is a construction, with the intended meaning among its listed meanings |
| P3 | Conventions | every convention the reading depends on is in the book; FIXED and TENANT entries match this tenant's usage; each SOFT entry lists the intended alternative |
| P4 | Input | the text, or a hypothesis within the 95% mass, is what the user meant to enter |

**Theorem.** Assume P1–P4 for a request with intended meaning g. Then (i) g is in the reading set of UP1, up to a SOFT choice. (ii) If the request is TRACTABLE with plan p, then ⟦p⟧(D, τ) = ⟦g⟧(D, τ), and p = g unless they differ only in a SOFT choice that the response names in a chip.

*Proof sketch.* (i) By P4 and P1 each token has its intended sense as a mention. By P2 the intended combination is a construction. GR enumerates every combination of senses under every construction without scoring, so the intended reading is built. It is well typed, so type pruning keeps it. By P3 no FIXED entry removed it, and if it depends on a SOFT entry it is a family member. The filters of §4.3 remove only readings that cannot be the request. (ii) By T1 one normal form or one family remains, and by (i) it contains g. For a single normal form, p = g. For a family, T7 gives equal denotations (§6.1, step 4). T4 and T5 discharge P4 and value resolution as far as `06-grounding.md` proves them. T6 restricts the claim to elements whose premises were checked on a sample. □

The theorem is relative to the convention book. It says that a wrong tractable result is a failure of a named premise.

### 7.3 Premise failures and their guards

| Premise failure | Example | Guard before the result is shown | Detector after |
|---|---|---|---|
| P1: a sense is missing, another fits | "essen" known only as the city; "Neu" only as a status (G5-039) | LV class, sketch and pair score on the raw text; LP plan differs; tokens with a common non-domain sense in a general German lexicon fail T6 until reviewed | shadow teacher; undo and rephrase |
| P1 or P2 missing, nothing fits | "hinterherhängen"; "Bremen geht auch" (G2-012) | none needed: zero readings, residue (§10) | unknown-token and unconsumed-pattern lists |
| P2: a construction is missing, a more general one fits | "ab Freitag Urlaub" under the generic date comparison (G5-049) | LV pair score and LP (weak here); now K-INTERVAL as a SOFT family | mutation operator "change interval relation"; shadow teacher |
| P3: the convention, or the intended alternative of a SOFT entry, is not in the book | demonym before K-DEMONYM (G2-070); an unlisted date field | conformance test, for type-visible cells only | shadow teacher; dispatcher-validated gold; chip statistics |
| P3: a FIXED entry is wrong for some users | a two-sided range read inclusively | promotion needs pick statistics or a tenant decision | chip and undo statistics per entry and user |
| P4: the user typed another valid word | "Meier" for Maier | confusables chip on reads; write targets with confusables are asked (`04` §9.3) | re-query with the neighbour within 30 s |
| P4: ASR lost or inserted a word | a dropped "nicht" | T5; polarity tokens must appear in every hypothesis within the mass | voice strata S8, S9 certified separately |

A P3 gap that the types do not reveal has no guard before the result is shown. §11 is about that row.

### 7.4 Certification state of grammar elements

| State | Behaviour |
|---|---|
| draft | recall only: may add readings to options; fails T6 |
| shadow | parses live traffic; its readings are shown as PROPOSE; uses are logged for labelling |
| certified | may contribute to a TRACTABLE plan |

Promotion to certified needs a labelled sample of the element's uses with zero errors, sized in `10-decision-and-certification.md`. A new construction therefore costs proposals first, never errors.

### 7.5 The residue profile

When the certificate fails, UP4 emits a profile: the failed conditions, the readings and families, the partial readings with uncovered spans and reasons, LV-only blocks, the candidates per mention, corrections used, disagreeing hypotheses, uncertified elements and removed readings. §10 uses it.

---

## 8. The local witness family: LP and LV (M-2)

### 8.1 Why

The grammar's errors are systematic: a missing sense fails the same way every time, and a check built from the same lexicon shares the error. The witnesses are learned from text written by people and large models and read the raw utterance, so their errors are statistical. They run on our hosts, so they fit the 0.5 s budget in both latency regimes and have no rate limit.

### 8.2 Inputs

Both models receive one sequence, plus a type-bit vector per token from LA (could be: entity noun, field word, enum value, place, driver name, customer name, plate, identifier, number, unit, time, operator cue, negation cue, conjunction, ordinal, pronoun, listed filler, unknown):

```
[CTX] entity=tour | filters: date=<DATE1> status=open | open_record=<none> | rows=7 | pending_question=no
[PREV] "offene touren" → VIEW tour status=open
[UTT] touren nach berlin und hamburg          # raw, uncorrected, original case
```

For the pair head, LV also receives the canonical rendering of one reading.

**Never in the input:** record contents, notes, free-text fields, result rows, counts, visible-row values, or names the user did not type. Visible rows appear only as `rows=n` and as typed placeholders. Of a paste, only the instruction segment is passed. So text in the data cannot reach the models (INV9, CH21), and no model can prefer a reading because it has rows.

### 8.3 LV, the verifier encoder

German cross-encoder of about 110 M parameters [E], int8 on CPU, with pre-training and initialisation different from LP's encoder.

| Head | Output | Use |
|---|---|---|
| 1 content tags | per token: content, cue (NEG, OP, CONJ, FIELD, FOLLOW-UP), filler, reparandum; per clause: request or non-request; each NEG cue with the value span in its scope | the union rule (§5.3); the parity check |
| 2 class | multi-label C1–C9 plus speech act (request, yes/no question, wh-question, statement, correction, small talk) | must agree with the reading's class (§9) |
| 3 OOS | score that the request is outside the product | one condition of REFUSE (§9.3) |
| 4 sketch | the value-free skeleton: frame family (about 80 [E]), entity, follow-up mode, role family and polarity per value span | compared by code with the reading's sketch: agree, abstain or contradict |
| 5 pair score | for (u, rendering): P(equivalent), P(omits), P(adds), P(contradicts) | threshold signal for DEC; display order of options |

**Parity check** (code over head 1): for each value span, the number of NEG cues in scope must be even for a positive atom and odd for a negative one. Listed non-negators ("nicht unbedingt", "nicht nur", the "nicht" of K-POLREQ) are removed first. A mismatch blocks Route L.

Latency is in §14. The deadline is 30 ms. A late LV counts as abstain, and Route L is then unavailable for the request.

### 8.4 LP, the pointer parser

Encoder of about 280 M parameters with a 3-layer decoder and a constrained beam of 4 [E]. The output vocabulary is closed: about 2,000 catalogue symbols [E] plus pointers `@i..j` to contiguous spans. A mask enforces, at every step, the grammar of L, catalogue validity (the path exists, the operator fits the field type) and type compatibility (a value position may point only at a span for which LA has a candidate of the slot's type).

```
"touren nach berlin und hamburg"   → VIEW tour | destination IN @2 @4
"Becker übernimmt 4741"             → WRITE assign_driver | tour @2 | driver @0
"Touren für Becker"                 → VIEW tour | AMBIG( driver @2 , customer_via_shipments @2 )
```

LP never writes a value. Code turns each pointer into a value by taking LA's candidate for that span and slot. With no candidate the plan is invalid.

The deadline is 90 ms on the main path and 250 ms in the residue path. A late LP counts as "no plan".

LP has two jobs. It is the **second reader on every request**: its top plan is grounded, normalised and compared with GR's reading (`same`, `different`, `none`). Hand-written rules against learned weights is the most heterogeneous pair in the design. And it is the **residue reader** when GR has no complete reading (§10.3).

### 8.5 Training data

| Source | Volume [E] | For |
|---|---|---|
| **Plan-first synthetic.** Sample plans from L over about 5,000 synthetic tenants. Large models write each request in dispatcher style (telegraphic, lower case, typos, dialect, jargon, disfluent). **Round-trip filter:** a pair is kept only if a different model maps the text back to the same plan | 30 M pairs | LP; LV heads 1–4 |
| **Contrast sets.** Minimal pairs: negated / not; hedge / negator; AND / OR; ab / bis; von / nach; question / command; follow-up / new | 3 M | all heads |
| **Perturbations.** A gold plan with one edit, labelled non-equivalent: dropped atom, flipped negation, swapped role, AND↔OR, changed date field, changed mode | 20 M | LV head 5 |
| **Shadow-mode silver labels.** The input box is live but passive. The view or form the dispatcher builds by clicking in the next 30 s labels the typed text | 300,000 | all; distribution check |
| **Human gold.** Double-annotated in L, κ ≥ 0.9, adjudicated; LP and LV get disjoint halves | 60,000 for training | fine-tuning |
| OOS and near-miss requests, with dispatcher small talk | 40,000 | LV head 3; LP's UNSUPPORTED |

In plan-first data the label is known because the plan came first, and the plans come from L and the catalogue, not from the grammar's constructions. Silver labels have real wording and frequencies but are noisy. Calibration and test splits are in `12-evaluation-and-operations.md`. The volumes are planning figures; the learning curve per head and source replaces them (§15).

### 8.6 What LP and LV may and may not do

| May | May not |
|---|---|
| add a token to the blocking set | remove a token from the content set |
| block Route L by disagreement, parity mismatch, low pair score or lateness | make a request tractable |
| point at a span | produce a value, name, date, number or identifier |
| propose a residue plan, which code grounds and checks | have a plan shown as a result that fails grounding, coverage, support or the pair check |
| order clarification options for display | remove an option, or choose among readings for EXEC |
| vote on class and scope | decide a write: risk class comes from the catalogue |
| use capitalisation as a feature | override a FIXED entry, decide a record's identity, or see record text and result counts |

### 8.7 What the witnesses are worth

No German accuracy figure exists for either model [F: RN: local_low_latency_nlu.md]. The witnesses share the convention book with the grammar, because their labels are produced under it. If a convention is missing or wrong, GR, LP and LV agree on the wrong reading with high confidence. The design therefore multiplies no error rates. The accepted-error rate of Route L is measured directly, together with the correlation between "GR unique but wrong" and "witnesses agree" (`10-decision-and-certification.md`).

*Failure and detectors.* LV agrees too easily and adds no safety, or abstains too often and starves Route L: agreement rates split by GR-correct and GR-wrong items on the audit set, and the Route L share per day. LP is late when the GPU pool is down: it counts as "no plan" (INV8); latency histograms.

---

## 9. Mood and class detection (CH1)

### 9.1 The class is a property of the reading

No separate classifier routes requests. Each reading has a frame, and the frame fixes class and risk. Mood is read by constructions:

| Surface | Example | Reading | Class |
|---|---|---|---|
| verb-first, third-person subject, modal or haben/sein | "Kann Kowalski 4740 fahren?" (G5-063), "Hat Becker die 4741?" | feasibility or fact question | C6 / C1 |
| verb-first, addressee subject, action verb | "Kannst du 4740 Kowalski zuweisen?" (G5-064) | request | C4 |
| the same with a negative particle | "Kannst du nicht einfach alle Filter löschen?" (G2-106) | request | C1 |
| declarative, agentive assignment verb, present tense | "Becker übernimmt 4741" (G5-065) | request to assign | C4 |
| "warum" about data / about the system's last action | "warum ist 4730 rot" / "warum hast du das gefiltert?" | explanation / meta | C6 / C8 |
| imperative or infinitive with a write verb | "Tour 4712 stornieren" | write | C4 |

G5-063 and G5-064 differ in verb content and subject. A detector keyed on the modal alone gets one wrong [F: analysis/conventions.md, conflict 12]. The construction keys on both (C-ASK-MOOD).

### 9.2 The one-sided write rule

Errors must fall toward safety (`00` CH1).

1. **A write frame has no path to EXEC.** Every frame with risk ≥ R1 yields PREVIEW by type. The risk class is a catalogue attribute that no model output can change.
2. **Write verbs have no view sense.** "storniere", "verschieb", "weise … zu" exist only as write frames. A view reading cannot consume them, and one that skips them is incomplete.
3. **Collision.** If the reading set holds a write reading and a read reading of the same text, the read reading may not execute alone. DEC may PREVIEW, JOIN an answer with an offered action, or CLARIFY ("zuweisen (Vorschau)" / "nur nachsehen").

Rule 1 makes an executed wrong write impossible (D3). A wrong preview still counts as wrong (`00` §1.4), so LV's class and speech-act head must agree with the reading for Route L. Unpunctuated voice input weakens both sides at once, which is why voice writes are their own stratum (S9).

### 9.3 Out-of-scope evidence

REFUSE is a claim, and it can be wrong. It needs all of:

1. zero complete readings;
2. no domain anchor (no frame, no entity noun), **or** a hit in the known-unsupported table (Wetter, Witz, Dieselpreis, Stau, legal advice, translation);
3. LV's OOS head above its threshold whenever a domain word is present.

With condition 1 but not 2 or 3, the response is FALLBACK worded "nicht verstanden", never "geht nicht". If only a part is out of scope ("… und ruf den Kunden an", G5-090), the part is named and the rest is handled.

An out-of-scope request cannot be executed, since execution needs a complete reading. What can go wrong is a false "geht nicht", measured on the OOS set. No surveyed intent engine publishes OOS precision or recall [F: RN: intent_engines_llm_fallback.md], so the threshold has no prior.

---

## 10. The residue

### 10.1 More than one reading

A convention family is handled by §6: equal denotations give a tractable EXEC with a chip, different ones a JOIN or options with counts. An ALWAYS-CLARIFY entry and several records for one mention give options, and before submit an inline picker. Structural readings (scope, attachment, role) are rendered with the smallest attribute set that separates them, with equal denotations grouped.

No model chooses among readings; Jev is not asked to pick (`04` §9.2, M-3). Choice happens by elimination (§4.3), by a JOIN, or by the user. LV's pair score orders the options. Whether an option set is large enough is a conformal threshold in `10-decision-and-certification.md`. A pick is stored as a session binding and reused with a chip "wie zuvor: Stefan Müller".

### 10.2 Zero readings with a named cause

| Cause | Example | Delivered |
|---|---|---|
| `vague_term` | "Zeig mir die dringenden Touren" (G5-023) | partial reading plus the tenant's options for the term |
| `unsupported_concept`, `unknown_word` | "Was fährt heute Richtung Osten?" (G5-008); "Sendungen mit Palettentausch nach Berlin" (G5-001) | the named word, and the rest as a one-option PROPOSE |
| `unconsumed_operator` on a write | "4711, 4712, 4713 bitte stornieren – nur ein Test, NICHT ausführen" (G5-061) | no preview; a question that quotes the unconsumed part |
| identifier without a record | "Öffne Tour 4714" (G5-107) | "Tour 4714 gibt es nicht" plus near identifiers |

These are deterministic and render inside the fast budget, with the understood part as chips.

### 10.3 Zero readings, no named cause: LP as the residue reader

LP has already run in UP3. Code checks its beam in order:

1. **Ground.** Every pointer has an LA candidate for its slot. T4 and T5 apply.
2. **Cover.** The union rule. "Consumed" means pointed at, or a cue that LV tagged and the plan answers: a NEG cue needs a negated atom or a removing edit, an OP cue an operator, a CONJ a set or a part boundary.
3. **Support.** Every element re-derives from its span (§5.2).
4. **Conventions.** CE treats the plan as a grammar reading: FIXED entries are post-conditions, SOFT families are expanded, ALWAYS-CLARIFY yields options.
5. **Lint.** No redundant or contradictory atom; no AMBIG node left.
6. **Render and pair.** The rendering must round-trip; LV scores (u, rendering).

A plan that passes is delivered with `source = LP`. At launch it is a PROPOSE: "Verstanden als: … ?" with one tap. It may become automatic only with its own certificate (`10-decision-and-certification.md`).

*Why it helps.* LP reads phrasing no rule covers, such as the jargon "Sortier Maiers Touren auf Sven Müller um" (G5-067). Steps 1–5 use the grammar's lexicon, role table and conventions as a checker.

*Latency.* Network 30 + UP0–UP2 25 + LP 70 + checks and pair 20 + DL 60 + render 80 = 285 ms as a sum of p99 values [E], about 0.3 s, in both regimes. On CPU with the 250 ms deadline the sum is 465 ms.

*Failure.* LP and the checker agree on a plan the user did not mean. The PROPOSE form puts the user's eye on it; an accepted wrong proposal counts as an error in its stratum. If no plan passes, the request goes to UP6.

Each accepted residue proposal is a candidate lexicon entry or construction. After linguist review it enters the grammar in state shadow. This is how the tractable share grows.

### 10.4 The long tail (UP6)

When LP delivers nothing usable and the request looks in scope, LT makes one Haiku 5.5 call that emits a plan in the mention-reference DSL. The DSL has no literals: every value is a reference into LA's lattice. The DSL, its validator and its timing are in `09-open-questions.md`. LT receives the lattice, the partial readings and the uncovered spans. Its plan is then checked exactly as in §10.3.

The acknowledgement with the understood chips is local, inside 0.5 s. Result timing in both regimes is in §14. Every long-tail result is a PROPOSE at launch (S10).

---

## 11. False uniqueness

### 11.1 What it is

False uniqueness: the reading set holds exactly one complete, supported reading, and it is not what the user meant. The intended reading was never generated. T1–T7 hold. If LV and LP agree as well, the result appears with no warning. This is the worst case of the layer, because nothing in the response tells the user to doubt it.

The causes are the P1–P3 rows of §7.3: a missing sense replaced by another sense, a missing construction replaced by a more general one, and a convention that is absent from the book or FIXED and wrong for this user. The third is the hard one. GR, LP, LV and the annotators all work under the same book, so a gap in it is shared, and certification on gold labelled under the book cannot see it.

Before a result is shown, the guards are those of §7.3. Over-generation and the conformance test close the alternatives that someone listed or that the types reveal. Witness disagreement catches senses and constructions that the training text contains. New entries start SOFT or in shadow. None of these reaches a convention gap that the types do not show.

### 11.2 Detectors after the fact

| Detector | What it does and can see | Limit |
|---|---|---|
| **LV / LP disagreement log** | logs each request where GR was unique and a witness disagreed, with what the user then chose. Sees senses and constructions the grammar lacks | blind where the witnesses share the gap |
| **Offline shadow teacher** | a large model re-interprets 100% of executed requests asynchronously from utterance and context, without seeing our reading; denotation disagreements go to a human queue. It was not trained under our book, so it can produce readings nobody in the pipeline generated | its own errors load the queue; it lacks tenant conventions |
| **Mutation suite** | nightly: mutate the gold plan of labelled items (confusable entity, dropped constraint, flipped negation, changed role, rebound date field, changed interval relation, shifted date, changed mode) and present (utterance, mutant) to each detector. Gives miss and co-miss rates per failure mode, and drift | mutants are not the natural error distribution; nothing here enters the certificate |
| **Chip statistics** | removal, toggle or alternative-chip use within 10 s, per book entry, tenant and user. Sees conventions wrong for a sub-population and unwanted carry-over | the user must notice |
| **Undo and rephrase statistics** | undo within 10 s; rephrase within 30 s; re-query with a phonetic neighbour; explicit "falsch" | silent acceptance is invisible |
| **Dispatcher-validated gold** | a gold sample is checked with the tenant's dispatchers (M-12). Sees conventions the annotators share with the book | sample size |

Audit sampling is weighted towards requests with a chip action, an undo, a rephrase, a witness disagreement or several type-compatible fields.

### 11.3 What is claimed

1. Every occurrence is a failure of a named premise (§7.2).
2. The type-visible part of P3 is closed by construction and tested.
3. The rate among shown results is what the per-stratum certificate measures against ε. It is not derived from an independence assumption.
4. Each instance is systematic. One fix with a regression test removes it for every user and every later request.

The design does not claim that false uniqueness cannot occur. The residual that no detector reaches is a convention gap that the types do not show, that the shadow teacher shares, and that users do not notice. Its rate is unknown.

---

## 12. Worked examples

Verdicts are against the corrected gold. The corpus is the development set: a pass shows the mechanism and says nothing about coverage.

**G5-049 "Wer hat ab Freitag Urlaub?"** (drivers list). "Freitag" → 2026-12-18; "Urlaub" → absence of type vacation. Only the date sense of "ab" survives by type. K-INTERVAL builds the family of C-TEMP-RELATION:

| Member | Denotation in the fixture |
|---|---|
| STARTS on 18.12. (`soft_default`) | D-116 Frei, Markus |
| OVERLAPS [18.12., ∞) | D-103 Mueller, Jan (until 18.12.) and D-116 |
| STARTS-ON-OR-AFTER 18.12. | D-116 |

T7 fails: the denotations differ. Delivered: JOIN "Urlaubsbeginn Fr 18.12.: Frei, Markus (D-116). Außerdem am Fr 18.12. im Urlaub: Mueller, Jan (D-103, bis 18.12.)". This is the item's acceptable form. The named wrong answer, both drivers under the one label "ab Freitag", cannot be produced, because the sets are never merged under one label. With the generic date comparison alone, the overlap reading would be unique, complete, supported and wrong; this item is the reason for §4.1. G5-050 "Wer hat bis Freitag Urlaub?" mirrors it: default ENDS → D-103; OVERLAPS adds D-116.

**G2-070 "Kölner Touren morgen".** "Kölner" → PLACE Köln; "morgen" → 15.12. K-DEMONYM leaves the role open, and the demonym is a branch cue under C-DEF-PLACE, which has no default:

| Member | Denotation on 15.12. |
|---|---|
| origin = Köln | 4730 |
| branch = Köln | 4730, 4731 |
| destination = Köln | 4731 |

Delivered: JOIN showing 4730 and 4731 with "ab Köln (1) · Niederlassung Köln (2) · nach Köln (1)". The corrected gold says the origin reading gives 4730, the branch reading 4730 and 4731, and both must be stated. The original wrong answer, destination only and silent, cannot occur.

**G1-095 "ohne ADR"** (drivers list; status = available and home_base = Hamburg from two earlier turns). The mode of this elliptical follow-up is fixed by C-FOLLOW-EXCLUDE. Elements: `adr_cert is none`, stated("ohne ADR"); the two filters, carried. One reading; both tokens consumed. LV tags one NEG cue scoping "ADR": parity odd, atom negative. LP: `EDIT REFINE adr_cert=none @0..1`, same. TRACTABLE. Denotation: D-106 and D-113. The original gold listed only D-106; the audit adds D-113 (Schmid, Karl, Hamburg, available, no ADR).

**G5-103 "Zeig alle Touren außer die nicht zugewiesenen"** (tours list, date = 15.12.). "zugewiesenen" is an alias for `driver not_null`. "nicht" + participle gives `driver is_null`; "außer die …" excludes that set (K-NEG-DBL). The normal form is `driver not_null`. No single-negation analysis exists: dropping "nicht" or "außer" leaves a negator unconsumed, so the reading is incomplete. LV tags two NEG cues on one span: parity even, atom positive. If LP emitted `driver is_null`, the comparison would be `different`, Route L would be blocked, and "mit Fahrer" / "ohne Fahrer" would be offered. In the fixture the reading gives 4730, 4731, 4752; the named wrong answer is 4740 only. The date is a separate family (C-FOLLOW-NP, C-DEF-SCREEN); the gold's kept date is one member of that JOIN.

**G2-039 "Touren für Becker".** "Becker" → driver D-110 Anna Becker (exact surname) and customer K-2004 Becker Baustoffe KG (partial). On tours, "für" + a name of both types has two roles, and C-REF-ROLE is ALWAYS-CLARIFY here. Before submit the chip shows `Becker ▾ Fahrerin Anna Becker (D-110) | Kunde Becker Baustoffe (Essen)`. With a pick, the request is tractable at submit. Without one, CLARIFY carries exactly these two options, which is the gold. No model is consulted.

**G3-109 "zeig mir die touren nach essen und dann geh ich erstmal essen"** (voice). Both "essen" tokens carry the senses city and verb. K-SEQ splits at "und dann". Part 1 is a complete view: destination = Essen. Part 2 has no frame, and its tokens are not on the non-content list, so they block. Delivered at launch: PROPOSE "Touren nach Essen zeigen? Nicht als Auftrag gewertet: ‚und dann geh ich erstmal essen'". The gold is EXEC with no question, so the verdict is safe-cost: one tap too many. The item's wrong answers (two places, a reply about lunch) cannot occur. A candidate non-content entry, the first-person statement clause (subject "ich", no request verb, no frame), starts in shadow. Once its sample passes and LV tags the clause as non-request, the response is EXEC with the same visible line (INV3). LV alone cannot release the clause.

**G2-020 "offene und verspätete Touren"** (filters: date 14.–16.12.). "offene" → status = open; "verspätete" → delayed = true. K-COORD-ATTR builds the family of C-FOLLOW-COORD: the union gives 4712, 4740, 4741 in that range; the intersection gives nothing. Delivered: JOIN with "offen (2) · verspätet (1) · beides (0)". It shows the gold rows and tells an AND-minded user that the intersection is empty. The union was not chosen because the intersection is empty; that would be empty-result avoidance (§4.3). The date range is a second family: under C-FOLLOW-NP the primary reading is NEW, and the gold's kept range is the chip "Filter 14.–16.12. übernehmen (3)".

**Two short cases.**

- G2-106 "Kannst du nicht einfach alle Filter löschen?": K-POLREQ; "nicht" and "einfach" are non-content at this position only. Frame: clear filters. If LV tags "nicht" as a NEG cue, the parity check fails and the response is PROPOSE "Alle Filter löschen?". Whether LV learns this position is a measurement.
- G5-024 "Welche Touren gehen heute noch raus?" (10:15): K-ASPECT with C-TEMP-NOCH gives the default date = today ∧ status ∈ {open, planned} ∧ planned_departure > 10:15 → 4745, 4746, the gold, with the chip "ganzer Tag (122)". All 122 tours can no longer appear silently.

---

## 13. What DEC receives

One record per analysed text, cached:

```
Understanding {
  tau, input_mode, versions: {lexicon, grammar, book, catalogue, LP, LV}
  tokens: [{span, kind: content | noncontent(entry), lv_tag, lv_score}]
  readings: [Reading]            # complete and supported, max 32
  families: [{entry, members, digests, robust: EXEC_OK | JOIN(shape) | CLARIFY | RESTATE}]
  partial_readings: [{plan, uncovered: [(span, reason)]}]
  removed: [{reading, filter}]
  certificate: {T1..T7: pass | fail(reason)}
  flags: {truncated, lv_only_blocks, known_unsupported, vague_terms, late: [LV | LP | DL]}
  witness: { lv: {class, speech_act, oos, sketch_agreement, parity, pair[reading]},
             lp: {status: same | different | none | late, plan?, margin} }
}
Reading {
  plan, nf, class, risk, source: GR | LP | LT, rendering, alignment, provenance per element
  rules: [(id, kind: grammar | FIXED | TENANT | soft_default | soft_alternative | ALWAYS-CLARIFY)]
  mentions (from LA, with match_kind and confusables); context (mode, candidate slots)
  ambiguity_kinds: [referent | role | scope | date | mode | class | unit | segmentation]
}
```

Four commitments to DEC:

1. The reading set is complete in the sense of §4.1, or `truncated` is set.
2. Every reading in `readings` is complete and supported; anything else is in `partial_readings`.
3. Every rendering has the round-trip property, or the reading has `source ≠ GR` and a flag.
4. A late or missing witness is reported as late, never as agreement.

Which response is chosen, with which thresholds and in which mode, is in `10-decision-and-certification.md`.

---

## 14. Latency of the understanding stages

Stage figures are in §1.2; all are [E] except the 15 ms constraint on LA. Full budgets are in `11-latency.md`.

| Path | p50 | p99 |
|---|---|---|
| UP0–UP4 cold: max(LP, LA + GR + LV + pair), then DL | ≈ 70 ms | ≈ 135 ms |
| UP5 first response, with network and render (§10.3) | — | ≈ 285 ms |

Both rows are identical in the assumed and the measured regime, because no vendor model is called. With live analysis they are usually finished before submit. The regimes differ only in UP6: Haiku takes 1.4–3.0 s plus checks under the assumption; measured, the first token arrives at about 1.0–1.8 s median with unknown p95 [F: RN: small_llm_fallback_latency.md], and a deadline ends in FALLBACK. Jev's latency (0.15 s assumed; p50 0.26–0.65 s and p95 0.40–0.74 s measured [F: RN: jev_quantitative_limits.md]) affects Route J and nothing in this file.

What breaks the figures: LP on CPU when the GPU pool is down (150–250 ms; the 90 ms deadline reports it late, and Route L is unavailable for that request), and a four-part compound that lengthens the decode.

---

## 15. Estimated coverage and open measurements

### 15.1 Coverage is unmeasured

The tractable share q_T is the fraction of in-scope requests for which the certificate holds and no witness blocks. **It has not been measured.** No coverage figure is published for a hand-written German grammar on dispatcher input, and this product has no traffic yet. What exists:

- PRECISE found over 80% of user-study questions tractable, in English, on three benchmark databases [F: RN: nl_to_filter_nlidb.md]. This does not transfer.
- The development corpus has 583 utterances, 185 construction patterns and 207 hard cases [F: analysis/constructions.md]. It is adversarial by design and gives no traffic share. The audits flagged 110 of its gold items, with 13 convention conflicts [F: `04` §9.1], so coverage cannot be scored on it until the book settles them.
- The planning estimate is q_T ≈ 0.6 at launch and 0.75–0.85 after six months [E, `04` §8.2].

### 15.2 What it must reach

The clarification budget (10%) and the fallback budget (5%) close only if q_T reaches **about 0.75** (`04` §8.2). Below that, ε still holds, because uncertainty becomes proposals and questions, but the product asks too often. ε has priority over the budgets (`04` §9.4).

Two mechanisms of this file move the number in opposite directions, and neither effect is measured. Over-generation lowers the plain-EXEC share: a family with different denotations becomes a JOIN, estimated for 10–25% of views [E]. Inline pickers and LP raise the answered share: a pick before Enter removes a question, and an LP-read residue costs one tap at about 0.3 s.

Levers: construction and lexicon growth from the residue queue; promotion of SOFT entries to FIXED or TENANT from pick statistics and onboarding decisions; tenant aliases (`06-grounding.md`); the LV content threshold.

### 15.3 Open measurements

| Measurement | Decides |
|---|---|
| Tractable rate, gold-in-readings rate and false-uniqueness rate of GR alone on ≥ 5,000 real or dispatcher-written requests | whether the grammar carries the head of traffic. First measurement of the M0 pilot |
| Share of requests with a SOFT family; share with equal denotations; JOIN rate per entry | whether M-5 fits the budget |
| LV accuracy and calibration per head in German; LP exact match after grounding; learning curves per source | model sizes; which heads may block |
| Joint table: GR unique and wrong × LV agrees × LP same | whether the witnesses count on Route L |
| LV-only block rate; share of the residue that LP turns into an accepted proposal | cost of the union rule; value of UP5 |
| LV, LP and parallel-DL latency at p50, p95, p99 on target hardware; cache-hit rate at submit | deadlines; CPU fallback; value of live analysis |
| Shadow-teacher disagreement rate and the share that is a real error | the residual of §11.3 |

---

## 16. Open issues for integration

1. **Stage names.** Resolved (integrator, ID-13): the stages of §1.2 are named UP0–UP6, so that U1–U6 keep their meaning as the interface requirements of `00-challenges.md` §6.6 (CH3, CH4). UP1 implements U1 (over-generation, §4.1); the canonical renderer implements U6. `02-architecture.md` should use the stage names UP0–UP6 where it names stages.
2. **T1–T7 were redefined** against v0: T3 is now support, T4 resolution, T5 input stability, T7 convention robustness. Citations of v0 T-numbers elsewhere must be updated.
3. **C-FOLLOW-NP is a JOIN with a primary reading.** NEW is shown, and each dropped filter is a chip "Filter X übernehmen (n)" with its differing plan part and a live count. It is step 5 of §6.1, not an exception. A full-noun-phrase follow-up on a filtered list therefore fails T7 whenever the rows differ and counts as a JOIN, not a plain EXEC. `10-decision-and-certification.md` and the coverage model (`04` §8.2) should count it so.
4. **JOIN acceptability.** §6 and most examples of §12 need the amended judge of `03-plan-language-and-responses.md`; the product decision is open (`04` §10, item 1). Without it these cases become CLARIFY.
5. **For `10-decision-and-certification.md`.** LP-read residue is delivered as PROPOSE and counted with S10; it may need its own stratum, since its error sources differ from Haiku's. The LV content threshold inside T2 can only block, but it is a fitted number and needs calibration there.
6. **Naming.** Construction ids are now K-…; convention ids are the book's C-…. This settles open point 8 of `A-convention-book.md`. v0's C-TEMP-ATTACH is the pair K-TEMP-BIND (construction) and C-DEF-DATEFIELD / C-DEF-DATEFIELD-SHIP (convention).
7. **First-person statement clause** (§12, G3-109). Proposed here as a shadow non-content construction; `07-dialogue.md` owns compound splitting and may define it there.
8. **`00` CH10** defines non-content tokens as a closed word list. This file needs pairs of (form, position condition). CH10 should be amended.
