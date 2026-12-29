# Graphics brief - Ore no Shikabane wo Koete Yuke (PS1)

You redraw Japanese text drawn as graphics in English for a fan patch. Work only on the groups named in your dispatch,
one at a time in the order given, each one finished before the next. Do all the drawing yourself; no subagents.

## Read first
1. `work/gfx/<group>.txt`: your images, what each says, the English to use and layout notes.
2. `python -X utf8 tools/gfx.py` (prints its help: the table format) and the docstring of `tools/strokes.py` (two more
   ways to clear lettering).
3. The first group done: `gfx/areas.tsv`, `tools/gfx_areas.py`, and the results in `gfx/out/areas/`. Copy its approach.
4. `glossary.md`: names exactly as there. Files over ~4 KB must be read in parts (offset/limit).

## How it works
- Originals: `work/gfx/jp/<group>/<name>.png`. Steps: `gfx/<group>.tsv` (tab separated, header row as in
  `gfx/areas.tsv`). Draw: `python -X utf8 tools/gfx.py draw <group> [name ..]` -> `gfx/out/<group>/<name>.png`.
- To use `strokes:` and `band`, create `tools/gfx_<group>.py` holding only a docstring and
  `from strokes import draw  # noqa: F401`. A group that needs real code may define its own `draw(name, image, rows)`.
- The size and palette of an image never change; new pixels take the nearest colour of its own palette, so choose
  colours the original already uses. Black (index 0) is usually transparent in the game: keep it pure where it was.
- Atlases are cut into fixed cells by the game: every label stays inside the cell its Japanese label had.

## You may write only
`gfx/<group>.tsv`, `gfx/out/<group>/`, `tools/gfx_<group>.py`, and scratch files under `work/gfx/tmp/<group>/`. Don't edit
`tools/gfx.py`, `tools/strokes.py`, the manifest, the build, `glossary.md` or another group's files; no emulator, no commit.
Edit .py files with the Edit/Write tools, never with sed or heredocs. TSV rows keep their empty columns.

## Style
- `brush` (Kaushan Script) for calligraphy, titles and banners; `bold` (Archivo Narrow Bold) for buttons, tabs, stencil or
  gothic lettering; `ark12` / `ark10` (pixel fonts, 16 px high cell) for tiny labels where smooth text turns to mush.
- Match the original's colour, outline, glow and position. Remove lettering over artwork with `strokes:` or `inpaint`,
  not with a flat colour.
- Vertical plates: rotate the text (`rotate` 90). Full words; squeeze (`xscale`, not under 0.7) before shortening. If it
  still won't fit, use the longest wording that does and report it as LONG.
- Leave a margin of at least 2 px to a plate's edge.

## Check every image
- `python -X utf8 tools/gfx.py compare <group> work/gfx/tmp/<group>/cmp.png [name ..]` and Read it: every letter
  readable at game size, nothing left of the Japanese, no smears. Zoom small ones. Fix and redraw until it is right.
- `python -X utf8 tools/gfx.py check <group>`: 0 problems. A "bytes compressed" line means the image got more complex
  than the original: use fewer shades or a flatter fill; report it if it can't be helped.

## Report (your final message)
Per group: images done, images not done and why, LONG / UNSURE lines, new terms (`JP -> EN`), shared-code changes needed.
