# Phase 7 checklist

`tools/phase7_check.py` fails while a box here or in `polish.md` is open. Background for each item: `re/english.md`.

- [x] Room for the longer text: stubs and per-module banks (`tools/textbank.py`, `tools/asm/bank.asm`).
- [x] Proportional font and every redrawn picture but the credits and print plates go into the build (`tools/insert.py`).
- [x] Home command menu: window widened to 176 px (`insert.WINDOWS`), seen on screen.
- [ ] Look at every other menu for wrapped rows like the one the command menu had.
- [x] Typing speed: `{pause:NN}` is a rate, and it was scaled the wrong way (`engtext.faster`).
- [x] Save and load: the card header's title stays Japanese (`textbank.CARD`); a Japanese disc's save loads.
- [ ] Card header in English. The campaign title in it shows as `※` in the console's card manager: the game's
  compact-to-Shift-JIS conversion has no entries for ASCII now. Map ASCII to full-width there, and decide whether the
  game name can be written full-width too (32 characters for the whole title) without refusing a Japanese save.
- [ ] Other strings code copies byte for byte instead of printing (stubs break them): find them among the `sjis`
  literals.
- [ ] Family names (14 letters) and member names: buffer sizes, storage, surname window, family tree.
- [ ] Latin name entry in place of the kana pages and kanji search. Until then every name on screen is Japanese.
- [ ] Values filled in at run time that push a line past its window.
- [ ] Stat panels: columns and header grids moved for word labels.
- [ ] Wider cells: every row of `wider-cells.tsv`, and the month, album list and location budgets.
- [ ] Credits roll: draw sizes and positions in `END.BIN`, then the `credits` pictures into the build.
- [x] Print plates (`gfx_faces.patched`) into the build.
- [ ] Redraw borders: `rectcover.py --new` over the redraws, exceptions written down.
- [ ] Look on screen: button glyph space on Status and Switch, tournament title, title-menu labels.
- [x] Writes outside the allowed ranges: `tools/writes.py` (in the phase check). It found text written into
  `DUEL.DAT`, `GOZEN.DAT` and `OPEN.DAT`, which had also pointed those modules' banks at the wrong place.
- [ ] Remaining kana in the compact alphabet on screen (rows with no `en`): they now draw as small letters.
- [ ] Look through every warp of the English build (`work/states/` proof shots) for garbled or cut text. Seen on
  2026-12-29, each to fix:
  - (fixed, all ten dungeon warps seen) dungeon location box: it was sized by `strlen` of the stub, or by the
    Japanese byte count in the code (`insert.MEASURED`, `insert.relabel`, `bank.asm`'s `measure`). The same measure
    now sizes the pop-ups at MAIN `800E98F8`, TITLE `800C35E0`, MAIN2 `800C75A4`: no warp shows those yet;
  - other windows may carry a Japanese byte count in the code the same way (look for `addiu a1, zero, N` before a
    window call);
  - (fixed, seen) god list heading: the column moved left (`{x:NN}` may now differ from the Japanese);
  - god list: `氏神７`, `氏神４` entries are Japanese. The names are `SCPS_100_0A9484..0A94CC`, past `textbank.HI`, so
    not inserted; the game must copy them into the god records before the first module overwrites them (guess: find the
    copy and the field size). `Clan God 7` is 10 bytes, the Japanese 6;
  - storehouse and travel bag: item names overlap in the three columns;
  - (fixed, seen) settings: the sound value `モノラル` (`insert.SOUND`, a table the extractor misses);
  - status: `素質`, `状態` headings and a clipped line (`le`) above the class;
  - dungeons: the month dial reads `四月` in kanji, compare with the graphics survey;
  - title menu scrolls and the family tree banner `一族系図` are Japanese: compare with the graphics survey.
