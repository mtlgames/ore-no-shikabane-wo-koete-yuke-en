# Phase 7 checklist

`tools/phase7_check.py` fails while a box here or in `polish.md` is open. Background for each item: `re/english.md`.

- [x] Room for the longer text: stubs and per-module banks (`tools/textbank.py`, `tools/asm/bank.asm`).
- [x] Proportional font and every redrawn picture but the credits and print plates go into the build (`tools/insert.py`).
- [x] Home command menu: window widened to 176 px (`insert.WINDOWS`), seen on screen.
- [ ] Look at every other menu for wrapped rows like the one the command menu had.
- [ ] Home greeting on the English disc finishes later than on the Japanese one: at frame 6300 of the `menu_save` warp
  it was still typing, in the Japanese run it was done by 6000, and in one `home` run it stood at "this mon" from 6800
  to 6830. So the warp's first press lands during typing, the menu routes miss their item, `menu_save` writes no save
  and `check_debug.py` on the English disc fails its save load (56 of 56 scenes boot). Find out why first (voice sync
  groups against the scaled pauses, `engtext.compose`; or a stall in the stubbed string), then fix the text or the
  warp's waits. `warp.lua`'s waits must keep passing on the Japanese disc (phase 2's check).
- [ ] Family names (14 letters) and member names: buffer sizes, storage, surname window, family tree.
- [ ] Latin name entry in place of the kana pages and kanji search. Until then every name on screen is Japanese.
- [ ] Values filled in at run time that push a line past its window.
- [ ] Stat panels: columns and header grids moved for word labels.
- [ ] Wider cells: every row of `wider-cells.tsv`, and the month, album list and location budgets.
- [ ] Credits roll: draw sizes and positions in `END.BIN`, then the `credits` pictures into the build.
- [ ] Print plates (`gfx_faces.patched`) into the build.
- [ ] Redraw borders: `rectcover.py --new` over the redraws, exceptions written down.
- [ ] Look on screen: button glyph space on Status and Switch, tournament title, title-menu labels.
- [ ] Writes outside the allowed ranges: a test that compares the built EXE and modules with the originals and admits
  only text places, the pictures, the font and the hooks (`romdiff.py`).
- [ ] Remaining kana in the compact alphabet on screen (rows with no `en`): they now draw as small letters.
- [ ] Look through every warp of the English build (`work/states/` proof shots) for garbled or cut text.
