"""Goes to maps of a dungeon and shoots each one, for the area cards, the doors and the signs inside.

    python -X utf8 tools/debug/maps.py 2:19 5:0-20 [--jp] [--shots 10] [--press "6 circle;60 -"]     DUNGEON:MAP or range
    python -X utf8 tools/debug/maps.py 1:14@18      by another entrance than the map menu's (20)
    python -X utf8 tools/debug/maps.py cards        the twelve painted area cards (or one by name, e.g. maiden)

Writes work/qa/walks_maps/<dungeon>_<map>/ and one sheet work/qa/walks_maps.png, a row a map (warp.lua's MAP).
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
JP = "rom/Ore no Shikabane wo Koete Yuke (Japan).cue"
ARRIVE, EVERY = 6060, 50  # warp.lua leaves for the map at about 6050, when the dungeon's first floor has faded in


# The painted area cards, shown on the way out of a map: name -> dungeon, map, and warp.lua's CARD (the calls of 0x80128EF0)
CARDS = {
    "palace": (1, 14, "16,17,8013FA64,0"), "maiden": (2, 20, "21,22,8013FC18,801477B0"),
    "kujuro": (3, 17, "18,7,8013FB90,80146970"), "inari": (4, 28, "32,16,8013FA14,80141060"),
    "ice": (5, 1, "10,3,8013F914,801411E8"), "hakkotsu": (6, 2, "3,5,8013FB48,80142360"),
    "redyears": (7, 0, "14,53,801401AC,801456F8"), "golden": (8, 73, "74,100,801408C4,8014E110"),
    "sai": (9, 0, "4,6,8013F9E4,0"), "needles": (9, 5, "12,8,8013FAA8,80142004"),
    "blood": (9, 5, "12,8,8013FAAC,80142038"), "shura": (9, 16, "20,23,8013FF94,801449DC"),
}


def visit(dungeon, number, entry, disc, out, shots, press, card=""):
    folder = out / (f"{dungeon}_{number:02d}" + f"_{entry}" * (entry != 20) + f"_{card}" * bool(card))
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    at = [ARRIVE + 460 * bool(card) + EVERY * i for i in range(shots)]
    extra = ["--var", f"CARD='{CARDS[card][2]}'"] if card else []
    if card:
        press += ";370 -;6 circle;60 -"  # the name of the map in between
    with (folder / "run.txt").open("w", encoding="utf8") as log:
        code = subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", disc, "--out", str(folder),
                               "--script", "tools/debug/warp.lua", "--var", f"SCENE='dungeon{dungeon}'", "--var",
                               f"MAP={number}", "--var", f"ENTRY={entry}", "--var", f"PRESS='{press}'", *extra, "--frames", str(at[-1] + 5), "--shots",
                               ",".join(map(str, at))],
                              cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode
    return folder, code


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("maps", nargs="+")
    args.add_argument("--jp", action="store_true")
    args.add_argument("--shots", type=int, default=10)
    args.add_argument("--press", default="800 -;6 circle;60 -")
    a = args.parse_args()
    todo = []
    for item in a.maps:
        if item in CARDS or item == "cards":
            todo += [(*CARDS[name][:2], 20, name) for name in (CARDS if item == "cards" else [item])]
            continue
        dungeon, span = item.split(":")
        span, _, entry = span.partition("@")
        first, _, last = span.partition("-")
        todo += [(int(dungeon), n, int(entry or 20)) for n in range(int(first), int(last or first) + 1)]
    out = ROOT / ("work/qa/walks_maps" + "_jp" * a.jp)
    disc = JP if a.jp else "build/oreshika_en.cue"
    sheet = Image.new("RGB", (160 * a.shots, 132 * len(todo)), "#400040")
    draw, bad = ImageDraw.Draw(sheet), 0
    with ThreadPoolExecutor(4) as pool:
        for row, (folder, code) in enumerate(pool.map(lambda t: visit(*t[:3], disc, out, a.shots, a.press, *t[3:]), todo)):
            bad += code != 0
            draw.text((2, row * 132), f"{folder.name} exit {code}", fill="#ffff00")
            for col, path in enumerate(sorted(folder.glob("f0*.png"))[: a.shots]):
                sheet.paste(Image.open(path).convert("RGB").resize((160, 120)), (col * 160, row * 132 + 12))
    sheet.save(out.with_suffix(".png"))
    print(len(todo), "maps,", bad, "failed;", out.with_suffix(".png"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
