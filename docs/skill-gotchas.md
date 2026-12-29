# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/setup.md`: the PCSX-Redux GUI keyboard check needs real window focus, so an unattended run can't do it (same finding in sibling repos); `emu.py --selfcheck` proves headless input only.
- `references/platform-ps1.md`: check the disc for developer files (`*.SYM`, `*.MAP`); this one ships them, from a slightly different build, so align functions by size (`tools/sym.py --retail`) instead of trusting addresses.
- `references/platform-ps1.md`: `dumpsxiso`'s extracted `.STR` files have no sector headers and `ffmpeg` rejects them; copy the raw 2352-byte sectors from the `.bin` (`tools/rawcut.py`).
- `scripts/doctor.py`: its smoke run needs nothing from the other checks, so `tools/doctor_check.py` starts both at once.
- `references/pipeline.md` §Extract — the PS1 compiler leaves nonzero bytes after a string's NUL up to the next word. Advance to the word boundary even when padding looks like kana, and consume zero-valued control arguments first.
- `references/platform-ps1.md` — nearby MIPS LUI and ADDIU instructions can use the same register across unrelated functions. Check register writes and branch delay slots before treating a hit inside a string as a relocation.
- `references/emulator-qa.md`: `emu.py` rejects `--var KEYS=...` (a driver global); give a warp script's extra-input variable another name.
- `references/emulator-qa.md`: PCSX-Redux warps can patch code and immediates in RAM from `L.on_frame` once an overlay loads (no `--debugger`), but a pointer read as the module starts is already consumed: redirect a later record.
- `references/platform-ps1.md`: look for developer entries in the title-menu jump table and for a module dispatcher's mode word before building warps from RAM writes.
- `references/pipeline.md` (Identity build): check for duplicate filenames at distinct offsets and preserve bytes after the name terminator. ORE1 repeats two modules and ORE2 has nonzero name padding.
- `references/platform-ps1.md` — dumpsxiso 2.30 writes an XML beside the process even for readback. Pass `-s layout.xml` and run from the temporary extraction directory.
- `references/emulator-qa.md` — schedule a dormant overlay task through the same scheduler as its retail counterpart. Calling the text roll directly made the interpreter log draws while the screen stayed black.
- `references/pipeline.md` (Marker) — icon-only layouts can carry colour controls and variables. Check their geometry before replacing the apparent characters or a stat chart turns into a column of ID fragments.
- `references/translation.md` (Review): tell reviewers which variables are positional and which are looked up by an argument. "Never swap placeholders" made codex put four names back into Japanese order.
- `references/translation.md` (Batch design): compose every translated line back to game codes in a test before the reviews. It found an extra window clear, a lost sync point and a printed "30% g" that printf would have eaten.
- `references/graphics.md`: portraits can hide text too. The disc's face file keeps one TIM per record with a 32-byte header in every 2048-byte sector, which a plain TIM scan renders as noise bands.
- `references/pipeline.md` (Recon): render every custom glyph a text code can select before calling it an icon. Here ①–⑦ and the box-drawing codes were small kanji (Heart, Fire, Attack), so 82 stat labels were left out of the translation until the last survey row.
- `references/graphics.md` (Edit): Pillow's `getlength` is the advance, not the ink. A script font's last letter overhangs it, so a canvas of that width cuts the letter's tail; add the font size.
