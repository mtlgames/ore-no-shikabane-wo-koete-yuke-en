# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started. Phases 0 (setup), 1 (recon) and 2 (debug tool) passed on 2026-12-29.
  No build yet.
- **Done:** Recon in `docs/re/` (index: `README.md`). Text is a single-byte kana set plus SJIS kanji, uncompressed, in
  the EXE and the `.BIN` modules (load base `0x800B79F0`); decoder `tools/gametext.py`. Images are an LZ format
  (`tools/lzx.py`, `tools/imgscan.py`); the Japanese-art list is in `docs/re/graphics.md`.
- **Debug tool:** `tools/debug/warp.lua` warps to 56 scenes from a cold boot and has the string viewer
  (`docs/re/debug.md`); `python -X utf8 tools/debug/check_debug.py` regenerates every state and loads a game-written
  save. Look at the proof shots in `work/states/*.png` after a change: the flag only proves the module.
- **Next:** Phase 3, unpack and repack the disc byte-identically (`dumpsxiso -x work/disc -s work/disc.xml`, then
  `mkpsxiso`; `docs/re/disc.md`, skill `references/platform-ps1.md`). `tools/build.py` must call `tools/check_rom.py`
  first; then set the phase-3 check in `status.json`. `ORECD/ORE0.DAT` and the `.STR`/`.XA` sectors are the likely
  trouble spots.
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
