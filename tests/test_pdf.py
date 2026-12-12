"""PDF reading: only runs set in a known legacy font are converted.

The PDFs come from tests/conftest.py (hand-written, font name set, legacy bytes as the text).
"""

import json

import pytest

import unglyph
from unglyph.cli import main

NUDI_TEXT = "ªÀÄvÀÄÛ PÀ£ÀßqÀ"
KRUTI_TEXT = "Hkkjr ljdkj dk;kZy;"
BAMINI_TEXT = "jkpo; ehL"


def test_only_legacy_runs_are_converted(make_pdf):
    path = make_pdf(
        [
            [
                ("Arial", "Annual report 2026"),
                ("Nudi 01 e", NUDI_TEXT),
                ("Helvetica", "Total: 12,500"),
                ("Kruti Dev 010", KRUTI_TEXT),
                ("Bamini", BAMINI_TEXT),
            ]
        ]
    )
    (page,) = unglyph.pdf(path)
    lines = page.text.split("\n")
    assert lines == [
        "Annual report 2026",
        "ಮತ್ತು ಕನ್ನಡ",
        "Total: 12,500",
        "भारत सरकार कार्यालय",
        "தமிழ் நாடு",
    ]
    converted = {r.family: r.converted for r in page.runs if r.converted is not None}
    assert set(converted) == {"nudi", "krutidev", "bamini"}
    assert page.fonts["Arial"] > 0
    assert page.converted_chars > 0
    assert page.guess is None


def test_pure_english_pdf_is_returned_unchanged(make_pdf):
    path = make_pdf([[("Arial", "The committee met on Monday."), ("Times New Roman", "Done.")]])
    (page,) = unglyph.pdf(path)
    assert page.text == "The committee met on Monday.\nDone."
    assert all(r.converted is None and r.family is None for r in page.runs)
    assert page.converted_chars == 0


def test_unicode_fonts_with_a_legacy_family_name_are_left_alone(make_pdf):
    # Nudi Parijatha is a Unicode font, so its text layer is already right and must not be touched.
    # (The test PDF cannot carry Kannada, so the run holds Latin-1 text; the font name decides.)
    path = make_pdf([[("Nudi Parijatha", NUDI_TEXT), ("Nudi 01 e", NUDI_TEXT)]])
    (page,) = unglyph.pdf(path)
    assert page.text.split("\n") == [NUDI_TEXT, "ಮತ್ತು ಕನ್ನಡ"]
    assert page.runs[0].converted is None


def test_pages_are_separate_and_numbered_from_1(make_pdf):
    path = make_pdf(
        [[("Nudi 01 e", NUDI_TEXT)], [("Arial", "Page two")], [("BRH Kannada", "PÀ£ÀßqÀ")]]
    )
    pages = unglyph.pdf(path)
    assert [p.page for p in pages] == [1, 2, 3]
    assert pages[0].text == "ಮತ್ತು ಕನ್ನಡ"
    assert pages[1].text == "Page two"
    assert pages[2].text == "ಕನ್ನಡ"


def test_subset_tagged_font_names_are_recognised(make_pdf):
    path = make_pdf([[("ABCDEF+Nudi01e", NUDI_TEXT)]])
    (page,) = unglyph.pdf(path)
    assert page.text == "ಮತ್ತು ಕನ್ನಡ"
    assert page.runs[0].font == "ABCDEF+Nudi01e"


def test_kannada_digit_fonts(make_pdf):
    path = make_pdf([[("Nudi 04 k", "2026"), ("Nudi 01 e", "2026")]])
    (page,) = unglyph.pdf(path)
    assert page.text.split("\n") == ["೨೦೨೬", "2026"]


def test_no_text_layer_page(make_pdf):
    path = make_pdf([[]])
    (page,) = unglyph.pdf(path)
    assert page.text == "" and page.runs == []


def test_unreadable_file_raises(tmp_path):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"not a pdf")
    with pytest.raises(Exception):  # noqa: B017 - pdfium raises its own error type
        unglyph.pdf(str(bad))


# --- guess -----------------------------------------------------------------------------------

LONG_NUDI = "ªÀÄvÀÄÛ ¥Àæw QÃwð PÀ£ÀßqÀ vÉÛÃ PÀÌ ªÀÄvÀÄÛ PÀ£ÀßqÀ"
LONG_KRUTI = "Hkkjr ljdkj dk;kZy; fo|ky; iz'u /keZ lw;Z ek= tkuk fgUnh"
LONG_BAMINI = "jkpo; ehL tzf;fk; Mq;fpyk; fhy; jkpo; ehL"


@pytest.mark.parametrize(
    ("text", "family"),
    [(LONG_NUDI, "nudi"), (LONG_KRUTI, "krutidev"), (LONG_BAMINI, "bamini")],
)
def test_guess_converts_a_page_with_no_legacy_font_name(make_pdf, text, family):
    # The font is reported as plain Arial (a re-saved or substituted PDF): the name does not help.
    path = make_pdf([[("Arial", text)]])
    (off,) = unglyph.pdf(path)
    assert off.text == text and off.guess is None  # off by default

    (on,) = unglyph.pdf(path, guess=True)
    assert on.guess is not None and on.guess.font == family
    assert on.guess.reasons  # it says why
    assert on.text != text
    assert on.converted_chars > 0


def test_guess_leaves_english_alone(make_pdf):
    text = "The committee reviewed the annual report and agreed the budget should reflect them."
    path = make_pdf([[("Arial", text)]])
    (page,) = unglyph.pdf(path, guess=True)
    assert page.guess is None and page.text == text


def test_guess_is_skipped_when_a_legacy_font_is_named(make_pdf):
    path = make_pdf([[("Nudi 01 e", NUDI_TEXT), ("Arial", LONG_KRUTI)]])
    (page,) = unglyph.pdf(path, guess=True)
    assert page.guess is None
    assert page.text.split("\n")[1] == LONG_KRUTI  # the Arial run is not touched


def test_guess_family_function():
    assert unglyph.guess_family(LONG_KRUTI).font == "krutidev"
    assert unglyph.guess_family("Hkkjr") is None  # too short to guess
    assert (
        unglyph.guess_family("Invoice INV-2024-0019 total 12,500.00 due 30/11/2024 ref ABC123")
        is None
    )


# --- CLI -------------------------------------------------------------------------------------


def test_cli_prints_fixed_text_per_page(make_pdf, capsys):
    path = make_pdf([[("Nudi 01 e", NUDI_TEXT)], [("Arial", "Two")]])
    assert main([path]) == 0
    out = capsys.readouterr().out
    assert out.splitlines() == ["--- page 1 ---", "ಮತ್ತು ಕನ್ನಡ", "--- page 2 ---", "Two"]


def test_cli_json(make_pdf, capsys):
    path = make_pdf([[("Arial", "Hello"), ("Kruti Dev 010", KRUTI_TEXT)]])
    assert main([path, "--json"]) == 0
    (page,) = json.loads(capsys.readouterr().out)
    assert page["page"] == 1
    assert {f["name"]: f["family"] for f in page["fonts"]} == {
        "Arial": None,
        "Kruti Dev 010": "krutidev",
    }
    (run,) = page["runs"]  # only converted runs are listed
    assert run["font"] == "Kruti Dev 010"
    assert run["original"] == KRUTI_TEXT
    assert run["converted"] == "भारत सरकार कार्यालय"
    assert page["guess"] is None


def test_cli_guess_reports_on_stderr_and_in_json(make_pdf, capsys):
    path = make_pdf([[("Arial", LONG_KRUTI)]])
    assert main([path, "--guess"]) == 0
    captured = capsys.readouterr()
    assert "guessed krutidev" in captured.err
    assert "भारत" in captured.out
    assert main([path, "--guess", "--json"]) == 0
    (page,) = json.loads(capsys.readouterr().out)
    assert page["guess"]["font"] == "krutidev" and page["guess"]["reasons"]


def test_cli_text(capsys):
    assert main(["text", "--font", "nudi", "ªÀÄvÀÄÛ"]) == 0
    assert capsys.readouterr().out == "ಮತ್ತು\n"
    assert main(["text", "--font", "Kruti Dev 010", "fgUnh"]) == 0
    assert capsys.readouterr().out == "हिन्दी\n"


def test_cli_text_from_stdin(capsys, monkeypatch):
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO("jkpo;\n"))
    assert main(["text", "--font", "bamini"]) == 0
    assert capsys.readouterr().out == "தமிழ்\n"


def test_cli_text_unknown_font(capsys):
    assert main(["text", "--font", "wingdings", "x"]) == 2
    assert "unknown font" in capsys.readouterr().err


def test_cli_fonts(capsys):
    assert main(["fonts"]) == 0
    out = capsys.readouterr().out
    for word in ("nudi", "krutidev", "bamini", "Kannada", "Tamil", "BRH Kannada"):
        assert word in out


def test_cli_unreadable_pdf(tmp_path, capsys):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"nope")
    assert main([str(bad)]) == 1
    assert "cannot read" in capsys.readouterr().err
