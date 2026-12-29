# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/setup.md`: the PCSX-Redux GUI keyboard check needs real window focus, so an unattended run can't do it (same finding in sibling repos); `emu.py --selfcheck` proves headless input only.
- `scripts/doctor.py`: its smoke run needs nothing from the other checks, so `tools/doctor_check.py` starts both at once.
