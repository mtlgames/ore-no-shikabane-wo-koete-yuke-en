# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Phase 0 (setup) passed on 2026-12-29. No build yet.
- **Done:** Repo wired (hooks, `rom.sha1`, instructions, rulings D1-D8). PCSX-Redux qa-3, the SCPH-5500 BIOS, mkpsxiso,
  xdelta3 and armips are in `tools/`. `emu.py --selfcheck` passed on the original disc: it boots, input reaches the
  game, Lua runs. `python -X utf8 tools/doctor_check.py` is the phase-0 check.
- **Seen so far on the original disc:** Cold boot shows the SCE, Contrail, MARS and Alfa System logos, then a fiction
  notice, then the title from about frame 3900. Start opens a menu of five hanging scrolls with vertical Japanese labels
  (開始, 序章, 歴史, 養子, 分社).
  Circle on the first one opens a second menu of two scrolls, and circle on its first one starts a new game, which opens
  by asking for the player's sex in a text box. Japanese drawn as graphics so far: the MARS credit card, the title logo
  and the scroll labels; whether the fiction notice is text or a picture is not known. Start the phase-1 survey with these.
- **Next:** Phase 1: unpack the disc with dumpsxiso (relative `-x`), look for earlier patches and docs, then text
  encoding, pointers, compression and the graphics-text survey into `docs/re/`.
- **Open bugs:** none.
- **Not checked:** Keyboard input in the PCSX-Redux window (`tools/pcsx/pcsx-redux.exe`). Its window ignores posted keys
  while unfocused, and an unattended run must not take the desktop's focus. Headless input works.
- **Waiting on the user:** nothing. When convenient, open that window once and confirm the keyboard moves the title menu.
