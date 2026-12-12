"""Read a PDF with pypdfium2 and convert only the text runs set in a known legacy font."""

from __future__ import annotations

import ctypes
import os
from dataclasses import dataclass, field

import pypdfium2 as pdfium
import pypdfium2.raw as raw

from . import guess as guess_mod
from .fonts import FAMILIES, draws_kannada_digits, family_for_font
from .guess import Guess


@dataclass
class Run:
    """A stretch of consecutive characters in one font."""

    font: str  # font name as PDFium reports it ("" if it reports none)
    family: str | None  # legacy family key if the font is a known legacy font
    text: str  # the text layer as extracted
    converted: str | None  # Unicode text if the run was converted, else None


@dataclass
class PageText:
    page: int  # 1-based
    text: str  # the page text with legacy runs converted
    runs: list[Run] = field(default_factory=list)
    fonts: dict[str, int] = field(default_factory=dict)  # font name -> characters
    guess: Guess | None = None  # set only with guess=True, when it converted the page
    converted_chars: int = 0  # characters in runs that were converted


def _font_name(textpage_raw, index: int) -> str:
    flags = ctypes.c_int()
    n = raw.FPDFText_GetFontInfo(textpage_raw, index, None, 0, ctypes.byref(flags))
    if n <= 0:
        return ""
    buf = ctypes.create_string_buffer(n + 1)
    raw.FPDFText_GetFontInfo(textpage_raw, index, buf, n + 1, ctypes.byref(flags))
    return buf.value.decode("utf-8", "replace")


def _units_to_str(units: list[int]) -> str:
    text = b"".join(u.to_bytes(2, "little") for u in units).decode("utf-16-le", "replace")
    return text.replace("\r\n", "\n")


def _runs_of_page(page: pdfium.PdfPage) -> list[tuple[str, str]]:
    """(font name, text) runs in reading order; spaces and line breaks join the run before them."""
    textpage = page.get_textpage()
    runs: list[tuple[str, list[int]]] = []
    for i in range(textpage.count_chars()):
        unit = raw.FPDFText_GetUnicode(textpage.raw, i)
        font = _font_name(textpage.raw, i)
        blank = unit in (0x20, 0x0A, 0x0D, 0x09, 0xA0) or not font
        if runs and (blank or runs[-1][0] == font):
            runs[-1][1].append(unit)
        else:
            runs.append((font, [unit]))
    return [(font, _units_to_str(units)) for font, units in runs]


def _convert_run(font: str, family: str, text: str) -> str:
    fam = FAMILIES[family]
    if family == "nudi":
        return fam.convert(text, kannada_digits=draws_kannada_digits(font)).text
    return fam.convert(text).text


def pdf(
    path: str | bytes | os.PathLike,
    guess: bool = False,
    password: str | None = None,
) -> list[PageText]:
    """Convert a PDF's legacy-font text. Returns one :class:`PageText` per page.

    Only runs set in a known legacy font (Nudi, BRH Kannada, Kruti Dev 010, Bamini) are
    converted; every other run is returned unchanged. With ``guess=True``, a page that names no
    legacy font is checked with a heuristic, and converted if it looks like legacy text; the
    result then carries the guess and its reasons.
    """
    doc = pdfium.PdfDocument(path, password=password)
    try:
        pages = []
        for number, page in enumerate(doc, 1):
            runs = []
            fonts: dict[str, int] = {}
            for font, text in _runs_of_page(page):
                fonts[font] = fonts.get(font, 0) + len(text)
                family = family_for_font(font)
                converted = _convert_run(font, family, text) if family else None
                runs.append(Run(font, family, text, converted))
            result = PageText(number, "", runs, fonts)
            result.converted_chars = sum(len(r.text) for r in runs if r.converted is not None)
            if guess and not any(r.family for r in runs):
                found = guess_mod.guess("".join(r.text for r in runs))
                if found is not None:
                    result.guess = found
                    for r in runs:
                        r.family = found.font
                        r.converted = _convert_run(r.font, found.font, r.text)
                    result.converted_chars = sum(len(r.text) for r in runs)
            result.text = "".join(r.converted if r.converted is not None else r.text for r in runs)
            pages.append(result)
        return pages
    finally:
        doc.close()
