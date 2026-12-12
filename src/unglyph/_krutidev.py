"""Hindi Kruti Dev 010 glyph text to Unicode.

The glyph-to-Unicode table is ``data/krutidev010.tsv``, extracted from SIL International's
KrutiDev010.map (MIT, see DATA_LICENSES.md). The map is a TECkit program: it runs 6 passes, 5 of
which reorder glyphs (nasals, the short-i matra that is typed before its consonant, reph that is
typed after its syllable) and a last one that maps codes. This module re-implements those passes
in Python from the rules in the map; it does not run TECkit.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

VERTBAR, IKAR, REPH, NUKTA, HALANT = 107, 102, 90, 43, 126

# Code lists below are transcribed from the Define / class lines of KrutiDev010.map.
HC_ONLY = [34, 39, 46, 47, 63, 70, 91, 184]
HC_ONLY_SPECIAL = [159, 218, 123]
HC_ALSO_SPECIAL = [153, 171]
HC_ALSO = [67, 68, 69, 72, 73, 182, 76, 79, 80, 82, 84, 85, 88, 89, 184, 186, 214]
FC_ALSO = [99, 100, 101, 210, 105, 81, 108, 111, 112, 114, 116, 117, 120, 121, 59, 103, 62]
FC_ALL = [
    *(59, 60, 62, 66, 71, 77, 78, 81, 86, 99, 100, 101, 103, 105, 106),
    *(108, 110, 111, 112, 114, 116, 117, 120, 121, 165, 179, 196, 210, 211),
]
SC_ALL = [
    *(41, 61, 74, 75, 124, 125, 163, 193, 204, 205, 206, 207, 212, 216, 221),
    *(224, 225, 227, 228, 230, 233, 240, 243, 244, 152),
]
DEP_VOWEL = [37, 104, 83, 96, 164, 119, VERTBAR, 115, 113, 168, 169]
NASALS = [97, 161, 87]
LOW_R = [122, 170, NUKTA]  # optional marks after a consonant: low r, tent r, nukta
# Pass 1 (duplicate glyphs are folded onto one code); 147/148 and 145/146 are the 010 variants.
DUPLICATES = {
    147: 39, 148: 39, 145: 34, 146: 34, 167: 164, 174: 168, 180: 165, 203: 47, 209: 151,
    144: 210, 217: 159, 231: 193, 232: 47, 234: 205, 235: 206, 236: 207, 237: 204, 238: 211,
    239: 212, 245: 155, 246: 152, 247: 214, 248: 191,
}  # fmt: skip
# Pass 3: glyphs that unpack into several.
UNPACK = {
    35: [106, 113], 58: [106, 119], 150: [110, 96], 151: [100, 96], 226: [103, 96],
    198: [IKAR, REPH], 199: [IKAR, 97], 200: [104, 97], 201: [IKAR, REPH, 97], 202: [104, REPH],
    155: [83, REPH, 97], 177: [REPH, 97],
}  # fmt: skip
CENTRE_EKAR = [100, 81, 151, 216, 221, 228, 244]  # consonants that take the centred ekar (162)
TENT_R = [179, 86, 66, 77, 60, 205, 206, 207, 212, 240]  # consonants that take tent-r (170)
BETWEEN = [NUKTA, 161, 97, 122, REPH, 113, 119, 96]
DIGITS = list(range(48, 58)) + list(range(131, 141))


def _cls(codes: list[int]) -> str:
    return "[" + "".join(re.escape(chr(c)) for c in codes) + "]"


def _load() -> tuple[dict[tuple[int, ...], str], dict[int, str]]:
    seqs: dict[tuple[int, ...], str] = {}
    halves: dict[int, str] = {}
    path = Path(__file__).parent / "data" / "krutidev010.tsv"
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        left, right = line.split("\t")
        text = "".join(chr(int(u[2:], 16)) for u in right.split())
        if left.startswith("half "):
            halves[int(left[5:])] = text
        else:
            seqs[tuple(int(c) for c in left.split())] = text
    return seqs, halves


_SEQS, _HALVES = _load()
_MAXSEQ = max(len(k) for k in _SEQS)

_C = _cls(FC_ALL + SC_ALL)
_HC = _cls(HC_ONLY + HC_ONLY_SPECIAL + HC_ALSO_SPECIAL + HC_ALSO)
_PC = _cls(LOW_R)
_CONS = f"(?:{_HC}*(?:{_C}|{_HC}{re.escape(chr(VERTBAR))}){_PC}?)"
_P4 = re.compile(
    f"(?P<ikar>{chr(IKAR)})(?P<reph>{chr(REPH)})?(?P<nas>{_cls(NASALS)})?(?P<cons>{_CONS})"
)
_P5 = re.compile(
    f"(?P<ikar>{chr(IKAR)})?(?P<cons>{_CONS})(?P<nukta>{re.escape(chr(NUKTA))})?"
    f"(?P<vwl>{_cls(DEP_VOWEL)})?(?P<reph>{chr(REPH)})?(?P<nas>{_cls(NASALS)})?"
)
_P0 = re.compile(f"(?P<nas>{_cls(NASALS)})(?P<vwl>{_cls(DEP_VOWEL)})")
_EKAR_AT_START = re.compile(f"(?P<c>{_cls(CENTRE_EKAR)})(?P<d>{_cls(BETWEEN)}*){chr(162)}")
_TENTR = re.compile(f"(?P<c>{_cls(TENT_R)})(?P<d>{_cls(BETWEEN)}*){chr(170)}")
_HC_VERT = {h: f for h, f in zip(HC_ALSO, FC_ALSO)}

_DIGIT_CHARS = {chr(c) for c in DIGITS}
_DEVA_CONSONANT = re.compile("‍(?=[क-हक़-य़])")


def _to_codes(text: str) -> str:
    """Text layer characters to glyph-code characters (Windows-1252 byte values as chr 0-255)."""
    out = []
    for ch in text:
        try:
            out.append(chr(ch.encode("cp1252")[0]))
        except UnicodeEncodeError:
            out.append(ch)  # not a Windows-1252 character: cannot be a Kruti Dev glyph
    return "".join(out)


def _passes_before_mapping(s: str) -> str:
    # Pass 0: nasals go after the dependent vowel that follows them.
    s = _P0.sub(lambda m: m.group("vwl") + m.group("nas"), s)
    # Pass 1: fold duplicate glyphs; collapse doubled nasals.
    s = "".join(chr(DUPLICATES.get(ord(c), ord(c))) if ord(c) < 256 else c for c in s)
    s = re.sub(f"({_cls(NASALS)})\\1+", r"\1", s)
    # Pass 2: half form + vertical bar is the full form; typing slips around aakar/ekar.
    s = re.sub(
        f"([{''.join(map(chr, HC_ALSO))}])" + chr(VERTBAR),
        lambda m: chr(_HC_VERT[ord(m.group(1))]),
        s,
    )
    s = s.replace(chr(171) + chr(VERTBAR), chr(61)).replace(chr(153) + chr(VERTBAR), chr(233))
    only = _cls(HC_ONLY + HC_ONLY_SPECIAL)
    s = re.sub(
        f"({only})(?:{chr(174)}|{chr(168)})", lambda m: m.group(1) + chr(VERTBAR) + chr(115), s
    )
    s = re.sub(f"({only}){chr(169)}", lambda m: m.group(1) + chr(VERTBAR) + chr(83), s)
    for a, b in (
        ((VERTBAR, 115), (168,)),
        ((VERTBAR, 83), (169,)),
        ((98, REPH), (195,)),
        ((87, 97), (161,)),
        ((VERTBAR, 87, 97), (VERTBAR, 161)),
        ((VERTBAR, 87), (130,)),
    ):
        s = s.replace("".join(map(chr, a)), "".join(map(chr, b)))
    s = re.sub(
        f"({_cls(HC_ALSO)})({chr(122)}){chr(VERTBAR)}",
        lambda m: m.group(1) + chr(VERTBAR) + m.group(2),
        s,
    )
    # Pass 3: ekar / tent-r variants by context; unpack combined glyphs.
    s = _EKAR_AT_START.sub(lambda m: m.group("c") + m.group("d") + chr(115), s)
    s = _TENTR.sub(lambda m: m.group("c") + m.group("d") + chr(122), s)
    s = "".join("".join(map(chr, UNPACK[ord(c)])) if c in _UNPACK_CHARS else c for c in s)
    # Pass 4: put the short-i matra, its reph and nasal into a shape pass 5 can reorder.
    s = _P4.sub(
        lambda m: (
            m.group("ikar") + m.group("cons") + (m.group("reph") or "") + (m.group("nas") or "")
        ),
        s,
    )
    # Pass 5: byte order to Unicode order.
    return _P5.sub(
        lambda m: (
            (m.group("reph") or "")
            + m.group("cons")
            + (m.group("nukta") or "")
            + (m.group("ikar") or "")
            + (m.group("vwl") or "")
            + (m.group("nas") or "")
        ),
        s,
    )


_UNPACK_CHARS = {chr(k) for k in UNPACK}


@dataclass
class Result:
    text: str
    unknown: int
    malformed: int


def to_unicode(text: str) -> Result:
    s = _passes_before_mapping(_to_codes(text))
    out: list[str] = []
    unknown = 0
    i, n = 0, len(s)
    while i < n:
        c = ord(s[i])
        if c > 255:
            out.append(s[i])
            i += 1
            continue
        # Pass 6: longest multi-glyph rule first.
        for ln in range(min(_MAXSEQ, n - i), 1, -1):
            hit = _SEQS.get(tuple(ord(x) if ord(x) < 256 else -1 for x in s[i : i + ln]))
            if hit is not None:
                out.append(hit)
                i += ln
                break
        else:
            if c in _HALVES:
                nxt = ord(s[i + 1]) if i + 1 < n else -1
                if c in HC_ONLY and nxt == VERTBAR:
                    out.append(_HALVES[c])
                    i += 2
                elif c in HC_ONLY or c in HC_ALSO:
                    full = _HALVES[c]
                    nukta = "़" if (c in HC_ALSO and nxt == NUKTA) else ""
                    out.append(full + nukta + "्‍")
                    i += 2 if nukta else 1
                else:
                    out.append(_HALVES[c])
                    i += 1
            elif c == 37 and i > 0 and s[i - 1] in _DIGIT_CHARS:
                out.append(":")
                i += 1
            elif (c,) in _SEQS:
                out.append(_SEQS[(c,)])
                i += 1
            else:
                if c >= 128 and chr(c) not in "•":
                    unknown += 1
                out.append(chr(c))
                i += 1
    result = "".join(out)
    # A half form that is followed by a consonant is a conjunct: drop the joiner the map adds.
    result = _DEVA_CONSONANT.sub("", result)
    return Result(result, unknown, _count_malformed(result))


def _count_malformed(text: str) -> int:
    """Dependent vowel signs or viramas with nothing to attach to, or 2 vowel signs in a row."""
    bad = 0
    prev = " "
    for ch in text:
        if "ा" <= ch <= "ौ" or ch == "ॢ" or ch == "ॣ":
            if not ("क" <= prev <= "ह" or prev in "़क़ख़ग़ज़ड़ढ़फ़य़"):
                bad += 1
        elif ch == "्" and not ("क" <= prev <= "ह" or prev == "़"):
            bad += 1
        prev = ch
    return bad
