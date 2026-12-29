"""The phase-2 check: every scene from a cold boot, then load the save the menu_save scene wrote.

    python -X utf8 tools/debug/check_debug.py [DISC.cue] [--jobs N]

Exit 0 when all of them pass. States and proof shots go to work/states/, the save to work/saves/first_month.mcd.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CUE = "rom/Ore no Shikabane wo Koete Yuke (Japan).cue"
# title > 開始 > continue > slot 1 > yes, then wait for the load
LOAD_ROUTE = "4500 -;6 start;300 -;6 circle;180 -;6 right;45 -;6 circle;500 -;6 circle;400 -;6 circle;400 -;6 circle;3000 -"


def regen(cue, jobs, *extra):
    return subprocess.run(
        [sys.executable, "-X", "utf8", "tools/skill.py", "scene_states.py", "regen", "tools/debug/scenes.tsv",
         "--rom", cue, "--warp", "tools/debug/warp.lua", "--out", "work/states", "--jobs", str(jobs), *extra],
        cwd=ROOT,
    ).returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cue", nargs="?", default=CUE)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    if regen(a.cue, a.jobs):
        sys.exit(1)
    save = ROOT / "work" / "saves" / "first_month.mcd"
    save.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "work" / "states" / "_run" / "menu_save" / "memcard1.mcd", save)
    # --resume keeps the states just made, so only the save is run
    sys.exit(regen(a.cue, a.jobs, "--resume", "--sav-cases", "work/saves/first_month.mcd", "--sav-route", LOAD_ROUTE,
                   "--sav-flag", "80061c90=30"))


if __name__ == "__main__":
    main()
