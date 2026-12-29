"""check.py: the repo's one-command check, run by the pre-commit hook. Exit 0 only when every step passes.

Steps run side by side. pytest leaves out the `slow` marker (disc builds and emulator runs); add the text lint
(`tools/batches.py lint`) to STEPS once script/ exists."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = (["-m", "pytest", "-q", "-m", "not slow", "tests"],)

if __name__ == "__main__":
    running = [subprocess.Popen([sys.executable, "-X", "utf8", *step], cwd=ROOT) for step in STEPS]
    sys.exit(max([process.wait() != 0 for process in running]))
