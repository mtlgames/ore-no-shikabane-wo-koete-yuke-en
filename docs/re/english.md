# The English side: font, translator form, limits

State: the font patch and the text tools are tested offline (`tests/test_english.py`) and seen in the game on a pilot
disc (`pilot.md`: a voiced talk, the home dialogue, redrawn pictures). Nothing is in the real build yet: that is phase 7.

## Proportional font

`tools/vwf.py install(exe)` writes `tools/asm/vwf.asm` and the glyphs over the game's 8×16 ASCII font at `0x80048F48`
and its dispatch table at `0x80011994`. Two fonts, both Ark Pixel: 12 px (normal) and 10 px, which code `04`
(`{narrow}`) selects. One byte per letter, `0x20-0x7E`, in place of the full-width ASCII; the Japanese alphabets of
those bytes are gone, so text left in Japanese (`script/keep_jp.txt`) has to be off the screen or in Shift-JIS.

## Translator form (`en` in `script/*.json`)

`engtext.view(row)` shows the Japanese in it, `engtext.compose(row, boxes, en)` turns the English back into jpcodec
source for `Codec.encode`.

| Form | Game code |
|---|---|
| `\|` | the voice sync group at that point (`1C xx`, `10 xx`, with the text speed after it) |
| running text | wrapped by the tools with `0D` for the tightest window the string appears in |
| `\n` | `0D` in a fixed layout, or `0A` in plain Shift-JIS strings |
| `{page}` | `09 0A`, or `09` alone where the Japanese has only that |
| `<s>` `<n:3>` | `14`, `13 xx` (the flag bits of `xx` come from the Japanese): filled in order, never swap |
| `<clan>` `<name:81>` | `18 80`, `18 81`: looked up by the argument, so they may move |
| `%` in a string without printf codes | byte 25 on its own |

Text speed (`0C xx`) is frames per character: scaled by Japanese characters over English characters between two sync
points. Speed changes inside such a stretch are dropped, because the next sync point brings the text back in time.

## Limits (`engtext.BOXES`, from `docs/boxes.tsv`)

Pixels per line, lines, and whether the narrow font may be used. A line is allowed at least the width of its own
Japanese (16 px a character). Reserved for what the game fills in: `<s>` and `%s` 72, `<clan>` 70, `<name:XX>` 54,
6 a digit, `{c06}` 16 (the cursor). Developer screens (`engtext.developer`) have no width limit.

A few budgets are wider than what was measured on the Japanese screens, because phase 7 widens the cell: month 52,
album list 100, location 132, item and technique names (each the narrowest screen that shows them, `engtext.py`;
`tests/test_displays.py`), and the rows of `docs/wider-cells.tsv`, each widening one display (id, box, px) only.
A name keeps the regular font only while it fits the Japanese cell (`engtext.NAME_CELL`).

Dialogue is wrapped at 272 px, clear of the wait cursor, or at the window's 288 px where a line would not fit
otherwise. **Window widths:** most windows get theirs from a constant in the code (`li a2` before `0x80021CA4`).
`tools/windows.py` pairs each with the strings printed in it and fails when a line is wider; after a text change run it
with `--fit`, which rewrites `tools/windows.tsv` (the build applies it; windows with other instructions are in
`insert.WINDOWS`). `docs/windows-ok.tsv` lists the pairs that only look too wide. It cannot see widths or strings that
come from tables (293 windows of 1,052): the scene tour shows those.

**Menus:** the pointer stands in the 16 px left of a cursor mark (`{c06}`), and up and down move between marks at the
same x, so `engtext.MARKS` places the marks of menus whose rows are printed one by one. The highlight copies the
entry's pixels in whole 4 px words over the width the code gives for the Japanese; `vwf.asm`'s `mark_width` measures the
English instead. Boss title cards are centred by `engtext.centre`.

A name longer than the reward reel's slot is clipped at its edge (`reel_clip`; wrapping shifted the reel's stops) and
listed in full in a window over the reel (`reel_full`, closed by `reel_close`). The status screen's gear page is two
pages, names then arts (`gear_print`).

## Room: stubs and text banks (`tools/textbank.py`, `tools/asm/bank.asm`)

English is about 1.6 times the Japanese in bytes; some 20,000 rows do not fit their place. Nothing moves a pointer:
a long string leaves a stub in its own place, and the interpreter follows it as it does a name insert.

- `1B a b c 00`: the English lies in the unused tail behind another stub of the same file.
- `1A x y 00`: it lies in the module's **bank**, appended to the module file, copied after the load to the top of the
  module's data heap (`0x801E0000` down; `0x801D0000` for `END`, which keeps a second heap there). `InitHeap_dat` is
  hooked to end the heap under it. The archives are laid out again (`oredat.repack`); the game finds files by name.
- `sprintf` follows a stubbed format string. `strcpy` and `strcat` just carry the stub. `strlen` sees 3 or 4 bytes, so
  where the game sizes a window by it the call is redirected to `measure` (drawn width in 8 px cells,
  `insert.MEASURED`). Some dungeon labels had the Japanese byte count in the code instead (`insert.relabel`).
  The BIOS string calls are A0 stubs: `strlen` is `0x800418EC` (`tools/sym.py --retail` names them one slot off).
- Hooks and the module table lie over the 35 small kanji of the 16x16 font (`0x80049E6C`), printed no more.
- EXE strings from file offset `0xA81F0` up are stale copies under the modules and stay Japanese.
- The voiced-line player (`0x8002CF98`) copies a line into a 256-byte scratch buffer first and reads its codes: it takes
  the wait `09` out and asks for the button after the voice has ended. It must never see a stub (whose digits may be
  `09`) or packed text, so its scratch allocation is hooked (`speak_text`) to follow them first. `tests/test_voiced.py`
  runs it over every voiced line.
- Room above the data heap was measured with a first-month family (`tools/debug/heap.lua`, under `--debugger`):
  dungeons 45 KB (banks of 38 KB), `MAIN` 166 KB (132 KB), `TITLE` 60 KB (35 KB), others far more. Late-game
  families load more faces: phase 8's stress saves have to run the probe again.

## Dungeon events (`tools/eventtext.py`, `tools/asm/event.asm`; verified on screen)

`DEVMOD` is the dungeon **ev**ent module, not developer code: Kitsuto's talks, the bosses, the story in the dungeons
(525 lines). A dungeon loads one of three modules over the first 180,224 bytes of its own: `BTLMOD`, `CMDMOD` or
`DEVMOD` (table at `0x80136980`, loader `0x80120C28`; `0x8012DD64` loads `DEVMOD` and calls the event function in `a0`).
The English needs 53 KB where the Japanese had 34; the region has 2.8 KB behind the module and the dungeons' banks are
full. So the lines are packed by byte pairs: code `1E`, then codes the text never uses, each standing for two others.
A packed line fills its own place and goes on, after a link code and a two-byte place, in what other lines left over.
The routine and its pair table lie behind the module and unpack a line into one of four 192-byte buffers there. If the
event text grows past the room, `tools/eventtext.py` stops the build ("does not fit, even packed").

## Names (`tools/namecode.py`, `bank.asm`; verified in a new game, save and load)

A record keeps a name in 6 bytes and a NUL: family name at save+4, head at +0xC, members at +0x12 of their record.
The game picks from the pointer tables in `MAIN` and `TITLE`, copies with `sprintf` and cuts at 6. Up to 6 letters are
stored as letters; longer names as `1D` and up to 5 unit bytes `80-FF` (romaji syllables and a few chunks, frozen
table), which the interpreter (code `1D`), `measure` and the card title routine spell out. A name ends at the first byte
below `80`, so text appended to it survives ("<clan> Blood Forever!"). No resident table of names: a save is valid on
any build with the same unit table. The decoder and `card_name` lie over 88 kanji variants of the 16x16 font that only
the Japanese kanji search offered; the unit table lies at the head of every module's bank (`textbank.HEAD`, read through
`bank_base`), so a module without a bank cannot spell a name. `textbank.names` packs the pools' strings and repoints
their tables.

**Portrait labels, 48 px:** `space_wrap` draws a pool name wider than 48 px (26 of 955) with its letters a pixel closer.
It knows a label by its width and the narrow font its format has chosen (code `04`), in any module; `MAIN`'s sortie
pop-up prints bare names, so there the module is asked. A 48 px menu in the regular font is left alone.

**Typed names wider than their cell** (D25): five units spell up to 25 letters (127 px in the narrow font), past every
cell. `tiny_fit` compares the name's narrow width with the window it prints in (48 px labels: more than 48 after the
1 px tightening; 96, 184, 232 px: 58; others: 72, so no pool name is ever affected) and `tiny_draw` prints it in two
rows of 3x7 letters (`tools/tinyfont.py`), at most 45 px wide, as 8 px glyphs of the unused slot `7F`. `space_wrap`
measures the same way, including code `18` names read from the save (`82`, worked out by the game, stays an estimate of
54 px). `tests/test_tiny.py`; on screen: `tools/debug/longnames.py --custom SCENE..` (tree, sortie pop-up, family list,
status header, battle panel and message, clan headers seen; `LONG=custom` with `explore.py`: member cards, Equip Gear and
a line of dialogue seen).

The memory card title is built by a converter copied in `MAIN`, `TITLE`, `END`, `YOSHI`, which wants Shift-JIS; all
jump to `card_name` now, which writes the title's first word (the family name) in full-width, 11 characters at most.

## Name entry (`tools/nameentry.py`, `tools/asm/entry.asm`; seen in a new game and in `MAIN`'s copy)

The screen is in `TITLE` (family names, entry `800C2F08(dest, random names, prompt)`) and in `MAIN` (births and renames,
`800E9248`); the routines behind it are the same code `0x26318` apart. Its menu reads 123 / ABC / abc / Auto / Delete /
Clear / Done: the first three open grids through the kana grid's routine (cells: 2 bytes each, grid string of
`{c06}letter` and two spaces). Typing edits a buffer of plain letters (`typed`, up to 25, the longest five units
spell), drawn as typed (in the narrow font past 88 px; the prompt window is 8 cells wider than its prompt), so a
half-finished unit is never refused and Delete removes one letter; Done encodes it into `dest` in the stored form and
refuses, with the error sound, a name 5 units cannot spell. The buffer is reloaded from `dest` on opening, Auto and
Clear (`tests/test_entry.py` types every pool name in both modules). The code lies over the kanji search
(`800C3880-800C4040`), which nothing reaches now.

Traps: the prompt is compared with "あなたの" to pick the surname's menu (patched to compare addresses); the random
pick printed `%s` and two full-width blanks cut at 6 bytes (patched to `%s`: after a coded name the blank's `81` read as
one more unit). `tools/debug/entry.lua` opens `MAIN`'s copy from a `home` state.

## Movie captions (`insert.captions`, `bank.asm`; seen on the `movie_*` warps, which are `DINTER`)

`OPEN` and `DINTER` print their own captions, not through the interpreter. They fetch glyphs with `moji816_getfont`
(`0x8001B54C`; `vwf.asm` supplies it, row 15 blank), centre at 8 px a byte and advance 8 px. So a stub there is printed
as garbage. The module's setter now calls `cap_set` (follows `1A`/`1B`, centres by the real widths) and the glyph
printer's epilogue calls `cap_advance`. The printer uploads 24-bit pixels, which start on even columns only, so
advances are rounded up to even (the widest line is 306 px). Not yet seen on screen: `OPEN`'s own movie, which plays
after the name entry. Its code is the same.

## Layout (`tools/engtext.py`, `tools/windows.py`; seen in the scene and stress tours)

- **Windows:** the code opens each window with its own constant width. `tools/windows.py` reads every call and the
  strings printed after it (`tools/windows.tsv`), and `insert.WINDOWS` widens those narrower than their English.
- **Run-time wrap** (`space_wrap`): a line past the window breaks at the last blank. The script's blank is `A0`, names
  and game formats hold `20`: both count. A line that wraps in a one-row window scrolls and ruins textures, so a list
  row must never wrap.
- **Columns:** values after a label stand at `{x:NN}` stops (4 px units): `STOPS`, `NUMBERS` (only before a number),
  `MARKS` (cursor marks), `WHOLE` (rows laid out as one table). Up and down in a menu move between marks at the same x.
- **Numbers:** the proportional digits are equally wide, and the padding blank before a number is as wide as a digit.
- **Room for icons:** full-width blanks at the start of a Japanese label are room for a button or the cursor; the
  English gets blanks of the same width. The list formats keep a full-width blank for the line height.
- **Centred texts:** boss title cards, the curse after Shuten Doji and the notice after the logos (`centred`).
- **Names in narrow cells:** `NAME_CELL` gives the widest a spell or item name may be per kind of list.
- **Credits** (`tools/creditroll.py`, `tools/gfx_credits.py`): the roll is a script at `END.BIN` file offset `0x489d0`,
  722 rows of (u16 image, s8 command, palette), image = pack * 256 + entry, over two offset-table packs at `0x49d04` and
  `0x779ac`. The game draws every strip at twice its width, so letters are fitted to whole columns of the half width.
- **Pictures** go back with `gfx.pack` at every offset in `gfx/manifest.tsv` (`copies` too), the prints with
  `gfx_faces.patched`.

## Columns the code prints (verified on screen)

Rows of numbers are formats in the module's data, not text. Theirs follow the widths of the Japanese words, so each has
English columns in `insert.py`: `GAINS` (after a battle), `APTITUDE` (a ring's effect in Equip Gear), `MARKET_ROWS` (the
broker's prices, one format a half), `GEAR_LIST`. Text rows get theirs from `STOPS` and `NUMBERS` in `engtext.py`.
The item list has one format per number of columns, and the one for a single column prints a price. Equip Gear's list has
one column in English, so it needs a row of its own: with the shop's, each price wrapped and every icon slipped down a line.
No width check sees such rows, nor a window filled by another function than the one that opens it: walk the screen, or
read `tools/windowseen.py report` (each print with the window it went to, and the windows no walk opened).

- **Party panel** (camp, tournament, month's end; left and right turn its pages): rows of 208 px. Its gear page is one print
  for weapon and armor and one for helm and accessory; in English the first two have a row each (`insert.PATCHES`, "The gear
  page of the party panel"). Its four icons are sprite frame 0x13 of the module: four records of 16 bytes that start with
  x and y, found by searching for their places (104, 16). It holds a helm of 84 px and an accessory of 92.
- **Battle lists:** items, gear and spells stand in as many columns as the English allows, with the icon at a fixed x and
  the name after a blank `A0`; the page arrows' place follows the number of columns (404 - 64 per column).
- **Battle status and prizes:** `PANEL_CALL`, `PANEL_GEAR` and `PRIZE_ROW` (two columns of 144 px instead of three of 80).
- **Camp menu:** `CMDMOD` in a dungeon, `CMDMOD2` between tournament matches. Many of the second's rows have no `same`
  link, so a table of ids in `engtext.py` needs both.
- **World map** (`FIELD`): the menu of a place, its beaten oni (formats at `0x490` and `0x4D0`, headings are sprites at
  `0x20FE2`) and its treasures. A font code holds from one print to the next within these pages.
- **Wrap:** the blank before a word is 4 px in the wide font and 3 in the narrow one; counting 4 broke rows that just fit,
  and a one-row window then showed only its last word.

## Movies

`OPEN.BIN` plays `ORE1.STR` and `ORE2.STR`, `DINTER.BIN` plays `ORE3-5.STR`, and both draw their own captions over
them (110 entries, window `caption`), so the translated script is the subtitle track. The element clips (`HI`, `KAZE`,
`MIZU`, `TUCHI`, `HONOO`) and the logo clips have no speech. Verified by the file names inside the modules and the
caption strings, and all 110 captions were compared with frames and sound (`scenes.md`). A caption lasts until the next
one: `tools/captions.py pace` lists those above 15 characters a second and fails above 17.5. Run it after any change to one.
