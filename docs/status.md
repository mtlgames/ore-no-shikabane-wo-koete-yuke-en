# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit and check, in progress.
- **Latest (2026-12-30, unattended 6):** menu-wrap box closed (Rearrange's stat panel, the Union popup, the shop's
  compare strip fixed). A full-width glyph now starts on a 4 px word, so it no longer cuts the letter or digit before
  it (`bank.asm`'s `wide_align`). The `effects` pictures are in the survey table (phase 6's check had been failing on
  them). Phase 6's check, tests, `writes.py` and all 57 warps pass. Five boxes of `docs/phase7.md` are open.
  For a Japanese comparison of a real save use `SAV=work/qa/p7/jp.mcd DISC=...`: the English save never finishes
  loading on the Japanese disc. `explore.py` scene `save` needs about 30 `circle`s to get past a first-time talk. Phases 0 through 6 passed on 2026-12-29. Open items are the boxes
  in `docs/phase7.md` and `docs/polish.md`; the check is `tools/phase7_check.py`.
- **Build:** `tools/build.py` makes the English disc in `build/` (smoke passes; all 56 warps boot). The whole script
  goes in through stubs and per-module text banks (`docs/re/english.md` §Room, `tools/textbank.py`,
  `tools/asm/bank.asm`), with the font, the pictures and the credit roll (`tools/insert.py`). Most layouts are still
  unfitted, so it is not ready to play.
- **Done in phase 6:** 9,487 distinct entries translated (`tools/batches.py lint`: 0 problems). Codex reviewed all 27
  batches, and all 31 story chapters again after the last text change: in story order with speakers, the order read from the
  game's own flags (`docs/re/scenes.md`, tested in `tests/test_story.py`), each report tied to the hash of its chapter. Findings were applied, or ruled in
  `docs/review-rulings.tsv` for a reason other than width; full wordings that need more room are in `docs/wider-cells.tsv`.
  404 pictures and 24 print plates redrawn, except the kept ones (`gfx/keep.tsv`); `docs/re/graphics.md` lists the pictures
  for each survey row. One reading per staff member: `gfx/staff.tsv`. `tools/phase6_check.py` proves all of it.
- **Recon and tools:** index `docs/re/README.md`. Warps and string viewer: `docs/re/debug.md` (56 scenes). Extraction:
  29 banks, 27,188 rows (`docs/re/extraction.md`). Marker disc: 56 measured windows (`docs/boxes.tsv`, `docs/re/marker.md`).
- **Done in phase 7 so far:** the dungeon location boxes show their full names (`bank.asm`'s `measure`,
  `insert.MEASURED` and `relabel`); the story-review polish was applied and every chapter reviewed again (phase 6's
  check passes on the present text).
- **Done last session:** 24 Japanese pictures the phase-6 survey missed (all 4bpp; found by rendering 16-colour
  images as 4bpp, `tools/sweep4.py`) are redrawn: `gfx/labels.tsv` and `title/scroll2`. Title menu, family tree banner,
  status headings and month dial seen in the game; phase 6's check, `writes.py`, the tests and all 56 warps pass.
  To find what drew something on screen: `emu.py --state-in` a warp state with `lua/probes/ppudump.lua`, then match
  the VRAM bytes against the decompressed images (a state older than the build still runs the old code).
- **Names (done):** family and member names are stored in the game's 6-byte fields (`docs/re/english.md` §Names), show
  in English in a new game, survive save and load, and head the memory card title. Warps still show the developers'
  hard-coded family (桝田, 省治 ...): test names with a real new game (route: title, new game, up then circle picks
  "Done" on the entry screen).
- **Latin name entry (done):** 123 / ABC / abc pages in `TITLE` and `MAIN` (`docs/re/english.md` §Name entry). To test
  `MAIN`'s copy: make a `home` warp state, then `emu.py --debugger --state-in` with `tools/debug/entry.lua`.
- **Done in the latest session:** the status screen is right (header, ages, aptitude list; details in the last box
  of `docs/phase7.md`). All 56 warps and a save then load passed before that fix, and every proof shot was looked
  through; `tools/check.py`, `tools/writes.py` and the build pass after it.
- **Done on 2026-12-30:** movie captions (the two movie warps crashed), medicine list, item lists in two columns,
  shop buy list, equip report, load prompt, story review closed again (phase 6's check passes).
- **Credits (done on 2026-12-30):** the roll is in English and was watched to its end on the `credits` warp
  (`tools/creditroll.py`, `docs/re/english.md` item 5).
- **Latest session (2026-12-30):** the boot's `MARS.STR` credit is in English (`tools/marsmovie.py`, seen on a cold
  boot); leading blanks of menu labels keep their 16 px (`Gene Info`); redraw borders checked (`tools/borders.py`); all
  56 warps passed before the blank fix and their shots were looked through (`tools/warpsheet.py`): nothing new.
  The `氏神` god-list entries are warp-only data.
- **Latest (2026-12-30):** byte-copy audit closed (the console-modified halt screen is full-width English). Name
  widths mostly done (`docs/phase7.md` has what is left); long names are tested with `tools/debug/longnames.py`, which
  plants them in RAM through `warp.lua`'s `POKE`. All 56 warps, `writes.py`, tests and phase 6's check pass; the warp
  shots were looked through (nothing new). `MAIN_017D94` is a developer info screen.
- **Latest (2026-12-30, unattended):** god list widened (narrow names, cost column moved, 184 px; `YOSHI`'s copy
  unseen); the no-English-rows box closed; all 56 warps passed on the build before the god list change. A story-chapter
  review was rerun after its two header rows and one wording changed. Findings on the values box: item names run to
  153 px against the 72 reserved for `<s>`, and about 2,700 rows take a run-time string, so it needs a run-time wrap or
  a per-row check of what each `<s>` can be.
- **Latest (2026-12-30, unattended 2):** the printer wraps at spaces at run time (`bank.asm`'s `space_wrap`,
  `tests/test_wrap.py`); one-line sprite labels that are too wide draw their letters closer (family tree portraits,
  tournament bracket); the new game's fire screen shows the campaign title on one centred line (`insert.fire_title`);
  the memory card header takes the family name; the tournament title card reads right. `vwf.asm` sends every English
  glyph to the interpreter's `0x8001EB94`, not `0x8001ECA8`: hook there.
- **Latest (2026-12-30, unattended 3):** all palette-less images looked through: Japanese battle status words,
  warnings, effect kanji, charm stones, a rock carving and a signpost redrawn (`gfx/effects.tsv`; not yet seen in the
  game). Status screen: the equipment/technique page and the Heart/Mind/Body table fit (seen).
- **Latest (2026-12-30, unattended 4):** reward reel names in the narrow font; Equip Gear screen stacked in one column
  (`insert.gear_screen`, seen with the real save); `explore.py`'s keys now start at the proof frame (`PRESS_AT`): its
  earlier sheets had pressed before the screen was up, so don't trust what they seemed to show. Battle: the command
  box covering the panel's HP labels is the original's layout. All warps, tests and `writes.py` pass.
- **Latest (2026-12-30, unattended 5):** cursor menus fixed (entries under the first line were unreachable), sortie
  pop-up and sell screens fitted; details in `docs/phase7.md`'s first box. All 56 warps, the save load, tests and
  `writes.py` pass.
- **Driving the real save in one run (use this):** `tools/debug/explore.py JOBS.tsv OUT` with scene `save` loads
  `work/saves/en_newgame.mcd` and starts at the home menu; the d-pad works there (it drops presses in `play.py`'s
  resumed sessions). A new menu entry must be tried with `down`, not only seen. `tools/debug/whomakes.lua` logs who
  makes each window and prints each string.
- **Real-save screens:** `play.py DIR --rom build/oreshika_en.cue --sav work/saves/en_newgame.mcd --wait 4500`, then
  `start circle right circle*6` (gap 90, wait 900), `circle*4` (wait 1200), `circle*6` (gap 150, wait 900) ends on the
  member portraits: `circle` opens Status/Gear/Spells, `right circle` is Gear; `cross` twice goes home. In resumed
  sessions some d-pad presses don't register; in warps the d-pad works.
- **Looking past a warp's last screen:** `tools/debug/explore.py JOBS.tsv OUT` (name, scene, keys; a shot after each
  press; `DISC=` for the original disc). `menu_family` then `triangle` switches the status screen's pages.
- **Room in the EXE:** `bank.asm`'s first two areas have about 8 bytes each. `panel_wrap` has its own 448-byte area
  (over 14 story kanji of the 16x16 font) with room left; 8 more unused glyphs lie at `0x80049B4C` (256 bytes).
- **Next:** the open boxes of `docs/phase7.md`: stat panels (battle, training goals, equipment change), wider cells
  (status techniques first), then the rest. To see deeper screens, add `--var "PRESS='6 circle;150 -;...'"` to a warp
  and look at `--shot-every` frames: that is how the bracket and title faults showed, which no warp's last shot had.
  `OPEN`'s movie after name entry has not been seen.
  A passing warp only says the scene was reached: look at the proof shots. `work/qa/p7/jp/` holds the Japanese
  disc's shots of the family, items, shop and restore menus to compare.
- **Finding a window:** a print resets the font, so `{narrow}` must open each string. To find who makes a window or
  prints a row, hook `0x80021CA4` (x, y, w, h) or `0x8001E418` (string) under `emu.py --debugger` and log `ra`.
- **Reaching menus with real stock:** the warps' first-month data leaves shop lists empty. Load
  `work/saves/en_newgame.mcd` from the title (4500, start, circle, right, circle x4, 1500), then cross, down, down,
  circle x7 (waits of 600) ends on the Trade errand menu. That save predates the name entry patch, so its 5-letter
  name shows a white box: not a fault of the present build. Never `--state-in` a state made by an older build to
  check a code change: the module in RAM is the old one.
- **Polish:** closed on 2026-12-29: real faults fixed, the rest ticked unchanged, all 31 chapters pass on the present
  text, phase 6's check and `tools/writes.py` pass. If a later text change makes `review.py verdicts` add lines, tick
  them without changing the text (no suffix on the line, or the next run adds it again) unless one is a real fault.
  After changing a movie caption run `tools/captions.py pace`.
- **Driving a real save:** from the title `play.py ... --sav work/saves/en_newgame.mcd --wait 4500`, then
  `start circle right circle*6 circle circle circle` (wait 1500) and `circle*4` (gap 90) ends on the home menu.
- **Traps:** a boot crash at `pc 80000098` came from writing English over an EXE word that is a variable
  (`textbank.NOT_TEXT`). `tools/debug/heap.lua` measures the room a bank has. Emulator runs can starve (exit 124)
  when other agents load the machine: rerun with `--timeout 1500`.
- **Don't run `clean.py` yet:** the review reports, verdicts and chapter files that phase 6's check and the release gate
  read are in `work/review/` and `work/qa/story/`, which git ignores. After any text change run `tools/batches.py chapters`,
  `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, then `tools/review.py story` (sends
  only the changed chapters), fix what it finds, and `tools/review.py verdicts`. Never write a verdict by hand.
- **Open for later phases:** the title logo's source is not located. Most module bases are inferred
  (DUEL uses 0x800B5908 in the extractor, MAIN's base is confirmed by the string
  viewer's pointers); sprite palettes in the sweep are often wrong. The warp patches use fixed addresses
  and words in `TITLE.BIN` and `MAIN.BIN`, so a build that moves them needs `warp.lua` updated. Phase 8 still needs a
  save editor for stress saves, and the warps run on a first-month family (later-game scenes and lists are empty).
- **Open bugs:** none.
- **Not checked:** Keyboard input in the PCSX-Redux window (`tools/pcsx/pcsx-redux.exe`). Its window ignores posted keys
  while unfocused, and an unattended run must not take the desktop's focus. Headless input works.
- **Waiting on the user:** nothing blocking. Question: the dungeon reward reel shows about 84 px of a name and 22
  item names are longer in the smallest font (e.g. "Octagonal Side-Sickle Spear"), so their tails are clipped there
  (whole everywhere else they were seen). Default kept: full names, clipped in the reel only. The status screen's gear
  page has the same limit for three of them ("Octagonal Side-Sickle Spear", "Two-Inch Machine-Gun Fire",
  "Thousand-Flame Buckshot"): their last letters lie under the technique's circles. Default kept: full names.
