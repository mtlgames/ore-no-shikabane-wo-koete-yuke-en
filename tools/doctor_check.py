"""Phase 0 check: the skill's doctor with --guard, and beside it a smoke boot of the original disc to its title menu.

    python -X utf8 tools/doctor_check.py

The two run at the same time (they share nothing); exit 0 only when both pass.
"""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
STEPS = {
    "doctor": ["doctor.py", str(ROOT), "--guard"],
    "smoke": ["emu.py", "rom/Ore no Shikabane wo Koete Yuke (Japan).cue", "--out", "work/qa/smoke_jp",
              "--route", "tools/routes/boot.txt", "--smoke"],
}

if __name__ == "__main__":
    running = {name: subprocess.Popen([sys.executable, "-X", "utf8", str(Path(SCRIPTS, script)), *args], cwd=ROOT)
               for name, (script, *args) in STEPS.items()}
    codes = {name: process.wait() for name, process in running.items()}
    print("  ".join(f"{name}: exit {code}" for name, code in codes.items()))
    sys.exit(any(codes.values()))
