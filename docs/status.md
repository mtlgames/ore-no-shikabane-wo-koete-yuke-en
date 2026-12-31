# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, done. All phases 0-9 passed on 2026-12-30.
- **Next:** player bug reports (`gh issue list --label bug`). v1.0 was published on 2026-12-31 at the user's word
  (D26, D27): https://github.com/mtlgames/ore-no-shikabane-wo-koete-yuke-en/releases/tag/v1.0. Disc
  `oreshika_en.bin` SHA-1 `0d43a50f22dbf36b2b8222a33af63228b578f9f2`; `release/Oreshika_EN_v1.0.zip` SHA-1
  `464e9b5f5375499bcfa3717f061d0296711639fe` (`Oreshika_EN_v1.0.xdelta` SHA-1
  `1d4e87ea157ebc9040ab7420a0b1345eb9acf4da`). `clean.py` ran afterwards: rebuild `build/` and refetch the emulator and
  tools (AGENTS.md §Paths) before any work.
- **Human QA, 2026-12-31:** one report (title menu labels hard to read), fixed and accepted. The session needs
  `humanqa.py serve --orca --rom build/oreshika_en.cue`. A replay that starts on the title screen keeps the old
  picture in VRAM: judge title graphics from a cold boot. humanqa hashes the `.cue`, which is the same for every
  build, so add a `REM` line to a new build's `.cue` or `repro` takes it for the reported one.
- **Phase 9, done:** six agent playtester sessions covered the whole game (`pt_newgame` cold-boot new game + Latin name
  entry + Clan/Status, `pt_prologue` Prologue on Mt. Oe, `pt_home_town` Home menus/shops/Union/Settings, `pt_dungeon`
  World Map/Soyokuin/battle/reward reel/camp menu, `pt_tournament` Emperor's Tournament, `pt_ending` Memorial
  cards/epilogue/staff credits/title return); all 15 lines in `docs/bugs.md` fixed or ruled. Real bugs caught and fixed:
  Prologue crash (`pc 800E2EA4`, fixed by splitting `OPEN` and `BTL` resident strings from their swappable battle
  overlays in `textbank.py OVERLAY_CUTS`), Name Entry 2D grid vertical navigation (`nameentry.py` 16 px `{x:4*i}`
  columns), Name Entry `[L1] Back` / `Your given name:` overlap (`entry.asm` 192 px prompt box + `insert.WINDOWS` Back
  at x 30 + shorter `Surname: `/`Given name: ` prompts), unison-casting originator wording (`BTL_01DBC0` and copies),
  Union `Go Ahead` consistency (`KOSIN_000330`), and empty spell list period (`BTL_01D024` and copies). All stale
  Phase 8 gates (`textwall`, `tour`, `tour --stress`, `visual`, `gfxseen`, `story` pass, `phase8_check.py`) were
  re-run and passed cleanly (`qa_gate.py scope`: 0 scenes to re-tour); 4 final-build screenshots committed in
  `docs/screenshots/`; `README.md`, `docs/release/README.md`, and `tools/release.py --version 1.0 --force` passed.
- **Phase 8, done:** windows as wide as their English, menus and number tables in columns, run-time wrap, spell lettering,
  painted area cards, credits, the notice after the logos (all in git, Phase 8 commits). Every string was printed on a
  text wall; the scene tour, its Japanese twin and the stress tour (longest item names, widest family names, seven-digit
  money) are walked by `tools/tour.py`.
- **After any change to the disc** every phase 8 report is stale. Again: `tools/tour.py` (`--jp`, `--stress`),
  `tools/textwall.py run|sheets|cover`, `tools/visual.py wall|scene|stress`, `tools/gfxseen.py`, then
  `tools/phase8_check.py`. A walk that ends with exit 124 was starved by other projects on the machine: run the tour
  again, it repeats only the missing walks. Never build into `build/` while a tour runs (the disc is open).
  `visual.py KIND --issues` also sends back sheets whose verdict is an issue, once the brief says why it is none.
- **Words cut inside a picture:** `tools/gfxcut.py` lists redrawn words no frame shows whole. What is left on its list was
  looked at on 2026-12-30: covered by a window, see-through or a false match; "Arts" and "Begin!" were real and are fixed.
- **Screens a width check can't judge:** panels put together from several prints and pages behind left/right or triangle.
  `tools/windowseen.py run|report` follows windows in the running game; the flags `oni`, `treasures` and `month_end` of
  `tools/debug/flags.lua` fill the world map's records and end a month in a dungeon.
- **Seen by hand, not by a gate:** the pictures of `docs/gfx-seen.tsv`.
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
- **Never delete `work/review/`, `work/qa/story/` or the verdicts by hand:** phase 6's check and the release gate read
  them and git ignores them (the skill's `clean.py` keeps them). After any text change run `tools/batches.py chapters`,
  `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, then `tools/review.py story`,
  fix what it finds, and `tools/review.py verdicts`. Never write a verdict by hand.
- **Open for later phases:** the title logo's source is not located. Most module bases are inferred (DUEL uses
  0x800B5908 in the extractor, MAIN's base is confirmed by the string viewer's pointers); sprite palettes in the sweep
  are often wrong. The warp patches use fixed addresses and words in `TITLE.BIN` and `MAIN.BIN`, so a build that moves
  them needs `warp.lua` updated. The warps run on a first-month family: later-game lists need the flags above.
- **Open bugs:** none.
- **Not checked:** The gene page of the adoption (`YOSHI`): it needs two memory cards with saves; its code and text are a
  copy of the family's (`KOSIN`, seen) and a test compares them. Keyboard input in the PCSX-Redux window (`tools/pcsx/pcsx-redux.exe`). Its window ignores posted keys
  while unfocused, and an unattended run must not take the desktop's focus. Headless input works.
- **Waiting on the user:** nothing.
