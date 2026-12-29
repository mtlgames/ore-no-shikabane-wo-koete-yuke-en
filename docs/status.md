# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translation and graphics redraws, not started. Phases 0 through 5 passed on 2026-12-29.
- **Build:** `build/marker/oreshika_en.cue` is the instrumented disc. Its BIN built at 13:49:52 local time on
  2026-12-29, SHA-1 `8312810ab493599a5499e9453872422ca4ea34be`. The default build is still Japanese.
  All 16 tests passed, including both slow disc tests. The identity build matches the original.
- **Done:** Recon in `docs/re/` (index: `README.md`). Text is a single-byte kana set plus SJIS kanji, uncompressed, in
  the EXE and the `.BIN` modules (load base `0x800B79F0`); decoder `tools/gametext.py`. Images are an LZ format
  (`tools/lzx.py`, `tools/imgscan.py`); the Japanese-art list is in `docs/re/graphics.md`.
- **Debug tool:** `tools/debug/warp.lua` warps to 56 scenes from a cold boot and has the string viewer
  (`docs/re/debug.md`); `python -X utf8 tools/debug/check_debug.py` regenerates every state and loads a game-written
  save. Look at the proof shots in `work/states/*.png` after a change: the flag only proves the module.
- **Script:** `python -X utf8 tools/extract.py check` passed on the original. 29 banks, 27,188 rows, 33,464
  physical strings including repeated members. See `docs/re/extraction.md` for fixed fields, copies, printf,
  captions, data rows and reference caveats. `18 80` is the family-name insertion.
- **Marker:** `python -X utf8 tools/marker.py check` exited 0. Disc readback, boot smoke, 16 probes,
  56/56 scene flags and `boxes.py` passed. 22,936 IDs and 56 measured groups. See `docs/re/marker.md`,
  `docs/boxes.tsv` and `work/qa/marker/`. The 8×16 hook reuses the resident renderer. No relocation yet.
  Traces matched 175 distinct bracketed IDs. Other assignments are inferred. Markers deliberately stress
  menus, including the narrow name commands, and the graphics are still Japanese.
- **Next:** Phase 6. Read the skill's translation and graphics references. Set one phase check covering
  batch lint, glossary, independent review, story verdicts and all graphics groups. Use Codex for reviews.
  Carry the smallest applicable cell limit, row count, byte limit and substitutions into the batch tools.
  Flag fields needing expansion and resolve any uncertain layout assignments against the emulator.
- **Open for later phases:** the title logo's source is not located. Most module bases are inferred
  (DUEL uses 0x800B5908 in the extractor, MAIN's base is confirmed by the string
  viewer's pointers); sprite palettes in the sweep are often wrong. The warp patches use fixed addresses
  and words in `TITLE.BIN` and `MAIN.BIN`, so a build that moves them needs `warp.lua` updated. Phase 8 still needs a
  save editor for stress saves, and the warps run on a first-month family (later-game scenes and lists are empty).
- **Open bugs:** none.
- **Not checked:** Keyboard input in the PCSX-Redux window (`tools/pcsx/pcsx-redux.exe`). Its window ignores posted keys
  while unfocused, and an unattended run must not take the desktop's focus. Headless input works.
- **Waiting on the user:** nothing blocking.
