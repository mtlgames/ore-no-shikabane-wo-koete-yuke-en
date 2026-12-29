"""Phase-6 check: script translated and reviewed, every chapter passed, every surveyed picture redrawn or kept.

    python -X utf8 tools/phase6_check.py

Steps run side by side, under a minute. Exit 0 = pass. The review reports and verdicts live in work/ (not in git): without
them this check can't pass on a fresh clone.
"""
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"
HEAVY = ("frames", "areas", "credits", "title", "dungeons", "maps records shops", "command banners screens town")  # slowest first


def tool(*args):
    done = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8")
    return done.returncode, (done.stdout + done.stderr).strip()


def chapters():
    """The verdicts are about the chapter files, so those must match the script as it is now."""
    with tempfile.TemporaryDirectory() as fresh:
        code, text = tool("tools/batches.py", "chapters", "--out", fresh)
        if code:
            return code, text
        new = {p.name: p.read_bytes() for p in Path(fresh).glob("*.txt")}
    old = {p.name: p.read_bytes() for p in (STORY / "chapters").glob("*.txt")}
    stale = sorted(n for n in new.keys() | old.keys() if new.get(n) != old.get(n))
    return int(bool(stale) or not new), f"{len(new)} chapters, {len(stale)} out of date {stale[:5]}"


def survey():
    """Every row of the survey table is done, and every picture belongs to a row."""
    sys.path.insert(0, str(ROOT / "tools"))
    import gfx
    names = {f"{r['group']}/{r['name']}" for r in gfx.manifest()}
    names |= {f"faces/{r['name']}" for r in gfx.read_table(ROOT / "gfx/faces.tsv", ["name", "plate", "clear", "text"])}
    kept = {f"{r['group']}/{r['name']}" for r in gfx.manifest() if r["name"] in gfx.keep()}
    rows, covered, waived, bad = 0, set(), set(), []
    table = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").split("| Group | What", 1)[1].split("\n\n")[0]
    for line in table.splitlines()[2:]:
        cells = [c.strip() for c in line.strip("|").split(" | ")]
        rows += 1
        if len(cells) != 5 or not cells[4]:
            bad.append(f"{cells[0]}: no English column")
            continue
        found = set()
        for pattern in re.findall(r"`([a-z]+/[^`]+)`", cells[4]):
            hits = {n for n in names if fnmatch(n, pattern)}
            if not hits:
                bad.append(f"{cells[0]}: no picture {pattern}")
            found |= hits
        if not found and not re.search(r"\b(?:kept|text): \S", cells[4]):
            bad.append(f"{cells[0]}: neither redrawn, text nor kept: {cells[4]}")
        covered |= found
        if "kept: " in cells[4]:
            waived |= found
    bad += [f"{n}: in no survey row" for n in sorted(names - covered)]
    bad += [f"{n}: kept Japanese, but its survey row doesn't say so" for n in sorted(kept - waived)]
    return int(bool(bad) or not rows), "\n".join([f"{rows} survey rows, {len(names)} pictures, {len(bad)} problems", *bad])


def main():
    steps = {
        **{f"pictures {g}": lambda g=g: tool("tools/gfx.py", "check", *g.split()) for g in HEAVY},
        "text": lambda: tool("tools/batches.py", "lint"),  # `batches.py check` plus: no Japanese line without English
        "batch reviews": lambda: tool("tools/review.py", "check"),
        "chapters": chapters,
        "story pass": lambda: tool("tools/skill.py", "qa_gate.py", "check", STORY / "manifest.tsv", STORY / "verdicts"),
        "story reports": lambda: tool("tools/review.py", "story-check"),  # each about the chapter as it is now
        "survey": survey,
        "prints": lambda: tool("tools/gfx_faces.py", "check"),
        "tests": lambda: tool("-m", "pytest", "-q", "tests/test_english.py", "tests/test_story.py"),
    }
    with ThreadPoolExecutor(min(10, os.cpu_count() or 4)) as pool:
        results = dict(zip(steps, pool.map(lambda f: f(), steps.values())))
    for name, (code, text) in results.items():
        lines = text.splitlines()
        print(f"{'FAIL' if code else 'ok  '} {name}: " + ("\n     ".join(lines[-15:]) if code else lines[0] if lines else ""))
    return int(any(code for code, _ in results.values()))


if __name__ == "__main__":
    sys.exit(main())
