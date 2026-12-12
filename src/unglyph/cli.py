"""Command line interface."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from .fonts import FAMILIES, convert
from .pdf import PageText, pdf


def _page_json(p: PageText) -> dict:
    return {
        "page": p.page,
        "text": p.text,
        "fonts": [
            {"name": name or "(none)", "family": _family_of(p, name), "chars": n}
            for name, n in p.fonts.items()
        ],
        "converted_chars": p.converted_chars,
        "runs": [
            {"font": r.font, "family": r.family, "original": r.text, "converted": r.converted}
            for r in p.runs
            if r.converted is not None
        ],
        "guess": asdict(p.guess) if p.guess else None,
    }


def _family_of(p: PageText, font: str):
    for r in p.runs:
        if r.font == font:
            return r.family
    return None


def _cmd_fonts() -> int:
    rows = [("family", "script", "fonts it converts", "table source")]
    rows += [(f.key, f.script, ", ".join(f.examples), f.source) for f in FAMILIES.values()]
    widths = [max(len(r[i]) for r in rows) for i in range(3)]
    for r in rows:
        print("  ".join(c.ljust(w) for c, w in zip(r[:3], widths)) + "  " + r[3])
    return 0


def _cmd_text(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="unglyph text", description="Convert a legacy-encoded string.")
    p.add_argument("--font", default="nudi", help="family key or font name (default: nudi)")
    p.add_argument("text", nargs="?", help="the string; reads stdin if omitted")
    args = p.parse_args(argv)
    text = args.text if args.text is not None else sys.stdin.read()
    try:
        print(convert(text, args.font), end="" if args.text is None else "\n")
    except ValueError as exc:
        print(f"unglyph: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_pdf(argv: list[str]) -> int:
    p = argparse.ArgumentParser(
        prog="unglyph",
        description="Convert legacy-font text in a PDF to Unicode, run by run. "
        "Other subcommands: 'unglyph text', 'unglyph fonts'.",
    )
    p.add_argument("pdf", help="path to a PDF file")
    p.add_argument("--json", action="store_true", help="per-page JSON: runs converted, fonts seen")
    p.add_argument(
        "--guess",
        action="store_true",
        help="when a page names no legacy font, guess from the text (reports what it guessed)",
    )
    p.add_argument("--password", help="password for an encrypted PDF")
    args = p.parse_args(argv)
    try:
        pages = pdf(args.pdf, guess=args.guess, password=args.password)
    except Exception as exc:  # pdfium raises generic errors for unreadable files
        print(f"unglyph: cannot read {args.pdf}: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps([_page_json(pg) for pg in pages], indent=2, ensure_ascii=False))
        return 0
    for pg in pages:
        print(f"--- page {pg.page} ---")
        if pg.guess:
            print(f"[guessed {pg.guess.font}: {'; '.join(pg.guess.reasons)}]", file=sys.stderr)
        print(pg.text)
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "fonts":
        return _cmd_fonts()
    if argv and argv[0] == "text":
        return _cmd_text(argv[1:])
    return _cmd_pdf(argv)


if __name__ == "__main__":
    sys.exit(main())
