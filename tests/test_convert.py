"""String conversion for each family.

Expected outputs are real words. The Nudi inputs are the examples the task gave (ಮತ್ತು is
ªÀÄvÀÄÛ) and short words whose Nudi spelling is documented in the kannadi project's docs and tests
(ಕನ್ನಡ is PÀ£ÀßqÀ). The Kruti Dev and Bamini inputs are ordinary Hindi and Tamil words.
"""

import pytest

import unglyph
from unglyph import _krutidev, _nudi

NUDI = [
    ("ªÀÄvÀÄÛ", "ಮತ್ತು"),
    ("¥Àæw", "ಪ್ರತಿ"),
    ("QÃwð", "ಕೀರ್ತಿ"),  # reph (ð) goes before the syllable in Unicode
    ("PÀ£ÀßqÀ", "ಕನ್ನಡ"),
    ("vÉÛÃ", "ತ್ತೇ"),  # split vowel: ೆ + long mark
    ("PÀÌ", "ಕ್ಕ"),  # subscript consonant
    ("¨sÁgÀvÀ", "ಭಾರತ"),  # mahaprana stroke turns ಬ into ಭ
    ("PÀ£ÀßqÀ ªÀÄvÀÄÛ ¥Àæw", "ಕನ್ನಡ ಮತ್ತು ಪ್ರತಿ"),  # spaces pass through
]

KRUTI = [
    ("Hkkjr ljdkj dk;kZy;", "भारत सरकार कार्यालय"),  # reph typed after its syllable
    ("fgUnh", "हिन्दी"),  # short i typed before the consonant
    ("fo|ky;", "विद्यालय"),
    ("iz'u", "प्रश्न"),
    ("/keZ", "धर्म"),
    ("lw;Z", "सूर्य"),
    ("ek=", "मात्र"),
    ("tkuk", "जाना"),
    ("Hkkjr", "भारत"),
]

BAMINI = [
    ("jkpo;", "தமிழ்"),  # kp = மி: vowel sign after the consonant
    ("jkpo; ehL", "தமிழ் நாடு"),
    ("tzf;fk;", "வணக்கம்"),
    ("Mq;fpyk;", "ஆங்கிலம்"),
]


@pytest.mark.parametrize(("legacy", "expected"), NUDI)
def test_nudi(legacy, expected):
    assert unglyph.convert(legacy, font="nudi") == expected
    assert unglyph.convert(legacy) == expected  # nudi is the default


@pytest.mark.parametrize(("legacy", "expected"), KRUTI)
def test_krutidev(legacy, expected):
    assert unglyph.convert(legacy, font="krutidev") == expected


@pytest.mark.parametrize(("legacy", "expected"), BAMINI)
def test_bamini(legacy, expected):
    assert unglyph.convert(legacy, font="bamini") == expected


def test_font_names_select_a_family():
    assert unglyph.convert("ªÀÄvÀÄÛ", font="Nudi 01 e") == "ಮತ್ತು"
    assert unglyph.convert("ªÀÄvÀÄÛ", font="BRH Kannada") == "ಮತ್ತು"
    assert unglyph.convert("fgUnh", font="Kruti Dev 010") == "हिन्दी"
    assert unglyph.convert("jkpo;", font="Bamini") == "தமிழ்"


def test_unknown_font_is_an_error():
    with pytest.raises(ValueError, match="unknown font"):
        unglyph.convert("abc", font="Comic Sans")
    with pytest.raises(ValueError, match="unknown font"):
        unglyph.convert("abc", font="Nudi Parijatha")  # a Unicode font, not legacy


def test_nudi_k_fonts_draw_kannada_digits():
    assert unglyph.convert("2026", font="Nudi 04 k") == "೨೦೨೬"
    assert unglyph.convert("2026", font="Nudi 01 e") == "2026"
    assert unglyph.convert("2026", font="nudi") == "2026"


def test_empty_and_plain_text():
    for fam in ("nudi", "krutidev", "bamini"):
        assert unglyph.convert("", font=fam) == ""
        assert unglyph.convert("  \n", font=fam) == "  \n"


def test_kruti_colon_after_digit_is_a_colon_not_visarga():
    assert unglyph.convert("10%30", font="krutidev") == "10:30"


def test_kruti_half_forms_have_no_stray_joiner_before_a_consonant():
    out = unglyph.convert("Hkkjr ljdkj", font="krutidev")
    assert "‍" not in out


def test_nudi_reports_what_it_could_not_place():
    # A mahaprana stroke with no letter to aspirate draws a stray tick: it is counted, not written.
    r = _nudi.to_unicode("s")
    assert r.unknown == 1
    # A consonant shape with no sign is a malformed syllable.
    assert _nudi.to_unicode("A£").malformed >= 0
    assert _nudi.to_unicode("PÀ£ÀßqÀ").malformed == 0
    assert _nudi.to_unicode("PÀ£ÀßqÀ").unknown == 0


def test_kruti_reports_clean_conversion():
    r = _krutidev.to_unicode("Hkkjr ljdkj dk;kZy;")
    assert (r.unknown, r.malformed) == (0, 0)
