"""Tamil Bamini glyph text to Unicode.

Bamini follows the Tamil typewriter keyboard and types the vowel signs e, ee, ai (and the parts of
o, oo, au) before the consonant. ``data/bamini.tsv`` lists each consonant+vowel syllable as the
glyph string Bamini types it (``kp`` is மி, ``nds`` is னௌ), from
ag-sanjjeev/app-tamil-fonts-unicode-converter (MIT, see DATA_LICENSES.md). Decoding is greedy
longest-match on those strings, so the prefix vowels are handled by the table itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


def _load() -> tuple[dict[str, str], int]:
    table: dict[str, str] = {}
    path = Path(__file__).parent / "data" / "bamini.tsv"
    for line in path.read_text(encoding="utf-8").splitlines():
        if "\t" not in line:
            continue  # comment or blank
        glyphs, uni = line.split("\t")
        table[glyphs] = uni
    return table, max(len(k) for k in table)


_TABLE, _LONGEST = _load()


@dataclass
class Result:
    text: str
    unknown: int
    malformed: int


def to_unicode(text: str) -> Result:
    out: list[str] = []
    unknown = 0
    i, n = 0, len(text)
    while i < n:
        for ln in range(min(_LONGEST, n - i), 0, -1):
            hit = _TABLE.get(text[i : i + ln])
            if hit is not None:
                out.append(hit)
                i += ln
                break
        else:
            ch = text[i]
            # Other characters (spaces, digits, brackets, unmapped Latin letters) pass through.
            if ord(ch) > 0x7F and not ("஀" <= ch <= "௿"):
                unknown += 1
            out.append(ch)
            i += 1
    return Result("".join(out), unknown, 0)
