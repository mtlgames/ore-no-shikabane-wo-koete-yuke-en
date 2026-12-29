# Phase 7 checklist

`tools/phase7_check.py` fails while a box here or in `polish.md` is open. Background for each item: `re/english.md`.

- [x] Room for the longer text: stubs and per-module banks (`tools/textbank.py`, `tools/asm/bank.asm`).
- [x] Proportional font and every redrawn picture but the credits and print plates go into the build (`tools/insert.py`).
- [x] Home command menu: window widened to 176 px (`insert.WINDOWS`), seen on screen.
- [x] Look at every other menu for wrapped rows like the one the command menu had. Also fixed: the errand's equip
  report (one item a line, six rows), the load prompt. To compose a row for its real window, add it to
  `wider-cells.tsv` under the first id that holds its Japanese (`batches.index()`).
  Clan → member → Gear ("Equip Gear") was broken (names wrapped in 96 px cells) and is fixed and seen: slots and
  candidates in one column (`insert.gear_screen`; DUEL's and CMDMOD's copies unseen). No warp reaches it, so look at
  other screens behind the warps the same way: Spells, sortie preparation (Profile/Prepare/Pick Items/Equip Best),
  the sell list, training goals (`CMDMOD_00010C`), Union, the clinic.
  Done on 2026-12-30 (real save, `explore.py` scene `save`): **cursor menus** (only the first line's leading blank
  was padded, so entries below it couldn't be selected: errand Sell, the Clan menu's Prepare..Rearrange; `engtext`
  pads every line and pins columns with `{x:NN}`, `tests/test_cursor.py`); sortie party pop-up (window 232 px,
  narrow row); Profile/Prepare/Pick Items/Equip Best; errand sell categories, list and bag/storehouse count;
  Spells with its training-goal panel; the clinic.
  Also done (2026-12-30): Rearrange (its stat panel wrapped: `{x:24}Speed`), the Union popup ("List of Gods" takes
  the narrow font), the rite's member and god lists, the shop's buy list and compare strip (`Atk`/`Def`/`Spd`, D22).
  The spell grid's dim names are the original's colours (seen on the Japanese disc with `work/qa/p7/jp.mcd`).
- [x] Typing speed: `{pause:NN}` is a rate, and it was scaled the wrong way (`engtext.faster`).
- [x] Save and load: the card header's title stays Japanese (`textbank.CARD`); a Japanese disc's save loads.
- [x] Card header: the campaign title is the family name in full-width letters (`bank.asm`'s `card_name`); the game
  name stays Japanese (D20).
- [x] Other strings code copies byte for byte instead of printing (stubs break them). The receivers of the stubbed
  `sjis` literals are the printer (`8001E418`), the debug `FntPrint` wrapper (`8001DCD0`), the movie, dungeon-label and
  name-entry routines already patched, and one per-character reader: `TITLE`'s halt screen for a modified console
  (`800C8174`), now short full-width English in place (`textbank.FULLWIDTH`; no emulator run shows that screen). The
  other callers of the BIOS kanji font (`MAIN` `800EB2BC`, `TITLE` `800C4FA4`) read save data.
- [x] Family and member names: stored in the 6-byte fields (`tools/namecode.py`, `re/english.md` §Names); seen in a
  new game, its save and the load screen.
- [x] Name widths. Test with the widest pool names planted in a warp: `tools/debug/longnames.py SCENE..` (shots in
  `work/qa/names/`). Done and seen: clan headers (family list, tree, album records; photos unseen), family list rows
  (and `YOSHI`'s copy, unseen), battle panel (narrow names, window 232 px), tree "To <name>" box, the tree's name copy
  that stopped after 5 bytes; tree portrait labels, 48 px (a name too long is drawn with its letters a pixel closer,
  `bank.asm`'s `space_wrap`); tournament bracket team names (windows widened, narrow font); a space after "Your
  surname:" / "Your given name:"; `MAIN`'s member cards (name and age in the narrow font, `insert.PATCHES`; Vigor and
  Loyalty as `Vig`/`Loy`, D23; those two pages unseen) and the sortie pop-up's 48 px name labels (same as the tree's).
  The clan roster `KOSIN_00075C` was checked with the widest names: the age column is clear of them.
- [x] Latin name entry in place of the kana pages and kanji search (`re/english.md` §Name entry): seen in a new game
  (long surname, Delete, Auto, intro) and in `MAIN`'s copy.
- [x] Check the warps' default family (桝田, 省治, ...): the developer's names, hard-coded in the warps only; a real
  new game takes them from the English pools (seen with `work/saves/en_newgame.mcd`).
- [x] Values filled in at run time that push a line past its window: the printer wraps at spaces at run time
  (`bank.asm`'s `space_wrap`, `tests/test_wrap.py`): at each space it measures the next word, the `14`, `13`, `18`
  inserts and stubs included, and starts a line there if it won't fit. A line too many scrolls the window, as the
  game's own per-glyph wrap already did.
- [x] Stat panels: columns and header grids moved for word labels. The status screen is done; the other `panel` rows
  (battle, training goals `Heart Now ...`, equipment change `Vigor <n>→<n>`) have not been seen. The composer no
  longer wraps them or fails on their width, so each needs looking at on screen. Done since: the status screen's
  Heart/Mind/Body by element table (`engtext.aptitudes`, seen). Seen since and right: the member stat panel
  (Rearrange), the training-goal table (Spells), the Equip Gear stats, the battle panel. The `X→Y` change rows
  (`CMDMOD`, the dungeon camp's "Health Changes if Raid Continues") are **checked by measurement only**: no warp or
  walk reaches them (the month's clock does not run while the party stands, and walking brings battles). In the
  288 px window the second column (`{x:1E}`, 120 px) ends at 218 px at three digits; the heading was 128 px, past the
  column, and is now "Now→If Continued" (110 px). Look at it in phase 8 if a playtester reaches a month's end there.
- [x] Cursor pointer over the entry before it ("Yes" under the pointer on "No"): a blank before a later `{c06}` mark
  now gets its 16 px (`engtext.mark_room`; seen on the new leader's confirmation).
- [x] Dungeon loot reel (dungeon1 warp, keys `up up`): names take the narrow font (`insert.reel_names`), "Camphor
  Domaru" seen whole. The slot shows about 84 px and cannot widen (three span the screen): a longer name is clipped
  at the slot's edge (`bank.asm`'s `reel_clip`; it used to wrap and shift the rows below) and a window over the reel
  lists the three rewards in full (`reel_full`, seen with `STRESS_ITEM=1`; D24).
- [x] Wider cells: every row of `wider-cells.tsv`, and the month, album list and location budgets. Done: the god
  list (`KOSIN`, seen; `YOSHI`'s copy, unseen): names in the narrow font, cost column at `x:20`, windows 184 px.
  `MAIN_00DD44` needs nothing more (the battle panel's narrow names fit 56 px).
  Also done: the status screen's equipment and technique page (seen: window 210 px, second column at x 96,
  `bank.asm`'s `panel_wrap` squeezes what is too wide). It is now two pages, names then arts, each with the whole
  row (`insert.gear_pages`, both seen with `STRESS_ITEM=1`; D24). Each screen has its own measured limit
  (`engtext.BOXES`, `tests/test_displays.py`).
  Item name cells: every list seen with the longest name in every row (`STRESS_ITEM=1 tools/build.py`, never ship it):
  the storehouse's two columns now take the narrow font (`bank.asm`'s `wide_row`); shop buy, sell and gear fit.
  Family photo title: window 160 -> 224 px, narrow (not seen: no warp's records hold a photo). Location box: it is
  anchored at the right (`x` 3FE0) and sized from its text, so a 216 px name grows leftwards, clear of the dial.
- [x] Status table: the Heart/Mind/Body page's first column was drawn under its numbers (the leading-blank padding
  also hit this placed layout); fixed and seen, `tests/test_placed.py`.
- [x] Credits roll: the `credits` strips are in the build (`tools/creditroll.py`; drawn at half width, which the game
  doubles) and the whole roll was watched on the `credits` warp.
- [x] Print plates (`gfx_faces.patched`) into the build.
- [x] `MARS.STR`, the boot logo sting: its Japanese design credit is re-encoded in English (`tools/marsmovie.py`,
  frames 14-49). `ALOGO.STR` holds only the kept Alfa System watermark (D13).
- [x] Redraw borders: `tools/borders.py`, exceptions in `docs/re/graphics.md` §Redraw borders.
- [x] Look on screen: tournament title (each sprite shows one cell of a 32 or 40 px strip: redrawn as two lines cut
  into those cells, `gfx_banners.title_card`; seen), title-menu labels (seen, legible; thin at this size), button glyph
  space on Status and Switch (seen, fine).
- [x] Writes outside the allowed ranges: `tools/writes.py` (in the phase check). It found text written into
  `DUEL.DAT`, `GOZEN.DAT` and `OPEN.DAT`, which had also pointed those modules' banks at the wrong place. Since the
  phase review it holds every build step to its own places (`journal.py`), fails on two steps changing one byte, and
  checks the built disc: files, pictures against the redraws, every string through its stub and bank, name pointers,
  leftover Japanese (`jp-left.tsv`), measured boxes (the review's faults: the credit repack zeroed `END.BIN`'s bank,
  name repointing wrote into a picture).
- [x] Second review (2026-12-30): typed names up to 25 letters are accepted and whole on every screen (two tiny
  rows, D25); every module's bank carries the unit table; `check.py` builds a fresh disc and verifies it (file sets both
  ways, every untouched byte, `jp-left.tsv` bound to single runs, a pointer-filtered kanji pass); rows sharing Japanese
  must share English.
- [x] Remaining kana in the compact alphabet on screen (rows with no `en`): none reachable. The shown rows without
  `en` are 271 of `TITLE`'s kanji search (the Latin keyboard's code lies over it, as for `MAIN`'s rows in
  `keep_jp.txt`) and one stale EXE copy (`SCPS_100_0BDC30`).
- [x] Look through every warp of the English build (`work/states/` proof shots) for garbled or cut text. All 56
  were looked through again on 2026-12-29 after the polish edits; the open faults below are all they showed, besides
  the Japanese credits roll (its own box). Seen, each to fix:
  - (fixed, all ten dungeon warps seen) dungeon location box: it was sized by `strlen` of the stub, or by the
    Japanese byte count in the code (`insert.MEASURED`, `insert.relabel`, `bank.asm`'s `measure`). The same measure
    now sizes the pop-ups at MAIN `800E98F8`, TITLE `800C35E0`, MAIN2 `800C75A4`: no warp shows those yet;
  - other windows may carry a Japanese byte count in the code the same way (look for `addiu a1, zero, N` before a
    window call);
  - (fixed, seen) god list heading: the column moved left (`{x:NN}` may now differ from the Japanese);
  - (no fault) god list: the `氏神７`, `氏神４` entries are the warps' developer data; a real new game's list (loaded
    `work/saves/en_newgame.mcd`) has none;
  - (fixed, seen) labels that open with a blank for a button icon or cursor (`Gene Info` was under the △ icon):
    `engtext.compose` pads them to the Japanese's 16 px a blank. Mid-line full-width blanks still draw 3-4 px wide:
    look for rows that used one as a column;
  - (fixed, storehouse seen; travel bag unseen) item lists: two columns (`insert.item_lists`);
  - (fixed, seen) settings: the sound value `モノラル` (`insert.SOUND`, a table the extractor misses);
  - (fixed, seen) status screen: the header's name and gender (window 96 px, narrow row: `insert.HEADER`), the age's
    units (code `16 80-82`, `vwf.signs`), and the aptitude list (panel rows were re-wrapped and printed the view's
    `/`: `engtext.layout`). The dungeon, `KOSIN` and `YOSHI` copies of this screen have the same patch, unseen;
  - (fixed, seen) dungeon month dial: Roman numerals (`gfx/labels.tsv`);
  - (fixed, seen) title menu scrolls, family tree banner, status screen headings: 4bpp pictures the phase-6 survey
    missed (`docs/re/graphics.md`, `tools/sweep4.py`);
  - (fixed, medicine list and shop buy list seen) price columns moved and windows widened (`insert.WINDOWS`,
    `PATCHES`). Still to check: the sell list, and the clan roster `KOSIN_00075C` (age column at x 64 after a
    cursor; 105 of 955 given names are over 48 px);
  - battle setup (developer screen): `Halberdier` touches `Dancer`.
  All 57 warps were looked through again on 2026-12-30 after the wide-glyph alignment: nothing new (the developer
  screen stays). Looked through once more after the last layout changes: nothing new. The clan roster
  `KOSIN_00075C` is clear with the widest names. No other window is sized from a Japanese byte count: every window
  call whose width is a count was traced (the dungeon label callers go through `insert.relabel`, the three pop-ups
  through `MEASURED`; `MAIN` `800D2060` takes cell counts from menu data, `800E5E88` a table for the market prices'
  56 px cells, whose "Charcoal" now takes the narrow font).
- [x] New-game birth date: a space after the era.
- [x] The campaign title on the new game's fire screen: it was a column of Shift-JIS glyphs (English showed as white
  blocks); now one centred line (`insert.fire_title`). The memory card header takes the family name (D20), not the
  title (`card_name`).
- [x] The other new `labels` pictures: sale banner and tournament title seen on screen; dungeon doors, records
  headings, winner stamps, art and teacher labels and spell lettering compared with their originals cell by cell
  (`gfx.py compare`; the flame sheet's clear box had cut into the fire sprites beside the lettering: fixed). No warp
  reaches those screens: **phase 8's cold-boot shot of every graphics row covers them** (not yet seen in play).
- [x] Graphics with no palette of their own: all 1,018 looked through (`sweep4.py --grey`); battle status words,
  warnings, spell-effect frames and kanji, the charm stones, a rock carving and a signpost were still Japanese and are
  redrawn (`gfx/effects.tsv`, `docs/re/graphics.md`).
