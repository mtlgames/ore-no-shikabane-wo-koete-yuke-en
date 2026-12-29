# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started. Phases 0 through 4 passed on 2026-12-29.
- **Build:** `python -X utf8 tools/build.py --identity` freshly unpacked and repacked all 284 ORE1/2/3 entries and
  matched every raw disc byte. The default build is still Japanese. `build/oreshika_en.cue` passed the boot smoke
  test and reached the title menu (`work/qa/smoke/final.png`). All 11 tests passed, including both slow disc tests.
- **Done:** Recon in `docs/re/` (index: `README.md`). Text is a single-byte kana set plus SJIS kanji, uncompressed, in
  the EXE and the `.BIN` modules (load base `0x800B79F0`); decoder `tools/gametext.py`. Images are an LZ format
  (`tools/lzx.py`, `tools/imgscan.py`); the Japanese-art list is in `docs/re/graphics.md`.
- **Debug tool:** `tools/debug/warp.lua` warps to 56 scenes from a cold boot and has the string viewer
  (`docs/re/debug.md`); `python -X utf8 tools/debug/check_debug.py` regenerates every state and loads a game-written
  save. Look at the proof shots in `work/states/*.png` after a change: the flag only proves the module.
- **Script:** `python -X utf8 tools/extract.py check` passed on the original. 29 banks, 27,188 rows, 33,464
  physical strings including repeated members. See `docs/re/extraction.md` for fixed fields, copies, printf,
  captions, data rows and reference caveats. `18 80` is the family-name insertion.
- **Next:** Phase 5. Read the skill's pipeline Marker and Width gate sections and PS1 notes. Set the phase-5
  check, decide fonts and relocation, build ID markers, confirm groups and data exclusions in-game, and
  measure every box with cold-boot shots. Validate pointer candidates before using them for writes.
- **Open for later phases:** the title logo's source is not located. Most module bases are inferred
  (DUEL uses 0x800B5908 in the extractor, MAIN's base is confirmed by the string
  viewer's pointers); sprite palettes in the sweep are often wrong. Phase 5/8: the warp patches use fixed addresses
  and words in `TITLE.BIN` and `MAIN.BIN`, so a build that moves them needs `warp.lua` updated. Phase 8 still needs a
  save editor for stress saves, and the warps run on a first-month family (later-game scenes and lists are empty).
- **Open bugs:** none.
- **Not checked:** Keyboard input in the PCSX-Redux window (`tools/pcsx/pcsx-redux.exe`). Its window ignores posted keys
  while unfocused, and an unattended run must not take the desktop's focus. Headless input works.
- **Waiting on the user:** nothing blocking. When convenient, open that window once and confirm the keyboard moves the
  title menu.
