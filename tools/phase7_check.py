"""Phase 7's check: nothing left open in the two lists, tests and lint, a build, and every scene on that build.

    python -X utf8 tools/phase7_check.py        (~15 min: the scenes run under the emulator)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LISTS = ("docs/phase7.md", "docs/polish.md")


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, check=True)


def main():
    still = [f"{name}: {line}" for name in LISTS
             for line in (ROOT / name).read_text(encoding="utf8").splitlines() if line.startswith("- [ ]")]
    if still:
        sys.exit(f"{len(still)} items open, first ones:\n" + "\n".join(still[:5]))
    run("tools/check.py")
    run("tools/build.py")
    run("tools/writes.py", "--disc", "build/oreshika_en.cue")  # each step's bytes, then the built disc itself
    run("tools/debug/check_debug.py", "build/oreshika_en.cue", "--jobs", "4")


if __name__ == "__main__":
    main()
