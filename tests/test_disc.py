"""The rebuilt disc, unpacked: every string reached through its stub and the installed bank table, every picture and
name in place, no step writing outside its own places (tools/writes.py). Needs tools/build.py's output."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CUE = ROOT / "build/oreshika_en.cue"


@pytest.mark.slow
def test_the_built_disc_holds_what_the_build_meant():
    assert CUE.exists(), "run tools/build.py first"
    run = subprocess.run([sys.executable, "-X", "utf8", "tools/writes.py", "--disc", str(CUE)], cwd=ROOT,
                         capture_output=True, text=True, encoding="utf8", stdin=subprocess.DEVNULL)
    assert run.returncode == 0, run.stdout[-4000:] + run.stderr[-4000:]
