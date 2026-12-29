# Marker disc and English text windows

Run `python -X utf8 tools/marker.py check` from the repository root. It builds
`build/marker/oreshika_en.cue` and its BIN, unpacks the result again and compares the
EXE and every edited overlay with staging. It runs a title smoke test, interpreter
probes, the 56 cold boots and the skill's width check. `build` stops after readback.
`boxes` repeats the width check against the existing export and shots. The normal
and identity builds still use the unedited source.

## Finding a string

The outputs below are under `work/qa/marker/`. They can all be regenerated.

- `ids.tsv` maps a case-sensitive code such as `CJ2` to a script ID such as
  `MAIN_011F80`. Use the first column for lookup. Very short fields only show
  one or two characters. Brackets appear when five bytes are available.
- `excluded.tsv` records unchanged data, control sequences, console messages and
  diagrams. For example, MAIN 0x17CD4 places twelve coloured element symbols in
  a vertical strip. Replacing them with letters broke the panel. The icon art
  belongs in the [graphics survey](graphics.md).
- `text.tsv` lists the source, projected to visible text, once per assigned
  window. `#2`, `#3` etc. identify other placements of the same ID. The last
  column tests the identifying code. The deliberately long filler on disc
  exposes clipping, wrapping and overlaps. It is excluded from that column.
- `observed.tsv` links complete bracketed codes seen at the renderer to their
  frame, RAM address, window and cursor. `PROBE/log.txt` also has partial runs,
  with the probe name in place of PROBE. A colour change, variable, voice cue
  or newline may split a code. A RAM address may point to a scratch copy.
- `tour/SCENE.png` is the marker proof for a scene. The viewer scene normally
  reads external Japanese strings from the original unpack. The `glyphs` and
  `pages` probes instead supply ASCII directly through its message records.

### Storage decision

The marker preserves each NUL, control and argument byte (including zero),
printf field, padding byte, record size and address. It fills the available
text bytes in sequence, including both bytes of a former kanji. The marker
does not depend on guessed overlay load bases. It keeps repeated archive
members identical and leaves the shared Japanese script files alone.

For insertion, use the original byte limits for fixed records and start with
in-place text everywhere else. The visual budget can be larger than the source
allocation. A six-byte spell at EXE 0x45EA8 has a seven-byte field including
its terminator. It cannot grow into its stats. Flag over-budget English for
engine work. Validate the actual reader and any fixed-size temporary copies
before relocating a pointer string or widening a record. Do not write to all
the candidate sites in `ptr`.

## Verified renderer

The resident dispatch table at 0x80011994 already has a special case for byte
60. It calls `moji816_put` at 0x8001B2F4 with a hardcoded comma. The marker
redirects printable ASCII 20–7E there and puts a NOP in the JAL delay slot at
0x8001EB98 so a0 keeps the dispatched byte. The routine advances 8 pixels.
It reads 16 scanlines per glyph at 0x80048F48. `tools/halfwidth.py` supplies
the missing glyphs and leaves one column free on their right. The hook adds
no executable payload or heap allocation. ASCII now overrides the font
controls, including the tiny font. Recheck tiny labels during insertion.
Original compact kana in those slots are incompatible with this patch.

`tools/debug/windows.lua` under `--debugger` logs runs at 0x8001EB94. The next
byte pointer is at 0x8008F6B8. The window at gp+0x11B0 has limits at +1C/+1E,
cursor at +24/+26 and flags at +2C. The check at 0x8001AF24 wraps before
an 8-pixel advance would exceed the horizontal limit. A typical dialogue
trace is 292×52 starting at (4,4), leaving 288×48 pixels. The two-page probe
fills both upper lines to 36, then tests 34 and 33 on the bottom line. The
wait icon occupies the last 16 pixels. Use 34 for uniform wrapping.
`glyphs/final.png` shows all 95 printable characters, two spaces and a final M.

DINTER has a separate movie path. A 39-cell line in a 65-byte two-line
caption reaches x316 in `captest/final.png`. Keep its explicit LF. The retail
credit roll draws strips. To see the optional text version the probe schedules
0x800BC1AC through the END task launcher instead of 0x800BBABC, in RAM only.
Its 316×268 scrolling surface uses x12 for roles, x96 for most people and
x68 for company lines. Both versions are in scope.

## Applying the measurements

[boxes.tsv](../boxes.tsv) records 8-pixel cells, row limits, proof paths and
the pixel intervals used. Intervals exclude the right endpoint. `self` means
the common renderer can advance to a new line. A one-row field still has to
fit its column. Preserve the grid, cursor stops, per-option boundaries, and
number of rows even if the enclosing window is wider. The name screen and
home grid need more space for English commands. Avoid shortening names.

`tools/marker_windows.py` assigns layouts using record columns, text pools,
controls and specific IDs. For example, the reward reel, inventory grid and
detail view share item names. The 28-byte records starting at EXE 0x42038
and 0x42C44 carry name, reading and effect pointers at +0, +4 and +8. The
12-byte collectible records at 0x42770 have the first two. The item detail
shot shows the name and reading on row one, effect on row two.

The gate covers the extracted inventory and measured layouts. Group assignment
outside the traced samples is inferred. Verify it as more routes become
available, especially the mixed battle pools, debug lists and later months.
An empty first-month list cannot establish the width of its contents.
The projection uses provisional allowances for names, numeric fields and
substitutions. At translation time expand each variable to its widest actual
value, use the English column in place of the marker code and check row count,
page count, byte capacity and cursor offsets separately. Marker success does
not certify translated line fit, graphics coverage or a playthrough.
