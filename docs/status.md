# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator, not started. Phases 0-6 passed on 2026-12-29, phase 7 on 2026-12-30.
- **Phase 7 third review (2026-12-30):** its finding is fixed: the Japanese scan reads only the built files, pointers
  included (`tools/leftover.py`, `writes.check_japanese`), and each run left has its own reason in `docs/jp-left.tsv`.
  It found real gaps, all fixed: `DEVMOD`, the dungeon story events (525 lines), was still Japanese and is now packed
  English (`docs/re/english.md` §Dungeon events); one courtesan line had been missed (INFO 0x3BDDC, MAIN2 0x65484); the
  voiced-line player broke three stubs and asked for the button too early in about 1,900 lines (`speak_text`).
  Dungeon events play with `EVENT=` (`docs/re/debug.md`). For phase 8: events of dungeons 6-9 and the choices in events
  are unseen, and so is that courtesan line.
- **Phase 7 second review (2026-12-30):** its four findings are fixed: names up to 25 letters are typed, stored and
  shown whole (tiny two-row letters past a cell's width, D25; `docs/re/english.md` §Names), `tools/check.py` builds and
  verifies a fresh disc (~5 min), Japanese exceptions are per run, one divergent line made American. For phase 8: member
  cards with a 25-letter name are unseen (same rule as the status header); the memory card title still takes 11
  letters of a surname (D20).
- **Phase 7 review fixes (2026-12-30):** the first codex review's five faults are fixed: the credit repack no longer zeroes
  `END.BIN`'s bank, names are repointed only through recorded slots, the name entry edits plain letters and encodes on
  Done, names are whole on every screen (two gear pages, a window over the reward reel; D24), and `tools/writes.py
  --disc` verifies every step's bytes and the built disc (in `phase7_check.py`). The epilogue and the developers'
  message were seen on screen (`docs/re/debug.md` §The ending). One credit heading ran off the screen: now smaller.
  For phase 8: a memorial card wraps "Martial Artist" beside a Japanese developer name.
- **Earlier (2026-12-30, unattended 7):** phase 7 closed: long names on member cards and the sortie pop-up, the
  storehouse's item names (narrow), room for the pointer before a second choice, the status table's first column
  (a regression), photo page title, the flame sheet. `STRESS_ITEM=1 tools/build.py` puts the longest item name in every
  list (test builds only); `LONG=1 tools/debug/explore.py` plants the widest family names. Walking in the `dungeon1`
  warp (`PRESS` of `120 left;120 right;6 circle`, repeated) gets through a month: battle, a death, the new leader and
  the death scroll, all first seen there.
- **For phase 8 to cover (not yet seen in play):** dungeon doors, records headings, winner stamps, art and teacher
  labels, spell lettering, battle status words and effect kanji, the member cards' Vigor/Loyalty pages, the dungeon
  camp's "Health Changes" screen (measured only), family photos, `OPEN`'s movie after name entry.
- **Build:** `tools/build.py` makes the English disc in `build/` (smoke passes; all 56 warps boot). The whole script
  goes in through stubs and per-module text banks (`docs/re/english.md` §Room, `tools/textbank.py`,
  `tools/asm/bank.asm`), with the font, the pictures and the credit roll (`tools/insert.py`).
- **Recon and tools:** index `docs/re/README.md`. Warps and string viewer: `docs/re/debug.md` (56 scenes). Extraction:
  29 banks, 27,190 rows (`docs/re/extraction.md`). Marker disc: 56 measured windows (`docs/boxes.tsv`,
  `docs/re/marker.md`). Every translated string was reviewed (`tools/phase6_check.py` proves it).
- **Names:** family and member names are stored in the game's 6-byte fields (`docs/re/english.md` §Names). Warps show
  the developers' hard-coded family (桝田, 省治 ...): test names with a real new game (title, new game, up then circle
  picks "Done" on the entry screen). Latin name entry in `TITLE` and `MAIN` (§Name entry); to test `MAIN`'s copy make a
  `home` warp state, then `emu.py --debugger --state-in` with `tools/debug/entry.lua`.
- **Next:** phase 8 (`references/emulator-qa.md`): smoke, routes and contact sheets, `qa_gate.py` with read-only codex
  verdicts (`work/qa/manifest.tsv`), every graphics row in a cold-boot shot, stress saves, `textcover.py`.
  `docs/status.json` holds phase 8's check. A passing warp only says the scene was reached: look at the proof shots. To
  see deeper screens add `--var "PRESS='6 circle;150 -;...'"` to a warp and look at `--shot-every` frames. `work/qa/p7/jp/`
  holds the Japanese disc's shots of the family, items, shop and restore menus. For a Japanese comparison of a real
  save use `SAV=work/qa/p7/jp.mcd DISC=...`: the English save never finishes loading on the Japanese disc.
- **Driving the real save in one run (use this):** `tools/debug/explore.py JOBS.tsv OUT` with scene `save` loads
  `work/saves/en_newgame.mcd` and starts at the home menu (about 30 `circle`s get past a first-time talk); the d-pad
  works there. A new menu entry must be tried with `down`, not only seen. `tools/debug/whomakes.lua` logs who makes
  each window and prints each string.
- **Real-save screens:** `play.py DIR --rom build/oreshika_en.cue --sav work/saves/en_newgame.mcd --wait 4500`, then
  `start circle right circle*6` (gap 90, wait 900), `circle*4` (wait 1200), `circle*6` (gap 150, wait 900) ends on the
  member portraits: `circle` opens Status/Gear/Spells, `right circle` is Gear; `cross` twice goes home. In resumed
  sessions some d-pad presses don't register. That save predates the name entry patch, so its 5-letter name shows a
  white box: not a fault of the present build.
- **Looking past a warp's last screen:** `tools/debug/explore.py` (name, scene, keys; a shot after each press; `DISC=`
  for the original disc). `menu_family` then `triangle` switches the status screen's pages.
- **Finding what drew something:** a print resets the font, so `{narrow}` must open each string (`engtext.NARROW`). Hook
  `0x80021CA4` (x, y, w, h) or `0x8001E418` (string) under `emu.py --debugger` and log `ra`. For pictures, `emu.py
  --state-in` a warp state with `lua/probes/ppudump.lua`, then match the VRAM bytes against the decompressed images.
  Never `--state-in` a state made by an older build to check a code change: the module in RAM is the old one.
- **Room in the EXE:** all of `bank.asm`'s areas are within a few bytes of full, including `panel_wrap`'s and the one
  over the glyphs at `0x80049B4C`: a new routine needs room found first.
  `vwf.asm` sends every English glyph to the interpreter's `0x8001EB94`, not `0x8001ECA8`: hook there.
- **Polish:** `docs/polish.md` is all ticked. If a later text change makes `review.py verdicts` add lines, tick them
  without changing the line (a suffix on it makes the next run add it again) unless one is a real fault. After changing
  a movie caption run `tools/captions.py pace`.
- **Traps:** a boot crash at `pc 80000098` came from writing English over an EXE word that is a variable
  (`textbank.NOT_TEXT`). `tools/debug/heap.lua` measures the room a bank has. Emulator runs can starve (exit 124)
  when other agents load the machine: rerun with `--timeout 1500`.
- **Don't run `clean.py` yet:** the review reports, verdicts and chapter files that phase 6's check and the release gate
  read are in `work/review/` and `work/qa/story/`, which git ignores. After any text change run `tools/batches.py chapters`,
  `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, then `tools/review.py story`,
  fix what it finds, and `tools/review.py verdicts`. Never write a verdict by hand.
- **Open for later phases:** the title logo's source is not located. Most module bases are inferred (DUEL uses
  0x800B5908 in the extractor, MAIN's base is confirmed by the string viewer's pointers); sprite palettes in the sweep
  are often wrong. The warp patches use fixed addresses and words in `TITLE.BIN` and `MAIN.BIN`, so a build that moves
  them needs `warp.lua` updated. Phase 8 still needs a save editor for stress saves, and the warps run on a first-month
  family (later-game scenes and lists are empty).
- **Open bugs:** none.
- **Not checked:** Keyboard input in the PCSX-Redux window (`tools/pcsx/pcsx-redux.exe`). Its window ignores posted keys
  while unfocused, and an unattended run must not take the desktop's focus. Headless input works.
- **Waiting on the user:** nothing.
