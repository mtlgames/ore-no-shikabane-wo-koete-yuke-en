"""Phase 8's check: the built disc boots, every string was printed on it, and every sheet of it was reviewed as ok.

    python -X utf8 tools/phase8_check.py        (about 5 min; needs build/ and the reports in work/qa/)

What it reads is made by tools/textwall.py run + sheets, tools/tour.py and the visual reviewers (docs/re/debug.md).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUE = "build/oreshika_en.cue"
CHECKS = [
    ("tools/windows.py",),  # no window in the code is narrower than its English
    ("tools/skill.py", "emu.py", CUE, "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"),
    ("tools/textwall.py", "cover"),  # each string printed by the game on this text, or waived with a reason
    ("tools/skill.py", "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts"),
    # the longest item name in every row, the widest family names, seven-digit money (tools/tour.py --stress)
    ("tools/skill.py", "qa_gate.py", "check", "work/qa/stress/manifest.tsv", "work/qa/stress/verdicts"),
    ("tools/gfxseen.py", "check"),  # each redrawn picture was on a screen of the walks, or listed with a reason
]


def main():
    failed = [" ".join(check) for check in CHECKS
              if subprocess.run([sys.executable, "-X", "utf8", *check], cwd=ROOT).returncode]
    if failed:
        sys.exit("phase 8 is not done:\n" + "\n".join(failed))
    print("phase 8: all checks passed")


if __name__ == "__main__":
    main()
