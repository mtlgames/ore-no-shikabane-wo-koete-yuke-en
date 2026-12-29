# Text engine, encoding, pointers

## Encoding (verified: decoded strings match the new-game screen, `TITLE.BIN` 0x4940)

Single-byte, with two-byte Shift-JIS for kanji. Interpreter: `print_line_one` `0x8001E884` (jump table `0x80011994`,
codes `0x00-0xA0`). Decoder: `tools/gametext.py`.

| Bytes | Meaning |
|---|---|
| `0x20-0x5F` | ASCII punctuation, digits, A-Z, drawn full-width (table `0x80011C18`) |
| `0x61-0x7E` | が..ぽ, …, braces (same table: a=が, n=で, ...) |
| `0x60` | half-width `、` |
| `0xA0` | half-width space |
| `0xA1-0xDF` | JIS X 0201 slots, drawn as **hiragana** (table `0x80011CD8`); after `0x02` as katakana |
| `0x80-0x9F`, `0xE0-0xFF` | lead byte of a Shift-JIS pair |

## Control codes (read from the handlers; arg counts verified in code, effects partly guessed)

| Code | Args | Effect |
|---|---|---|
| `00` | 0 | end of string (or return from a pushed string) |
| `01` / `02` | 0 | hiragana / katakana |
| `03` / `04` / `05` | 0 | font 8x8 / 8x16 / 16x16 |
| `06` | 0 | calls `0x800181E4(0)` (guess: stop voice or wait) |
| `07` / `08` | 1 | cursor X / Y |
| `09` | 0 | returns 3: wait for button (end of page) |
| `0A` | 0 | clear window |
| `0B` | 0 | nothing |
| `0C` | 1 | typing speed `{pause:NN}`, a rate: `(NN & 0x1F) << (NN >> 5)` per frame, one character per `0x80`; `NN >= 0xE0` is the player's setting; skipped when a flag is set |
| `0D` | 0 | newline |
| `0E` / `0F` | 1 / 0 | push colour / pop |
| `10`, `11`, `13`, `15`, `17`, `18`, `1C` | 1 | `1C` stores a byte (guess: voice sync); others call helpers |
| `12`, `14`, `19` | 0 | helpers (`19` = home, guess) |
| `16` | 1 | draw one 8x16 glyph |

Verified by disassembly in phase 4. The `18 80` before 家 in `MAIN.BIN` is a single instruction.
The handler at `0x8001EB2C` reads an unsigned byte and calls `chain_ins_name` at `0x8001F1E8`.
Selector 80 pushes the family name at the start of the save structure, 81 uses offset 0xC,
and 82 obtains a member name through `0x80028C4C`. Preserve the selector, including 00.
The format strings use ASCII specifiers. For example, `25 64` in a printf template is `%d`,
while 64 by itself draws げ in the interpreter. See [extraction.md](extraction.md) for the codecs.

## Where the text is (verified: SJIS/kana scan of every file, `tools/sjisscan.py`)

All text is in the EXE and the `.BIN` modules, uncompressed, NUL-terminated. About 8,000 distinct candidate strings and
38,000 Japanese characters before the extractor removes noise (the scan reads kana bytes as half-width, so treat the
counts as rough). Biggest: `MAIN.BIN`, `TITLE.BIN`, the EXE (item, god and monster names), `BTL.BIN`, `OPEN.BIN`,
`GOZEN.BIN`, `FIELD.BIN`. The nine `DMAP*.BIN` modules repeat most of each other's strings.

## Recon scan

File offsets of the dense clusters (15+ strings within `0x200` of each other) from the recon scan; a guide to where the
tables are. The [phase 4 ranges](../../tbl/coverage.tsv) supersede these estimates, including the
false positives in compressed graphics. Packed spell and deity records also have inline fields.

| File (`work/dat/`) | Ranges |
|---|---|
| `ORE2/MAIN.BIN` | 0x59-0xbbe8, 0xbf4b-0xcd40, 0xd1e2-0xf4f2, 0x11d43-0x14722, 0x166b5-0x199c5, 0x74b53-0x75489 |
| `ORE3/TITLE.BIN` | 0x38-0x3046, 0x40c4-0x5023 |
| `ORE3/BTL.BIN` | 0x14-0x26ea, 0x1c410-0x1ff94 |
| `ORE3/OPEN.BIN` | 0x3-0x116e, 0x21a30-0x247e7..0x2540d |
| `ORE2/GOZEN.BIN` | 0x20-0x366c, 0x65090-0x668f3 |
| `ORE2/FIELD.BIN` | 0x85-0x6c9c |
| `ORE1/DMAP1.BIN`, `BTLMOD.BIN` | 0x20-0x39fd (same block), `DMAP1.BIN` also 0x67077-0x88214 |
| `ORE2/MAIN2.BIN` | 0x5d-0xbcd1, 0x2a8aa-0x2ae95 |
| `ORE3/DUEL.BIN` | 0x10-0x3614, 0x61fe8-0x63499 |
| `ORE3/END.BIN`, `DINTER.BIN`, `INFO.BIN` | 0x3-0x1852, 0x28-0x975, 0x3-0xe30 |
| `ORE3/YOSHI.BIN`, `ORE2/KOSIN.BIN` | 0x1e-0x1606 and 0x366ab-0x36fe1; 0x30-0x652, 0x208a6-0x39ded |
| `ORE1/CMDMOD.BIN`, `DEVMOD.BIN` | 0x73b-0x1bf4, 0x11fe7-0x1291d; 0xd7b-0x8568 |
| `SCPS_100.74` | 0x287c-0x6c8b, 0x45ea7-0x48880, 0x513a0-0x522e7, 0xa8bb0-0xaae9b |

## Pointers

Module strings are referenced by absolute 32-bit words (verified for the base, see `disc.md`); `lui`/`addiu` pairs are
also expected. Find every reference with `disasm.py xref` before moving a string.

## Fonts

| Font | Where | State |
|---|---|---|
| 8x16, 1bpp, codes `0x20-0xDF` (`moji816_put`) | EXE `0x80048F48`, 16 bytes a glyph | verified (rendered) |
| 16x16 | BIOS kanji ROM (`Krom2RawAdd` `0x80041ACC`), with about 150 custom glyphs listed at `0x80048804`, bitmaps at `0x80049B4C` (32 bytes each, 16 rows, little-endian) | verified (rendered). ①–⑦ and the box-drawing symbols are small kanji for the stat panels (`engtext.KANJI`) |
| 8x8 (`moji88_put`) | not located | - |

The 16x16 routine (`0x8001B5B4`) and the glyph lookup (`0x8001B960`) both have hook pointers (`gp+0x128C`, `gp+0x1288`).
In the 8x16 font, `a-z` are redrawn as voiced katakana and `0x80+` holds frame pieces: an English build needs its own
lowercase there. Dialogue uses fixed 16x16 cells, so English needs a narrow or variable-width font (phase 5 decision).
