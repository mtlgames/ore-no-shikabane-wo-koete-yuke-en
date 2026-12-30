"""The scene tour for the visual reviewers: walk every scene, dungeon event and menu, and make contact sheets.

    python -X utf8 tools/tour.py [NAME ..] [--jp] [--jobs 4] [--again]

The walks are tools/debug/tour.tsv (name, scene, keys; the scenes of tools/debug/explore.py, `dungeon3@AEF8` plays that
event of tools/debug/events.tsv, `*8` repeats a key). Every event gets a walk of its own. English sheets go to
work/qa/tour/scene_NAME_NN_sheet.png; --jp walks the original disc into work/qa/tour_jp/ under the same names, so that
the skill's vqa.py pairs them. --stress walks the disc of `STRESS_ITEM=1 tools/build.py --out build/stress` (every item
has the longest name) with the widest names and the largest numbers a family can have (longnames.py) into
work/qa/tour_stress/. A walk already made on the same disc with the same keys is kept unless --again.
"""
import argparse
import hashlib
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import explore  # noqa: E402

DISCS = {False: "build/oreshika_en.cue", True: "rom/Ore no Shikabane wo Koete Yuke (Japan).cue"}
STRESS = "build/stress/oreshika_en.cue"
COLS, ROWS, ZOOM = 3, 3, 2
EVENT_KEYS = "circle*13"


def walks():
    """[(name, scene, keys)] of tour.tsv and one for each dungeon event."""
    out = []
    for line in (ROOT / "tools/debug/tour.tsv").read_text(encoding="utf8").splitlines():
        if line and not line.startswith("#"):
            out.append(tuple(line.split("\t")))
    for line in (ROOT / "tools/debug/events.tsv").read_text(encoding="utf8").splitlines():
        if not line.startswith("#"):
            event, dungeons, arg = line.split("\t")
            out.append((f"event_{event}", f"dungeon{dungeons[0]}@{event}" + (f":{arg}" if arg != "-" else ""), EVENT_KEYS))
    return [(name, scene, re.sub(r"(\S+)\*(\d+)", lambda m: " ".join([m[1]] * int(m[2])), keys)) for name, scene, keys in out]


def sheets(name, images, keys, out):
    """Pages of nine shots; a shot equal to the one before it is left out."""
    from PIL import Image, ImageDraw
    for old in out.glob(f"scene_{name}_[0-9][0-9]_sheet.png"):
        old.unlink()
    shots, last = [], None
    for path, key in zip(images, ["", *keys.split()]):
        shot = Image.open(path).convert("RGB")
        shot = shot if shot.size == (320, 240) else shot.resize((320, 240), Image.NEAREST)
        if shot.tobytes() != last:
            shots.append((key, shot))
        last = shot.tobytes()
    size = COLS * ROWS
    for page in range(0, len(shots), size):
        part = shots[page:page + size]
        sheet = Image.new("RGB", (COLS * 320 * ZOOM, -(-len(part) // COLS) * (240 * ZOOM + 14)), "#400040")
        draw = ImageDraw.Draw(sheet)
        for i, (key, shot) in enumerate(part):
            x, y = i % COLS * 320 * ZOOM, i // COLS * (240 * ZOOM + 14)
            sheet.paste(shot.resize((320 * ZOOM, 240 * ZOOM), Image.NEAREST), (x, y + 14))
            draw.text((x + 2, y + 2), f"{page + i} {key}", fill="#ffff00")
        sheet.save(out / f"scene_{name}_{page // size + 1:02d}_sheet.png")
    return -(-len(shots) // size)


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("names", nargs="*")
    args.add_argument("--jp", action="store_true")
    args.add_argument("--stress", action="store_true")
    args.add_argument("--draft", action="store_true", help="sheets into work/qa/tour_try/, beside a review that is running")
    args.add_argument("--jobs", type=int, default=4)
    args.add_argument("--again", action="store_true")
    a = args.parse_args()
    os.environ["DISC"] = image = STRESS if a.stress else DISCS[a.jp]
    if a.stress:
        os.environ["LONG"] = "1"
    disc = hashlib.sha1((ROOT / image).with_suffix(".bin").read_bytes()).hexdigest()
    kind = "_try" if a.draft else "_stress" if a.stress else "_jp" * a.jp
    out, runs = ROOT / f"work/qa/tour{kind}", ROOT / f"work/qa/walks{kind}"
    out.mkdir(parents=True, exist_ok=True)
    frames, failed = explore.scene_frames(), []
    warp = (ROOT / "tools/debug/warp.lua").read_text(encoding="utf8")

    def walk(job):
        name, scene, keys = job
        done, key = runs / name / "done", hashlib.sha1(f"{disc} {scene} {keys} {warp}".encode()).hexdigest()
        if not a.again and done.exists() and done.read_text() == key:
            return f"{name}: kept"
        code, images = explore.run(job, runs, frames)
        if code or len(images) != len(keys.split()) + 1:
            failed.append(name)
            return f"{name}: FAILED, exit {code}, {len(images)} shots"
        pages = sheets(name, images, keys, out)
        done.write_text(key)
        return f"{name}: {len(images)} shots, {pages} sheets"

    jobs = [w for w in walks() if (not a.names or w[0] in a.names) and not (a.jp and w[1] == "save")]
    with ThreadPoolExecutor(a.jobs) as pool:
        for line in pool.map(walk, jobs):
            print(line, flush=True)
    print(f"{len(jobs)} walks, {len(failed)} failed: {' '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
