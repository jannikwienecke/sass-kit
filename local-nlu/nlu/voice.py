"""Voice & spoken-German normalization (ITN, plate spelling, compound rejoining, n-best consensus).

Pure Python, deterministic, < 1 ms. Never guesses an identifier: spoken IDs and letter-spelled
plates are only accepted when they normalize to an existing record in the tenant's data D.
"""
import re
from . import lexicon as L
from .text import fold

# Spoken single digits and small teens for ID readouts ("zehn null null drei vier" -> 10034)
_DIGIT_WORDS = {
    "null": "0", "eins": "1", "ein": "1", "eine": "1", "zwei": "2", "zwo": "2",
    "drei": "3", "vier": "4", "funf": "5", "sechs": "6", "sieben": "7",
    "acht": "8", "neun": "9", "zehn": "10", "elf": "11", "zwolf": "12",
    "dreizehn": "13", "vierzehn": "14", "funfzehn": "15", "sechzehn": "16",
    "siebzehn": "17", "achtzehn": "18", "neunzehn": "19",
}

# German compositional number words ("fuenfhundert" -> 500, "zweihundertfunfzig" -> 250)
_UNITS = {
    "null": 0, "ein": 1, "eine": 1, "einer": 1, "einem": 1, "einen": 1, "eins": 1,
    "zwei": 2, "zwo": 2, "drei": 3, "vier": 4, "funf": 5, "sechs": 6,
    "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwolf": 12,
    "dreizehn": 13, "vierzehn": 14, "funfzehn": 15, "sechzehn": 16,
    "siebzehn": 17, "achtzehn": 18, "neunzehn": 19,
}
_TENS = {
    "zwanzig": 20, "dreissig": 30, "vierzig": 40, "funfzig": 50,
    "sechzig": 60, "siebzig": 70, "achtzig": 80, "neunzig": 90,
}

# German / NATO spoken letters for license plates ("ha ha a b hundert" -> HH-AB 100)
_SPOKEN_LETTERS = {
    "a": "a", "ah": "a", "anton": "a",
    "b": "b", "be": "b", "beh": "b", "berta": "b",
    "c": "c", "ce": "c", "zeh": "c", "casar": "c",
    "d": "d", "de": "d", "deh": "d", "dora": "d",
    "e": "e", "eh": "e", "emil": "e",
    "f": "f", "ef": "f", "eff": "f", "friedrich": "f",
    "g": "g", "ge": "g", "geh": "g", "gustav": "g",
    "h": "h", "ha": "h", "hah": "h", "heinrich": "h",
    "i": "i", "ih": "i", "ida": "i",
    "j": "j", "jot": "j", "jott": "j", "julius": "j",
    "k": "k", "ka": "k", "kah": "k", "kaufmann": "k",
    "l": "l", "el": "l", "ell": "l", "ludwig": "l",
    "m": "m", "em": "m", "emm": "m", "martha": "m",
    "n": "n", "en": "n", "enn": "n", "nordpol": "n",
    "o": "o", "oh": "o", "otto": "o",
    "p": "p", "pe": "p", "peh": "p", "paula": "p",
    "q": "q", "ku": "q", "qu": "q", "quelle": "q",
    "r": "r", "er": "r", "err": "r", "richard": "r",
    "s": "s", "es": "s", "ess": "s", "samuel": "s",
    "t": "t", "te": "t", "teh": "t", "theodor": "t",
    "u": "u", "uh": "u", "ulrich": "u",
    "v": "v", "vau": "v", "fau": "v", "viktor": "v",
    "w": "w", "we": "w", "weh": "w", "wilhelm": "w",
    "x": "x", "ix": "x", "iks": "x", "xanthippe": "x",
    "y": "y", "ypsilon": "y",
    "z": "z", "zet": "z", "zett": "z", "zacharias": "z",
}

_SPLIT_COMPOUNDS = [
    ("gefahr", "gut", "gefahrgut"),
    ("kuhl", "tour", "kuhltour"),
    ("kuhl", "touren", "kuhltouren"),
    ("kuhl", "sendung", "kuhlsendung"),
    ("kuhl", "sendungen", "kuhlsendungen"),
    ("kuhl", "fahrzeug", "kuhlfahrzeug"),
    ("kuhl", "fahrzeuge", "kuhlfahrzeuge"),
    ("kuhl", "wagen", "kuhlwagen"),
    ("kuhl", "lkw", "kuhllkw"),
    ("tank", "wagen", "tankwagen"),
    ("sattel", "zug", "sattelzug"),
    ("sattel", "zuge", "sattelzuge"),
    ("plan", "tafel", "plantafel"),
    ("lade", "stelle", "ladestelle"),
    ("entlade", "stelle", "entladestelle"),
    ("ablade", "stelle", "abladestelle"),
    ("fuhrer", "schein", "fuhrerschein"),
    ("liefer", "termin", "liefertermin"),
    ("liefer", "datum", "lieferdatum"),
    ("abhol", "datum", "abholdatum"),
    ("paletten", "tausch", "palettentausch"),
    ("jahres", "ende", "jahresende"),
]

_ALL_NUMERIC_IDS = set()
for _tid in L.TRANSPORTS:
    _ALL_NUMERIC_IDS.add(_tid.split("-")[-1])
for _sid in L.SHIPMENTS:
    _ALL_NUMERIC_IDS.add(_sid.split("-")[-1])
for _oid in L.ORDERS:
    _ALL_NUMERIC_IDS.add(_oid.split("-")[-1])

_PLATE_LOOKUP = {k: v["plate"] for k, v in ((fold(v["plate"]).replace(" ", "").replace("-", ""), v) for v in L.VEHICLES)}


def parse_german_number_word(word: str):
    """Parse a single German number word like 'fuenfhundert', 'zweihundertfuenfzig', 'tausend'.
    Returns int or None."""
    w = fold(word)
    if not w or not w.isalpha():
        return None
    if w in _UNITS:
        return _UNITS[w]
    if w in _TENS:
        return _TENS[w]
    if w == "hundert":
        return 100
    if w == "tausend":
        return 1000

    total = 0
    rest = w
    if "tausend" in rest:
        pre, post = rest.split("tausend", 1)
        mult = 1 if pre in ("", "ein", "eine") else parse_german_number_word(pre)
        if mult is None:
            return None
        total += mult * 1000
        rest = post
        if not rest:
            return total

    if "hundert" in rest:
        pre, post = rest.split("hundert", 1)
        mult = 1 if pre in ("", "ein", "eine") else _UNITS.get(pre)
        if mult is None:
            return None
        total += mult * 100
        rest = post
        if not rest:
            return total

    if rest in _UNITS:
        return total + _UNITS[rest]
    if rest in _TENS:
        return total + _TENS[rest]
    # e.g. "einundzwanzig", "fuenfundvierzig"
    if "und" in rest:
        a, b = rest.split("und", 1)
        if a in _UNITS and b in _TENS and 1 <= _UNITS[a] <= 9:
            return total + _UNITS[a] + _TENS[b]
    return None


def _resolve_spoken_id_run(run_words):
    """Convert a run of >= 3 spoken digit/teen words into a numeric ID string.
    Handles spoken double-zero overshoot like 'zehn null null elf' (10+0+0+11=100011 -> 10011)
    ONLY when the collapsed form is an exact existing record ID in D."""
    parts = [_DIGIT_WORDS[fold(w)] for w in run_words]
    raw_digits = "".join(parts)
    if raw_digits in _ALL_NUMERIC_IDS:
        return raw_digits
    # If a 2-digit teen ("elf", "zwolf", ...) followed redundant zeros ("zehn null null elf" -> 100011),
    # try removing a single redundant "0" if that yields an exact existing ID.
    if len(raw_digits) in (6, 7) and "00" in raw_digits:
        collapsed = raw_digits.replace("00", "0", 1)
        if collapsed in _ALL_NUMERIC_IDS:
            return collapsed
    return raw_digits


def _normalize_spoken_plates(tokens):
    """Detect letter-spelled German license plates like 'ha ha a b hundert' -> 'HH-AB 100'.
    Only replaces when the result matches an exact existing vehicle plate in L.VEHICLES."""
    out = []
    i = 0
    n = len(tokens)
    while i < n:
        matched = False
        # Plate has 2..5 letters (1..3 city + 1..2 letters) + 1 number token (or spoken number)
        for let_len in range(5, 1, -1):
            if i + let_len >= n:
                continue
            letters = []
            ok = True
            for k in range(let_len):
                fk = fold(tokens[i + k])
                # Avoid turning ordinary German words ("in", "an", "am", "er", "es", "im", "um", "zu")
                # into plate letters unless they are explicitly phonetic letter spellings or single chars
                if fk in ("in", "an", "am", "im", "um", "zu", "ab", "ob", "so", "da", "du", "ja", "ne") and len(fk) > 1:
                    ok = False
                    break
                ch = _SPOKEN_LETTERS.get(fk)
                if not ch:
                    ok = False
                    break
                letters.append(ch)
            if not ok:
                continue
            num_tok = tokens[i + let_len]
            num_val = None
            num_span = 1
            if num_tok.isdigit():
                num_val = num_tok
            else:
                nv = parse_german_number_word(num_tok)
                if nv is not None and 10 <= nv <= 9999:
                    num_val = str(nv)
                elif i + let_len + 2 < n:
                    # e.g. "eins null null"
                    sub = []
                    j = i + let_len
                    while j < n and fold(tokens[j]) in _DIGIT_WORDS and len(sub) < 4:
                        sub.append(_DIGIT_WORDS[fold(tokens[j])])
                        j += 1
                    if len(sub) >= 2:
                        num_val = "".join(sub)
                        num_span = len(sub)
            if num_val:
                key = "".join(letters) + num_val
                if key in _PLATE_LOOKUP:
                    out.append(_PLATE_LOOKUP[key])
                    i += let_len + num_span
                    matched = True
                    break
        if not matched:
            out.append(tokens[i])
            i += 1
    return out


def _rejoin_split_compounds(tokens):
    """Rejoin ASR-split German domain compounds ('kühl touren' -> 'kühltouren')."""
    out = []
    i = 0
    n = len(tokens)
    pair_map = {(a, b): c for a, b, c in _SPLIT_COMPOUNDS}
    while i < n:
        if i + 1 < n:
            pair = (fold(tokens[i]), fold(tokens[i + 1]))
            if pair in pair_map:
                out.append(pair_map[pair])
                i += 2
                continue
        out.append(tokens[i])
        i += 1
    return out


def normalize_spoken(utterance: str) -> str:
    """Apply safe spoken-German inverse text normalization:
    1. Rejoin ASR-split domain compounds.
    2. Normalize letter-spelled plates verified against exact vehicle plates.
    3. Collapse >=3 spoken digit/teen sequences into ID numbers (with exact-ID verification).
    4. Convert multi-part/large German number words ('fuenfhundert' -> '500') when >= 100 or before a unit.
    """
    if not utterance or not utterance.strip():
        return utterance
    # Keep punctuation separated cleanly only when matching runs
    raw_toks = utterance.split()
    toks = _rejoin_split_compounds(raw_toks)
    toks = _normalize_spoken_plates(toks)

    # Collapse spoken digit runs (>= 3 words)
    out = []
    run = []

    def flush():
        if len(run) >= 3:
            out.append(_resolve_spoken_id_run(run))
        else:
            out.extend(run)
        run.clear()

    for t in toks:
        clean = t.strip(".,?!")
        if clean and fold(clean) in _DIGIT_WORDS and t == clean:
            run.append(t)
        else:
            flush()
            out.append(t)
    flush()

    # Convert compositional large number words ("fuenfhundert", "zweihundert", "tausend")
    # and "einer"/"einem" directly before a known unit ("unter einer Tonne" -> "unter 1 Tonne")
    final = []
    n = len(out)
    for i, t in enumerate(out):
        clean = t.strip(".,?!")
        suffix = t[len(clean):] if clean else ""
        fc = fold(clean)
        nv = parse_german_number_word(fc) if clean and clean.isalpha() else None
        if nv is not None and nv >= 20 and fc not in ("ein", "eine", "einen", "einer", "einem"):
            # Safe to normalize >= 20 ("fuenfhundert", "zweihundert", "tausend", "dreissig", ...)
            final.append(str(nv) + suffix)
        elif fc in ("einer", "einem", "eine", "einen") and i + 1 < n and fold(out[i + 1].strip(".,?!")) in L.NUM_FIELDS:
            final.append("1" + suffix)
        else:
            final.append(t)
    return " ".join(final)


_NEG_WORDS = {"nicht", "kein", "keine", "keinen", "keiner", "keines", "ohne", "ausser", "ausgenommen"}
_WRITE_INTENTS = {
    "update", "assign_driver", "unassign_driver", "assign_vehicle", "unassign_vehicle",
    "add_task", "remove_task", "record_action", "cancel", "delete", "set_driver_status",
}


def recognize_voice_nbest(hypotheses, context, recognizer_fn, mass_threshold=0.95):
    """CH20 Voice N-Best Stability Gate.

    Takes an ASR n-best list [(text, prob), ...] (probabilities normalized or unnormalized).
    Auto-executes ONLY when:
      1. All hypotheses covering >= `mass_threshold` of probability mass yield the exact same canonical plan.
      2. Negation/polarity word presence agrees across all hypotheses in that mass.
      3. No write target relies on phonetic-only or fuzzy matching.
    Otherwise returns a safe 'clarify' (union of distinct plans) or 'unknown'.
    """
    if not hypotheses:
        return {"status": "unknown", "reason": "empty asr hypotheses"}
    total_p = sum(max(0.0, p) for _, p in hypotheses) or 1.0
    ordered = sorted([(t, max(0.0, p) / total_p) for t, p in hypotheses], key=lambda x: -x[1])

    covered_mass = 0.0
    selected = []
    for text, prob in ordered:
        selected.append((text, prob))
        covered_mass += prob
        if covered_mass >= mass_threshold:
            break

    results = []
    neg_sigs = set()
    for text, prob in selected:
        norm_text = normalize_spoken(text)
        words = {fold(w.strip(".,?!")) for w in norm_text.split()}
        neg_sigs.add(bool(words & _NEG_WORDS))
        res = recognizer_fn(norm_text, context)
        results.append((text, norm_text, prob, res))

    # Polarity disagreement across ASR hypotheses ALWAYS blocks auto-exec (CH20)
    if len(neg_sigs) > 1:
        opts = []
        for _, _, _, r in results:
            if r["status"] == "exec" and r["plan"] not in opts:
                opts.append(r["plan"])
            elif r["status"] == "clarify":
                for o in r["options"]:
                    if o not in opts:
                        opts.append(o)
        if opts:
            return {"status": "clarify", "options": opts[:5], "reason": "asr polarity disagreement"}
        return {"status": "unknown", "reason": "asr polarity disagreement"}

    # Check exact agreement across all hypotheses in the 95% mass
    exec_plans = []
    all_opts = []
    all_exec = True
    for _, _, _, r in results:
        if r["status"] == "exec":
            exec_plans.append(r["plan"])
            if r["plan"] not in all_opts:
                all_opts.append(r["plan"])
        else:
            all_exec = False
            if r["status"] == "clarify":
                for o in r["options"]:
                    if o not in all_opts:
                        all_opts.append(o)

    if all_exec and exec_plans:
        first = exec_plans[0]
        if all(p == first for p in exec_plans):
            # Voice write homophone guard: if write touches a driver with phonetic neighbours, clarify
            if first.get("intent") in _WRITE_INTENTS and first.get("driver"):
                drv_id = first["driver"]
                drv = next((d for d in L.DRIVERS if d["id"] == drv_id), None)
                if drv:
                    from .text import koelner
                    neigh = sorted(L.DRIVER_PHON.get(koelner(drv["last_name"]), set()))
                    if len(neigh) > 1:
                        hom_opts = [dict(first, driver=nid) for nid in neigh]
                        return {"status": "clarify", "options": hom_opts[:5], "reason": "voice write homophone"}
            return {"status": "exec", "plan": first}

    if len(all_opts) >= 1:
        return {"status": "clarify", "options": all_opts[:5], "reason": "asr n-best disagreement"}
    return {"status": "unknown", "reason": "asr hypotheses unresolved"}
