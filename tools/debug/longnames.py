"""The widest names the game can give a family, as the warps' POKE value (tools/debug/warp.lua).

    python -X utf8 tools/debug/longnames.py          print "POKE='...'" for --var
    python -X utf8 tools/debug/longnames.py SCENE..  run those warps with it; shots in work/qa/names/SCENE/
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools")]

import namecode  # noqa: E402
import vwf  # noqa: E402
from marker_windows import groups  # noqa: E402
from skill import SKILL  # noqa: E402

SURNAME, HEAD, MEMBERS, STRIDE = 0x80062144, 0x8006214C, 0x8006218E, 0x258  # the warps' family in RAM
TREE, TREE_STRIDE = 0x80064700, 0x18
COUNT = 9  # members of the warps' family
MONEY, RICH = 0x80065F0C, (9999999).to_bytes(4, "little") * 3  # money, Devotion and its total: seven digits each


def widest(group, count):
    """The `count` widest pool names of a group that a name field can hold."""
    names = set()
    for bank in ("MAIN", "TITLE"):
        for row in json.loads((ROOT / f"script/{bank}.json").read_text(encoding="utf8")):
            if group in groups(row) and row["en"]:
                names.add(row["en"])
    return sorted(names, key=lambda n: (-vwf.width(n), n))[:count]


CUSTOM = "Machimachimachimachimachi"  # the widest name a player can type (five units, 127 px narrow)


def poke(custom=False):
    family, members = widest("surname", 1)[0], widest("member", COUNT)
    if custom:
        family, members = CUSTOM, [CUSTOM] * COUNT
    places = [(SURNAME, family), (HEAD, members[0])]
    places += [(MEMBERS + i * STRIDE, name) for i, name in enumerate(members)]
    # the table the family tree builds its labels from
    places += [(TREE + i * TREE_STRIDE, name) for i, name in enumerate(members)]
    return ",".join([f"{at:08X}:{namecode.encode(name).hex()}" for at, name in places] + [f"{MONEY:08X}:{RICH.hex()}"])


def main(scenes):
    """--custom: the widest typed name in every place instead of the widest pool names."""
    custom = "--custom" in scenes
    scenes = [s for s in scenes if s != "--custom"]
    value = f"POKE='{poke(custom)}'"
    if not scenes:
        print(value)
        return
    for scene in scenes:
        out = f"work/qa/names/{scene}"
        done = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"),
                               "build/oreshika_en.cue", "--out", out, "--script", "tools/debug/warp.lua",
                               "--var", f"SCENE='{scene}'", "--var", value, "--frames", "10500"
                               if scene.startswith("menu_") else "6600"], cwd=ROOT, capture_output=True, text=True)
        print(scene, done.returncode, f"{out}/final.png")


if __name__ == "__main__":
    main(sys.argv[1:])
