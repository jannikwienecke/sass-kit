"""Normalisation, tokenisation, fuzzy matching and German phonetics (no dependencies)."""
import re
import unicodedata

_FOLD = [("ß", "ss"), ("ä", "a"), ("ö", "o"), ("ü", "u"), ("ae", "a"), ("oe", "o"), ("ue", "u"),
         ("é", "e"), ("è", "e"), ("ı", "i"), ("ć", "c"), ("č", "c"), ("ś", "s"), ("ł", "l")]


def fold(s: str) -> str:
    """Matching key: lowercase, umlauts and their ASCII spellings collapsed, other accents removed."""
    s = s.lower()
    for a, b in _FOLD:
        s = s.replace(a, b)
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


# Special tokens recognised on the raw text before word tokenisation.
SPECIAL = [
    ("order_id", re.compile(r"\bA-?2026-?(\d{5})\b", re.I)),
    ("shipment_id", re.compile(r"\bS-?(5\d{5})\b", re.I)),
    ("transport_id", re.compile(r"\bT-?(1\d{4})\b", re.I)),
    ("driver_id", re.compile(r"\bD-?(1\d{2})\b")),
    ("vehicle_id", re.compile(r"\bV-?(3\d{2})\b")),
    ("customer_id", re.compile(r"\bK-?(2\d{3})\b")),
    ("plate", re.compile(r"\b([A-ZÄÖÜa-zäöü]{1,3})[- ]([A-Za-z]{1,2}) ?(\d{2,4})\b")),
    ("date_abs", re.compile(r"\b(\d{1,2})\.(\d{1,2})\.?(\d{2,4})?(?!\d)")),
    ("date_day", re.compile(r"\b(?:am|zum|bis|ab|vom|seit)\s+(\d{1,2})\.(?!\d)", re.I)),
    ("phone", re.compile(r"(\+?\d[\d /-]{7,}\d)")),
    ("number", re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)?)(?![\w.])")),
]

TOKEN_RE = re.compile(r"[a-zäöüßéèáàıćčśłA-ZÄÖÜ0-9]+(?:[-'][a-zäöüßA-ZÄÖÜ0-9]+)*|[?!]")


def tokenize(text: str):
    """Return a list of tokens: dicts with raw text, folded key and character span. Special tokens are kept whole."""
    spans = []
    taken = [False] * len(text)
    for kind, rx in SPECIAL:
        for m in rx.finditer(text):
            a, b = m.span()
            if kind == "date_day":
                a = m.start(1)  # keep the preposition as its own word
            if any(taken[a:b]):
                continue
            if kind == "plate" and not _plausible_plate(m):
                continue
            for i in range(a, b):
                taken[i] = True
            spans.append((a, b, kind, m))
    for m in TOKEN_RE.finditer(text):
        a, b = m.span()
        if any(taken[a:b]):
            continue
        spans.append((a, b, "word", m))
    spans.sort(key=lambda x: x[0])
    toks = []
    for a, b, kind, m in spans:
        raw = text[a:b]
        toks.append({"raw": raw, "key": fold(raw), "kind": kind, "m": m, "span": (a, b)})
    return toks


_PLATE_PREFIX = {"hh", "hb", "h", "do", "l"}


def _plausible_plate(m) -> bool:
    return fold(m.group(1)) in _PLATE_PREFIX and m.group(2).isalpha()


def damerau(a: str, b: str, maxd: int = 2) -> int:
    """Optimal-string-alignment distance with early exit above maxd."""
    if abs(len(a) - len(b)) > maxd:
        return maxd + 1
    prev2 = None
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        best = cur[0]
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if prev2 is not None and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
            best = min(best, cur[j])
        if best > maxd:
            return maxd + 1
        prev2, prev = prev, cur
    return prev[-1]


def max_edits(word: str) -> int:
    n = len(word)
    if n >= 9:
        return 2
    if n >= 5:
        return 1
    return 0


def koelner(word: str) -> str:
    """Kölner Phonetik code of a word (German phonetic key)."""
    w = fold(word)
    w = re.sub(r"[^a-z]", "", w)
    if not w:
        return ""
    out = []
    for i, c in enumerate(w):
        p = w[i - 1] if i > 0 else ""
        n = w[i + 1] if i + 1 < len(w) else ""
        if c in "aeijouy":
            code = "0"
        elif c == "h":
            code = ""
        elif c == "b":
            code = "1"
        elif c == "p":
            code = "3" if n == "h" else "1"
        elif c in "dt":
            code = "8" if n in "csz" else "2"
        elif c in "fvw":
            code = "3"
        elif c in "gkq":
            code = "4"
        elif c == "c":
            if i == 0:
                code = "4" if n in "ahkloqrux" else "8"
            else:
                code = "8" if (p in "sz" or n not in "ahkoqux") else "4"
        elif c == "x":
            code = "8" if p in "ckq" else "48"
        elif c == "l":
            code = "5"
        elif c in "mn":
            code = "6"
        elif c == "r":
            code = "7"
        elif c in "sz":
            code = "8"
        else:
            code = ""
        out.append(code)
    s = "".join(out)
    dedup = []
    for ch in s:
        if not dedup or dedup[-1] != ch:
            dedup.append(ch)
    s = "".join(dedup)
    return s[0] + s[1:].replace("0", "") if s else s
