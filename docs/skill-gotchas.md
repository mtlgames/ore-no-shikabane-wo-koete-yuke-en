# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/graphics.md` (Edit): check the on-screen scale of a picture group before redrawing it. Credit strips here are drawn at twice their width; redraws at normal proportions passed the offline check and came out double wide.
- `references/platform-ps1.md`: a name field too short for romaji can hold one byte per syllable behind a marker code; give the syllable bytes their own range (80-FF), because games append text straight to a name and the decoder must stop there.
- `references/platform-ps1.md`: before writing a second font over a game font's unused-looking slots, search for a "draw glyph NN" code. Here three slots were small kanji for ages (years, months) and three were arrows.
- `references/translation.md` (Translator form): a marker shown only in the source view (our " / " line break) gets copied into the English of layout rows; make the composer treat it as the break, or lint it.
- `references/emulator-qa.md`: warps that skip name entry show the developers' hard-coded default names, so test names with a real new game.

- `references/platform-ps1.md`: when most strings outgrow their slots, leave a call code in each slot (the interpreter already nests strings for name inserts) and put the text in a per-overlay bank taken off the top of the data heap; no pointer has to be found.
- `references/pipeline.md` (Extract): a "string" every reference to which is a `lui` + load is a variable. One kana-looking halfword in small data passed roundtrip and coverage, and crashed the game once translated.
- `references/emulator-qa.md`: a variant-build script that calls a `ProcessPoolExecutor` build needs a `__main__` guard on Windows, or each worker runs the whole build.
- `references/platform-ps1.md`: strings that code copies byte for byte (memory card header title, BIOS calls) must never become a stub or other engine code; the symptom here was "couldn't load the data" for every save.
- `references/translation.md`: a text-speed code may be a rate (units per frame), not a delay; check the print loop before scaling it for longer English.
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
- `references/graphics.md` (Edit): an image header's unknown word matters. A flag written as 0 passed every offline round trip, because our own decoder ignored it, and showed as false colours and double width in the game. Compare the whole header with the original's, and boot one redrawn picture before drawing 400.
- `references/translation.md` (Story pass): export scenes in playback order with speakers before the story pass. For voiced games the recording's channel and position give the order; the portrait on a pilot disc settles who speaks.
- `references/translation.md` (Story pass): bind a report to the hash of the chapter that was sent. A verdict file that is only newer than the chapter says nothing about what was read.
- `references/translation.md` (Review): show the reviewer why a line has no English (kept bytes, symbols only). Blank rows cost a round of false findings, and hid a real one: a string shared by a keyboard key and a sentence.
- `references/translation.md` (Credits): staff names of an obscure game are often in the English credits of the studio's later games, or in the patch of its earlier one. Search the studio, not the game.
- `references/platform-ps1.md`: when code order stands in for scene order, mind the MIPS delay slot: the word after a jump still runs. Without that, 477 lines were marked as alternatives, or not, the wrong way round.
- `references/platform-ps1.md`: index 0 reaches a function as `move a0, zero` (`0x00002021`), not as `addiu a0, zero, 0`. A scanner that looks for the constant alone loses the first line of every talk, or gives it the index of an earlier call.
- `references/translation.md` (Story pass): recordings order the lines of a talk, not the plot. Find the flag of the big reveal and list which talks test it: that gives the chapters, with proof.
- `references/translation.md` (Story pass): show a name and its reading together even when one was shown before, or the reviewer judges the reading alone.
- `references/translation.md` (Review): before taking or refusing a finding about `<s>`, read what the code passes. One word for "child" printed as if it were a name was wrong in two lines and right in the one that was reported.
- `references/graphics.md` (Survey): on PS1, render every image with a 16-colour palette as 4bpp too. An 8bpp-only sweep shows 4bpp lettering as noise: 24 Japanese pictures passed the survey and were only seen in the phase-7 shots.
- `references/platform-ps1.md`: armips is case-insensitive, so a `-equ` name collides with a label spelled the same in lower case; the error is "Parse error '0x...'" at the label.
- `references/emulator-qa.md`: PCSX-Redux `--debugger` ignores a pc written from an exec hook, and a patched instruction restored by the game's own code was still run as patched. To call a function from a state, patch a jump to a stub that guards itself with a flag.
- `references/platform-ps1.md`: in an interpreter game, a print call can reset the font, so a font code has to open each string; and a name can be copied byte by byte with a length cap (a 5-byte cap cut English names), which a string-literal audit misses.
- `references/emulator-qa.md`: a warp's last shot misses faults on the screens before it. Tournament bracket names cut to their tails, a title drawn as white blocks and a mis-sliced title card all showed only with `--shot-every` and circle presses.
- `references/emulator-qa.md`: a unit test that calls a hooked routine directly passes even when the game never reaches it (a dispatch table had been repointed). Assert the call site too.
- `references/graphics.md` §Survey: images with no palette of their own still carry lettering (status words, effect kanji, carved text). Render them all as 4bpp greys and look (1,018 images here); a palette-driven sweep misses them.
