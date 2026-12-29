# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Phases 0 (setup) and 1 (recon) passed on 2026-12-29. No build yet.
- **Done:** Recon in `docs/re/` (index: `README.md`). Text is a single-byte kana set plus SJIS kanji, uncompressed, in
  the EXE and the `.BIN` modules (load base `0x800B79F0`); decoder `tools/gametext.py`. Images are an LZ format
  (`tools/lzx.py`, `tools/imgscan.py`); the Japanese-art list is in `docs/re/graphics.md`. `tools/sym.py --retail`
  names EXE functions from the disc's own symbol file. `python -X utf8 tools/recon_check.py` is the phase-1 check.
- **Next:** Phase 2, the debug tool. Start with the developer menu left in the game: the EXE tail above `0x800B79F0`
  opens with a `DEBUG MENU`, and `DEVMOD.BIN` / `DEVMOD` text exists; find what calls it (symbols `debsw_menu`,
  `tools/sym.py debsw|debug`) before writing warps of your own. Title menu: Start at frame 4500, circle twice for a new
  game (route in `tools/routes/boot.txt` reaches the menu).
- **Open for later phases:** the title logo's source is not located; the `0x80`-prefixed placeholder in `MAIN.BIN`
  strings is unexplained; module bases other than `TITLE.BIN` are inferred, not checked in RAM; sprite palettes in the
  sweep are often wrong (4bpp shown as 8bpp).
- **Open bugs:** none.
- **Not checked:** Keyboard input in the PCSX-Redux window (`tools/pcsx/pcsx-redux.exe`). Its window ignores posted keys
  while unfocused, and an unattended run must not take the desktop's focus. Headless input works.
- **Waiting on the user:** nothing. When convenient, open that window once and confirm the keyboard moves the title menu.
