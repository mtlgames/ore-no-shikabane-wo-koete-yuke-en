# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/setup.md`: the PCSX-Redux GUI keyboard check needs real window focus, so an unattended run can't do it (same finding in sibling repos); `emu.py --selfcheck` proves headless input only.
- `references/platform-ps1.md`: check the disc for developer files (`*.SYM`, `*.MAP`); this one ships them, from a slightly different build, so align functions by size (`tools/sym.py --retail`) instead of trusting addresses.
- `references/platform-ps1.md`: `dumpsxiso`'s extracted `.STR` files have no sector headers and `ffmpeg` rejects them; copy the raw 2352-byte sectors from the `.bin` (`tools/rawcut.py`).
- `scripts/doctor.py`: its smoke run needs nothing from the other checks, so `tools/doctor_check.py` starts both at once.
