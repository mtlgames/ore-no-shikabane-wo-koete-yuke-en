"""Casts spells in the developers' test battle and shoots each one closely, to see the lettering of its effect.

    python -X utf8 tools/debug/spells.py Warrior "Fire Rite" [--jp] [--out DIR]     `list` prints the names; --jp: the original

The battle set-up teaches everyone every spell and raises them by 50 or 100. Writes DIR/<spell>/ and DIR/<spell>.png, a
sheet of the shots (default work/qa/walks_spells).
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

import explore

ROOT = Path(__file__).resolve().parents[2]
JP = "rom/Ore no Shikabane wo Koete Yuke (Japan).cue"
GRID = [row.split(", ") for row in (  # the battle's list when every spell is known
    "Red Orb, Fire Bloom, Fire Frenzy, Skyburst", "Fire Wheel, Karma Fire, Fire Drake, Call Phoenix",
    "Twin Fans, Fire Ring, Twin Drakes, Call Firebird", "Red Tears, Bloodfire, Red Hell", "Oen, Mad Summer, Fudomyo",
    "Pinwheel, Swordwind, Palm Storm", "Pebbles, Wild Stones, Gozumaru", "Shiranami, Kegon Falls, Manahime",
    "Rumble, Dodoro, Demon Ring", "Ikazuchimaru, Raiden, Indorahime, Thunder Lion",
    "Hebimaro, Midzuchi, White Mirror, Dark Mirror", "Sengenji, Oshizu, Maruko, Iyohime",
    "Ochibo, Haruna, Himiko, Sage's Sake", "Soul Pledge, Soul Call, Soul Gift", "Kurara, Netaro, Lightless, Nowaki",
    "Hayase, Hayatori, Midoro, Heat Haze", "Genpachi, Yumeko, Taishoten, Tokoyomi", "Warrior, Moeko, Bonpin",
    "Rust Spear, Snap Spear, Steal Spear", "Guardian, Oko, Ishizaru", "Shave Shield, Pierce Shield, Split Shield",
    "Fire Rite, Water Rite, Air Rite, Earth Rite", "Cremation, Water Burial, Sky Burial, Earth Burial")]
# learn all, grow by 50, the first group of dungeon 1; past the start of the fight; the spell list
SETUP = "up right circle down circle up right right circle circle cross right circle circle -*4 circle cross circle"
STEP, COLS = 14, 8


def cast(name, disc, out, frames, target):
    start = at = explore.scene_frames()["battle_setup"]
    press = []

    def add(keys, wait):
        nonlocal at
        for key in explore.repeat(keys).split():
            if key != "-":
                press.append(f"6 {key}")
                at += 6
            press.append(f"{wait} -")
            at += wait

    row = next(i for i, names in enumerate(GRID) if name in names)
    add(SETUP, explore.WAIT)
    add(" ".join(["down"] * row + ["right"] * GRID[row].index(name)), 30)
    begin = at
    add("circle " + target, 90)
    shots = list(range(begin, at + frames, STEP))
    folder = out / name.replace(" ", "_").replace("'", "")
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("f*.png"):
        old.unlink()
    with (folder / "run.txt").open("w", encoding="utf8") as log:
        code = subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", disc, "--out", str(folder),
                               "--script", "tools/debug/warp.lua", "--var", "SCENE='battle_setup'", "--var",
                               f"PRESS_AT={start}", "--var", f"PRESS='{';'.join(press)}'", "--frames", str(shots[-1] + 5),
                               "--shots", ",".join(map(str, shots))],
                              cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode
    images = sorted(folder.glob("f0*.png"))
    sheet = Image.new("RGB", (COLS * 240, -(-len(images) // COLS) * 190 or 190), "#400040")
    draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(images):
        x, y = i % COLS * 240, i // COLS * 190
        sheet.paste(Image.open(path).convert("RGB").resize((240, 180)), (x, y + 10))
        draw.text((x + 2, y), path.stem, fill="#ffff00")
    sheet.save(folder.with_suffix(".png"))
    return code, len(images)


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("spells", nargs="+")
    args.add_argument("--jp", action="store_true")
    args.add_argument("--out")
    args.add_argument("--frames", type=int, default=500, help="how long to shoot after the target is chosen")
    args.add_argument("--target", default="circle circle", help="the presses from the target list on")
    a = args.parse_args()
    if a.spells == ["list"]:
        print("\n".join(", ".join(row) for row in GRID))
        return 0
    out = (ROOT / (a.out or "work/qa/walks_spells" + "_jp" * a.jp)).resolve()
    bad = 0
    with ThreadPoolExecutor(4) as pool:
        disc = JP if a.jp else "build/oreshika_en.cue"
        for name, (code, count) in zip(a.spells, pool.map(lambda n: cast(n, disc, out, a.frames, a.target), a.spells)):
            bad += code != 0
            print(name, "exit", code, count, "shots", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
