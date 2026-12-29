# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/tinyfont.py` | Original 3×7 drawings made for this project, phase 7 | Project source | Yes | Typed names too wide for their cell (D25) | a-z, A-Z |
| `tools/halfwidth.py` | Original glyph drawings made for this project, phase 5 | Project source | Yes | 8×16 ASCII in the marker build | Draws lowercase, backslash, grave accent and 7B–7E |
| `fonts/ark-pixel-12px-ascii.bdf`, `fonts/ark-pixel-10px-ascii.bdf` | [Ark Pixel Font](https://github.com/TakWolf/ark-pixel-font) 2026.11.10, proportional Latin | SIL OFL 1.1 (`fonts/ark-pixel-OFL.txt`) | Yes | All English text; tiny labels in pictures | Printable ASCII only; a few wide glyphs redrawn (`vwf.OVERRIDE`) |
| `fonts/ArchivoNarrow-Bold.ttf` | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/archivonarrow) Archivo Narrow, weight 700 | SIL OFL 1.1 (`fonts/ArchivoNarrow-OFL.txt`), no reserved name | Yes, as pictures | Printed lettering in pictures, credits | Fixed weight, Latin only |
| `fonts/KaushanScript-Regular.ttf` | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/kaushanscript) Kaushan Script | SIL OFL 1.1 (`fonts/KaushanScript-OFL.txt`), reserved name | Yes, as pictures | Brush lettering in pictures | None: the reserved name forbids altered copies |

The remaining ASCII bitmaps come from the player's disc. The patch changes the dispatch table
and only the listed glyphs. There is no separate font download. See [the engine notes](re/marker.md).
