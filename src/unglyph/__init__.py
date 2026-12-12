"""Convert legacy-font text (Kannada Nudi/Baraha, Hindi Kruti Dev 010, Tamil Bamini) to Unicode."""

from .fonts import FAMILIES, Family, convert, family_for_font
from .guess import Guess
from .guess import guess as guess_family
from .pdf import PageText, Run, pdf

__all__ = [
    "FAMILIES",
    "Family",
    "Guess",
    "PageText",
    "Run",
    "convert",
    "family_for_font",
    "fonts",
    "guess_family",
    "pdf",
]
__version__ = "0.1.0"


def fonts() -> list[Family]:
    """The supported font families."""
    return list(FAMILIES.values())
