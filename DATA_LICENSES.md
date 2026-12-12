# Data licences

unglyph is Apache-2.0. Every glyph table it ships comes from a source whose licence allows
redistribution; nothing was written from memory. Each data file in `src/unglyph/data/` repeats its
source in a header. Sources were checked on 2026-12-12.

## Shipped

| File | What | Source | Licence |
| --- | --- | --- | --- |
| `data/nudi.tsv` | Kannada Nudi 01 e / Baraha BRH Kannada glyph table, copied unchanged | [openkannada/kannadi](https://github.com/openkannada/kannadi), `crates/kannadi/data/nudi.tsv`, commit `1a3f0b5` | MIT OR Apache-2.0 (the file's own header and the project's NOTICE.md; used here under Apache-2.0). Copyright 2026 The Open Kannada Authors |
| `data/krutidev010.tsv` | Kruti Dev 010 glyph codes to Devanagari, extracted from pass 6 of the map | [silnrsi/wsresources](https://github.com/silnrsi/wsresources), `scripts/Deva/legacy/kruti-dev-010/mappings/KrutiDev010.map`, commit `2a39449` | MIT, Copyright (c) 2016-2019 SIL International (the map itself: 2006 SIL International). Reordering rules in `_krutidev.py` are re-implemented from the same map |
| `data/bamini.tsv` | Bamini glyph strings to Tamil, the table inverted | [ag-sanjjeev/app-tamil-fonts-unicode-converter](https://github.com/ag-sanjjeev/app-tamil-fonts-unicode-converter), `src/tamilFontsUnicode.json`, key `bamini`, commit `9faf622` | MIT, Copyright (c) 2023 ag-sanjjeev |

The MIT notices above are kept in the headers of the data files and here, as the MIT licence
requires. The kannadi table was derived by its authors from the Nudi 01 e font and public
documents; per their NOTICE.md it holds no font software and nothing from ascii2unicode.

Five Bamini glyph strings that mapped to several Tamil syllables in the source (`*`, listed in the
bamini.tsv header) were dropped, so they are left unconverted.

## Looked at, not used

| Source | Licence | Why not used |
| --- | --- | --- |
| [sanchaya/kannada-font-converter](https://github.com/sanchaya/kannada-font-converter) | GPL-3.0 | Not compatible with redistributing under Apache-2.0. No table, code or test string was copied. |
| [aravindavk/ascii2unicode](https://github.com/aravindavk/ascii2unicode) | GPL-3.0 (its COPYING; GitHub shows no licence) | Same. Its `tests/` data is GPL-covered too, so it is not used as test data. |
| SIL wsresources, Kannada and Bamini | n/a | The repository has no Kannada or Bamini legacy mapping. It has Kruti Dev 010 (used) and a Tamil WinScript map (a different font). |
| kannadi test fixtures (`tests/fixtures/*.tsv`, `corpus/`) | "No licence stated" (excerpts of Karnataka government pages) | Not redistributable by us; not copied. |
| KovaPDF/krutidev-unicode, aparsoft/lipi (MIT) | MIT | Usable, but SIL's map was chosen as the primary Kruti Dev source. They are not included. |

## Tests

The test suite stores no third-party data. Test PDFs are generated at test time by
`tests/conftest.py`. The expected strings in the tests are short, common words (ಕನ್ನಡ, भारत,
தமிழ்) checked by hand; they are not taken from any licensed test file. A few Kruti Dev words
(`Hkkjr ljdkj dk;kZy;`, `fgUnh`) also appear in the README of the MIT-licensed
[encoding-exorcist](https://github.com/VigneshwaranKbgv/encoding-exorcist) project; they are
single common words and are listed here for credit.

## Font names

Nudi, Baraha, Kruti Dev and Bamini are the names of their owners' fonts and products. unglyph uses
them only to say which font a PDF run is set in. No font files are included or needed.
