"""Kannada Nudi / Baraha (ANSI) glyph text to Unicode.

The glyph table is ``data/nudi.tsv`` from the openkannada/kannadi project (MIT OR Apache-2.0, see
DATA_LICENSES.md). The decoding code below is written for unglyph; it follows the table format
documented in the kannadi sources (glyph sequences, a kind, a Kannada value) and rebuilds
each syllable in Unicode order: reph, base consonant, subscript consonants, vowel sign, virama,
anusvara or visarga.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from pathlib import Path

VIRAMA = "್"
NUKTA = "಼"
ASPIRATED = {"ಪ": "ಫ", "ಬ": "ಭ", "ಡ": "ಢ", "ದ": "ಧ"}
KANNADA_DIGITS = {str(i): chr(0x0CE6 + i) for i in range(10)}


def _is_consonant(ch: str) -> bool:
    return "ಕ" <= ch <= "ಹ" or ch in "ೞೱೲ"


def _is_vowel_sign(ch: str) -> bool:
    return unicodedata.category(ch) in ("Mc", "Mn") and ch not in (VIRAMA, NUKTA, "ಂ", "ಃ")


def _glyph_char(code: int) -> str:
    """The character a text layer shows for glyph code ``code`` (Windows-1252)."""
    try:
        return bytes([code]).decode("cp1252")
    except UnicodeDecodeError:
        return chr(code)


@dataclass(frozen=True)
class _Entry:
    kind: str
    value: str


def _load() -> tuple[dict[str, _Entry], int]:
    table: dict[str, _Entry] = {}
    longest = 1
    path = Path(__file__).parent / "data" / "nudi.tsv"
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        cols = line.split("\t")
        key = "".join(_glyph_char(int(h, 16)) for h in cols[0].split())
        kind = cols[1]
        value = cols[2] if len(cols) > 2 else ""
        # Column 4 holds encoder preferences (on/with/after-ottu/read); decoding ignores it.
        # An earlier row is never replaced by a later row with the same key.
        table.setdefault(key, _Entry(kind, value))
        longest = max(longest, len(key))
    return table, longest


_TABLE, _LONGEST = _load()


@dataclass
class Result:
    text: str
    unknown: int  # glyphs with no meaning in the table (kept as they were)
    malformed: int  # syllables that are not valid Kannada (a consonant shape with no sign, 2 signs)


class _Syllable:
    __slots__ = (
        "letter",
        "needs_sign",
        "signed",
        "signs",
        "virama",
        "ottus",
        "arka",
        "nukta",
        "mods",
    )

    def __init__(self, letter: str, needs_sign: bool):
        self.letter = letter
        self.needs_sign = needs_sign
        self.signed = False
        self.signs = ""
        self.virama = False
        self.ottus: list[str] = []
        self.arka = False
        self.nukta = False
        self.mods = ""

    def aspirate(self) -> bool:
        head = self.letter[:1]
        if head in ASPIRATED:
            self.letter = ASPIRATED[head] + self.letter[1:]
            return True
        return False

    def add(self, entry: _Entry) -> bool:
        k, v = entry.kind, entry.value
        if k == "sign":
            self.signed = True
            if v == VIRAMA:
                if self.virama:
                    return False
                self.virama = True
            else:
                self.signs += v
            return True
        if k == "ottu":
            self.ottus.extend(c for c in v if _is_consonant(c))
            tail = "".join(c for c in v if _is_vowel_sign(c))
            if tail:
                self.signed = True
                self.signs += tail
            return True
        if k == "arka":
            if self.arka:
                return False
            self.arka = True
            return True
        if k == "mod":
            self.mods += v
            return True
        if k == "nukta":
            if self.nukta:
                return False
            self.nukta = True
            return True
        return False

    def render(self) -> tuple[str, bool]:
        letter = self.letter
        head = letter[:1]
        # The cluster is the head consonant and any conjunct already in the letter (ಶ್ರೀ);
        # subscripts typed after it join the cluster, except a final ್ರ, which Unicode keeps last.
        end = 1
        while end + 1 < len(letter) and letter[end] == VIRAMA and _is_consonant(letter[end + 1]):
            end += 2
        if end > 2 and letter[end - 2 : end] == VIRAMA + "ರ":
            end -= 2
        out = ""
        if self.arka:
            out += "ರ" + VIRAMA
        cluster = letter[:end]
        if self.nukta:
            cluster = cluster[:1] + NUKTA + cluster[1:]
        out += cluster
        if cluster == "ರ" and self.ottus and not self.arka:
            out += "‍"  # ರ drawn in full with a subscript: ರ + ZWJ + virama
        for o in self.ottus:
            out += VIRAMA + o
        out += letter[end:] + self.signs
        if self.virama:
            out += VIRAMA
        out += self.mods
        out = unicodedata.normalize("NFC", out)
        n_signs = sum(1 for c in out if _is_vowel_sign(c))
        on_vowel = bool(head) and "ಅ" <= head <= "ಔ"
        ok = not (self.needs_sign and not self.signed)
        ok = ok and n_signs <= 1 and not (self.virama and n_signs)
        ok = ok and not (on_vowel and (self.arka or self.signed or self.ottus))
        return out, ok


def to_unicode(text: str, kannada_digits: bool = False) -> Result:
    out: list[str] = []
    unknown = malformed = 0
    syl: _Syllable | None = None

    def flush() -> None:
        nonlocal syl, malformed
        if syl is not None:
            s, ok = syl.render()
            out.append(s)
            malformed += 0 if ok else 1
            syl = None

    i, n = 0, len(text)
    while i < n:
        entry: _Entry | None = None
        length = 0
        for ln in range(min(_LONGEST, n - i), 0, -1):
            hit = _TABLE.get(text[i : i + ln])
            if hit is not None:
                entry, length = hit, ln
                break
        if entry is None:
            flush()
            ch = text[i]
            if kannada_digits and ch in KANNADA_DIGITS:
                ch = KANNADA_DIGITS[ch]
            elif not (ch.isspace() or ch.isdigit() or ord(ch) < 0x80 or "ಀ" <= ch <= "೿"):
                unknown += 1
            out.append(ch)
            i += 1
            continue
        i += length
        k = entry.kind
        if k in ("letter", "base"):
            flush()
            syl = _Syllable(entry.value, k == "base")
        elif k == "ignore":
            continue
        elif k == "literal":
            flush()
            out.append(entry.value)
        elif k == "aspirate":
            if syl is None or not syl.aspirate():
                unknown += 1  # a stray stroke draws a tick; it has no text value
        elif syl is not None:
            if not syl.add(entry):
                unknown += 1
        else:
            # A sign or mark with no letter before it: keep its text, count it as malformed.
            if k == "sign":
                out.append(entry.value)
            elif k in ("mod", "ottu"):
                out.append(entry.value if k == "mod" else VIRAMA + entry.value)
            else:
                unknown += 1
                continue
            malformed += 1
    flush()
    return Result("".join(out), unknown, malformed)
