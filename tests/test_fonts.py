import pytest

import unglyph
from unglyph.fonts import draws_kannada_digits, family_for_font


@pytest.mark.parametrize(
    ("name", "family"),
    [
        ("Nudi 01 e", "nudi"),
        ("Nudi01e", "nudi"),
        ("NUDI 01 E Bold", "nudi"),
        ("ABCDEF+Nudi 01 e", "nudi"),  # subset tag
        ("Nudi Akshar", "nudi"),
        ("BRH Kannada", "nudi"),
        ("BRH Kannada Extra", "nudi"),
        ("Kruti Dev 010", "krutidev"),
        ("KrutiDev010", "krutidev"),
        ("Kruti Dev 010 Bold", "krutidev"),
        ("Bamini", "bamini"),
        ("XYZABC+Bamini", "bamini"),
        # not legacy
        ("Arial", None),
        ("", None),
        ("Nudi Parijatha", None),  # Unicode Nudi font
        ("Nudi Unicode", None),
        ("BRH Devanagari", None),  # Baraha font for another script
        ("Kruti Dev 011", None),  # different table, deliberately not claimed
        ("Mangal", None),
        ("Noto Sans Kannada", None),
    ],
)
def test_family_for_font(name, family):
    assert family_for_font(name) == family


def test_draws_kannada_digits():
    assert draws_kannada_digits("Nudi 04 k")
    assert draws_kannada_digits("Nudi04k")
    assert not draws_kannada_digits("Nudi 01 e")
    assert not draws_kannada_digits("BRH Kannada")


def test_fonts_lists_three_families():
    fams = unglyph.fonts()
    assert [f.key for f in fams] == ["nudi", "krutidev", "bamini"]
    assert {f.script for f in fams} == {"Kannada", "Devanagari (Hindi)", "Tamil"}
    assert all(f.examples and f.source for f in fams)
