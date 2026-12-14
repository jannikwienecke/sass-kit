"""Rule-based recogniser: utterance + context -> plan, clarification, or 'unknown' (hand to the AI).

Safety rule: a plan is returned only if every content word was used by the interpretation and no reference is
ambiguous. Anything else returns 'unknown' (or 'clarify' when the only problem is an ambiguous reference)."""
import datetime as dt
import itertools
import re

from . import lexicon as L
from .text import tokenize, fold, damerau, max_edits, koelner
from . import data as D
from . import voice as V
from . import safety as S

TODAY = dt.date.fromisoformat(L.SEED["today"])
MONTHS = {"januar": 1, "februar": 2, "marz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8,
          "september": 9, "oktober": 10, "november": 11, "dezember": 12, "jan": 1, "feb": 2, "dez": 12, "nov": 11,
          "okt": 10}
WEEKDAYS = {"montag": 0, "dienstag": 1, "mittwoch": 2, "donnerstag": 3, "freitag": 4, "samstag": 5, "sonntag": 6,
            "mo": 0, "di": 1, "mi": 2, "do": 3, "fr": 4, "sa": 5, "so": 6, "montags": 0, "dienstags": 1,
            "mittwochs": 2, "donnerstags": 3, "freitags": 4, "samstags": 5, "sonntags": 6}
NUMWORDS = {"eins": 1, "ein": 1, "eine": 1, "einen": 1, "einer": 1, "einem": 1, "zwei": 2, "zwo": 2, "drei": 3,
            "vier": 4, "funf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwolf": 12,
            "funfzehn": 15, "zwanzig": 20, "dreissig": 30, "hundert": 100}
ORDINALS = {"erste": 1, "ersten": 1, "erster": 1, "erstes": 1, "zweite": 2, "zweiten": 2, "zweiter": 2, "dritte": 3,
            "dritten": 3, "dritter": 3, "vierte": 4, "vierten": 4, "vierter": 4, "funfte": 5, "funften": 5,
            "letzte": -1, "letzten": -1, "letzter": -1, "1.": 1, "2.": 2, "3.": 3, "4.": 4, "5.": 5}
STOP_WORDS = {"stopp", "stopps", "stop", "stops", "halt", "station", "haltestelle", "haltestellen"}
PICKUP_WORDS = {"abholung", "beladen", "beladung", "ladestelle", "ladestellen", "laden", "abholstelle", "beladestelle",
                "pickup", "ladeort", "abholort", "abholen"}
DELIVERY_WORDS = {"entladen", "entladung", "entladestelle", "entladestellen", "abladen", "abladestelle",
                  "abladestellen", "zustellung", "lieferung", "anlieferung", "empfanger", "entladeort",
                  "lieferort", "zustellort"}
VTYPES = {"sattelzug": "tractor", "sattelzuge": "tractor", "zugmaschine": "tractor", "zugmaschinen": "tractor",
          "sattelzugmaschine": "tractor", "sattelzugmaschinen": "tractor", "kuhlwagen": "reefer", "kuhlfahrzeug": "reefer",
          "kuhlfahrzeuge": "reefer", "kuhllaster": "reefer", "kuhllkw": "reefer", "kuhl-lkw": "reefer",
          "kuhler": "reefer", "tankwagen": "tanker", "tanker": "tanker", "tanklaster": "tanker", "tankzug": "tanker",
          "tankzuge": "tanker", "transporter": "van", "sprinter": "van", "kastenwagen": "van", "van": "van",
          "vans": "van", "solo": "rigid", "solofahrzeug": "rigid", "solofahrzeuge": "rigid", "motorwagen": "rigid",
          "gliederzug": "rigid", "kuhlfahrzeugen": "reefer", "tankwagens": "tanker"}
LICENSES = {"ce": "CE", "c1e": "C1E", "c": "C", "b": "B"}
LIC_CUES = {"klasse", "fuhrerschein", "fuhrerscheinklasse", "lizenz", "schein"}
DELIV_CUES = {"kommt", "gelieferte", "gelieferten", "ausgelieferte", "ausgelieferten", "zugestellten", "zugestellt", "geliefert", "zustellung", "liefertermin", "lieferdatum", "ankommen", "ankunft",
              "ausgeliefert", "angeliefert", "anlieferung", "zuzustellen", "zustelltermin", "liefern", "geliefert",
              "kommen", "ankommt", "ankommen", "eintreffen", "zugestellte"}
PREPS_DEST = {"nach", "richtung", "zum", "zur", "bis"}
PREPS_ORIG = {"von", "ab", "aus", "vom"}
PREPS_VIA = {"in", "uber", "via", "bei", "durch", "im"}
PRON = {"ihn", "ihm", "er", "sie", "ihr", "dem", "den", "der", "die", "das", "diese", "dieser", "diesen", "dieses",
        "es", "ihnen", "ihre", "seine", "seiner", "ihrer", "deren", "dessen", "selbe", "selben", "gleiche", "gleichen"}
SORT_VERBS = {"sortier", "sortiere", "sortieren", "sortiert", "sortierung", "ordne", "ordnen", "geordnet", "sort",
              "sorted", "nach"}
QEXTRA = {"fahren", "ubernehmen", "machen", "einspringen", "ankommen", "an", "da", "sein", "zu", "spat", "verspatet",
          "krank", "ist", "sind", "statt", "fur", "seine", "ihre", "touren", "tour", "fahrt", "noch", "heute",
          "fahrer", "jemand", "wer", "denn", "dran", "hat", "gerade", "jetzt", "eigentlich", "uns", "wir", "zeit",
          "frei", "verspatung", "bleibt", "drin", "fahrten", "auftrage", "kann", "konnte", "will", "geht", "tun",
          "arbeit", "einsatze", "zugestellt", "geliefert", "sendung", "lieferung", "unterwegs", "steht", "dauert",
          "kommt", "erledigen", "springen", "ein", "einen", "eine", "dafur", "mehr", "platz", "lkw", "lkws",
          "fahrzeug", "fahrzeuge", "transporte", "sendungen", "zusatzlich", "zusatzliche", "aus", "fallt",
          "ausgefallen", "krankgemeldet", "urlaub", "im", "ersatz", "vertretung", "sie", "er", "mit", "los", "woche",
          "befindet", "sich", "gerade", "momentan", "aktuell", "bescheid", "auftrag", "vor", "kommen", "liegt",
          "voll", "ausgelastet", "schaffen", "packen", "reicht", "reichen", "genug", "kapazitat", "ihn", "ihm",
          "hangt", "leute", "ne", "zusatzliche", "zusatzlichen", "personal", "vertreten", "den", "die", "der",
          "dem", "seinen", "ihren", "job", "dienst", "schicht", "frage", "mal", "infos", "status", "wo", "wann",
          "warum", "wieso", "weshalb", "wie", "viel", "viele", "was", "sollen", "soll", "eignet", "sich", "am",
          "besten", "geeignet", "passt", "nehmen", "nehme", "ich", "konnen", "fahrervorschlag", "vorschlag",
          "angekommen", "ankunft", "da", "eta", "ab", "bis"}
NAV_VERBS = {"geh", "gehe", "gehen", "wechsel", "wechsle", "wechseln", "spring", "springe", "navigiere", "bring",
             "zum", "zur", "nach", "offne", "offnen", "zeig", "zeige", "auf", "die", "den", "das", "in", "mach",
             "aufrufen", "ruf", "wieder"}
UNDO_EXTRA = {"stopp", "falsch", "war", "mach", "das", "machen", "bitte", "letzte", "aktion", "nimm", "zuruck", "ruckgangig", "vergiss",
              "war", "falsch", "die", "anderung", "eben", "gerade", "nee", "doch", "nicht", "wieder", "nein", "oops",
              "ups", "hoppla", "sorry", "lieber", "rueckgangig", "storno", "letzten", "schritt"}
TASK_ADD_CUES = {"hinzufugen", "hinzu", "fuge", "fug", "neue", "neu", "aufgabe", "anlegen", "machen", "lassen",
                 "soll", "sollen", "muss", "mussen", "einplanen", "erganze", "erganzen", "add", "einfugen", "einbauen",
                 "dazu", "packen", "pack", "plus", "auch", "noch", "benotigt", "brauchen", "braucht", "verlangen",
                 "machen", "nehmen", "einholen", "holen", "mach", "setz", "setze", "als", "task", "aufnehmen", "einen",
                 "ein", "eine", "beim", "bei", "am", "an", "im", "der", "die", "das", "dem", "fur", "zu", "zum",
                 "wird", "werden", "gemacht", "fahrer", "dort", "da", "stopp", "stop"}
TASK_REMOVE_CUES = {"entfernen", "entferne", "loschen", "losche", "losch", "weg", "raus", "streichen", "streiche",
                    "nicht", "kein", "keine", "keinen", "mehr", "notig", "notwendig", "brauchen", "braucht",
                    "rausnehmen", "nimm", "wegnehmen", "weglassen", "lass", "lassen", "aufgabe"}
UPDATE_VERBS = {"reschedule", "umplanen", "umlegen", "schieben", "verschieb", "verschiebe", "verschieben", "verleg", "verlege", "verlegen", "umbuchen", "vorziehen",
                "zieh", "ziehe", "schieb", "schiebe", "schieben", "andere", "andern", "aendere", "setz", "setze",
                "setzen", "mach", "mache", "stell", "stelle", "umstellen", "auf", "markiere", "markieren", "datum",
                "termin", "neuer", "neues", "neue", "verschoben", "soll", "sollen", "muss", "ist", "sind",
                "statt", "vor", "nach"}


# ---------------------------------------------------------------------------------------------------------------
# lexicon index: folded phrase (tuple of words) -> readings

def _keyseq(text):
    return tuple(t["key"] for t in tokenize(text) if t["kind"] in ("word", "number"))


PHRASES = {}


def _add(phrase, cat, val):
    k = _keyseq(phrase) if isinstance(phrase, str) else phrase
    if not k:
        return
    PHRASES.setdefault(k, []).append((cat, val))


for w, e in L.ENTITY_WORDS.items():
    _add(w, "ent", e)
for e, d in L.STATUS_F.items():
    for w, v in d.items():
        _add(w, "status", w)
_COMPOUND_FLAG_ENT = {
    "kuhltour": ("reefer", "transport"), "kuhltouren": ("reefer", "transport"),
    "kuhltransport": ("reefer", "transport"), "kuhltransporte": ("reefer", "transport"),
    "gefahrguttransport": ("adr", "transport"), "gefahrguttransporte": ("adr", "transport"),
    "kuhlsendung": ("reefer", "shipment"), "kuhlsendungen": ("reefer", "shipment"),
    "adr-fahrer": ("adr_cert", "driver"),
}
for w, f in L.FLAG_F.items():
    if w not in _COMPOUND_FLAG_ENT:
        _add(w, "flag", f)
for w, t in L.NAV_F.items():
    _add(w, "nav", t)
for w, t in L.TASK_F.items():
    _add(w, "task", t)
for w, a in L.ACTION_F.items():
    _add(w, "action", a)
for w, s in L.DSS_F.items():
    _add(w, "dss", s)
for w in L.COUNT_CUES:
    _add(w, "count", True)
for w in L.UNDO_CUES:
    _add(w, "undo", True)
for w, op in L.COMPARATORS.items():
    _add(w, "cmp", op)
for w, v in L.SORT_ADJ.items():
    _add(w, "sortadj", v)
for w, v in L.SORT_DIR.items():
    _add(w, "sortdir", v)
for w, v in L.FIELD_NOUNS.items():
    _add(w, "fieldnoun", v)
for w, v in VTYPES.items():
    _add(w, "vtype", v)
for k, p in L.PLACE_KEYS.items():
    _add(k, "place", p)
for k, ps in L.AMBIGUOUS_PLACES.items():
    PHRASES.pop(_keyseq(k), None)
    _add(k, "ambplace", ps)
PHRASES.pop(("frankfurt",), None)
_add("frankfurt", "ambplace", ["Frankfurt am Main", "Frankfurt (Oder)"])
for k, ids in L.DRIVER_LAST.items():
    _add(k, "drvlast", ids)
for k, ids in L.DRIVER_FIRST.items():
    _add(k, "drvfirst", ids)
for k, cid in L.CUST_FULL.items():
    if len(k.split()) >= 2:
        _add(k, "cust", [cid])
for k, ids in L.CUST_TOKENS.items():
    _add(k, "custtok", sorted(ids))
for w in L.NEG:
    _add(w, "neg", True)
for w in L.VIEW_VERBS:
    _add(w, "vview", True)
for w in L.OPEN_VERBS:
    _add(w, "vopen", True)
for w in L.CREATE_VERBS:
    _add(w, "vcreate", True)
for w in L.CANCEL_VERBS:
    _add(w, "vcancel", True)
for w in L.DELETE_VERBS:
    _add(w, "vdelete", True)
for w in L.ASSIGN_VERBS:
    _add(w, "vassign", True)
for w in L.UNASSIGN_CUES:
    _add(w, "vunassign", True)
for w in L.UPDATE_VERBS | UPDATE_VERBS:
    _add(w, "vupdate", True)
for w in SORT_VERBS:
    _add(w, "vsort", True)
for w in L.FILLER:
    _add(w, "filler", True)
for w in ORDINALS:
    _add(w, "ord", ORDINALS[w])
for w in NUMWORDS:
    _add(w, "numw", NUMWORDS[w])
for w in ["top"]:
    _add(w, "top", True)
for w in ["statt", "anstelle", "anstatt", "ersetzen", "ersetze", "tauschen", "tausche", "wechseln"]:
    _add(w, "instead", True)
for p in ["nach", "richtung", "zum", "zur", "von", "ab", "aus", "vom", "in", "uber", "via", "bei", "fur", "an",
          "mit", "auf", "bis", "seit", "am", "um", "im", "beim"]:
    _add(p, "prep", p)
for w in L.ALL_STATUS_WORDS:
    pass

for code in ("hh", "hb", "muc", "dd", "ffm", "dus", "ki", "hro", "cgn", "lpz", "hl", "ef", "md", "ks", "wob", "nbg",
             "hd", "ber", "dtm"):
    if (code,) not in PHRASES or all(c == "prep" for c, _ in PHRASES[(code,)]):
        _add(code, "place", L.PLATE_CODES[code])
for lc in ("b", "c", "ce", "c1e"):
    for suf in ("fuhrerschein", "fuhrerscheine", "fuhrerscheinen", "schein", "klasse", "lizenz"):
        _add(lc + "-" + suf, "lic", LICENSES[lc])
        _add(lc + suf, "lic", LICENSES[lc])
for w in ("wer",):
    _add(w, "who", True)
QPATTERNS = sorted(((_keyseq(p), t) for t, ps in L.QUESTION_PATTERNS.items() for p in ps), key=lambda x: -len(x[0]))
MAXN = max(len(k) for k in PHRASES)

# single-word vocabulary for fuzzy matching (only words long enough to allow an edit)
FUZZY_VOCAB = {}
for k, rs in PHRASES.items():
    if len(k) == 1 and max_edits(k[0]) > 0:
        FUZZY_VOCAB[k[0]] = rs
FUZZY_BY_LEN = {}
for w in FUZZY_VOCAB:
    FUZZY_BY_LEN.setdefault(len(w), []).append(w)


# ---------------------------------------------------------------------------------------------------------------
# dates

def _wd(n, strict=False):
    d = (n - TODAY.weekday()) % 7
    if strict and d == 0:
        d = 7
    return TODAY + dt.timedelta(days=d)


def _iso(d):
    return d.isoformat()


def parse_dates(atoms):
    """Find date expressions in the atom list and replace them with 'date' atoms {kind: day|range, from, to, mod}."""
    out = []
    i = 0
    keys = [a["key"] for a in atoms]
    n = len(atoms)
    while i < n:
        a = atoms[i]
        k = keys[i]
        nxt = keys[i + 1] if i + 1 < n else None
        nx2 = keys[i + 2] if i + 2 < n else None
        val = None
        alt_val = None
        span = 1
        if a["kind"] == "date_abs":
            m = a["m"]
            d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
            y = int(y) if y else TODAY.year
            if y < 100:
                y += 2000
            try:
                dd = dt.date(y, mo, d)
                val = ("day", dd, dd)
            except ValueError:
                val = None
        elif a["kind"] == "date_day":
            d = int(a["m"].group(1))
            try:
                dd = dt.date(TODAY.year, TODAY.month, d)
                if dd < TODAY - dt.timedelta(days=15):
                    dd = dt.date(TODAY.year + (TODAY.month == 12), TODAY.month % 12 + 1, d)
                val = ("day", dd, dd)
            except ValueError:
                val = None
        elif k == "heute" or k == "heut":
            val = ("day", TODAY, TODAY)
            if nxt in ("abend", "fruh", "nachmittag", "vormittag", "mittag", "nacht"):
                span = 2
        elif k == "morgen":
            if i > 0 and keys[i - 1] == "heute":
                val = None
            else:
                d = TODAY + dt.timedelta(days=1)
                val = ("day", d, d)
                if nxt in ("fruh", "abend", "nachmittag", "vormittag", "mittag"):
                    span = 2
        elif k in ("ubermorgen", "uebermorgen"):
            d = TODAY + dt.timedelta(days=2)
            val = ("day", d, d)
        elif k == "gestern":
            d = TODAY - dt.timedelta(days=1)
            val = ("day", d, d)
        elif k == "vorgestern":
            d = TODAY - dt.timedelta(days=2)
            val = ("day", d, d)
        elif k in ("diese", "dieser", "diesen", "kommende", "kommenden", "nachste", "nachsten", "letzte", "letzten",
                   "vorige", "vorigen", "vergangene", "vergangenen", "laufende", "laufenden", "letzter", "voriger",
                   "nachster", "kommender", "vergangener") and nxt in ("woche", "wochenende", "kw"):
            mon = TODAY - dt.timedelta(days=TODAY.weekday())
            if k in ("nachste", "nachsten", "kommende", "kommenden", "nachster", "kommender"):
                mon += dt.timedelta(days=7)
            elif k in ("letzte", "letzten", "vorige", "vorigen", "vergangene", "vergangenen", "letzter", "voriger", "vergangener"):
                mon -= dt.timedelta(days=7)
            if nxt == "woche" and nx2 in WEEKDAYS and len(nx2) > 2:
                # "nächste Woche Mittwoch" -> Wednesday of next week (3 tokens consumed together)
                d = mon + dt.timedelta(days=WEEKDAYS[nx2])
                val = ("day", d, d)
                span = 3
            elif nxt == "wochenende":
                val = ("range", mon + dt.timedelta(days=5), mon + dt.timedelta(days=6))
                span = 2
            else:
                val = ("range", mon, mon + dt.timedelta(days=6))
                span = 2
        elif k == "rest" and nxt == "der" and nx2 == "woche":
            sun = TODAY + dt.timedelta(days=(6 - TODAY.weekday()))
            val = ("range", TODAY, sun)
            span = 3
        elif k == "jahresende":
            val = ("day", dt.date(TODAY.year, 12, 31), dt.date(TODAY.year, 12, 31))
            span = 1
        elif k == "ende" and nxt in MONTHS:
            m_ = MONTHS[nxt]
            y = TODAY.year if m_ >= TODAY.month - 3 else TODAY.year + 1
            last = dt.date(y + (m_ == 12), m_ % 12 + 1, 1) - dt.timedelta(days=1)
            val = ("day", last, last)
            span = 2
        elif k == "ende" and nxt in ("des", "dieses") and nx2 == "monats":
            last = dt.date(TODAY.year + (TODAY.month == 12), TODAY.month % 12 + 1, 1) - dt.timedelta(days=1)
            val = ("day", last, last)
            span = 3
        elif k in ("nachste", "nachsten", "kommende", "kommenden", "diesen", "diese", "letzten", "letzte") and nxt in WEEKDAYS and len(nxt) > 2:
            wd = WEEKDAYS[nxt]
            if k in ("letzten", "letzte"):
                d = TODAY - dt.timedelta(days=((TODAY.weekday() - wd) % 7) or 7)
            elif k in ("diesen", "diese"):
                d = _wd(wd)
            else:
                d = _wd(wd, strict=True)
            val = ("day", d, d)
            span = 2
            if k in ("nachste", "nachsten"):
                # "nächsten Dienstag" on a Monday: tomorrow, or Tuesday of next week?
                mon = TODAY - dt.timedelta(days=TODAY.weekday()) + dt.timedelta(days=7)
                d2 = mon + dt.timedelta(days=wd)
                if d2 != d:
                    alt_val = ("day", d2, d2)
        elif k == "wochenende":
            mon = TODAY - dt.timedelta(days=TODAY.weekday())
            val = ("range", mon + dt.timedelta(days=5), mon + dt.timedelta(days=6))
        elif k in ("kw", "kalenderwoche") and nxt and nxt.isdigit():
            w = int(nxt)
            try:
                mon = dt.date.fromisocalendar(TODAY.year if w >= 40 or TODAY.month < 6 else TODAY.year + 1, w, 1)
                val = ("range", mon, mon + dt.timedelta(days=6))
                span = 2
            except ValueError:
                val = None
        elif re.fullmatch(r"kw(\d{1,2})", k or ""):
            w = int(k[2:])
            mon = dt.date.fromisocalendar(TODAY.year, w, 1)
            val = ("range", mon, mon + dt.timedelta(days=6))
        elif k in WEEKDAYS and (len(k) > 2 or (i > 0 and keys[i - 1] in ("am", "bis", "ab", "seit", "vom"))):
            d = _wd(WEEKDAYS[k])
            val = ("day", d, d)
            # On a Monday, "für Montag" / "auf Montag" can mean today OR next Monday (+7d)
            if d == TODAY and i > 0 and keys[i - 1] in ("fur", "auf", "zum"):
                d2 = TODAY + dt.timedelta(days=7)
                alt_val = ("day", d2, d2)
        elif k in ("diesen", "dieser", "nachsten", "nachster", "letzten", "letzter") and nxt == "monat":
            if k.startswith("n"):
                y, m = (TODAY.year + (TODAY.month == 12), TODAY.month % 12 + 1)
            elif k.startswith("l"):
                y, m = (TODAY.year - (TODAY.month == 1), (TODAY.month - 2) % 12 + 1)
            else:
                y, m = TODAY.year, TODAY.month
            first = dt.date(y, m, 1)
            last = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
            val = ("range", first, last)
            span = 2
        if val is None and k in MONTHS:
            m_ = MONTHS[k]
            y = TODAY.year if m_ >= TODAY.month - 3 else TODAY.year + 1
            first = dt.date(y, m_, 1)
            val = ("range", first, dt.date(y + (m_ == 12), m_ % 12 + 1, 1) - dt.timedelta(days=1))
        if val is None and k in ("ende", "anfang", "mitte") and nxt in ("der", "dieser", "nachster", "nachsten") and nx2 == "woche":
            mon = TODAY - dt.timedelta(days=TODAY.weekday()) + dt.timedelta(days=7 if nxt.startswith("n") else 0)
            if k == "ende":
                val = ("range", mon + dt.timedelta(days=3), mon + dt.timedelta(days=4))
            span = 3
            val = None if k != "ende" else val
        if val:
            # "zwischen 21. und 23.12." / "vom 21. bis 23.12."
            if len(out) >= 2 and out[-1].get("kind") == "word" and out[-1]["key"] in ("und", "bis") and \
                    out[-2].get("kind") in ("word", "number") and out[-2]["key"].isdigit() and val[0] == "day":
                d0 = int(out[-2]["key"])
                if len(out) >= 3 and out[-3].get("kind") == "word" and out[-3]["key"] in ("zwischen", "vom", "von"):
                    try:
                        a0 = val[1].replace(day=d0)
                        raw = " ".join(x["raw"] for x in out[-3:]) + " " + a["raw"]
                        del out[-3:]
                        out.append({"kind": "date", "key": "<date>", "raw": raw, "dval": ("range", a0, val[2]), "mod": None, "idx": i})
                        i += span
                        continue
                    except ValueError:
                        pass
            if len(out) >= 2 and out[-1].get("kind") == "word" and out[-1]["key"] == "und" and out[-2].get("kind") == "date" \
                    and len(out) >= 3 and out[-3].get("kind") == "word" and out[-3]["key"] == "zwischen":
                first = out[-2]
                del out[-3:]
                out.append({"kind": "date", "key": "<date>", "raw": first["raw"] + " und " + a["raw"],
                            "dval": ("range", first["dval"][1], val[2]), "mod": None, "idx": i})
                i += span
                continue
            # a preposition before the date changes its meaning
            mod = None
            prev = out[-1] if out else None
            if prev and prev.get("kind") == "word" and prev["key"] in ("bis", "ab", "seit", "vom", "von", "am", "zum", "fur", "auf", "nach", "vor", "um", "furs", "im", "zur", "den", "dem"):
                mod = prev["key"]
                out.pop()
                if mod in ("den", "dem", "zum") and out and out[-1].get("kind") == "word" and out[-1]["key"] in ("bis", "ab", "auf", "am", "vor", "nach", "seit"):
                    mod = out.pop()["key"]
                if mod in ("im", "zur", "den", "dem", "zum", "furs", "fur"):
                    mod = "am" if mod != "fur" else "fur"
            date = {"kind": "date", "key": "<date>", "raw": " ".join(x["raw"] for x in atoms[i:i + span]),
                    "dval": val, "mod": mod, "idx": i}
            if alt_val:
                date["alt"] = alt_val
            # "vom X bis Y" / "von X bis Y"
            if mod in ("vom", "von") and out is not None:
                pass
            if prev and mod == "bis" and len(out) >= 1 and out[-1].get("kind") == "date" and out[-1].get("mod") in ("vom", "von", "ab", None):
                first = out.pop()
                date["dval"] = ("range", first["dval"][1], val[2])
                date["mod"] = None
                date["raw"] = first["raw"] + " bis " + date["raw"]
            # "heute und morgen" / "Montag und Dienstag" -> merged inclusive range
            elif mod is None and len(out) >= 2 and out[-1].get("kind") == "word" and out[-1]["key"] == "und" and \
                    out[-2].get("kind") == "date" and out[-2]["dval"][0] == "day" and val[0] == "day":
                d1, d2 = out[-2]["dval"][1], val[1]
                if 0 < (d2 - d1).days <= 2:
                    first = out[-2]
                    del out[-2:]
                    date["dval"] = ("range", d1, d2)
                    date["mod"] = first.get("mod")
                    date["raw"] = first["raw"] + " und " + date["raw"]
            # "nicht morgen sondern am Donnerstag" -> contrastive repair (keep second date only)
            elif len(out) >= 2 and out[-1].get("kind") == "word" and out[-1]["key"] == "sondern" and \
                    out[-2].get("kind") == "date":
                del out[-2:]
                if out and out[-1].get("kind") == "word" and out[-1]["key"] == "nicht":
                    out.pop()
                date["repaired"] = True
            out.append(date)
            i += span
            continue
        out.append(a)
        i += 1
    return out


def date_filter(field, date):
    kind, a, b = date["dval"]
    mod = date["mod"]
    if mod in ("ab", "seit") and kind == "day":
        if mod == "seit":
            return {"field": field, "op": "between", "value": {"from": _iso(a), "to": _iso(TODAY)}}
        return {"field": field, "op": "gte", "value": _iso(a)}
    if mod == "bis" and kind == "day":
        if field in ("license_expiry", "code95_expiry"):
            return {"field": field, "op": "lte", "value": _iso(a)}
        if a >= TODAY:
            return {"field": field, "op": "between", "value": {"from": _iso(TODAY), "to": _iso(a)}}
        return {"field": field, "op": "lte", "value": _iso(a)}
    if mod == "vor":
        if field == "next_service" and a >= TODAY:
            return {"field": field, "op": "between", "value": {"from": _iso(TODAY), "to": _iso(a)}}
        return {"field": field, "op": "lt", "value": _iso(a)}
    if mod == "nach":
        return {"field": field, "op": "gt", "value": _iso(b)}
    if kind == "day":
        return {"field": field, "op": "eq", "value": _iso(a)}
    return {"field": field, "op": "between", "value": {"from": _iso(a), "to": _iso(b)}}


# ---------------------------------------------------------------------------------------------------------------
# atoms

ID_KIND = {"order_id": "order", "shipment_id": "shipment", "transport_id": "transport", "driver_id": "driver",
           "vehicle_id": "vehicle", "customer_id": "customer"}


def _id_of(kind, m):
    g = m.group(1)
    return {"order": f"A-2026-{g}", "shipment": f"S-{g}", "transport": f"T-{g}", "driver": f"D-{g}",
            "vehicle": f"V-{g}", "customer": f"K-{g}"}[kind]


def _exists(ent, i):
    return {"transport": L.TRANSPORTS, "shipment": L.SHIPMENTS, "order": L.ORDERS}.get(ent, {}).get(i) is not None or \
        (ent == "driver" and any(d["id"] == i for d in L.DRIVERS)) or \
        (ent == "vehicle" and any(v["id"] == i for v in L.VEHICLES)) or \
        (ent == "customer" and any(c["id"] == i for c in L.CUSTOMERS))


_DIALECT_MAP = {
    "fer": "fur", "uff": "auf", "mol": "mal", "gugg": "guck", "em": "dem",
}


def build_atoms(text):
    text = V.normalize_spoken(text)
    text = text.replace("€", " euro ").replace("→", " an ").replace("->", " an ").replace("=>", " an ")
    toks = tokenize(text)
    for idx_t, t in enumerate(toks):
        if t["kind"] == "word":
            if t["key"] in _DIALECT_MAP:
                t["orig_key"] = t["key"]
                t["key"] = _DIALECT_MAP[t["key"]]
            elif t["key"] == "e" and idx_t + 1 < len(toks) and toks[idx_t + 1]["key"] in ("neu", "neue", "neuen", "neuer", "neues"):
                t["orig_key"] = t["key"]
                t["key"] = "eine"
    toks = correct_typos(toks)
    toks = [t for t in toks if not (t["kind"] == "word" and t["key"] in ("?", "!"))]
    toks = parse_dates(toks)
    atoms = []
    i = 0
    n = len(toks)
    while i < n:
        t = toks[i]
        if t["kind"] == "date" and atoms and atoms[-1]["key"] == "<date>" \
                and atoms[-1]["cats"]["date"]["dval"] == t["dval"] and t["mod"] in (None, "am"):
            i += 1  # "Montag, den 21.12." names the same day twice
            continue
        if t["kind"] == "date":
            atoms.append({"cats": {"date": t}, "raw": t["raw"], "key": "<date>"})
            i += 1
            continue
        if t["kind"] in ID_KIND:
            ent = ID_KIND[t["kind"]]
            atoms.append({"cats": {"id": (ent, _id_of(ent, t["m"]))}, "raw": t["raw"], "key": t["key"]})
            i += 1
            continue
        if t["kind"] == "plate":
            m = t["m"]
            key = fold(m.group(1) + m.group(2) + m.group(3))
            vid = L.PLATES.get(key)
            atoms.append({"cats": {"plate": vid}, "raw": t["raw"], "key": t["key"]})
            i += 1
            continue
        if t["kind"] == "phone":
            atoms.append({"cats": {"phone": t["raw"]}, "raw": t["raw"], "key": t["key"]})
            i += 1
            continue
        if t["kind"] == "number":
            v = float(t["key"].replace(",", "."))
            atoms.append({"cats": {"num": v}, "raw": t["raw"], "key": t["key"]})
            i += 1
            continue
        # single-letter German plate area code directly after a place preposition ("ab M", "nach B")
        if t["kind"] == "word" and len(t["key"]) == 1 and t["key"] in L.SINGLE_PLATE and atoms and \
                atoms[-1]["key"] in PREPS_DEST | PREPS_ORIG | PREPS_VIA:
            atoms.append({"cats": {"place": L.SINGLE_PLATE[t["key"]]}, "raw": t["raw"], "key": t["key"], "first_raw": t["raw"]})
            i += 1
            continue
        # word: longest phrase match
        best = None
        for L_ in range(min(MAXN, n - i), 0, -1):
            seq = toks[i:i + L_]
            if any(s["kind"] not in ("word",) for s in seq):
                continue
            k = tuple(s["key"] for s in seq)
            # Never match "nicht über" as numeric <= when followed by a place ("nicht über Köln")
            if k == ("nicht", "uber") and i + 2 < n:
                nxt_k = toks[i + 2]["key"]
                if (nxt_k,) in PHRASES and any(c in ("place", "ambplace") for c, _ in PHRASES[(nxt_k,)]):
                    continue
            if k in PHRASES:
                best = (L_, PHRASES[k])
                break
        if best:
            L_, rs = best
            cats = {}
            for c, v in rs:
                cats.setdefault(c, v)
            if any(s.get("fuzzy") for s in toks[i:i + L_]):
                cats["fuzzy"] = True
            if L_ == 1 and toks[i]["key"] not in L.DRIVER_LAST and len(toks[i]["key"]) >= 4 and \
                    any(c in cats for c in ("custtok", "drvfirst")):
                ph = sorted(L.DRIVER_PHON.get(koelner(toks[i]["key"]), ()))
                if ph:
                    cats["drvphon"] = ph
            if cats.get("fuzzy") and any(c in cats for c in ("drvlast", "custtok", "drvfirst", "cust")):
                # a corrected person name: add the sound-alike and spelling neighbours too, the user confirms
                ok = toks[i].get("orig_key", toks[i]["key"])
                ph = set(L.DRIVER_PHON.get(koelner(ok), ()))
                ph |= set(d["id"] for d in L.DRIVERS if damerau(ok, fold(d["last_name"]), 2) <= 2)
                if ph:
                    cats["drvphon"] = sorted(ph)
            atoms.append({"cats": cats, "raw": " ".join(s["raw"] for s in toks[i:i + L_]),
                          "key": " ".join(s["key"] for s in toks[i:i + L_]), "first_raw": toks[i]["raw"]})
            i += L_
            continue
        cats = analyse_word(t)
        if cats.get("compound"):
            for part_cat, part_key in cats["parts"]:
                atoms.append({"cats": part_cat, "raw": t["raw"], "key": part_key, "first_raw": t["raw"]})
        else:
            atoms.append({"cats": cats, "raw": t["raw"], "key": t["key"], "first_raw": t["raw"]})
        i += 1
    for a in atoms:
        a["used"] = False
    return atoms


KNOWN = set(w for k in PHRASES for w in k) | set(WEEKDAYS) | set(MONTHS) | set(NUMWORDS) | QEXTRA | UNDO_EXTRA | \
    TASK_ADD_CUES | TASK_REMOVE_CUES | UPDATE_VERBS | STOP_WORDS | PICKUP_WORDS | DELIVERY_WORDS | DELIV_CUES | \
    set(VTYPES) | LIC_CUES | SORT_VERBS | {"heute", "morgen", "ubermorgen", "gestern", "vorgestern", "woche",
                                           "wochenende", "monat", "monats", "zwischen", "kalenderwoche", "ende",
                                           "anfang", "rest", "jahresende", "service", "tuv", "ablauft", "lauft",
                                           "tag", "tage", "tagen", "hinten", "vorne", "spater", "fruher"} | \
    set(L.NUM_FIELDS)
# common verbs that must never be "corrected" into a status word (laufen -> laufend, gefahren -> gefahrene)
NEUTRAL = {"laufen", "lauft", "gelaufen", "gefahren", "fahren", "fahrt", "fahre", "kommen", "gekommen", "gegangen",
           "stehen", "steht", "liegen", "liegt", "waren", "wurde", "worden", "haben", "hatten", "geworden", "fertig",
           "planen", "plane", "starten", "startet", "liefern", "liefert", "laden", "ladet", "offnet", "geoffnet"}
KNOWN = set(w for w in KNOWN | NEUTRAL if w.isalpha())
KNOWN_BY_LEN = {}
for w in KNOWN:
    KNOWN_BY_LEN.setdefault(len(w), []).append(w)
PERSON_WORDS = set(L.DRIVER_LAST) | set(L.DRIVER_FIRST) | set(L.CUST_TOKENS)


def _stem(w):
    for _ in range(2):
        w2 = re.sub(r"(en|em|er|es|e|n)$", "", w)
        if w2 == w or len(w2) < 4:
            break
        w = w2
    return w


def correct_typos(toks):
    """Replace an unknown word by the one known word within its edit budget (unique best match only)."""
    for idx_t, t in enumerate(toks):
        k = t["key"]
        if t["kind"] != "word" or k in KNOWN or not k.isalpha() or len(k) < 4:
            continue
        # "wie vile" -> "wie viele" (context-safe 4-letter typo)
        if k == "vile" and idx_t > 0 and toks[idx_t - 1]["key"] == "wie":
            t["orig_key"] = k
            t["key"] = "viele"
            t["fuzzy"] = True
            continue
        # Don't fuzzy-corrupt valid compound words ("gefahrgutsedungen", "freitagstour")
        if any(k.endswith(ew) and len(k) > len(ew) + 2 for ew in L.ENTITY_WORDS if len(ew) >= 4):
            continue
        raw_low = t["raw"].lower()
        # Check single-edit transposition on raw lowercase before ue->u folding distorts diphthongs ("lafuenden" -> "laufenden")
        if raw_low != k and raw_low.isalpha() and len(raw_low) >= 6:
            raw_hits = [w for w in KNOWN_BY_LEN.get(len(raw_low), ()) if damerau(raw_low, w, 1) == 1]
            if len(raw_hits) == 1:
                t["orig_key"] = k
                t["key"] = raw_hits[0]
                t["fuzzy"] = True
                continue
        me = 1 if len(k) < 8 else 2
        best_d, hits = me + 1, []
        for ln in range(len(k) - me, len(k) + me + 1):
            for w in KNOWN_BY_LEN.get(ln, ()):
                if w[0] != k[0] and len(k) < 6:
                    continue
                d = damerau(k, w, me)
                if d < best_d:
                    best_d, hits = d, [w]
                elif d == best_d:
                    hits.append(w)
        if len(hits) > 1:
            # a tie is harmless when every candidate reads the same (fahrer / fahrern)
            reads = set(repr(sorted(map(repr, PHRASES.get((w,), [])))) for w in hits)
            if len(reads) == 1 and PHRASES.get((hits[0],)):
                hits = [sorted(hits)[0]]
            elif len({_stem(w) for w in hits}) == 1:
                # Doubled-letter typo ("fahrerr" -> "fahrer") or inflections of one stem
                if k[:-1] in hits:
                    hits = [k[:-1]]
                elif len({frozenset(c for c, _ in PHRASES.get((w,), [])) for w in hits}) == 1 and PHRASES.get((hits[0],)):
                    hits = [sorted(hits, key=len)[0]]
                elif all(dict(PHRASES.get((w,), [])).get("ent") for w in hits) and \
                        len({dict(PHRASES.get((w,), [])).get("ent") for w in hits}) == 1:
                    hits = [sorted(hits, key=len)[0]]
                elif "stornieren" in hits and k.endswith("n"):
                    hits = ["stornieren"]
                elif len(hits) >= 2 and all(w.startswith(k[:4]) for w in hits) and any(
                        dict(PHRASES.get((w,), [])).get("status") for w in hits) and \
                        len({L.STATUS_F["transport"].get(w) for w in hits}) == 1:
                    hits = [sorted(hits, key=len)[0]]
        if best_d > me or len(hits) != 1:
            continue
        w = hits[0]
        if len(k) == 4 and sorted(k) != sorted(w) and best_d == 1 and len(w) <= 4:
            continue  # 4-letter words: only letter swaps, or a missing letter
        t["orig_key"] = k
        t["key"] = w
        t["fuzzy"] = True
    return toks


_UNIT_RE = re.compile(r"^(\d+(?:[.,]\d+)?)(t|to|kg|km|pal|eur|tonnen|paletten)$")


def _match_prefix_cats(pre):
    """Interpret the left-hand modifier of a German compound ('adr', 'ce', 'haribo', 'freitags', 'hamburg', 'zimmermann-holz')."""
    if not pre:
        return None
    if pre in LICENSES:
        return {"lic": LICENSES[pre]}
    # Weekday genitive stem: "freitags" -> freitag, "sonntags" -> sonntag
    if pre in WEEKDAYS and len(pre) > 2:
        d = _wd(WEEKDAYS[pre])
        return {"date": {"kind": "date", "key": "<date>", "raw": pre, "dval": ("day", d, d), "mod": None, "idx": -1}}
    if (pre,) in PHRASES:
        rs = dict(PHRASES[(pre,)])
        keep = {c: v for c, v in rs.items() if c in ("place", "flag", "custtok", "cust", "drvlast")}
        if keep:
            return keep
    # Multi-word hyphenated customer prefix ("zimmermann-holz" -> "zimmermann holz")
    if "-" in pre:
        spaced = tuple(pre.split("-"))
        if spaced in PHRASES:
            rs = dict(PHRASES[spaced])
            keep = {c: v for c, v in rs.items() if c in ("cust", "custtok", "place", "flag")}
            if keep:
                return keep
        spaced_str = " ".join(spaced)
        if spaced_str in L.CUST_FULL:
            return {"cust": [L.CUST_FULL[spaced_str]]}
    # Fugenelement -s / -en ("gefahrguts" -> "gefahrgut")
    if pre.endswith("s") and len(pre) > 4 and (pre[:-1],) in PHRASES:
        rs = dict(PHRASES[(pre[:-1],)])
        keep = {c: v for c, v in rs.items() if c in ("place", "flag", "custtok", "cust", "drvlast")}
        if keep:
            return keep
    return None


def analyse_word(t):
    k = t["key"]
    cats = {}
    if k in _COMPOUND_FLAG_ENT:
        fl, ent = _COMPOUND_FLAG_ENT[k]
        return {"compound": True, "parts": [({"flag": fl}, fl), ({"ent": ent}, ent)]}
    m = _UNIT_RE.match(k)
    if m:
        cats["numunit"] = (float(m.group(1).replace(",", ".")), m.group(2))
        return cats
    if k.isdigit():
        cats["num"] = float(k)
        return cats
    if k.endswith(".") and k[:-1].isdigit():
        cats["ord"] = int(k[:-1])
        return cats
    # Compound: <prefix>[-]<entity> (exact entity suffix first, then edit-1 fuzzy entity suffix >= 6 chars)
    ent_items = sorted(L.ENTITY_WORDS.items(), key=lambda x: -len(x[0]))
    for ew, ent in ent_items:
        if len(ew) >= 4 and k.endswith(ew) and len(k) > len(ew) + 1:
            pre = k[:-len(ew)].rstrip("-")
            pcats = _match_prefix_cats(pre)
            if pcats:
                return {"compound": True, "parts": [(pcats, pre), ({"ent": ent}, ew)]}
    # Hyphenated compound with fuzzy right-hand entity or unhyphenated prefix + fuzzy entity ("gefahrgutsedungen")
    for fl_w in sorted(list(L.FLAG_F.keys()) + list(L.PLACE_KEYS.keys()), key=len, reverse=True):
        if len(fl_w) >= 5 and k.startswith(fl_w) and len(k) > len(fl_w) + 3:
            suf = k[len(fl_w):].lstrip("-")
            for ew, ent in ent_items:
                if len(ew) >= 5 and damerau(suf, ew, 1) <= 1:
                    pcats = _match_prefix_cats(fl_w)
                    if pcats:
                        return {"compound": True, "parts": [(pcats, fl_w), ({"ent": ent}, ew)]}
    # phonetic match on driver surnames
    if len(k) >= 4 and k.isalpha():
        code = koelner(k)
        ids = sorted(L.DRIVER_PHON.get(code, ()))
        if ids:
            cats["drvphon"] = ids
            cats["fuzzy"] = True
        # genitive / plural of a name: "lehmanns", "beckers", "schneiders"
        if k.endswith("s") and k[:-1] in L.DRIVER_LAST:
            cats = {"drvlast": L.DRIVER_LAST[k[:-1]], "genitive": True}
    return cats


# ---------------------------------------------------------------------------------------------------------------
# interpretation

class Fail(Exception):
    pass


class Ctx:
    def __init__(self, atoms, context, choice):
        self.atoms = atoms
        self.context = context or {}
        self.choice = choice  # atom index -> forced reading (for ambiguous references)

    def has(self, cat):
        return [i for i, a in enumerate(self.atoms) if cat in a["cats"] and not a["used"]]

    def use(self, i):
        self.atoms[i]["used"] = True

    def cat(self, i, c):
        return self.atoms[i]["cats"].get(c)

    def key(self, i):
        return self.atoms[i]["key"] if 0 <= i < len(self.atoms) else None

    def prev_key(self, i, skip=("dem", "den", "der", "die", "das")):
        j = i - 1
        while j >= 0 and self.atoms[j]["key"] in skip:
            j -= 1
        return (j, self.atoms[j]["key"]) if j >= 0 else (None, None)


PERSON_CATS = ("cust", "drvlast", "drvfirst", "custtok", "drvphon")


def person_readings(ctx, i):
    """Readings of a person-like atom: (list of ('driver', id) / ('customer', id), needs_confirmation)."""
    a = ctx.atoms[i]
    c = a["cats"]
    fuzzy = bool(c.get("fuzzy"))
    if "cust" in c and not fuzzy:
        return [("customer", x) for x in c["cust"]], False
    rs = []
    if "cust" in c:
        rs += [("customer", x) for x in c["cust"]]
    if "drvlast" in c:
        ids = list(c["drvlast"])
        if i > 0 and "drvfirst" in ctx.atoms[i - 1]["cats"]:
            both = [x for x in ids if x in ctx.atoms[i - 1]["cats"]["drvfirst"]]
            if both:
                ids = both
        rs += [("driver", x) for x in ids]
    elif "drvfirst" in c:
        ids = list(c["drvfirst"])
        if i + 1 < len(ctx.atoms) and "drvlast" in ctx.atoms[i + 1]["cats"]:
            ids = [x for x in ids if x in ctx.atoms[i + 1]["cats"]["drvlast"]] or ids
        rs += [("driver", x) for x in ids]
    if "custtok" in c:
        rs += [("customer", x) for x in c["custtok"]]
    if "drvphon" in c and ("drvlast" not in c or fuzzy):
        rs += [("driver", x) for x in c["drvphon"] if ("driver", x) not in rs]
        fuzzy = True
    return rs, fuzzy


def is_person(ctx, i):
    c = ctx.atoms[i]["cats"]
    if any(k in c for k in PERSON_CATS):
        other = [k for k in c if k not in PERSON_CATS + ("fuzzy", "genitive")]
        if c.get("drvphon") and not any(k in c for k in ("cust", "drvlast", "drvfirst", "custtok")):
            # a sound-alike only: an unknown word that sounds like a surname. Treat as a name only when typed
            # with a capital letter or right after a role word.
            j, pk = ctx.prev_key(i)
            role = j is not None and ctx.atoms[j]["cats"].get("ent") == "driver"
            prep = pk in ("an", "auf", "fur", "von", "mit", "herr", "herrn", "frau")
            return not other and (ctx.atoms[i].get("first_raw", "")[:1].isupper() or role or prep)
        return not other or bool(c.get("cust"))
    return False


def resolve_person(ctx, i, want=None):
    rs, confirm = person_readings(ctx, i)
    # first name directly before a surname belongs to it
    if i + 1 < len(ctx.atoms) and "drvfirst" in ctx.atoms[i]["cats"] and "drvlast" in ctx.atoms[i + 1]["cats"] \
            and not ctx.atoms[i + 1]["used"]:
        i2 = i + 1
        rs2, c2 = person_readings(ctx, i2)
        ctx.use(i)
        i, rs, confirm = i2, rs2, c2
    j, pk = ctx.prev_key(i)
    if j is not None and ctx.atoms[j]["cats"].get("ent") == "driver" and not ctx.atoms[j]["used"]:
        rs2 = [r for r in rs if r[0] == "driver"]
        if rs2:
            rs = rs2
            ctx.use(j)
    elif j is not None and ctx.atoms[j]["cats"].get("ent") == "customer" and not ctx.atoms[j]["used"]:
        rs2 = [r for r in rs if r[0] == "customer"]
        if rs2:
            rs = rs2
            ctx.use(j)
    if want:
        rs = [r for r in rs if r[0] in want]
    if not rs:
        raise Fail("person has no reading for role")
    if i > 0 and "drvfirst" in ctx.atoms[i - 1]["cats"] and "drvlast" in ctx.atoms[i]["cats"]:
        ctx.use(i - 1)
    if len(rs) == 1 and not confirm:
        ctx.use(i)
        return rs[0]
    ch = ctx.choice.get(i)
    if ch is None:
        raise Ambiguous(i, rs, confirm)
    ctx.use(i)
    return rs[ch]


class Ambiguous(Exception):
    def __init__(self, i, readings, confirm=False):
        self.i = i
        self.readings = readings
        self.confirm = confirm


def resolve_place(ctx, i):
    c = ctx.atoms[i]["cats"]
    if "place" in c:
        ctx.use(i)
        return c["place"]
    ps = c["ambplace"]
    ch = ctx.choice.get(i)
    if ch is None:
        raise Ambiguous(i, ps)
    ctx.use(i)
    return ps[ch]


def ref_ids(ctx, ent=None):
    """Explicit ids, numbers in an entity context, or contextual references."""
    found = []
    for i in ctx.has("id"):
        e, v = ctx.cat(i, "id")
        if ent and e != ent:
            continue
        found.append((i, e, v))
    for i in ctx.has("num"):
        v = ctx.cat(i, "num")
        if v != int(v):
            continue
        v = int(v)
        j, pk = ctx.prev_key(i, skip=("nr", "nummer", "no", "nr.", "#"))
        pe = ctx.atoms[j]["cats"].get("ent") if j is not None else None
        cand = None
        if 10001 <= v <= 10999 and pe in (None, "transport"):
            cand = ("transport", f"T-{v}")
        elif 500000 <= v <= 599999 and pe in (None, "shipment"):
            cand = ("shipment", f"S-{v}")
        elif 40001 <= v <= 40999 and pe in (None, "order"):
            cand = ("order", f"A-2026-{v}")
        elif 101 <= v <= 199 and pe == "driver":
            cand = ("driver", f"D-{v}")
        elif 301 <= v <= 399 and pe == "vehicle":
            cand = ("vehicle", f"V-{v}")
        if cand and (ent is None or cand[0] == ent):
            found.append((i, cand[0], cand[1]))
            if pe and j is not None:
                ctx.use(j)
    return found


def take_id(ctx, ent):
    """Return the one id of type ent the request refers to, using context for references. None if none."""
    ids = ref_ids(ctx, ent)
    if len(ids) > 1:
        raise Fail("several ids")
    if ids:
        i, e, v = ids[0]
        if not _exists(e, v):
            raise Fail("id does not exist")
        ctx.use(i)
        # the entity word before it ("Tour 10012", "die Tour T-10012")
        j, pk = ctx.prev_key(i, skip=("nr", "nummer", "no", "nr.", "#"))
        if j is not None and ctx.atoms[j]["cats"].get("ent") == e:
            ctx.use(j)
        return v
    # a description: "die Tour ab Krefeld morgen", "Lehmanns Tour am Samstag"
    r = describe(ctx, ent)
    if r:
        return r
    # contextual: selected record, or a pronoun / "die Tour" pointing at it
    sel = ctx.context.get("selected")
    if sel and _ent_of_id(sel) == ent:
        for i, a in enumerate(ctx.atoms):
            if a["cats"].get("ent") == ent and not a["used"]:
                ctx.use(i)
                break
        return sel
    last = last_mentioned(ctx, ent)
    if last:
        for i, a in enumerate(ctx.atoms):
            if a["cats"].get("ent") == ent and not a["used"]:
                ctx.use(i)
                break
        return last
    return None


def describe(ctx, ent):
    """Resolve a description of one record by running it as a query on the data."""
    ew = [i for i in ctx.has("ent") if ctx.cat(i, "ent") == ent]
    gen = [i for i in ctx.has("drvlast") if ctx.cat(i, "genitive")]
    if not ew and not gen:
        return None
    snap = [a["used"] for a in ctx.atoms]
    for i in ew[:1]:
        ctx.use(i)
    filters = []
    for i in gen:
        if ent == "transport":
            role, pid = resolve_person(ctx, i, ("driver",))
            filters.append({"field": "driver", "op": "eq", "value": pid})
    try:
        f2, sort, limit = build_query(ctx, ent)
    except Fail:
        for a, u in zip(ctx.atoms, snap):
            a["used"] = u
        return None
    filters += f2
    if not filters:
        for a, u in zip(ctx.atoms, snap):
            a["used"] = u
        return None
    ids = D.run(ent, filters)
    if not ids:
        raise Fail("description matches nothing")
    if len(ids) == 1:
        return ids[0]
    if len(ids) > 5:
        raise Fail("description matches many")
    ch = ctx.choice.get("desc")
    if ch is None:
        raise Ambiguous("desc", ids)
    return ids[ch]


def _ent_of_id(x):
    if not isinstance(x, str):
        return None
    return {"T": "transport", "S": "shipment", "A": "order", "D": "driver", "V": "vehicle", "K": "customer"}.get(x[:1])


def last_mentioned(ctx, ent):
    """Id of type ent in the previous turn's plan, if it names exactly one."""
    prev = ctx.context.get("prev") or []
    if not prev:
        return None
    p = prev[-1].get("plan") or {}
    keymap = {"transport": ["transport"], "driver": ["driver"], "vehicle": ["vehicle"]}
    if p.get("entity") == ent and p.get("id"):
        return p["id"]
    for k in keymap.get(ent, []):
        if isinstance(p.get(k), str):
            return p[k]
    sl = p.get("slots") or {}
    if isinstance(sl.get(ent), str):
        return sl[ent]
    # "gib die dem Neumann" right after a list: the list must hold one record (or a few to choose from)
    if p.get("intent") == "view" and p.get("entity") == ent and not p.get("limit") and \
            any(a["key"] in ("die", "den", "diese", "diesen", "sie", "ihn", "der", "das") for a in ctx.atoms):
        ids = D.run(ent, p.get("filters") or [])
        if len(ids) == 1:
            return ids[0]
        if 2 <= len(ids) <= 5:
            ch = ctx.choice.get("prevlist")
            if ch is None:
                raise Ambiguous("prevlist", ids)
            return ids[ch]
    return None


def take_persons(ctx, want):
    out = []
    for i in sorted(set(i for c in PERSON_CATS for i in ctx.has(c))):
        if ctx.atoms[i]["used"] or not is_person(ctx, i):
            continue
        out.append((i, resolve_person(ctx, i, want)))
    return out


def leftovers(ctx, allowed=()):
    bad = []
    for a in ctx.atoms:
        if a["used"]:
            continue
        c = a["cats"]
        if "filler" in c or a["key"] in allowed:
            continue
        if "prep" in c and len(c) <= 2:
            continue
        bad.append(a["raw"])
    return bad


RELAX = {"on": False}  # candidate mode: leftovers are counted, not fatal


def finish(ctx, plan, allowed=()):
    bad = leftovers(ctx, allowed)
    if bad:
        if RELAX["on"]:
            plan = dict(plan)
            plan["_left"] = len(bad)
            return plan
        raise Fail("unused: " + ", ".join(bad))
    return plan


# ---------------------------------------------------------------------------------------------------------------
# filters for view / count

def entity_of_main(ctx):
    ents = []
    for i in ctx.has("ent"):
        e = ctx.atoms[i]["cats"]["ent"]
        j, pk = ctx.prev_key(i)
        if pk in ("ohne", "mit", "kein", "keinen", "keine") and e in ("driver", "vehicle"):
            continue
        if j is not None and "lic" in ctx.atoms[j]["cats"]:
            continue
        if i + 1 < len(ctx.atoms) and is_person(ctx, i + 1) and e in ("driver", "customer"):
            continue
        # Subordinate entity after "von"/"mit"/"auf" when another primary entity already appeared:
        # "Sendungen von Tour 10012", "Touren mit Sendungen von Becker", "Tr. mit ADR Sdg.", "Touren mit CE-Fahrern und ADR-Ladung"
        if ents and e in ("transport", "shipment", "driver", "vehicle"):
            # check if preceded within 3 tokens by "mit", "von", "auf", "und"
            if any(ctx.key(k) in ("mit", "von", "vom", "auf", "und") for k in range(max(0, i - 3), i)):
                continue
        ents.append(i)
    return ents


def build_query(ctx, ent, base_filters=None):
    filters = list(base_filters or [])
    sort = []
    limit = None

    def add(f, replace=True):
        if replace:
            for g in list(filters):
                if g["field"] == f["field"]:
                    filters.remove(g)
        filters.append(f)

    # "ohne Fahrer", "mit Fahrer", "ohne LKW"
    for i in ctx.has("ent"):
        e2 = ctx.cat(i, "ent")
        j, pk = ctx.prev_key(i)
        if e2 in ("driver", "vehicle") and pk in ("ohne", "mit", "kein", "keinen", "keine") and ent in ("transport",):
            ctx.use(i)
            ctx.use(j)
            add({"field": e2, "op": "is_null" if pk != "mit" else "not_null"})
        elif e2 == "driver" and pk in ("ohne", "mit") and ent == "shipment":
            ctx.use(i)
            ctx.use(j)
            add({"field": "transport.driver", "op": "is_null" if pk == "ohne" else "not_null"})
        elif e2 in ("shipment", "driver") and ent == "transport":
            # Subordinate noun in "Touren mit Sendungen von Becker" / "Tr. mit ADR Sdg." / "Touren mit CE-Fahrern und ADR-Ladung"
            if any(ctx.key(k) in ("mit", "und") for k in range(max(0, i - 3), i)):
                ctx.use(i)

    # Transport ID filter on shipments or stops ("Sendungen von Tour 10012", "wieviele Stopps hat 10015")
    if ent in ("shipment", "stop"):
        tids = ref_ids(ctx, "transport")
        if len(tids) == 1:
            ti, _, tv = tids[0]
            if _exists("transport", tv):
                ctx.use(ti)
                j, pk = ctx.prev_key(ti, skip=("nr", "nummer", "no", "nr.", "#"))
                if j is not None and ctx.atoms[j]["cats"].get("ent") == "transport":
                    ctx.use(j)
                add({"field": "transport", "op": "eq", "value": tv})

    # Stop type cues ("alle Ladestellen in Braunschweig", "Entladestellen")
    if ent == "stop":
        for i, a in enumerate(ctx.atoms):
            if a["key"] in ("ladestelle", "ladestellen", "abholstelle", "beladestelle"):
                a["used"] = True
                add({"field": "type", "op": "eq", "value": "pickup"})
            elif a["key"] in ("entladestelle", "entladestellen", "abladestelle", "abladestellen"):
                a["used"] = True
                add({"field": "type", "op": "eq", "value": "delivery"})

    # Domain status macros:
    # 1) "offene Aufträge" -> status in ["new", "confirmed", "in_progress"]
    # 2) "noch nicht gefahren" -> status in ["draft", "planned"]
    flat_keys = [a["key"] for a in ctx.atoms]
    if ent == "order":
        for i, a in enumerate(ctx.atoms):
            if not a["used"] and a["key"] in ("offen", "offene", "offenen", "offener"):
                a["used"] = True
                add({"field": "status", "op": "in", "value": ["new", "confirmed", "in_progress"]})
    if ent == "transport":
        for i in range(len(ctx.atoms) - 2):
            if flat_keys[i:i + 3] == ["noch", "nicht", "gefahren"] or (
                i + 1 < len(ctx.atoms) and flat_keys[i:i + 2] == ["nicht", "gefahren"]
            ):
                span_end = i + 3 if flat_keys[i:i + 3] == ["noch", "nicht", "gefahren"] else i + 2
                for k_ in range(i, span_end):
                    ctx.use(k_)
                add({"field": "status", "op": "in", "value": ["draft", "planned"]})
        # "wie viele touren laufen grad" -> status=running (only if not auxiliary with vehicle/flag)
        if not ctx.has("status") and not ctx.has("vtype") and not ctx.has("flag") and not ctx.has("place"):
            for i, a in enumerate(ctx.atoms):
                if not a["used"] and a["key"] in ("laufen", "lauft") and any(
                    ctx.key(k_) in ("grad", "gerade", "aktuell", "jetzt", "momentan") for k_ in range(len(ctx.atoms))
                ):
                    a["used"] = True
                    add({"field": "status", "op": "eq", "value": "running"})

    # Passive/future delivery participle detection ("was wird heute zugestellt" / "die heute zugestellt werden")
    passive_delivery = ent == "shipment" and any(
        a["key"] in ("wird", "werden", "soll", "sollen", "muss", "mussen") for a in ctx.atoms
    ) and any(
        a["key"] in ("zugestellt", "geliefert", "ausgeliefert", "angeliefert", "abgeholt") for a in ctx.atoms
    )

    # status words (one or more; joined by und/oder -> in)
    sts = []
    for i in ctx.has("status"):
        w = ctx.cat(i, "status")
        if passive_delivery and w in ("zugestellt", "geliefert", "ausgeliefert", "angeliefert", "abgeholt"):
            continue
        v = L.STATUS_F.get(ent, {}).get(w)
        if v is None:
            continue
        j, pk = ctx.prev_key(i, skip=("den", "die", "der", "dem", "das", "noch", "mehr"))
        neg = j is not None and "neg" in ctx.atoms[j]["cats"] and not ctx.atoms[j]["used"] and \
            pk in ("nicht", "kein", "keine", "ausser", "ohne", "ausgenommen", "exklusive", "exkl")
        if neg:
            ctx.use(j)
        ctx.use(i)
        sts.append((v, neg))
    if sts:
        pos = sorted(set(v for v, n in sts if not n))
        negs = sorted(set(v for v, n in sts if n))
        if pos and negs:
            raise Fail("mixed status")
        if len(pos) == 1:
            add({"field": "status", "op": "eq", "value": pos[0]})
        elif pos:
            add({"field": "status", "op": "in", "value": pos})
        elif len(negs) == 1:
            add({"field": "status", "op": "ne", "value": negs[0]})
        else:
            add({"field": "status", "op": "not_in", "value": negs})

    # flags
    for i in ctx.has("flag"):
        f = ctx.cat(i, "flag")
        field = {("shipment", "adr"): "adr", ("transport", "adr"): "shipment.adr", ("driver", "adr"): "adr_cert",
                 ("driver", "adr_cert"): "adr_cert", ("vehicle", "adr"): "adr_approved",
                 ("shipment", "reefer"): "reefer", ("transport", "reefer"): "shipment.reefer",
                 ("transport", "delayed"): "delayed", ("transport", "adr_cert"): "driver.adr_cert"}.get((ent, f))
        if f == "reefer" and ent == "vehicle":
            ctx.use(i)
            add({"field": "vehicle_type", "op": "eq", "value": "reefer"})
            continue
        if not field:
            continue
        j, pk = ctx.prev_key(i, skip=())
        neg = j is not None and pk in ("nicht", "kein", "keine", "ohne") and not ctx.atoms[j]["used"]
        if neg:
            ctx.use(j)
        ctx.use(i)
        add({"field": field, "op": "eq", "value": not neg})

    # vehicle types
    for i in ctx.has("vtype"):
        v = ctx.cat(i, "vtype")
        if ent == "vehicle":
            ctx.use(i)
            add({"field": "vehicle_type", "op": "eq", "value": v})
        elif ent == "transport":
            j, pk = ctx.prev_key(i, skip=("dem", "den", "der", "die", "das", "nem", "nen", "einem", "einen", "ein"))
            if pk in ("mit", "per"):
                ctx.use(j)
                ctx.use(i)
                add({"field": "vehicle.vehicle_type", "op": "eq", "value": v})

    # license classes
    for i, a in enumerate(ctx.atoms):
        if a["used"]:
            continue
        k = a["key"]
        if k in LICENSES:
            j, pk = ctx.prev_key(i, skip=())
            if (pk in LIC_CUES or k in ("ce", "c1e")) and ent in ("driver", "transport"):
                if pk in LIC_CUES:
                    ctx.use(j)
                    jj, ppk = ctx.prev_key(j, skip=())
                    if ppk in ("mit",):
                        ctx.use(jj)
                ctx.use(i)
                add({"field": "license_class" if ent == "driver" else "driver.license_class", "op": "eq",
                     "value": LICENSES[k]})

    for i in ctx.has("lic"):
        if ent not in ("driver", "transport"):
            raise Fail("licence on entity")
        ctx.use(i)
        j, pk = ctx.prev_key(i)
        if pk == "mit":
            ctx.use(j)
        for k in (i + 1,):
            if k < len(ctx.atoms) and ctx.atoms[k]["cats"].get("ent") == "driver":
                ctx.use(k)
        add({"field": "license_class" if ent == "driver" else "driver.license_class", "op": "eq",
             "value": ctx.cat(i, "lic")})

    # places
    places = []
    for i in ctx.has("place") + ctx.has("ambplace"):
        if ctx.atoms[i]["used"]:
            continue
        j, pk = ctx.prev_key(i)
        prep = pk if pk in PREPS_DEST | PREPS_ORIG | PREPS_VIA else None
        if prep == "bis" and ent != "transport":
            prep = None
        if prep:
            ctx.use(j)
        neg = False
        jj = j - 1 if prep else j
        if jj is not None and jj >= 0 and ctx.atoms[jj]["key"] in ("nicht", "ausser", "ausgenommen") and not ctx.atoms[jj]["used"]:
            ctx.use(jj)
            neg = True
        p = resolve_place(ctx, i)
        if ctx.cat(i, "compound") and ctx.cat(i, "ent"):
            pass
        if ent in ("transport", "shipment"):
            if prep in PREPS_DEST:
                field = "destination"
            elif prep in PREPS_ORIG:
                field = "origin"
            elif ent == "transport":
                field = "stop_place"
            elif any(a["key"] in ("ankommen", "ankommt", "an", "zugestellt", "geliefert", "eintreffen") for a in ctx.atoms):
                field = "destination"
            else:
                raise Fail("place without direction on shipment")
        elif ent == "driver":
            field = "home_base"
        elif ent == "customer":
            field = "city"
        elif ent == "stop":
            field = "place"
        else:
            raise Fail("place on entity without place")
        places.append((field, p, neg))
    byf = {}
    for f, p, neg in places:
        byf.setdefault((f, neg), []).append(p)
    for (f, neg), ps in byf.items():
        ps = sorted(set(ps))
        if len(ps) == 1:
            add({"field": f, "op": "ne" if neg else "eq", "value": ps[0]}, replace=True)
        else:
            add({"field": f, "op": "not_in" if neg else "in", "value": ps}, replace=True)

    # plates / vehicle ids
    for i in ctx.has("plate"):
        vid = ctx.cat(i, "plate")
        if not vid:
            raise Fail("unknown plate")
        if ent == "transport":
            ctx.use(i)
            j, pk = ctx.prev_key(i)
            if pk in ("mit",):
                ctx.use(j)
            add({"field": "vehicle", "op": "eq", "value": vid})

    # persons
    for i in sorted(set(i for c in PERSON_CATS for i in ctx.has(c))):
        if ctx.atoms[i]["used"] or not is_person(ctx, i):
            continue
        want = {"transport": ("driver", "customer"), "shipment": ("customer", "driver"), "order": ("customer",),
                "driver": ("driver",), "customer": ("customer",), "vehicle": (), "stop": ()}[ent]
        if not want:
            raise Fail("person on entity without person")
        j, pk = ctx.prev_key(i)
        neg_p = False
        if pk in ("ausser", "ausgenommen", "ohne", "nicht"):
            ctx.use(j)
            neg_p = True
            j2, pk2 = ctx.prev_key(j)
        elif pk in ("fur", "von", "bei", "mit", "an", "vom", "fuer", "zu"):
            ctx.use(j)
            if pk == "zu" and "customer" in want:
                want = ("customer",)
            # Note: "für" on a name that matches ONLY customer stays customer; if it matches BOTH driver and customer,
            # keep customer only when unambiguous customer or clarify both!
            if pk == "fur" and "customer" in want:
                rs_all, _ = person_readings(ctx, i)
                has_c = any(r == "customer" for r, _ in rs_all)
                has_d = any(r == "driver" for r, _ in rs_all)
                if has_c and not has_d:
                    want = ("customer",)
            if j is not None and j > 0 and ctx.atoms[j - 1]["key"] in ("nicht", "ausser", "ausgenommen") and not ctx.atoms[j - 1]["used"]:
                ctx.use(j - 1)
                neg_p = True
        # "alle Fahrer außer Müller" -> last_name ne "Müller" (even if two drivers share last_name)
        if neg_p and ent == "driver" and "drvlast" in ctx.atoms[i]["cats"]:
            ctx.use(i)
            lname = D.DRV[ctx.atoms[i]["cats"]["drvlast"][0]]["last_name"]
            add({"field": "last_name", "op": "ne", "value": lname})
            continue
        role, pid = resolve_person(ctx, i, want)
        op_p = "ne" if neg_p else "eq"
        if ent == "transport":
            add({"field": "driver" if role == "driver" else "shipment.customer", "op": op_p, "value": pid})
        elif ent == "shipment":
            add({"field": "customer" if role == "customer" else "transport.driver", "op": op_p, "value": pid})
        elif ent == "order":
            add({"field": "customer", "op": op_p, "value": pid})
        else:
            add({"field": "id", "op": op_p, "value": pid})

    # dates
    date_idxs = ctx.has("date")
    if len(date_idxs) > 1 and not base_filters:
        # Don't silently drop a second distinct date in a fresh query
        vals = {ctx.cat(di, "date")["dval"] for di in date_idxs}
        if len(vals) > 1:
            raise Fail("multiple distinct dates")
    for i in date_idxs:
        d = ctx.cat(i, "date")
        if ent == "transport":
            field = "date"
        elif ent == "shipment":
            field = "delivery_date" if (passive_delivery or any(a["key"] in DELIV_CUES or "zugestellt" in a["key"] for a in ctx.atoms)) else "pickup_date"
            for a in ctx.atoms:
                if a["key"] in DELIV_CUES and not a["used"] and ("status" not in a["cats"] or passive_delivery):
                    a["used"] = True
        elif ent == "order":
            field = "order_date"
        elif ent == "driver" and any(a["key"] in ("fuhrerschein", "lizenz", "schein", "ablauft", "ab") for a in ctx.atoms):
            field = "license_expiry"
            for a in ctx.atoms:
                if a["key"] in ("fuhrerschein", "lizenz", "schein", "ablauft", "lauft", "ab", "wessen", "deren"):
                    a["used"] = True
        elif ent == "driver" and any("code" in a["key"] or "95" in a["key"] for a in ctx.atoms):
            field = "code95_expiry"
            for a in ctx.atoms:
                if "code" in a["key"] or "95" in a["key"] or a["key"] in ("ablauft", "lauft", "ab", "wessen", "deren"):
                    a["used"] = True
        elif ent == "vehicle" and any(a["key"] in ("service", "wartung", "tuv", "hu", "inspektion") for a in ctx.atoms):
            field = "next_service"
            for a in ctx.atoms:
                if a["key"] in ("service", "wartung", "tuv", "hu", "inspektion", "mussen", "muss"):
                    a["used"] = True
        elif ent in ("driver", "vehicle") and d["dval"] == ("day", TODAY, TODAY) and not d["mod"] and any(
                f["field"] == "status" for f in filters):
            ctx.use(i)
            continue
        else:
            raise Fail("date on entity without date")
        ctx.use(i)
        add(date_filter(field, d))

    # numeric comparisons: [cmp] number unit
    nums = ctx.has("num") + ctx.has("numunit") + ctx.has("numw")
    for i in sorted(nums):
        a = ctx.atoms[i]
        if a["used"]:
            continue
        if "numunit" in a["cats"]:
            v, u = a["cats"]["numunit"]
            unit_key = {"t": "t", "to": "t", "tonnen": "t", "kg": "kg", "km": "km", "pal": "paletten",
                        "paletten": "paletten", "eur": "euro"}[u]
            ui = None
        else:
            v = a["cats"].get("num", a["cats"].get("numw"))
            ui = i + 1 if i + 1 < len(ctx.atoms) else None
            unit_key = ctx.key(ui) if ui is not None else None
            if unit_key not in L.NUM_FIELDS:
                continue
        field, scale = L.NUM_FIELDS[unit_key]
        cmp_i = None
        op = "eq"
        for back in (1, 2):
            if i - back >= 0 and "cmp" in ctx.atoms[i - back]["cats"] and not ctx.atoms[i - back]["used"]:
                cmp_i = i - back
                op = ctx.atoms[cmp_i]["cats"]["cmp"]
                break
        if op == "between":
            raise Fail("between numbers not supported")
        real = {"transport": {"distance_km": "distance_km", "weight_kg": "shipment.weight_kg",
                              "pallets": "shipment.pallets"},
                "shipment": {"weight_kg": "weight_kg", "pallets": "pallets"},
                "order": {"value_eur": "value_eur"}}.get(ent, {}).get(field)
        if not real:
            raise Fail("number field not on entity")
        if op == "eq" and cmp_i is None:
            raise Fail("bare number with unit")
        ctx.use(i)
        if ui is not None:
            ctx.use(ui)
        if cmp_i is not None:
            ctx.use(cmp_i)
            # "mehr als" etc may leave "als"
        val = v * scale
        val = int(val) if val == int(val) else val
        add({"field": real, "op": op, "value": val})

    # sorting: superlative adjectives, "sortiert nach <field>"
    date_field = {"transport": "date", "shipment": "pickup_date", "order": "order_date"}.get(ent)
    for i in ctx.has("sortadj"):
        if ctx.has("vsort") and any(ctx.key(x) != "nach" for x in ctx.has("vsort")):
            continue
        kind, d = ctx.cat(i, "sortadj")
        f = date_field if kind == "date" else {"transport": {"distance_km": "distance_km"},
                                                 "shipment": {"weight_kg": "weight_kg"},
                                                 "order": {"value_eur": "value_eur"}}.get(ent, {}).get(kind)
        if not f:
            continue
        ctx.use(i)
        sort = [{"field": f, "dir": d}]
        # number before it is a limit: "die 5 schwersten", "die letzten 10"
        for jj in (i - 1, i + 1):
            if 0 <= jj < len(ctx.atoms) and not ctx.atoms[jj]["used"] and ("num" in ctx.atoms[jj]["cats"] or "numw" in ctx.atoms[jj]["cats"]):
                v = ctx.atoms[jj]["cats"].get("num", ctx.atoms[jj]["cats"].get("numw"))
                if v == int(v) and 0 < v <= 500:
                    ctx.use(jj)
                    limit = int(v)
                    break
        if kind == "date" and ctx.key(i) in ("ersten",) and limit is None:
            raise Fail("ersten without number")
    for i in ctx.has("vsort"):
        if ctx.key(i) == "nach":
            continue
        ctx.use(i)
        found = False
        for jj in range(max(0, i - 3), min(len(ctx.atoms), i + 6)):
            a = ctx.atoms[jj]
            if not a["used"] and "fieldnoun" in a["cats"]:
                kind = a["cats"]["fieldnoun"]
                f = {"date": date_field, "pickup_date": "pickup_date" if ent == "shipment" else None,
                     "delivery_date": "delivery_date" if ent == "shipment" else None,
                     "weight_kg": "weight_kg" if ent == "shipment" else None,
                     "distance_km": "distance_km" if ent == "transport" else None,
                     "value_eur": "value_eur" if ent == "order" else None,
                     "status": "status", "name": "name" if ent == "customer" else ("last_name" if ent == "driver" else None),
                     "last_name": "last_name" if ent == "driver" else None}.get(kind)
                if not f:
                    raise Fail("sort field not on entity")
                a["used"] = True
                if jj > 0 and ctx.atoms[jj - 1]["key"] == "nach":
                    ctx.atoms[jj - 1]["used"] = True
                d = "asc"
                for kk in range(len(ctx.atoms)):
                    sa = ctx.atoms[kk]["cats"].get("sortadj")
                    if sa and sa[0] == kind:
                        d = sa[1]
                        ctx.atoms[kk]["used"] = True
                for kk in range(i - 2, min(len(ctx.atoms), jj + 3)):
                    if 0 <= kk < len(ctx.atoms) and "sortdir" in ctx.atoms[kk]["cats"]:
                        d = ctx.atoms[kk]["cats"]["sortdir"]
                        ctx.atoms[kk]["used"] = True
                sort = [{"field": f, "dir": d}]
                found = True
                break
        if not found:
            raise Fail("sort without field")
    # "die ersten 5"
    for i, a in enumerate(ctx.atoms):
        if not a["used"] and (a["key"] in ("ersten", "top") or a["cats"].get("ord") == 1) and i + 1 < len(ctx.atoms):
            b = ctx.atoms[i + 1]
            if not b["used"] and "num" in b["cats"]:
                a["used"] = b["used"] = True
                limit = int(b["cats"]["num"])
    return filters, sort, limit


def query_plan(ctx, intent, ent, base=None):
    filters, sort, limit = build_query(ctx, ent, (base or {}).get("filters"))
    plan = {"intent": intent, "entity": ent, "filters": filters}
    if intent == "view":
        if sort or (base or {}).get("sort"):
            plan["sort"] = sort or base["sort"]
        if limit or (base or {}).get("limit"):
            plan["limit"] = limit or base["limit"]
    return plan


# ---------------------------------------------------------------------------------------------------------------
# intents

def try_correction(ctx):
    """Multi-turn slot repair: 'nicht Müller Klaus, Sabine', 'nee, doch lieber Fischer', 'nimm stattdessen den Köhler'."""
    prev = ctx.context.get("prev") or []
    if not prev:
        return None
    pplan = prev[-1].get("plan")
    if not isinstance(pplan, dict):
        return None
    keys = [a["key"] for a in ctx.atoms]
    is_corr = (
        any(k in ("stattdessen", "lieber", "nee") for k in keys)
        or (len(keys) >= 2 and keys[0] in ("nicht", "nein") and len(keys) <= 7)
    )
    if not is_corr:
        return None
    intent = pplan.get("intent")
    # Driver slot repair on set_driver_status / assign_driver
    if intent in ("set_driver_status", "assign_driver") and not ctx.has("dss") and not ctx.has("date"):
        # Find the replacement person: prefer the last mentioned driver/first-name token (after comma / stattdessen / lieber)
        persons = [i for i in range(len(ctx.atoms)) if is_person(ctx, i)]
        if not persons:
            return None
        # For "nicht Müller Klaus, Sabine": last person token ("Sabine") combined with last name of prev driver!
        last_i = persons[-1]
        c = ctx.atoms[last_i]["cats"]
        new_did = None
        if "drvfirst" in c and "drvlast" not in c and pplan.get("driver") in D.DRV:
            prev_lname = fold(D.DRV[pplan["driver"]]["last_name"])
            cand = [did for did in c["drvfirst"] if fold(D.DRV[did]["last_name"]) == prev_lname]
            if len(cand) == 1:
                new_did = cand[0]
        if new_did is None:
            role, pid = resolve_person(ctx, last_i, ("driver",))
            new_did = pid
        if new_did and new_did != pplan.get("driver"):
            for i in range(len(ctx.atoms)):
                ctx.use(i)
            out = dict(pplan)
            out["driver"] = new_did
            return out
    return None


def try_relational(ctx):
    """Data-grounded relational hops & deictic subset selection across turns and open records (CH8)."""
    keys = [a["key"] for a in ctx.atoms]
    kset = set(keys)
    sel = ctx.context.get("selected")
    sel_ent = _ent_of_id(sel)
    prev = ctx.context.get("prev") or []
    pplan = prev[-1].get("plan") if prev else None

    # 1) "welcher Auftrag gehört zu der Tour" (selected transport -> linked order)
    if sel_ent == "transport" and any(ctx.cat(i, "ent") == "order" for i in ctx.has("ent")) and \
            any(k in kset for k in ("gehort", "gehoert", "dazu", "zu")):
        oids = D.order_of_transport(sel)
        if len(oids) == 1:
            for i in range(len(ctx.atoms)):
                ctx.use(i)
            return {"intent": "open", "entity": "order", "id": oids[0]}

    # 2) "zeig die Touren dazu" (selected order -> order's transports)
    if sel_ent == "order" and any(ctx.cat(i, "ent") == "transport" for i in ctx.has("ent")) and \
            any(k in kset for k in ("dazu", "davon", "darin", "dafur")):
        tids = D.transports_of_order(sel)
        if tids:
            for i in range(len(ctx.atoms)):
                ctx.use(i)
            return {"intent": "view", "entity": "transport",
                    "filters": [{"field": "id", "op": "in", "value": tids}]}

    # 3) "zeig mal deren Aufträge" (selected customer -> orders/shipments/transports for that customer)
    if sel_ent == "customer" and any(k in kset for k in ("deren", "dessen", "seine", "ihre", "dazu")):
        ents = [ctx.cat(i, "ent") for i in ctx.has("ent")]
        if len(set(ents)) == 1 and ents[0] in ("order", "shipment", "transport"):
            ent = ents[0]
            fld = "shipment.customer" if ent == "transport" else "customer"
            for i in range(len(ctx.atoms)):
                ctx.use(i)
            return {"intent": "view", "entity": ent, "filters": [{"field": fld, "op": "eq", "value": sel}]}

    # 4) "den aus Bremen für die 10019" (previous vehicle list + place + transport -> assign_vehicle)
    if pplan and pplan.get("intent") == "view" and pplan.get("entity") == "vehicle":
        pls = [ctx.cat(i, "place") for i in ctx.has("place")]
        tids = ref_ids(ctx, "transport")
        if len(pls) == 1 and len(tids) == 1 and _exists("transport", tids[0][2]):
            vids = D.run("vehicle", pplan.get("filters") or [])
            matched = [v for v in vids if D.vehicle_city(v) == pls[0]]
            if len(matched) == 1:
                for i in range(len(ctx.atoms)):
                    ctx.use(i)
                return {"intent": "assign_vehicle", "transport": tids[0][2], "vehicle": matched[0]}

    # 5) "die mit Gefahrgut öffnen" (previous list + attribute filter + open -> open single matching record)
    if pplan and pplan.get("intent") == "view" and pplan.get("entity") in ("shipment", "transport", "vehicle", "driver", "order") \
            and ctx.has("vopen") and not ctx.has("ent") and not ref_ids(ctx):
        ent = pplan["entity"]
        snap = [a["used"] for a in ctx.atoms]
        try:
            for i in ctx.has("vopen"):
                ctx.use(i)
            f2, _, _ = build_query(ctx, ent, pplan.get("filters"))
            if f2 != (pplan.get("filters") or []):
                ids = D.run(ent, f2)
                if len(ids) == 1:
                    return finish(ctx, {"intent": "open", "entity": ent, "id": ids[0]}, {"mit", "die", "der", "das", "den"})
        except Fail:
            pass
        for a, u in zip(ctx.atoms, snap):
            a["used"] = u

    # 6) Elliptical week shift: "und nächste?" / "und letzte?" following a week-range query
    if pplan and pplan.get("intent") in ("view", "count") and len(keys) <= 3 and \
            any(k in ("nachste", "nachsten", "letzte", "letzten", "vorige", "kommende") for k in keys) and \
            not ctx.has("date") and not ctx.has("ent") and not ctx.has("place"):
        shift = 7 if any(k in ("nachste", "nachsten", "kommende") for k in keys) else -7
        new_fs = []
        changed = False
        for f in (pplan.get("filters") or []):
            f2 = dict(f)
            if f.get("op") == "between" and isinstance(f.get("value"), dict):
                try:
                    d1 = dt.date.fromisoformat(f["value"]["from"]) + dt.timedelta(days=shift)
                    d2 = dt.date.fromisoformat(f["value"]["to"]) + dt.timedelta(days=shift)
                    f2["value"] = {"from": d1.isoformat(), "to": d2.isoformat()}
                    changed = True
                except ValueError:
                    pass
            new_fs.append(f2)
        if changed:
            for i in range(len(ctx.atoms)):
                ctx.use(i)
            out = dict(pplan)
            out["filters"] = new_fs
            return out

    return None


def interpret(atoms, context, choice):
    ctx = Ctx(atoms, context, choice)
    content = [a for a in atoms if not ("filler" in a["cats"] and len(a["cats"]) == 1)]
    if not content:
        raise Fail("empty")

    # undo
    if ctx.has("undo"):
        for i in ctx.has("undo"):
            ctx.use(i)
        return finish(ctx, {"intent": "undo"}, UNDO_EXTRA)

    # multi-turn slot repair & relational hops (before generic handlers)
    for fn in (try_correction, try_relational):
        snap = [a["used"] for a in atoms]
        try:
            r = fn(ctx)
        except Fail:
            r = None
        if r:
            return r
        for a, u in zip(atoms, snap):
            a["used"] = u

    # open questions
    q = match_question(ctx)
    if q:
        return q

    # driver status changes: "<driver> ist ab morgen krank"
    sel = ctx.context.get("selected")
    if ctx.has("dss") and (any(is_person(ctx, i) for c in PERSON_CATS for i in ctx.has(c))
                           or any(ctx.cat(i, "id")[0] == "driver" for i in ctx.has("id"))
                           or (_ent_of_id(sel) == "driver" and any(a["key"] in ("er", "sie", "der", "die", "fahrer", "fahrerin") for a in atoms))) \
            and not any(ctx.cat(i, "ent") not in ("driver",) for i in ctx.has("ent")):
        snap = [a["used"] for a in atoms]
        r = try_driver_status(ctx)
        if r:
            return r
        for a, u in zip(atoms, snap):
            a["used"] = u

    # writes on a transport
    first_fail = None
    for fn in (try_cancel_delete, try_assign, try_task, try_action, try_update):
        snap = [a["used"] for a in atoms]
        try:
            r = fn(ctx)
        except Fail as e:
            r = None
            first_fail = first_fail or e
        if r:
            return r
        for a, u in zip(atoms, snap):
            a["used"] = u

    # navigation, create, open: a handler that gives up must hand back every word it marked as used
    for need, fn in (("nav", try_nav), ("vcreate", try_create), (None, try_open)):
        if need and not ctx.has(need):
            continue
        snap = [a["used"] for a in atoms]
        try:
            r = fn(ctx)
        except Fail:
            for a, u in zip(atoms, snap):
                a["used"] = u
            raise
        if r:
            return r
        for a, u in zip(atoms, snap):
            a["used"] = u

    # count / view
    try:
        return try_query(ctx)
    except Fail as e:
        raise Fail(f"{first_fail}; {e}" if first_fail else str(e))


def match_question(ctx):
    keys = [a["key"] for a in ctx.atoms]
    flat = []
    owner = []
    for i, a in enumerate(ctx.atoms):
        for w in a["key"].split(" "):
            flat.append(w)
            owner.append(i)
    hits = []
    for pat, t in QPATTERNS:
        n = len(pat)
        for s in range(len(flat) - n + 1):
            if tuple(flat[s:s + n]) == pat:
                hits.append((t, set(owner[s:s + n]), n))
                break
    if not hits:
        # "Fahrer für die 10034?" (question mark + driver word + transport id, no person named)
        tids = ref_ids(ctx, "transport")
        if tids and len(tids) == 1 and any(ctx.cat(i, "ent") == "driver" for i in ctx.has("ent")) and \
                not any(is_person(ctx, i) for c in PERSON_CATS for i in ctx.has(c)) and \
                any(a["key"] == "fur" for a in ctx.atoms) and not ctx.has("vunassign"):
            ti, _, tv = tids[0]
            if _exists("transport", tv):
                ctx.use(ti)
                for i in ctx.has("ent"):
                    if ctx.cat(i, "ent") == "driver":
                        ctx.use(i)
                return finish(ctx, {"intent": "question", "type": "suggest_driver", "slots": {"transport": tv}}, QEXTRA)
        return None
    prio = {"replacement": 0, "delay_reason": 1, "eta": 2, "workload": 3, "capacity": 4, "suggest_driver": 5}
    t = min((prio[h[0]], -h[2]) for h in hits)
    t = [h for h in hits if prio[h[0]] == t[0]][0][0]
    idx = set().union(*[h[1] for h in hits])
    for i in idx:
        ctx.use(i)
    slots = {}
    if t in ("replacement", "workload"):
        drv = None
        for i in ctx.has("id"):
            if ctx.cat(i, "id")[0] == "driver":
                ctx.use(i)
                drv = ctx.cat(i, "id")[1]
        if not drv:
            ps = take_persons(ctx, ("driver",))
            if len(ps) == 1:
                drv = ps[0][1][1]
            elif len(ps) > 1:
                raise Fail("several drivers")
        if not drv:
            sel = ctx.context.get("selected")
            if _ent_of_id(sel) == "driver":
                drv = sel
            else:
                drv = last_mentioned(ctx, "driver")
        if not drv:
            raise Fail("question without driver")
        slots["driver"] = drv
        ds = ctx.has("date")
        if len(ds) > 1:
            raise Fail("several dates")
        if ds:
            d = ctx.cat(ds[0], "date")
            ctx.use(ds[0])
            k, a, b = d["dval"]
            if d["mod"] == "ab" and t == "replacement":
                slots["date"] = _iso(a)
            elif k == "day" and d["mod"] in (None, "am", "fur", "zum"):
                slots["date"] = _iso(a)
            elif t == "workload":
                f = date_filter("x", d)
                if f["op"] == "between":
                    slots["date"] = f["value"]
                elif f["op"] == "eq":
                    slots["date"] = f["value"]
                else:
                    raise Fail("open date range")
            else:
                raise Fail("range in replacement")
        elif t == "replacement":
            slots["date"] = _iso(TODAY)
        else:
            slots["date"] = _iso(TODAY)
        for i in ctx.has("dss") + ctx.has("status"):
            ctx.use(i)
    elif t in ("suggest_driver",):
        tid = take_id(ctx, "transport")
        if not tid:
            raise Fail("suggest without transport")
        slots["transport"] = tid
    elif t in ("eta", "delay_reason"):
        ids = [x for x in ref_ids(ctx) if x[1] in ("transport", "shipment")]
        if len(ids) == 1:
            i, e, v = ids[0]
            if not _exists(e, v):
                raise Fail("id does not exist")
            ctx.use(i)
            j, pk = ctx.prev_key(i)
            if j is not None and ctx.atoms[j]["cats"].get("ent") == e:
                ctx.use(j)
            slots[e] = v
        elif not ids:
            sel = ctx.context.get("selected")
            e = _ent_of_id(sel)
            if e in ("transport", "shipment"):
                slots[e] = sel
            else:
                # Try last_mentioned transport/shipment (e.g. "warum ist die zu spät?" after single delayed tour)
                lm_t = last_mentioned(ctx, "transport")
                lm_s = None if lm_t else last_mentioned(ctx, "shipment")
                if lm_t:
                    slots["transport"] = lm_t
                elif lm_s:
                    slots["shipment"] = lm_s
                else:
                    raise Fail("eta without record")
        else:
            raise Fail("several records")
        for i in ctx.has("flag"):
            if ctx.cat(i, "flag") == "delayed":
                ctx.use(i)
        # "ist die 10053 schon in Saarbrücken?" -> consume place mentioned on the transport
        if t == "eta":
            for i in ctx.has("place"):
                ctx.use(i)
    elif t == "capacity":
        ds = ctx.has("date")
        if len(ds) != 1:
            raise Fail("capacity needs one date")
        d = ctx.cat(ds[0], "date")
        ctx.use(ds[0])
        f = date_filter("x", d)
        if f["op"] not in ("eq",):
            raise Fail("capacity range")
        slots["date"] = f["value"]
        for i in ctx.has("num") + ctx.has("numw"):
            ctx.use(i)
    plan = {"intent": "question", "type": t, "slots": slots}
    return finish(ctx, plan, QEXTRA | {"dauert", "rechtzeitig", "schon", "liste", "auf", "am", "besten", "jemand"})


def try_driver_status(ctx):
    dss = ctx.has("dss")
    drv = None
    for i in ctx.has("id"):
        if ctx.cat(i, "id")[0] == "driver":
            ctx.use(i)
            drv = ctx.cat(i, "id")[1]
    if not drv:
        ps = take_persons(ctx, ("driver",))
        if len(ps) > 1:
            return None
        if ps:
            drv = ps[0][1][1]
        else:
            sel = ctx.context.get("selected")
            if _ent_of_id(sel) != "driver":
                return None
            drv = sel
            for i, a in enumerate(ctx.atoms):
                if a["key"] in ("er", "sie", "der", "die") or a["cats"].get("ent") == "driver":
                    a["used"] = True
                    break
    st = set(ctx.cat(i, "dss") for i in dss)
    # "auf frei" on a driver is ambiguous between 'off' and 'available'
    if st == {"off"} and any(ctx.key(i) == "frei" and ctx.prev_key(i)[1] == "auf" for i in dss):
        ch = ctx.choice.get("frei_amb")
        if ch is None:
            raise Ambiguous("frei_amb", ["off", "available"])
        chosen_st = ["off", "available"][ch]
    elif len(st) != 1:
        raise Fail("several statuses")
    else:
        chosen_st = st.pop()
    for i in dss:
        ctx.use(i)
    plan = {"intent": "set_driver_status", "driver": drv, "status": chosen_st}
    ds = ctx.has("date")
    if len(ds) == 2 and ctx.cat(ds[0], "date")["mod"] in ("ab", "von", "vom", None) and ctx.cat(ds[1], "date")["mod"] == "bis":
        plan["from"] = _iso(ctx.cat(ds[0], "date")["dval"][1])
        plan["to"] = _iso(ctx.cat(ds[1], "date")["dval"][2])
        ctx.use(ds[0])
        ctx.use(ds[1])
        ds = []
        done_dates = True
    else:
        done_dates = False
    if len(ds) > 1:
        raise Fail("several dates")
    if done_dates:
        pass
    elif ds:
        d = ctx.cat(ds[0], "date")
        ctx.use(ds[0])
        k, a, b = d["dval"]
        if d["mod"] == "bis":
            plan["from"] = _iso(TODAY)
            plan["to"] = _iso(b)
        elif k == "range":
            plan["from"], plan["to"] = _iso(a), _iso(b)
        elif d["mod"] in ("ab", "seit"):
            plan["from"] = _iso(a)
        else:
            # Explicit single day without "ab"/"seit" ("heute krank", "morgen frei") -> from == to
            plan["from"] = _iso(a)
            plan["to"] = _iso(a)
    else:
        plan["from"] = _iso(TODAY)
    for i in ctx.has("status"):
        ctx.use(i)
    return finish(ctx, plan, {"ist", "sind", "wieder", "ab", "seit", "jetzt", "gemeldet", "hat", "sich", "melden",
                              "setz", "setze", "auf", "eintragen", "trag", "als", "status", "markieren", "markiere",
                              "nicht", "verfugbar", "bis", "einschliesslich", "inklusive", "fur", "die", "woche",
                              "ihn", "ihm", "ihr", "sie", "er", "den"})


def try_cancel_delete(ctx):
    cv = ctx.has("vcancel")
    dv = [i for i in ctx.has("vdelete") if ctx.key(i) in ("losch", "losche", "loschen", "delete", "entferne", "entfernen", "entfern")]
    if not cv and not dv:
        return None
    if ctx.has("task") or ctx.has("drvlast") or ctx.has("plate") or any(ctx.cat(i, "ent") in ("driver", "vehicle") for i in ctx.has("ent")):
        return None
    intent = "cancel" if cv else "delete"
    for i in cv + dv:
        ctx.use(i)
    for ent in ("transport", "shipment", "order"):
        ids = ref_ids(ctx, ent)
        if ids:
            break
    cands = [x for x in ref_ids(ctx) if x[1] in ("transport", "shipment", "order")]
    if len(cands) > 1:
        raise Fail("several ids")
    if cands:
        i, e, v = cands[0]
        if not _exists(e, v):
            raise Fail("id does not exist")
        ctx.use(i)
        j, pk = ctx.prev_key(i)
        if j is not None and ctx.atoms[j]["cats"].get("ent") == e:
            ctx.use(j)
    else:
        sel = ctx.context.get("selected")
        e = _ent_of_id(sel)
        ents = [ctx.cat(i, "ent") for i in ctx.has("ent")]
        others = [a for a in ctx.atoms if not a["used"] and not ("filler" in a["cats"]) and "ent" not in a["cats"]]
        if e and (not ents or ents == [e]) and not others:
            for i in ctx.has("ent"):
                ctx.use(i)
            v = sel
        elif len(set(ents)) == 1:
            e = ents[0]
            v = describe(ctx, e)
            if not v:
                raise Fail("cancel without record")
        elif "customer" in ents and len(set(ents) - {"customer"}) == 1 and any(a["key"] == "abgesagt" for a in ctx.atoms):
            # "kunde hat abgesagt, tour nach würzburg am mittwoch canceln"
            for i in ctx.has("ent"):
                if ctx.cat(i, "ent") == "customer":
                    ctx.use(i)
            e = (set(ents) - {"customer"}).pop()
            v = describe(ctx, e)
            if not v:
                raise Fail("cancel without record")
        else:
            raise Fail("cancel without record")
    return finish(ctx, {"intent": intent, "entity": e, "id": v},
                  {"sag", "ab", "die", "das", "den", "kunde", "hat", "abgesagt", "zuruckgezogen", "weil", "wegen",
                   "storniert", "wird", "nicht", "gebraucht", "mehr", "fallt", "aus", "komplett", "ganz", "lassen",
                   "kunden", "wunsch", "auf"})


def try_assign(ctx):
    has_driver_word = any(ctx.cat(i, "ent") == "driver" for i in ctx.has("ent"))
    has_vehicle_word = any(ctx.cat(i, "ent") == "vehicle" for i in ctx.has("ent"))
    persons = [i for i in ctx.has("drvlast") + ctx.has("drvfirst") + ctx.has("custtok") if is_person(ctx, i)]
    drv_ids = [i for i in ctx.has("id") if ctx.cat(i, "id")[0] == "driver"]
    veh = ctx.has("plate") + [i for i in ctx.has("id") if ctx.cat(i, "id")[0] == "vehicle"]
    unassign = [i for i in ctx.has("vunassign")]
    assign = ctx.has("vassign")
    if not (persons or drv_ids or veh or has_driver_word or has_vehicle_word):
        return None
    if ctx.has("task") or ctx.has("action") or ctx.has("count") or ctx.has("status") and not unassign:
        return None
    # unassign: "nimm den Fahrer von T-10012 runter", "Becker von 10012 abziehen", "LKW von T-10012 entfernen"
    if unassign and not veh and (has_driver_word or persons or drv_ids) and not has_vehicle_word:
        tid = take_id(ctx, "transport")
        if not tid:
            return None
        for i in unassign:
            ctx.use(i)
        for i in ctx.has("ent"):
            if ctx.cat(i, "ent") == "driver":
                ctx.use(i)
        for i in drv_ids:
            ctx.use(i)
        take_persons(ctx, ("driver",))
        return finish(ctx, {"intent": "unassign_driver", "transport": tid}, {"von", "der", "die", "den", "aus", "ab"})
    if not unassign and has_vehicle_word and not veh and any(ctx.key(i) in ("kein", "keinen", "ohne") for i in range(len(ctx.atoms))) \
            and any(ctx.key(i) == "mehr" for i in range(len(ctx.atoms))):
        unassign = [i for i in range(len(ctx.atoms)) if ctx.key(i) in ("kein", "keinen", "ohne", "mehr")]
    if not unassign and has_driver_word and not persons and not drv_ids and any(ctx.key(i) in ("kein", "keinen", "ohne") for i in range(len(ctx.atoms))) \
            and any(ctx.key(i) == "mehr" for i in range(len(ctx.atoms))):
        unassign = [i for i in range(len(ctx.atoms)) if ctx.key(i) in ("kein", "keinen", "ohne", "mehr")]
    if unassign and has_vehicle_word and not persons and not drv_ids:
        tid = take_id(ctx, "transport")
        if not tid:
            return None
        for i in unassign + veh:
            ctx.use(i)
        for i in ctx.has("ent"):
            if ctx.cat(i, "ent") == "vehicle":
                ctx.use(i)
        return finish(ctx, {"intent": "unassign_vehicle", "transport": tid}, {"von", "der", "die", "den", "aus", "ab"})
    if veh and not persons and not drv_ids:
        if len(veh) != 1:
            raise Fail("several vehicles")
        i = veh[0]
        vid = ctx.cat(i, "plate") if "plate" in ctx.atoms[i]["cats"] else ctx.cat(i, "id")[1]
        if not vid:
            raise Fail("unknown plate")
        ctx.use(i)
        for j in ctx.has("vtype"):
            ctx.use(j)
        tid = take_id(ctx, "transport")
        if not tid:
            return None
        for j in assign:
            ctx.use(j)
        for j in ctx.has("ent") + ctx.has("vtype"):
            if ctx.cat(j, "ent") == "vehicle" or "vtype" in ctx.atoms[j]["cats"]:
                ctx.use(j)
        return finish(ctx, {"intent": "assign_vehicle", "transport": tid, "vehicle": vid},
                      {"mit", "auf", "an", "fur", "als", "den", "dem", "nehmen", "nimm", "soll", "fahren", "fahrt",
                       "kriegt", "bekommt", "bekommen", "kommt", "statt", "nehme", "ins", "lkw", "nehmen", "nimm",
                       "einsetzen", "setz", "setze", "zuweisen", "die", "der", "das", "drauf", "rauf"})
    if persons or drv_ids:
        if not assign and not any(ctx.key(i) in ("an", "auf", "mit") for i in range(len(ctx.atoms))) and \
                not (has_driver_word and any(ctx.key(i) == "fur" for i in range(len(ctx.atoms)))) and \
                not any(ctx.key(i) in ("andere", "andern", "wechsel", "wechsle", "tausche", "tauschen") for i in range(len(ctx.atoms))):
            return None
        # the assignee: a person after "an"/"auf"/"gegen", before "fährt"/"übernimmt"/"soll"/"bekommt", else the last non-genitive person
        cand = [i for i in persons if not ctx.cat(i, "genitive")]
        assignee = None
        for i in cand:
            j, pk = ctx.prev_key(i)
            if pk in ("an", "auf", "mit", "fur", "gegen") or ctx.key(i + 1) in ("fahrt", "ubernimmt", "soll", "macht", "faehrt", "bekommt", "kriegt", "drauf"):
                assignee = i
        if assignee is None and cand:
            assignee = cand[-1]
        did = None
        if assignee is not None and not drv_ids:
            # protect the other persons: resolve the assignee now
            role, did = resolve_person(ctx, assignee, ("driver",))
            j, pk = ctx.prev_key(assignee)
            if pk in ("an", "auf", "mit", "fur", "gegen"):
                ctx.use(j)
        tid = take_id(ctx, "transport")
        # "becker drauf" right after a single-row transport list
        if not tid:
            prev = ctx.context.get("prev") or []
            if prev:
                p = prev[-1].get("plan") or {}
                if p.get("intent") == "view" and p.get("entity") == "transport":
                    ids = D.run("transport", p.get("filters") or [])
                    if len(ids) == 1:
                        tid = ids[0]
        if not tid:
            return None
        # "statt X" names the current driver: consume it
        for i in ctx.has("instead"):
            ctx.use(i)
            if i + 1 < len(ctx.atoms) and is_person(ctx, i + 1):
                ctx.use(i + 1)
        if drv_ids:
            if len(drv_ids) != 1:
                raise Fail("several drivers")
            ctx.use(drv_ids[0])
            did = ctx.cat(drv_ids[0], "id")[1]
        elif did is None:
            ps = take_persons(ctx, ("driver",))
            if len(ps) != 1:
                raise Fail("several drivers")
            did = ps[0][1][1]
        for i in assign:
            ctx.use(i)
        for i in ctx.has("ent"):
            if ctx.cat(i, "ent") == "driver":
                ctx.use(i)
        return finish(ctx, {"intent": "assign_driver", "transport": tid, "driver": did},
                      {"an", "auf", "mit", "fur", "als", "soll", "sollen", "fahren", "fahrt", "ubernehmen",
                       "ubernimmt", "kriegt", "bekommt", "bekommen", "machen", "macht", "nehmen", "nimm", "neuer",
                       "neue", "neu", "jetzt", "stattdessen", "der", "die", "den", "dem", "kann", "nehme", "zu", "ein",
                       "andern", "andere", "wechseln", "tauschen", "tausch", "gegen", "ersetzen", "bitte", "ab",
                       "drauf", "rauf"})
    return None


def stop_of(ctx, tid, want_type=None):
    """Resolve the stop the request means: ordinal, 'Stopp 2', a place, or pickup/delivery words."""
    t = L.TRANSPORTS[tid]
    stops = t["stops"]
    for i in ctx.has("ord"):
        o = ctx.cat(i, "ord")
        nk = ctx.key(i + 1)
        # Ordinal + pickup/delivery noun ("an der zweiten Entladestelle" -> 2nd delivery stop)
        if nk in PICKUP_WORDS or nk in DELIVERY_WORDS:
            typ = "pickup" if nk in PICKUP_WORDS else "delivery"
            typed_stops = [s["seq"] for s in stops if s["type"] == typ]
            idx_s = len(typed_stops) - 1 if o == -1 else o - 1
            if not (0 <= idx_s < len(typed_stops)):
                raise Fail("no such typed stop")
            ctx.use(i)
            ctx.use(i + 1)
            return typed_stops[idx_s]
        if nk in STOP_WORDS or any(ctx.key(i + d) in STOP_WORDS for d in (1, 2)):
            ctx.use(i)
            for d in (1, 2):
                if ctx.key(i + d) in STOP_WORDS:
                    ctx.use(i + d)
                    break
            seq = len(stops) if o == -1 else o
            if not 1 <= seq <= len(stops):
                raise Fail("no such stop")
            return seq
    for i, a in enumerate(ctx.atoms):
        if a["key"] in STOP_WORDS and not a["used"] and i + 1 < len(ctx.atoms) and "num" in ctx.atoms[i + 1]["cats"]:
            seq = int(ctx.atoms[i + 1]["cats"]["num"])
            if not 1 <= seq <= len(stops):
                raise Fail("no such stop")
            a["used"] = ctx.atoms[i + 1]["used"] = True
            return seq
    pl = [i for i in ctx.has("place") + ctx.has("ambplace") if not ctx.atoms[i]["used"]]
    if len(pl) == 1:
        pi = pl[0]
        if "ambplace" in ctx.atoms[pi]["cats"]:
            ps = ctx.cat(pi, "ambplace")
            seqs = [s["seq"] for s in stops if s["place"] in ps and (want_type is None or s["type"] == want_type)]
            if len(seqs) > 1:
                ch = ctx.choice.get(("stop_amb", pi))
                if ch is None:
                    raise Ambiguous(("stop_amb", pi), seqs)
                ctx.use(pi)
                return seqs[ch]
            if len(seqs) == 1:
                ctx.use(pi)
                return seqs[0]
            raise Fail("ambplace not on stop")
        p = ctx.cat(pi, "place")
        seqs = [s["seq"] for s in stops if s["place"] == p and (want_type is None or s["type"] == want_type)]
        if len(seqs) == 1:
            ctx.use(pi)
            j, pk = ctx.prev_key(pi)
            if pk in ("in", "bei", "nach", "von", "aus", "im"):
                ctx.use(j)
            for i, a in enumerate(ctx.atoms):
                if a["key"] in STOP_WORDS and not a["used"]:
                    a["used"] = True
            return seqs[0]
        raise Fail("place does not name one stop")
    for words, typ in ((PICKUP_WORDS, "pickup"), (DELIVERY_WORDS, "delivery")):
        hits = [i for i, a in enumerate(ctx.atoms) if a["key"] in words and not a["used"]]
        if hits:
            seqs = [s["seq"] for s in stops if s["type"] == typ]
            if len(seqs) == 1:
                for i in hits:
                    ctx.use(i)
                return seqs[0]
            raise Fail("several stops of that type")
    if want_type:
        seqs = [s["seq"] for s in stops if s["type"] == want_type]
        if len(seqs) == 1:
            return seqs[0]
    if len(stops) == 1:
        return 1
    return None


def try_task(ctx):
    ts = ctx.has("task")
    if not ts:
        return None
    tid = take_id(ctx, "transport")
    if not tid:
        return None
    tasks = set(ctx.cat(i, "task") for i in ts)
    if len(tasks) != 1:
        raise Fail("several tasks")
    for i in ts:
        ctx.use(i)
    removing = any(a["key"] in ("entfernen", "entferne", "loschen", "losche", "losch", "streichen", "streiche", "weg",
                                "raus", "rausnehmen", "weglassen", "nicht", "kein", "keine", "keinen") for a in ctx.atoms)
    seq = stop_of(ctx, tid)
    if seq is None:
        raise Fail("task without stop")
    task = tasks.pop()
    st = L.TRANSPORTS[tid]["stops"][seq - 1]
    if removing and task not in st["tasks"]:
        raise Fail("task not on stop")
    intent = "remove_task" if removing else "add_task"
    allowed = TASK_REMOVE_CUES | TASK_ADD_CUES if removing else TASK_ADD_CUES
    for i in ctx.has("neg"):
        if removing:
            ctx.use(i)
    return finish(ctx, {"intent": intent, "transport": tid, "stop": seq, "task": task}, allowed)


def try_action(ctx):
    acts = ctx.has("action")
    keys = [a["key"] for a in ctx.atoms]
    start_cue = any(k in ("begonnen", "angefangen", "startet", "beginnt", "gestartet") for k in keys)
    if not acts:
        if start_cue:
            if any(k in ("entladen", "entladung") for k in keys):
                inferred = "unloading_start"
            elif any(k in ("beladen", "beladung") for k in keys):
                inferred = "loading_start"
            else:
                return None
            for i, a in enumerate(ctx.atoms):
                if a["key"] in ("entladen", "entladung", "beladen", "beladung", "begonnen", "angefangen", "startet", "beginnt"):
                    ctx.use(i)
            action = inferred
        else:
            return None
    else:
        a = set(ctx.cat(i, "action") for i in acts)
        if len(a) != 1:
            raise Fail("several actions")
        for i in acts:
            ctx.use(i)
        action = a.pop()
        if start_cue:
            if action == "unloading_end":
                action = "unloading_start"
            elif action == "loading_end":
                action = "loading_start"
            for i, at in enumerate(ctx.atoms):
                if at["key"] in ("begonnen", "angefangen", "startet", "beginnt"):
                    ctx.use(i)
    ids = [x for x in ref_ids(ctx, "transport")]
    sel = ctx.context.get("selected")
    tid = None
    if ids or _ent_of_id(sel) == "transport":
        tid = take_id(ctx, "transport")
    else:
        # Data-grounded driver + place resolution: "Herrmann ist in Saarbrücken angekommen", "Abfahrt in Bonn für die Tour von Schäfer melden"
        persons = [i for c in ("drvlast", "drvfirst") for i in ctx.has(c) if is_person(ctx, i)]
        pls = [ctx.cat(i, "place") for i in ctx.has("place")]
        if persons:
            role, did = resolve_person(ctx, persons[0], ("driver",))
            cands = D.driver_transports_at_place(did, pls[0] if pls else None, active_only=True)
            if len(cands) == 1:
                tid = cands[0]
                for i in ctx.has("ent"):
                    if ctx.cat(i, "ent") == "transport":
                        ctx.use(i)
    if not tid:
        return None
    want = "pickup" if action.startswith("loading") else ("delivery" if action.startswith("unloading") else None)
    seq = stop_of(ctx, tid, want)
    if seq is None:
        raise Fail("action without stop")
    for i in ctx.has("status"):
        if ctx.cat(i, "status") in L.ACTION_F:
            ctx.use(i)
    return finish(ctx, {"intent": "record_action", "transport": tid, "stop": seq, "action": action},
                  {"ist", "sind", "hat", "haben", "gerade", "eben", "jetzt", "der", "die", "das", "fahrer", "dort",
                   "an", "am", "beim", "stopp", "erfassen", "erfasse", "melden", "melde", "buchen", "buche",
                   "eintragen", "trag", "ein", "fertig", "mit", "dem", "worden", "wurde", "lkw", "ware", "angekommen",
                   "vor", "ort", "status", "setzen", "setz", "auf", "abfahrt", "ankunft", "begonnen", "angefangen"})


UPD_ALLOWED = {"auf", "den", "die", "das", "der", "zum", "am", "nach", "bitte", "um", "ist", "sind", "jetzt", "als",
               "neu", "neue", "neuer", "neues", "wert", "gewicht", "paletten", "status", "datum", "termin", "von",
               "wiegt", "wiegen", "hat", "haben", "mit", "statt", "eigentlich", "nur", "noch", "setzen", "setze",
               "setz", "andern", "andere", "korrigieren", "korrigiere", "eintragen", "trag", "ein", "fur", "wieder",
               "liefertermin", "lieferdatum", "abholdatum", "ladetermin", "ladedatum", "verschoben", "werden",
               "wird", "muss", "soll", "markieren", "markiere", "auftragswert", "betrag", "legen", "leg", "lege",
               "fahren"}


def try_update(ctx):
    upd = ctx.has("vupdate")
    ds = ctx.has("date")
    sts = ctx.has("status")
    flags = [i for i in ctx.has("flag") if ctx.cat(i, "flag") == "delayed"]
    nums = ctx.has("num") + ctx.has("numunit")
    dss = ctx.has("dss")
    fnoun = ctx.has("fieldnoun")
    ids = [x for x in ref_ids(ctx) if x[1] in ("transport", "shipment", "order")]
    plates = ctx.has("plate") + [i for i in ctx.has("id") if ctx.cat(i, "id")[0] == "vehicle"]
    sel = ctx.context.get("selected")
    if not (upd or (fnoun and any(ctx.key(i) == "auf" for i in range(len(ctx.atoms))))
            or (ids and any(ctx.cat(i, "date")["mod"] in ("auf",) for i in ds))):
        return None
    # vehicle status: "H-HW 359 ist wieder fit", "V-305 in die Werkstatt"
    if plates and len(plates) == 1 and not ids:
        i = plates[0]
        vid = ctx.cat(i, "plate") if "plate" in ctx.atoms[i]["cats"] else ctx.cat(i, "id")[1]
        vals = set(L.STATUS_F["vehicle"].get(ctx.cat(j, "status")) for j in sts)
        if dss and all(ctx.cat(j, "dss") == "available" for j in dss):
            vals.add("available")
        vals.discard(None)
        if vid and len(vals) == 1:
            ctx.use(i)
            for j in sts + dss + upd:
                ctx.use(j)
            for j in ctx.has("ent"):
                if ctx.cat(j, "ent") == "vehicle":
                    ctx.use(j)
            return finish(ctx, {"intent": "update", "entity": "vehicle", "id": vid, "set": {"status": vals.pop()}},
                          UPD_ALLOWED | {"in", "fit", "kommt", "geht", "muss", "zur", "wartung", "werkstatt"})
        return None
    # Relative date shift: "verschieb die 10019 um zwei Tage nach hinten" / "einen Tag vorziehen"
    shift_days = None
    for i_s, a_s in enumerate(ctx.atoms):
        if a_s["used"]:
            continue
        if a_s["key"] in ("tag", "tage", "tagen") and i_s > 0:
            prev_a = ctx.atoms[i_s - 1]
            nv = prev_a["cats"].get("num", prev_a["cats"].get("numw"))
            if nv is not None and nv == int(nv) and 1 <= int(nv) <= 30:
                after_keys = [ctx.key(k_) for k_ in range(i_s + 1, min(len(ctx.atoms), i_s + 4))]
                all_keys_s = [a["key"] for a in ctx.atoms]
                if any(k_ in ("hinten", "spater", "spaeter") for k_ in after_keys):
                    shift_days = int(nv)
                elif any(k_ in ("vorne", "fruher", "frueher", "vor", "vorziehen", "zieh", "ziehe") for k_ in after_keys + all_keys_s):
                    shift_days = -int(nv)
                elif any(k_ in ("verschieb", "verschiebe", "verschieben", "schieb", "schiebe") for k_ in all_keys_s):
                    shift_days = int(nv)
                if shift_days is not None:
                    prev_a["used"] = a_s["used"] = True
                    if i_s - 2 >= 0 and ctx.atoms[i_s - 2]["key"] == "um":
                        ctx.atoms[i_s - 2]["used"] = True
                    for k_ in range(i_s + 1, min(len(ctx.atoms), i_s + 4)):
                        if ctx.key(k_) in ("nach", "hinten", "vorne", "spater", "fruher", "vor"):
                            ctx.atoms[k_]["used"] = True
                    break

    if not (ds or sts or flags or nums or shift_days is not None):
        return None
    st = {}
    # target date first (it may follow "auf"), so a description can use the other atoms
    target = None
    if ds:
        tds = [i for i in ds if ctx.cat(i, "date")["mod"] in ("auf", "zum", "nach") ]
        if not tds and len(ds) == 1:
            tds = ds
        if len(tds) != 1:
            raise Fail("which date is the target")
        target = tds[0]
        d = ctx.cat(target, "date")
        if d["dval"][0] != "day" or d["mod"] not in (None, "auf", "am", "zum", "fur", "nach"):
            raise Fail("not a single day")
        ctx.use(target)
    if ids:
        if len(ids) > 1:
            raise Fail("several ids")
        i, e, v = ids[0]
        if not _exists(e, v):
            raise Fail("id does not exist")
        ctx.use(i)
        j, pk = ctx.prev_key(i)
        if j is not None and ctx.atoms[j]["cats"].get("ent") == e:
            ctx.use(j)
    else:
        ents = set(ctx.cat(i, "ent") for i in ctx.has("ent"))
        if len(ents) == 1 and ents <= {"transport", "shipment", "order"}:
            e = ents.pop()
            if e == _ent_of_id(sel) and len([a for a in ctx.atoms if not a["used"] and "filler" not in a["cats"]]) <= 4:
                v = sel
                for i in ctx.has("ent"):
                    ctx.use(i)
            else:
                v = None
                if target is not None or sts or flags or nums:
                    # description: only if the status/flag words are not part of it
                    v = describe(ctx, e)
                if not v:
                    raise Fail("update without record")
        elif not ents and _ent_of_id(sel) in ("transport", "shipment", "order"):
            e, v = _ent_of_id(sel), sel
        else:
            raise Fail("update without record")
    if shift_days is not None and target is None:
        field = {"transport": "date", "shipment": "pickup_date", "order": "order_date"}[e]
        rec = {"transport": L.TRANSPORTS, "shipment": L.SHIPMENTS, "order": L.ORDERS}[e].get(v)
        if rec and rec.get(field):
            cur_d = dt.date.fromisoformat(rec[field])
            st[field] = _iso(cur_d + dt.timedelta(days=shift_days))
        else:
            raise Fail("cannot shift missing date")
    if target is not None:
        d = ctx.cat(target, "date")
        field = {"transport": "date", "shipment": "pickup_date", "order": "order_date"}[e]
        if e == "shipment" and any(a["key"] in DELIV_CUES or a["cats"].get("fieldnoun") == "delivery_date" for a in ctx.atoms):
            field = "delivery_date"
            for a in ctx.atoms:
                if a["key"] in DELIV_CUES or a["cats"].get("fieldnoun") == "delivery_date":
                    a["used"] = True
        st[field] = _iso(d["dval"][1])
    sts = [i for i in sts if not ctx.atoms[i]["used"]]
    if sts:
        vals = set(L.STATUS_F.get(e, {}).get(ctx.cat(i, "status")) for i in sts)
        if None in vals or len(vals) != 1:
            raise Fail("status not for entity")
        for i in sts:
            ctx.use(i)
        st["status"] = vals.pop()
        if st["status"] == "cancelled":
            raise Fail("cancel is its own intent")
    for i in flags:
        if not ctx.atoms[i]["used"]:
            if e != "transport":
                raise Fail("delayed on non-transport")
            ctx.use(i)
            neg = any(ctx.key(i - k) in ("nicht", "kein", "keine") for k in (1, 2))
            st["delayed"] = not neg
    for i in nums:
        if ctx.atoms[i]["used"]:
            continue
        a = ctx.atoms[i]
        if "numunit" in a["cats"]:
            v_, u = a["cats"]["numunit"]
            unit_key = {"t": "t", "to": "t", "tonnen": "t", "kg": "kg", "km": "km", "pal": "paletten",
                        "paletten": "paletten", "eur": "euro"}[u]
            ui = None
        else:
            v_ = a["cats"]["num"]
            ui = i + 1
            unit_key = ctx.key(ui)
            if unit_key not in L.NUM_FIELDS:
                # "Gewicht auf 18500" with a field noun
                fn = [ctx.cat(j, "fieldnoun") for j in fnoun]
                if len(fn) == 1 and fn[0] in ("weight_kg", "pallets", "value_eur"):
                    unit_key = {"weight_kg": "kg", "pallets": "paletten", "value_eur": "euro"}[fn[0]]
                    ui = None
                else:
                    raise Fail("number without unit")
        field, scale = L.NUM_FIELDS[unit_key]
        real = {"shipment": {"weight_kg": "weight_kg", "pallets": "pallets"}, "order": {"value_eur": "value_eur"},
                "transport": {"distance_km": "distance_km"}}.get(e, {}).get(field)
        if not real:
            raise Fail("number field not on entity")
        ctx.use(i)
        if ui is not None:
            ctx.use(ui)
        val = v_ * scale
        st[real] = int(val) if val == int(val) else val
    for i in fnoun:
        ctx.use(i)
    if not st:
        raise Fail("nothing to set")
    for i in upd:
        ctx.use(i)
    return finish(ctx, {"intent": "update", "entity": e, "id": v, "set": st}, UPD_ALLOWED)


def try_nav(ctx):
    ns = ctx.has("nav")
    if len(ns) > 1:
        # "geh bitte zurück zum dashboard" -> prefer concrete screen over 'back'
        non_back = [i for i in ns if ctx.cat(i, "nav") != "back"]
        if len(non_back) == 1:
            for i in ns:
                if i != non_back[0]:
                    ctx.use(i)
            ns = non_back
    if len(ns) != 1:
        return None
    if ref_ids(ctx) or ctx.has("status") or ctx.has("place") or ctx.has("date"):
        return None
    i = ns[0]
    ctx.use(i)
    t = ctx.cat(i, "nav")
    try:
        return finish(ctx, {"intent": "navigate", "target": t}, NAV_VERBS | {"zuruck", "back"})
    except Fail:
        return None


def try_create(ctx):
    ents = [i for i in ctx.has("ent")]
    if len(ents) != 1:
        return None
    i = ents[0]
    ent = ctx.cat(i, "ent")
    # "kunden" is also singular accusative in German ("Kunden Spedition Nord anlegen")
    if ctx.atoms[i]["key"] in L.PLURAL_HINT and ctx.atoms[i]["key"] != "kunden":
        return None
    ctx.use(i)
    for j in ctx.has("vcreate"):
        ctx.use(j)
    fields = {}
    for j in ctx.has("place") + ctx.has("ambplace"):
        if ctx.atoms[j]["used"]:
            continue
        jj, pk = ctx.prev_key(j)
        if pk in PREPS_DEST:
            f = "destination"
        elif pk in PREPS_ORIG:
            f = "origin"
        elif j + 2 < len(ctx.atoms) and ctx.key(j + 1) == "nach" and "place" in ctx.atoms[j + 2]["cats"]:
            f = "origin"  # "neue Tour Köln nach Leipzig"
            jj = j
        else:
            raise Fail("place without direction in create")
        if ent == "customer" and pk in ("aus", "in"):
            ctx.use(jj)
            fields["city"] = resolve_place(ctx, j)
            continue
        if ent not in ("transport", "shipment"):
            raise Fail("place on create")
        ctx.use(jj)
        fields[f] = resolve_place(ctx, j)
    # vehicle plate / id on transport create ("neue fahrt nach dortmund mit DO-DK 211")
    if ent == "transport":
        for j in ctx.has("plate"):
            vid = ctx.cat(j, "plate")
            if vid:
                ctx.use(j)
                fields["vehicle"] = vid
    # flags on shipment create ("neue adr-sendung für basf ab leipzig")
    if ent == "shipment":
        for j in ctx.has("flag"):
            fl = ctx.cat(j, "flag")
            if fl in ("adr", "reefer"):
                ctx.use(j)
                fields[fl] = True
    # numeric fields on create ("auftrag für würth über 4500 euro erfassen")
    for j in sorted(ctx.has("num") + ctx.has("numunit")):
        a = ctx.atoms[j]
        if a["used"]:
            continue
        if "numunit" in a["cats"]:
            v_, u = a["cats"]["numunit"]
            uk = {"t": "t", "to": "t", "tonnen": "t", "kg": "kg", "km": "km", "pal": "paletten",
                  "paletten": "paletten", "eur": "euro"}[u]
            ui = None
        else:
            v_ = a["cats"]["num"]
            ui = j + 1 if j + 1 < len(ctx.atoms) else None
            uk = ctx.key(ui) if ui is not None else None
            if uk not in L.NUM_FIELDS:
                continue
        fld, scale = L.NUM_FIELDS[uk]
        real = {"order": {"value_eur": "value_eur"}, "shipment": {"weight_kg": "weight_kg", "pallets": "pallets"},
                "transport": {"distance_km": "distance_km"}}.get(ent, {}).get(fld)
        if real:
            ctx.use(j)
            if ui is not None:
                ctx.use(ui)
            jj, pk = ctx.prev_key(j)
            if pk in ("uber", "mit", "fur", "von"):
                ctx.use(jj)
            val = v_ * scale
            fields[real] = int(val) if val == int(val) else val
    # free-text customer name on create customer ("kunden spedition nord aus kiel anlegen")
    if ent == "customer" and "name" not in fields:
        name_toks = []
        for j in range(i + 1, len(ctx.atoms)):
            a = ctx.atoms[j]
            if a["used"] or a["key"] in ("aus", "in", "anlegen", "erstellen", "erfassen", "neu", "bitte"):
                break
            if "place" in a["cats"] or "vcreate" in a["cats"]:
                break
            name_toks.append(a["raw"])
            ctx.use(j)
        if name_toks:
            fields["name"] = " ".join(w[:1].upper() + w[1:] if w.islower() else w for w in name_toks)
    ps = take_persons(ctx, ("customer",) if ent in ("order", "shipment") else ("driver", "customer"))
    for (j, (role, pid)) in ps:
        if role == "customer":
            if ent == "transport":
                raise Fail("customer on transport create")
            fields["customer"] = pid
        else:
            fields["driver"] = pid
        jj, pk = ctx.prev_key(j)
        if pk in ("fur", "von", "mit", "an"):
            ctx.use(jj)
    for j in ctx.has("date"):
        d = ctx.cat(j, "date")
        if d["dval"][0] != "day":
            raise Fail("range in create")
        ctx.use(j)
        f = {"transport": "date", "shipment": "pickup_date", "order": "order_date"}.get(ent)
        if not f:
            raise Fail("date on create")
        fields[f] = _iso(d["dval"][1])
    return finish(ctx, {"intent": "create", "entity": ent, "fields": fields},
                  {"fur", "mit", "an", "einen", "eine", "ein", "neuen", "neue", "neuer", "neues", "formular",
                   "maske", "anlegen", "erstellen", "bitte", "kunden", "kunde", "neu", "mach", "auf", "uber"})


def try_open(ctx):
    ids = [x for x in ref_ids(ctx)]
    opener = ctx.has("vopen")
    viewer = ctx.has("vview")
    # "zeig mir Neumann" / "zeig mir den Fahrer Neumann" (singular person + view verb, no other filters/plural entity)
    if not ids and (opener or viewer) and not ctx.has("plate") and not ctx.has("date") and not ctx.has("status") and not ctx.has("place"):
        ents = set(ctx.cat(i, "ent") for i in ctx.has("ent"))
        has_plural = any(ctx.atoms[i]["key"] in L.PLURAL_HINT for i in ctx.has("ent"))
        persons = [i for c in PERSON_CATS for i in ctx.has(c) if is_person(ctx, i)]
        if persons and len(set(persons)) == 1 and ents <= {"driver", "customer"} and not has_plural:
            snap = [a["used"] for a in ctx.atoms]
            try:
                want = tuple(ents) if ents else ("driver", "customer")
                role, pid = resolve_person(ctx, persons[0], want)
                for i in ctx.has("ent"):
                    ctx.use(i)
                for i in opener + viewer:
                    ctx.use(i)
                return finish(ctx, {"intent": "open", "entity": role, "id": pid},
                              {"details", "detail", "zu", "von", "info", "infos", "akte", "datensatz", "mal", "auf",
                               "detailansicht", "profil", "stammdaten"})
            except Fail:
                for a, u in zip(ctx.atoms, snap):
                    a["used"] = u
    if not ids and opener and not ctx.has("plate"):
        ents = set(ctx.cat(i, "ent") for i in ctx.has("ent"))
        persons = [i for c in PERSON_CATS for i in ctx.has(c) if is_person(ctx, i)]
        snap = [a["used"] for a in ctx.atoms]
        try:
            # "öffne den tankwagen" (vehicle type without explicit 'fahrzeug' noun)
            if not ents and ctx.has("vtype"):
                for i in opener:
                    ctx.use(i)
                f2, _, _ = build_query(ctx, "vehicle")
                if f2:
                    vids = D.run("vehicle", f2)
                    if len(vids) == 1:
                        return finish(ctx, {"intent": "open", "entity": "vehicle", "id": vids[0]},
                                      {"details", "detail", "zu", "von", "mal", "auf", "detailansicht"})
            # "was fährt kaya morgen, öffnen" (driver + date -> single transport)
            if not ents and persons and ctx.has("date"):
                for i in opener:
                    ctx.use(i)
                f2, _, _ = build_query(ctx, "transport")
                if f2:
                    tids = D.run("transport", f2)
                    if len(tids) == 1:
                        return finish(ctx, {"intent": "open", "entity": "transport", "id": tids[0]},
                                      {"was", "fahrt", "fahren", "details", "detail", "zu", "von", "mal", "auf"})
            if len(ents) == 1:
                e = ents.pop()
                if e in ("transport", "shipment", "order", "vehicle", "driver"):
                    for i in opener:
                        ctx.use(i)
                    v = describe(ctx, e)
                    if v:
                        return finish(ctx, {"intent": "open", "entity": e, "id": v},
                                      {"details", "detail", "zu", "von", "mal", "auf", "detailansicht"})
        except Fail:
            pass
        for a, u in zip(ctx.atoms, snap):
            a["used"] = u
    if len(ids) != 1:
        plates = ctx.has("plate")
        if len(plates) == 1 and not ids:
            vid = ctx.cat(plates[0], "plate")
            if not vid:
                raise Fail("unknown plate")
            ctx.use(plates[0])
            for i in ctx.has("vopen") + ctx.has("vview"):
                ctx.use(i)
            for i in ctx.has("ent"):
                if ctx.cat(i, "ent") == "vehicle":
                    ctx.use(i)
            try:
                return finish(ctx, {"intent": "open", "entity": "vehicle", "id": vid},
                              {"details", "detail", "zu", "von", "info", "infos", "akte", "datensatz"})
            except Fail:
                return None
        return None
    i, e, v = ids[0]
    if not _exists(e, v):
        raise Fail("id does not exist")
    snap = [a["used"] for a in ctx.atoms]
    ctx.use(i)
    j, pk = ctx.prev_key(i, skip=("nr", "nummer", "no", "nr.", "#"))
    if j is not None and ctx.atoms[j]["cats"].get("ent") == e:
        ctx.use(j)
    for k in ctx.has("vopen") + ctx.has("vview"):
        ctx.use(k)
    try:
        return finish(ctx, {"intent": "open", "entity": e, "id": v},
                      {"details", "detail", "zu", "von", "info", "infos", "akte", "datensatz", "mal", "auf",
                       "detailansicht", "modal", "fenster", "ansicht", "uber", "alles", "maske", "formular"})
    except Fail:
        for a, u in zip(ctx.atoms, snap):
            a["used"] = u
        return None


def try_query(ctx):
    counting = bool(ctx.has("count"))
    for i in ctx.has("count"):
        ctx.use(i)
    ents = entity_of_main(ctx)
    kinds = set(ctx.cat(i, "ent") for i in ents)
    prev = (ctx.context.get("prev") or [])
    pplan = prev[-1].get("plan") if prev else None
    base = None
    if len(kinds) > 1:
        raise Fail("several entities")
    if kinds:
        ent = kinds.pop()
        for i in ents:
            ctx.use(i)
        sel_ent = _ent_of_id(ctx.context.get("selected"))
        if any(a["key"] in ("dazu", "davon", "darauf", "darin", "dafur", "dabei") for a in ctx.atoms) and (
                (sel_ent and sel_ent != ent) or (pplan and pplan.get("entity") not in (None, ent))):
            raise Fail("relation to another record")  # "zeig die Touren dazu" (to the open order)
        # a follow-up that names the same entity again keeps the earlier filters only when it says so
        if pplan and pplan.get("intent") in ("view", "count") and pplan.get("entity") == ent and any(
                a["key"] in ("davon", "nur", "auch", "noch", "dazu", "jetzt", "stattdessen") for a in ctx.atoms):
            base = pplan
    else:
        vt = ctx.has("vtype")
        drv_st = [i for i in ctx.has("status") if ctx.cat(i, "status") in L.STATUS_F["driver"]]
        follow = any(a["key"] in ("davon", "darunter", "denen", "dieser", "diesen") for a in ctx.atoms)
        if vt and not pplan:
            ent = "vehicle"
        elif any(a["key"] in ("fuhrerschein", "code95") for a in ctx.atoms) and any(a["key"] in ("wessen", "ablauft", "lauft") for a in ctx.atoms):
            ent = "driver"
        elif any(a["key"] in ("wird", "werden") for a in ctx.atoms) and any(a["key"] in ("zugestellt", "geliefert", "ausgeliefert") for a in ctx.atoms):
            ent = "shipment"
        elif any(a["cats"].get("flag") == "delayed" for a in ctx.atoms) and not pplan:
            ent = "transport"
        elif follow and pplan and pplan.get("intent") in ("view", "count"):
            ent = pplan["entity"]
            base = pplan
            for i in ctx.has("who"):
                ctx.use(i)
        elif ctx.has("who") and drv_st and not ctx.has("place") and not ctx.has("date") or \
                (ctx.has("who") and drv_st and ctx.has("date") and all(ctx.cat(i, "date")["dval"] == ("day", TODAY, TODAY) for i in ctx.has("date"))):
            ent = "driver"
            for i in ctx.has("who"):
                ctx.use(i)
        elif pplan and pplan.get("intent") in ("view", "count"):
            ent = pplan["entity"]
            base = pplan
        else:
            scr = ctx.context.get("screen") or ""
            ent = {"transport_list": "transport", "shipment_list": "shipment", "order_list": "order",
                   "driver_list": "driver", "vehicle_list": "vehicle", "customer_list": "customer",
                   "planning_board": "transport"}.get(scr)
            if not ent:
                raise Fail("no entity")
    has_view = bool(ctx.has("vview"))
    for i in ctx.has("vview"):
        ctx.use(i)
    intent = "count" if counting else ("count" if base and base.get("intent") == "count" and not ctx.has("vview") and False else "view")
    if base and base.get("intent") == "count" and not counting and not has_view:
        intent = "count"
    plan = query_plan(ctx, intent, ent, base)
    if intent == "count":
        plan.pop("sort", None)
        plan.pop("limit", None)
    if base and plan["filters"] == base.get("filters") and plan.get("sort") == base.get("sort") and intent == base.get("intent"):
        raise Fail("follow-up changed nothing")
    return finish(ctx, plan, {"aber", "liegen", "liegt", "darunter", "denen", "von", "davon", "nur", "auch", "noch", "dazu", "stattdessen", "und", "was", "ist", "mit",
                              "gibt", "es", "an", "da", "sind", "die", "welche", "haben", "wir", "fahren", "gehen",
                              "geht", "kommen", "laufen", "raus", "alle", "liste", "zeigen", "suchen",
                              "zahlen", "bitte", "sortiert", "nach", "insgesamt", "gesamt", "total", "kurze", "kleine"})


# ---------------------------------------------------------------------------------------------------------------

def recognize(utterance, context=None):
    """Return {"status": "exec"|"clarify"|"unknown", "plan"?, "options"?, "reason"?}."""
    base = build_atoms(utterance)
    # Positive OOS check: immediately defer out-of-scope requests (never execute or guess)
    is_oos, oos_cat = S.detect_oos(utterance, base)
    if is_oos:
        return {"status": "unknown", "reason": oos_cat, "oos": True}
    variants = [base]
    for k, a in enumerate(base):
        d = a["cats"].get("date")
        if d and d.get("alt"):
            new = []
            for v in variants:
                v2 = list(v)
                v2[k] = dict(a, cats=dict(a["cats"], date=dict(d, dval=d["alt"], alt=None)))
                new.append(v2)
            variants += new
    choice = {}
    plans = []
    reasons = []
    for atoms0 in variants[:4]:
        _explore(atoms0, context, plans, reasons, _flags := {})
    amb_found = any(p is None for p in plans)
    confirm = "confirm" in reasons
    plans = [p for p in plans if p is not None]
    reasons = [r for r in reasons if r != "confirm"]
    if len(variants) > 1 and not plans:
        return {"status": "unknown", "reason": "; ".join(sorted(set(reasons)))[:200]}
    res = _decide(plans, reasons, amb_found or len(variants) > 1, confirm)
    # Deterministic post-parse safety gate before local auto-execution
    if res["status"] == "exec":
        ok, why = S.verify_local_plan(utterance, base, context, res["plan"])
        if not ok:
            return {"status": "unknown", "reason": f"safety_gate:{why}"}
    return res


def _explore(atoms0, context, plans, reasons, _f):
    # explore readings of ambiguous references (at most 2 ambiguous atoms, 8 combinations)
    stack = [dict()]
    seen = 0
    amb_found = False
    confirm = False
    while stack and seen < 24:
        ch = stack.pop()
        seen += 1
        atoms = [dict(a, used=False) for a in atoms0]
        try:
            p = interpret(atoms, context, ch)
            plans.append(p)
        except Ambiguous as e:
            plans.append(None)
            if e.confirm:
                reasons.append("confirm")
            for r in range(len(e.readings)):
                c2 = dict(ch)
                c2[e.i] = r
                stack.append(c2)
        except Fail as e:
            reasons.append(str(e))


def _decide(plans, reasons, amb_found, confirm):
    uniq = []
    for p in plans:
        if p not in uniq:
            uniq.append(p)
    if uniq and confirm:
        return {"status": "clarify", "options": uniq, "confirm": True}
    if len(uniq) == 1 and not (amb_found and reasons):
        return {"status": "exec", "plan": uniq[0]}
    if len(uniq) > 1:
        return {"status": "clarify", "options": uniq}
    if len(uniq) == 1:
        # one reading works, the others failed: still a unique interpretation
        return {"status": "exec", "plan": uniq[0]}
    return {"status": "unknown", "reason": "; ".join(sorted(set(reasons)))[:200]}
