"""Item and technique names on every screen that shows them, at the width they are drawn with: the narrow font's
advances, a family name in a technique counted at 54 px, against each display's own room (px)."""
import json
import struct
import sys
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import batches  # noqa: E402
import engtext  # noqa: E402
import gfx  # noqa: E402
from PIL import Image  # noqa: E402

ITEM_SCREENS = {"storehouse and travel bag, per column": 136, "sell list": 152, "Equip Gear": 176,
                "status gear page": 204, "window over the reward reel": 184}
ART_SCREENS = {"status art page": 204}
DETAIL_LINE, DETAIL_GAP = 288, 20  # the storehouse's line under the list: the name, a space, its reading
ITEM_TABLES = ((0x42038, 0x42770, 28), (0x42770, 0x42C44, 12), (0x42C44, 0x45EA0, 28))  # records: name, reading


@cache
def rows():
    return json.loads((ROOT / "script/SCPS_100.json").read_text(encoding="utf8"))


def english(row):
    by = {r["id"]: r for r in rows()}
    return row["en"] or by[row["same"]]["en"]


def items():
    """(name, reading) rows of every item record."""
    at = {int(ref[1:], 16): r for r in rows() for ref in r["ptr"] if ref[0] == "p"}
    return [(at[p], at[p + 4]) for start, end, stride in ITEM_TABLES for p in range(start, end, stride)
            if p in at and p + 4 in at]


def test_every_item_name_is_whole_on_every_screen():
    names = [english(name) for name, _ in items()]
    assert len(names) > 600
    for screen, room in ITEM_SCREENS.items():
        cut = [n for n in names if engtext.pixels(n, True) > room]
        assert not cut, f"{screen} ({room} px): {cut}"


def test_name_and_reading_share_the_detail_line():
    pairs = [(english(n), english(r)) for n, r in items() if r["en"] or r.get("same")]
    cut = [p for p in pairs if sum(engtext.pixels(s, True) for s in p) + DETAIL_GAP > DETAIL_LINE]
    assert not cut


def test_every_credit_strip_is_on_screen():
    """The roll draws a strip at twice its width, roles from x 12, on a 320 px screen."""
    steps = {s["name"]: s for s in gfx.read_table(gfx.GFX / "credits.tsv", gfx.STEP)}
    cut = [row["name"] for row in gfx.manifest(["credits"]) if row["name"] in steps
           and Image.open(gfx.english(row)).width * 2 > (308 if steps[row["name"]]["align"] == "l" else 320)]
    assert not cut


def test_every_art_name_is_whole():
    arts = [e["en"] for e in batches.index().values() if "skill" in e["boxes"]]
    assert len(arts) > 30
    for screen, room in ART_SCREENS.items():
        cut = [n for n in arts if engtext.pixels(n, True) > room]
        assert not cut, f"{screen} ({room} px): {cut}"
