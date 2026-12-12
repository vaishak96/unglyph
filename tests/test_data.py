"""The data files carry their provenance, and every table row is usable."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src" / "unglyph" / "data"


def test_every_data_file_names_its_source_and_licence():
    for name in ("nudi.tsv", "krutidev010.tsv", "bamini.tsv"):
        head = "\n".join((DATA / name).read_text(encoding="utf-8").splitlines()[:8])
        assert "MIT" in head, name


def test_data_licenses_documents_each_source():
    text = (ROOT / "DATA_LICENSES.md").read_text(encoding="utf-8")
    for needle in (
        "openkannada/kannadi",
        "silnrsi/wsresources",
        "ag-sanjjeev/app-tamil-fonts-unicode-converter",
        "sanchaya/kannada-font-converter",
        "aravindavk/ascii2unicode",
        "GPL",
    ):
        assert needle in text, needle


def test_nudi_table_rows_are_well_formed():
    kinds = {
        "letter",
        "base",
        "sign",
        "ottu",
        "arka",
        "mod",
        "aspirate",
        "nukta",
        "ignore",
        "literal",
    }
    rows = 0
    for line in (DATA / "nudi.tsv").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        cols = line.split("\t")
        assert cols[1] in kinds, line
        for code in cols[0].split():
            assert 0 <= int(code, 16) <= 0xFF, line
        rows += 1
    assert rows > 150


def test_bamini_table_has_no_duplicate_glyph_strings():
    seen = set()
    for line in (DATA / "bamini.tsv").read_text(encoding="utf-8").splitlines():
        if "\t" not in line:
            continue
        glyphs = line.split("\t")[0]
        assert glyphs not in seen, glyphs
        seen.add(glyphs)
    assert len(seen) > 250


def test_wheel_data_is_inside_the_package():
    # The converters read these files at import time; they must live under src/unglyph.
    assert (DATA / "nudi.tsv").is_file() and (DATA / "krutidev010.tsv").is_file()
