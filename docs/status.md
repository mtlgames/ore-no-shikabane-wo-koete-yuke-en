# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started. Phases 0 through 3 passed on 2026-12-29.
- **Build:** `python -X utf8 tools/build.py --identity` freshly unpacked and repacked all 284 ORE1/2/3 entries and
  matched every raw disc byte. The default build is still Japanese. `build/oreshika_en.cue` passed the boot smoke
  test and reached the title menu (`work/qa/smoke/final.png`). All six tests passed, including the slow disc test.
- **Done:** Recon in `docs/re/` (index: `README.md`). Text is a single-byte kana set plus SJIS kanji, uncompressed, in
  the EXE and the `.BIN` modules (load base `0x800B79F0`); decoder `tools/gametext.py`. Images are an LZ format
  (`tools/lzx.py`, `tools/imgscan.py`); the Japanese-art list is in `docs/re/graphics.md`.
- **Debug tool:** `tools/debug/warp.lua` warps to 56 scenes from a cold boot and has the string viewer
  (`docs/re/debug.md`); `python -X utf8 tools/debug/check_debug.py` regenerates every state and loads a game-written
  save. Look at the proof shots in `work/states/*.png` after a change: the flag only proves the module.
- **Next:** Phase 4, extract text from the EXE and modules. See `docs/re/text.md` and the skill's
  `references/pipeline.md` Extract section. Set the phase-4 check in `status.json` for byte-exact text roundtrips
  and full range coverage on the original. Count repeated ORE1 members when checking coverage (see `docs/re/disc.md`).
- **Open for later phases:** the title logo's source is not located; the `0x80`-prefixed placeholder in `MAIN.BIN`
  strings is unexplained; module bases other than `TITLE.BIN` are inferred (`MAIN.BIN`'s is now confirmed by the string
  viewer's pointers); sprite palettes in the sweep are often wrong. Phase 5/8: the warp patches use fixed addresses
  and words in `TITLE.BIN` and `MAIN.BIN`, so a build that moves them needs `warp.lua` updated. Phase 8 still needs a
  save editor for stress saves, and the warps run on a first-month family (later-game scenes and lists are empty).
- **Open bugs:** none.
- **Not checked:** Keyboard input in the PCSX-Redux window (`tools/pcsx/pcsx-redux.exe`). Its window ignores posted keys
  while unfocused, and an unattended run must not take the desktop's focus. Headless input works.
- **Waiting on the user:** nothing blocking. When convenient, open that window once and confirm the keyboard moves the
  title menu.
