"""The windows tools/windows.py can't judge (their text comes from another function), followed in the running game.

    python -X utf8 tools/windowseen.py run [NAME ..] [--jobs 4]    every walk of tools/tour.py with a hook that logs who
                                                                   opens each window and prints each string
                                                                   (tools/debug/whomakes.lua) into work/qa/who/; walks
                                                                   already logged on this disc are kept
    python -X utf8 tools/windowseen.py report                      strings wider than the window they were printed after,
                                                                   then the windows no walk opened

A string is matched to the last window opened before it, which can be the wrong one: look at the shots before fixing.
The copies of the battle code in 15 modules count as one.
"""
import argparse
import hashlib
import os
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import engtext
import textbank
import tour
import windows

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/qa/who"
DISC = os.environ.get("DISC", "build/oreshika_en.cue")
WINDOW = re.compile(r"WHO \d+ window \S+ \S+ w=(-?\d+) h=(-?\d+) ra=(\w+) code=(\w+)")
PRINT = re.compile(r"WHO \d+ print (\w+) ra=\w+ win=(\w+):(\w+):(-?\d+)")


def run(names, jobs):
    os.environ.update(WHO="1", DISC=DISC)
    disc = hashlib.sha1((ROOT / DISC).with_suffix(".bin").read_bytes()).hexdigest()
    frames, failed = tour.explore.scene_frames(), []

    def walk(job):
        name, scene, keys = job
        done, key = OUT / name / "done", f"{disc} {scene} {keys}"
        if done.exists() and done.read_text() == key:
            return f"{name}: kept"
        code, _ = tour.explore.run(job, OUT, frames)
        for shot in (OUT / name).glob("f*.png"):
            shot.unlink()  # the tour has the pictures
        if code:
            failed.append(name)
            return f"{name}: FAILED, exit {code}"
        done.write_text(key)
        return f"{name}: logged"

    todo = [w for w in tour.walks() if not names or w[0] in names]
    with ThreadPoolExecutor(jobs) as pool:
        for line in pool.map(walk, todo):
            print(line, flush=True)
    print(f"{len(todo)} walks, {len(failed)} failed: {' '.join(failed)}")
    return 1 if failed else 0


def report():
    opened, printed = set(), defaultdict(set)
    logs = sorted(OUT.glob("*/log.txt"))
    for log in logs:
        for line in log.read_text(encoding="utf8", errors="replace").splitlines():
            if m := WINDOW.search(line):
                opened.add((int(m[3], 16) - 8, int(m[4], 16)))
            elif m := PRINT.search(line):
                printed[int(m[2], 16) - 8, int(m[3], 16), int(m[4])].add((int(m[1], 16), log.parent.name))
    sites, code = defaultdict(list), {}
    for name, at, width, height, found, words, _ in windows.windows():
        code[name] = words
        sites[textbank.BASE + at, words[at // 4 + 2]].append((name, at, width, height, bool(width and found)))
    texts, bad = dict(windows.english()), 0
    for (call, word, width), strings in sorted(printed.items()):
        for at, walk in sorted(strings):
            if at < textbank.BASE:
                ids = [f"{windows.EXE}_{at - 0x8000F800:06X}"]
            else:
                ids = [f"{name}_{at - textbank.BASE:06X}" for name, *_ in sites.get((call, word), ())]
            for rid in ids:
                if rid not in texts or rid in windows.known():
                    continue
                row, en = texts[rid]
                pixels = windows.widest(engtext.compose(row, engtext.row_boxes(row), en))
                if pixels > width:
                    bad += 1
                    print(f"{pixels} px in {width}\t{rid}\twindow {call:08X}\t{walk}\t{en[:90]}")
                    break
    unseen = [group for site, group in sites.items() if site not in opened and not all(known for *_, known in group)]
    for group in unseen:
        name, at, width, height, _ = group[0]
        print(f"never opened\t{name}+{at:X}\t{width}x{height}\t{len(group)} modules")
    print(f"{len(logs)} walks, {len(opened)} windows opened, {bad} strings to look at, {len(unseen)} windows never opened")
    return 1 if bad or not opened else 0


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("what", choices=("run", "report"))
    args.add_argument("names", nargs="*")
    args.add_argument("--jobs", type=int, default=4)
    a = args.parse_args()
    sys.exit(run(a.names, a.jobs) if a.what == "run" else report())
