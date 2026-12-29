# Phase 7 checklist

`tools/phase7_check.py` fails while a box here or in `polish.md` is open. Background for each item: `re/english.md`.

- [x] Room for the longer text: stubs and per-module banks (`tools/textbank.py`, `tools/asm/bank.asm`).
- [x] Proportional font and every redrawn picture but the credits and print plates go into the build (`tools/insert.py`).
- [x] Home command menu: window widened to 176 px (`insert.WINDOWS`), seen on screen.
- [ ] Look at every other menu for wrapped rows like the one the command menu had. Also fixed: the errand's equip
  report (one item a line, six rows), the load prompt. To compose a row for its real window, add it to
  `wider-cells.tsv` under the first id that holds its Japanese (`batches.index()`).
- [x] Typing speed: `{pause:NN}` is a rate, and it was scaled the wrong way (`engtext.faster`).
- [x] Save and load: the card header's title stays Japanese (`textbank.CARD`); a Japanese disc's save loads.
- [x] Card header: the campaign title is the family name in full-width letters (`bank.asm`'s `card_name`); the game
  name stays Japanese (D20).
- [ ] Other strings code copies byte for byte instead of printing (stubs break them): find them among the `sjis`
  literals.
- [x] Family and member names: stored in the 6-byte fields (`tools/namecode.py`, `re/english.md` §Names); seen in a
  new game, its save and the load screen.
- [ ] Name widths: surname window, family tree, member lists with the longest names (`Shichihonmatsu`), and a space
  after "Your surname:" / "Your given name:" if the box allows.
- [x] Latin name entry in place of the kana pages and kanji search (`re/english.md` §Name entry): seen in a new game
  (long surname, Delete, Auto, intro) and in `MAIN`'s copy.
- [x] Check the warps' default family (桝田, 省治, ...): the developer's names, hard-coded in the warps only; a real
  new game takes them from the English pools (seen with `work/saves/en_newgame.mcd`).
- [ ] Values filled in at run time that push a line past its window.
- [ ] Stat panels: columns and header grids moved for word labels. The status screen is done; the other `panel` rows
  (battle, training goals `Heart Now ...`, equipment change `Vigor <n>→<n>`) have not been seen. The composer no
  longer wraps them or fails on their width, so each needs looking at on screen.
- [ ] Wider cells: every row of `wider-cells.tsv`, and the month, album list and location budgets.
- [x] Credits roll: the `credits` strips are in the build (`tools/creditroll.py`; drawn at half width, which the game
  doubles) and the whole roll was watched on the `credits` warp.
- [x] Print plates (`gfx_faces.patched`) into the build.
- [ ] `MARS.STR`, the boot logo sting, has `ゲームデザイン・シナリオ 桝田省治` in its video (cold boot, about frame 2100); the
  still card after it (`title/mars`) is already English. Re-encode the movie's text frames, or find a way to show the
  still in its place (D5: translate all of it). Look at `ALOGO.STR` and the boot's other stings the same way.
- [ ] Redraw borders: `rectcover.py --new` over the redraws, exceptions written down.
- [ ] Look on screen: button glyph space on Status and Switch, tournament title, title-menu labels.
- [x] Writes outside the allowed ranges: `tools/writes.py` (in the phase check). It found text written into
  `DUEL.DAT`, `GOZEN.DAT` and `OPEN.DAT`, which had also pointed those modules' banks at the wrong place.
- [ ] Remaining kana in the compact alphabet on screen (rows with no `en`): they now draw as small letters.
- [ ] Look through every warp of the English build (`work/states/` proof shots) for garbled or cut text. All 56
  were looked through again on 2026-12-29 after the polish edits; the open faults below are all they showed, besides
  the Japanese credits roll (its own box). Seen, each to fix:
  - (fixed, all ten dungeon warps seen) dungeon location box: it was sized by `strlen` of the stub, or by the
    Japanese byte count in the code (`insert.MEASURED`, `insert.relabel`, `bank.asm`'s `measure`). The same measure
    now sizes the pop-ups at MAIN `800E98F8`, TITLE `800C35E0`, MAIN2 `800C75A4`: no warp shows those yet;
  - other windows may carry a Japanese byte count in the code the same way (look for `addiu a1, zero, N` before a
    window call);
  - (fixed, seen) god list heading: the column moved left (`{x:NN}` may now differ from the Japanese);
  - god list: `氏神７`, `氏神４` entries are Japanese. The names are `SCPS_100_0A9484..0A94CC`, past `textbank.HI`, so
    not inserted; the game must copy them into the god records before the first module overwrites them (guess: find the
    copy and the field size). `Clan God 7` is 10 bytes, the Japanese 6;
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
- [x] New-game birth date: a space after the era.
- [ ] See the other new `labels` pictures on screen (sale banner seen; dungeon doors, records headings, winner stamps,
  tournament title, art and teacher labels, spell lettering); no warp showed them yet.
- [ ] Graphics with no palette of their own: about 1,000 images not looked through for 4bpp lettering
  (`sweep4.py` skips them); find any left by dumping VRAM on screens that still read as Japanese.
