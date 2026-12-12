"""Supported legacy font families and font-name matching."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from . import _bamini, _krutidev, _nudi


@dataclass(frozen=True)
class Converted:
    text: str
    unknown: int  # glyphs the table does not know (kept as they were)
    malformed: int  # output sequences that are not valid text in the script


@dataclass(frozen=True)
class Family:
    key: str  # what you pass as font=
    script: str
    description: str
    examples: tuple[str, ...]  # font names that select this family
    source: str  # where the glyph table comes from (details in DATA_LICENSES.md)
    convert: Callable[..., Converted]


def _nudi_convert(text: str, kannada_digits: bool = False) -> Converted:
    r = _nudi.to_unicode(text, kannada_digits=kannada_digits)
    return Converted(r.text, r.unknown, r.malformed)


def _kruti_convert(text: str) -> Converted:
    r = _krutidev.to_unicode(text)
    return Converted(r.text, r.unknown, r.malformed)


def _bamini_convert(text: str) -> Converted:
    r = _bamini.to_unicode(text)
    return Converted(r.text, r.unknown, r.malformed)


FAMILIES: dict[str, Family] = {
    "nudi": Family(
        "nudi",
        "Kannada",
        "Nudi (ANSI) and Baraha BRH Kannada fonts",
        ("Nudi 01 e", "Nudi 04 k", "Nudi Akshar", "BRH Kannada"),
        "openkannada/kannadi nudi.tsv (MIT OR Apache-2.0)",
        _nudi_convert,
    ),
    "krutidev": Family(
        "krutidev",
        "Devanagari (Hindi)",
        "Kruti Dev 010",
        ("Kruti Dev 010", "KrutiDev010"),
        "SIL wsresources KrutiDev010.map (MIT)",
        _kruti_convert,
    ),
    "bamini": Family(
        "bamini",
        "Tamil",
        "Bamini",
        ("Bamini",),
        "ag-sanjjeev/app-tamil-fonts-unicode-converter (MIT)",
        _bamini_convert,
    ),
}

_SUBSET_TAG = re.compile(r"^[A-Z]{6}\+")


def _key(font_name: str) -> str:
    name = _SUBSET_TAG.sub("", font_name.strip())
    return re.sub(r"[^a-z0-9]", "", name.lower())


def family_for_font(font_name: str) -> str | None:
    """The family key for a PDF font name, or None if it is not a known legacy font.

    Matches by name only: "Nudi 01 e", "BRH Kannada", "Kruti Dev 010", "Bamini" and their
    bold/subset-tagged forms. Unicode fonts that share a family name (Nudi Parijatha, anything with
    "Uni" in the name) are not legacy and return None.
    """
    key = _key(font_name)
    if not key or "uni" in key:
        return None
    if key.startswith("brh"):
        # Baraha's BRH fonts for other scripts (BRH Devanagari, BRH Tamil) are not Kannada.
        return "nudi" if key[3:].startswith("kannada") else None
    if key.startswith("nudi"):
        rest = key[4:]
        if re.match(r"\d\d", rest) or rest.startswith("akshar"):
            return "nudi"
        return None
    if key.startswith("krutidev010"):
        return "krutidev"
    if key.startswith("bamini"):
        return "bamini"
    return None


def draws_kannada_digits(font_name: str) -> bool:
    """True for the numbered Nudi 'k' fonts (Nudi 04 k): Kannada digits at the ASCII digits."""
    return bool(re.match(r"nudi\d\dk", _key(font_name)))


def resolve(font: str) -> tuple[Family, bool]:
    """Resolve ``font`` (a family key or a PDF font name) to a family and a Kannada-digits flag."""
    fam = FAMILIES.get(font.strip().lower())
    if fam is not None:
        return fam, False
    key = family_for_font(font)
    if key is None:
        known = ", ".join(sorted(FAMILIES))
        raise ValueError(f"unknown font {font!r}; supported families: {known}")
    return FAMILIES[key], draws_kannada_digits(font)


def convert(text: str, font: str = "nudi") -> str:
    """Convert legacy-encoded text to Unicode.

    ``font`` is a family key ("nudi", "krutidev", "bamini") or a font name as a PDF reports it
    ("Nudi 01 e", "Kruti Dev 010"). Only pass text that was set in that font: English text in the
    same string would be converted too.
    """
    fam, digits = resolve(font)
    if fam.key == "nudi":
        return fam.convert(text, kannada_digits=digits).text
    return fam.convert(text).text
