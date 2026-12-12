"""Test PDFs, generated at test time (no binary fixtures).

The legacy fonts (Nudi, Kruti Dev, Bamini) are not freely redistributable, so no test PDF embeds
them. Each PDF below is written by hand with a non-embedded simple font whose /BaseFont is the
legacy font's name ("Nudi 01 e", "Kruti Dev 010", ...) and whose text string holds the legacy
glyph codes as Windows-1252 bytes. That is exactly what a text extractor sees in a real PDF set in
such a font: a font name, and Latin-1 characters. Nothing here depends on the glyph shapes, because
unglyph never reads glyph shapes, only the font name and the text layer. The PDFs are not meant to
render as Kannada, Hindi or Tamil.
"""

from __future__ import annotations

import pytest

Run = tuple  # (font name, text)


def build_pdf(pages: list[list[Run]]) -> bytes:
    """A PDF with one page per entry; each page is a list of (font name, text) runs, top to bottom.

    Text is encoded as Windows-1252 and written as a hex string, so legacy glyph codes survive.
    """
    fonts: dict[str, int] = {}
    objs: list[bytes] = []

    def add(body: bytes) -> int:
        objs.append(body)
        return len(objs)

    add(b"")  # 1: catalog, filled in below
    add(b"")  # 2: pages, filled in below
    for page in pages:
        for name, _ in page:
            if name not in fonts:
                pdf_name = name.replace(" ", "#20")
                fonts[name] = add(
                    f"<< /Type /Font /Subtype /TrueType /BaseFont /{pdf_name} "
                    f"/Encoding /WinAnsiEncoding >>".encode("latin-1")
                )
    page_ids = []
    for page in pages:
        ops = []
        y = 780
        for name, text in page:
            idx = list(fonts).index(name) + 1
            hexed = text.encode("cp1252").hex().upper()
            ops.append(f"BT /F{idx} 14 Tf 40 {y} Td <{hexed}> Tj ET")
            y -= 24
        stream = "\n".join(ops).encode("latin-1")
        content = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        res = " ".join(f"/F{i + 1} {oid} 0 R" for i, oid in enumerate(fonts.values()))
        page_ids.append(
            add(
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                f"/Contents {content} 0 R /Resources << /Font << {res} >> >> >>".encode("latin-1")
            )
        )
    kids = " ".join(f"{p} 0 R" for p in page_ids)
    objs[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objs[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("latin-1")

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


@pytest.fixture
def make_pdf(tmp_path):
    def _make(pages, name="t.pdf"):
        path = tmp_path / name
        path.write_bytes(build_pdf(pages))
        return str(path)

    return _make
