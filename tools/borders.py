"""rectcover.py over every redraw: strokes of the original that run past a text rect, and pixels changed outside them.

    python -X utf8 tools/borders.py [group ..]     needs work/gfx/jp (tools/gfx.py extract); prints only the findings
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import gfx
from skill import SKILL

ROOT = gfx.ROOT


def one(row, rects):
    png = ROOT / f"work/gfx/jp/{row['group']}/{row['name']}.png"
    run = subprocess.run([sys.executable, "-X", "utf8", SKILL + "/scripts/rectcover.py", str(png), *rects,
                          "--new", str(gfx.english(row))], capture_output=True, text=True, encoding="utf8")
    return f"{row['group']}/{row['name']}", run.returncode, (run.stdout + run.stderr).strip()


def main(groups):
    jobs, waived = [], gfx.keep()
    for row in gfx.manifest(groups):
        table = ROOT / f"gfx/{row['group']}.tsv"
        if row["name"] in waived or not table.exists():
            continue
        rects = [r["box"] for r in gfx.read_table(table, gfx.STEP) if r["name"] == row["name"] and r["box"]]
        if rects:
            jobs.append((row, rects))
    with ThreadPoolExecutor(8) as pool:
        found = [(name, text) for name, code, text in pool.map(lambda j: one(*j), jobs) if code]
    for name, text in found:
        print(f"== {name}\n" + "\n".join(text.splitlines()[:4]))
    print(f"{len(jobs)} images checked, {len(found)} with findings: {' '.join(n for n, _ in found)}")


if __name__ == "__main__":
    main(sys.argv[1:])
