# Source script

Run `python -X utf8 tools/extract.py check` from the repo root. It verifies the disc hash, unpacks a temporary
tree, checks the 284 archive members including equal-content checks for reused filenames, then decodes and
re-encodes each string, including its terminator. It compares every source field and range against the
committed JSON and [coverage ledger](../../tbl/coverage.tsv). The check leaves translations alone.
The `dump` command writes a new script. It refuses to overwrite the existing files unless given
`--force`, which discards edits. Both commands take `--lang` (default `en`).

## Verified layout

The 29 banks hold 27,190 rows and 531,265 bytes of strings. Counting all nine occurrences of BTLMOD
and four of CMDMOD gives 33,464 physical strings. The ledger uses hexadecimal half-open file offsets.
For every span, text bytes (including NUL), numeric or resource data, RAM pointer words and padding
sum to its length. Its digest pins the ordered IDs, capacities and kinds. See `tools/textrefs.py`
for the read-only sections and `tools/textlayout.py` for the mixed tables, map-specific text islands
and fixed fields. Code, font maps, pixels and audio lie outside the script.

- Most strings start on a word boundary. Consume control arguments before looking for NUL and then
  align to four bytes. For example, the byte after the NUL in the last FIELD string begins the
  discarded padding `50 6F 77`. Zero words and empty C strings have no glyphs to translate.
- The EXE has 87 spell labels at 0x45EA8 (stride 40, seven bytes including NUL) and 109 deity names
  at 0x47294 (stride 48, 13 bytes including NUL). Both are inline. The nearby numeric fields and
  the item stats between small-data strings are excluded. The keyboard legends are a packed list
  in MAIN and TITLE. Keep the cell boundaries when replacing the keyboard.
- Two additional MAIN menu labels at 0xB308C and 0xB3098 have MIPS references near 0x373B4.
  YOSHI has adoption messages at 0x4D86C and 0x4D8C4. They sit beyond the initial read-only strings.
  So does one courtesan line, INFO 0x3BDDC (shown from code at 0x403C when a woman heads the clan) with a copy at
  MAIN2 0x65484. A sweep of every pointer and `lui` pair of the original files (2026-12-30) found no other.
- The battle overlays contain short numeric tables that resemble formatting commands. For example
  DMAP1 0x33F4 and 0x33FC are separate eight-byte records. The next string starts at 0x3404.
  The similar data at 0x34B4 ends just before a printf template at 0x34C4.
- The recon clusters at MAIN 0x74B53, CMDMOD 0x11FE7 and YOSHI 0x366AB start with identical
  image bytes. The clusters at MAIN2 0x2A8AA and KOSIN 0x208A6 likewise repeat binary data.

## Rows and references

IDs use the bank and a six-digit file offset. `max` counts bytes before the terminator and excludes
alignment padding. It gives the original in-place limit. Pixel widths and boxes still need measurement.
Use `status=todo` for translation, `copy` for a known overlay copy with `same` pointing to the source ID,
and `data` for control-only layouts, ASCII file keys, save signatures and diagnostics. Give an individual
copy its own translation to override the link. Unrelated occurrences of identical phrases retain separate IDs.

In `ptr`, `pHEX` is a candidate 32-bit pointer at that file offset. `?p` flags unaligned hits, often two
adjacent instructions. `hHI+LO` locates the LUI and the instruction using its register. A bank prefix
identifies references into the resident EXE from other modules. A missing direct reference is possible,
for instance for an indexed list. The scanner assumes 0x800B5908 for DUEL and 0x800B79F0 for the
other overlays based on reference density. Validate any proposed writes by inspecting the code and RAM.
The EXE overlay uses the EXE file mapping. Some apparent interior references there come from the
0xC88xx numeric records. The load at 0x36EC8 reads the terminator of the ASCII directory key at 0x810C.

## Source notation

The [interpreter controls](text.md) retain their argument bytes in hex. `{name:80}家` inserts the family
name before 家. `{hira}` and `{kata}` switch alphabets. `{sj}` marks a two-byte spelling of the next
character when a compact spelling exists. `[XX]` preserves an unknown byte. Keep spaces, including
ideographic spaces. Plain SJIS literals and captions use `{lf}` for byte 0A and may use a half-width
comma. The game interpreter uses 0A for `{clear}` and 0D for `{br}`. Keep printf conversions such as
`%s`, `%D` and `%3d` in argument order. `tools/jpcodec.py` uses the two EXE tables and the vendored
skill codec. Supply `literal=True` for `ascii`, `sjis` and `keyboard`.

## Independent sweep and limits

`python -X utf8 tools/textaudit.py` scans the unpacked original (`work/disc`), including all archive
members and the pixel buffers found by the LZ image scanner. It tests for matching NUL-terminated
Japanese sequences of four or more bytes before filtering covered offsets. The phase 4 sweep checked
4,324 distinct sequences across 3,329 blocks and found no uncovered copies. Its separate long-run
heuristic is noisy in pixel data, in keyboard and font order tables, and where random bytes precede a
deity name. Neither test proves visual coverage. Check the marker build for text assembled in code,
indexed suffixes, missing groups and accidental data rows. Follow the graphics survey separately.
