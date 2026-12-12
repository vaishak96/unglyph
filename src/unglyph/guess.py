"""Opt-in heuristic: does this text look like legacy-font text, and from which family?

Used only when a PDF names no known legacy font (``--guess``). It is a guess and always says so:
it returns the evidence, not a probability. Short text (under 20 non-space characters) is never
guessed.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from .fonts import FAMILIES

MIN_CHARS = 20
THRESHOLD = 0.7  # best family must score at least this
MARGIN = 0.1  # and beat the next family that passed the gate by this much

_BLOCKS = {"nudi": ("ಀ", "೿"), "krutidev": ("ऀ", "ॿ"), "bamini": ("஀", "௿")}
_PUNCT_IN_WORD = re.compile(r"[A-Za-z][;\[\]\\`][A-Za-z]")


@dataclass
class Guess:
    font: str  # family key
    score: float  # script_ratio^3 * (1 - 4 * defect_rate); a heuristic score, not a probability
    reasons: list[str] = field(default_factory=list)


def _defects(text: str, script: tuple[str, str]) -> int:
    """Marks with nothing to attach to: a vowel sign or virama after a non-letter or a sign."""
    bad = 0
    prev = " "
    for ch in text:
        cat = unicodedata.category(ch)
        if cat in ("Mc", "Mn") and script[0] <= ch <= script[1]:
            if not (unicodedata.category(prev).startswith("L") or prev in "़಼"):
                bad += 1
        prev = ch
    return bad


def guess(text: str) -> Guess | None:
    """Guess which legacy family ``text`` is in, or None if it does not look like legacy text."""
    chars = [c for c in text if not c.isspace()]
    if len(chars) < MIN_CHARS:
        return None
    indic = sum(1 for c in chars if "ऀ" <= c <= "෿")
    if indic / len(chars) >= 0.3:
        return None  # already Unicode Indic text
    latin1 = sum(1 for c in chars if 0x80 <= ord(c) <= 0xFF or c in "–—‘’“”†‡•…ŒœŠšŸŽžˆ˜‰‹›ƒ€™")
    letters = [c.lower() for c in chars if c.isascii() and c.isalpha()]
    vowel = sum(c in "aeiou" for c in letters) / len(letters) if len(letters) >= MIN_CHARS else -1.0
    punct = len(_PUNCT_IN_WORD.findall(text))
    reasons = []
    if latin1 / len(chars) >= 0.10:
        reasons.append(f"{latin1 / len(chars):.0%} of characters are accented Latin-1 glyphs")
    if 0 <= vowel < 0.22:
        reasons.append(f"vowel ratio {vowel:.2f} among Latin letters (English is about 0.38)")
    if punct >= 2:
        reasons.append(f"{punct} punctuation marks inside words")
    if not reasons:
        return None

    scored = []
    for key, fam in FAMILIES.items():
        conv = fam.convert(text)
        out = [c for c in conv.text if not c.isspace()]
        wordy = [c for c in out if c.isalpha() or unicodedata.category(c) in ("Mc", "Mn")]
        if not wordy:
            continue
        lo, hi = _BLOCKS[key]
        script_ratio = sum(1 for c in wordy if lo <= c <= hi) / len(wordy)
        defects = conv.unknown + conv.malformed + _defects(conv.text, (lo, hi))
        # Leftover characters of the wrong script count heavily: real legacy text converts almost
        # completely, wrong-family text leaves Latin letters or invalid sequences behind.
        score = script_ratio**3 * max(0.0, 1 - 4 * defects / len(chars))
        scored.append((score, key, conv, defects, script_ratio))
    scored.sort(reverse=True)
    if not scored or scored[0][0] < THRESHOLD:
        return None
    if len(scored) > 1 and scored[0][0] - scored[1][0] < MARGIN:
        return None
    score, key, conv, defects, script_ratio = scored[0]
    reasons.append(f"converted with {key}: {script_ratio:.0%} script letters, {defects} defects")
    return Guess(key, round(score, 3), reasons)
