"""Windows as wide as their English, title cards centred, and the battle commands in columns in every module."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import engtext
import insert
import textbank
import windows

ROWS = {r["id"]: r for p in sorted((ROOT / "script").glob("*.json")) for r in json.loads(p.read_text(encoding="utf8"))}


def composed(rid):
    row = ROWS[rid]
    return engtext.compose(row, engtext.row_boxes(row), row["en"] or ROWS[row["same"]]["en"])


@pytest.mark.skipif(not (ROOT / "work/dat").exists(), reason="needs the original disc's files")
def test_no_window_is_narrower_than_its_text():
    pairs = [(name, at, width, rid, px) for name, at, width, _, found, *_ in windows.windows() for rid, px, _ in found if width]
    assert len(pairs) > 600
    assert not [p for p in pairs if p[4] > p[2] and p[3] not in windows.known()]


def test_a_window_is_sized_once():
    places = [(module, at) for module, at, *_ in insert.WINDOWS]
    assert len(places) == len(set(places))
    assert all(new & 0xFFFF <= 312 for *_, new in insert.WINDOWS if new >> 16 == 0x2406)


def test_windows_follow_registers_through_a_jump():
    base = textbank.BASE
    words = [0x24060040, 0x24041000, insert.jal(windows.RECT), 0x24070030,  # li a2, 64 / li a0 / call / li a3, 48
             0x08000000 | (base + 32 & 0x0FFFFFFF) >> 2, 0x3C04800C, 0x03E00008, 0,  # j on / lui a0
             0x24841234, insert.jal(0x8001E418), 0, 0x03E00008, 0]
    calls = list(windows.after(words, 2))
    assert calls[0][1][6] == 64 and calls[0][1][7] == 48
    assert [(f, regs[4]) for f, regs in calls[1:]] == [(0x8001E418, 0x800C1234)]
    assert windows.setter(words, 2) == 0


def test_title_cards_and_the_opening_notice_are_centred():
    cards = [rid for rid, row in ROWS.items() if row["en"] and engtext.centred(row)]
    assert len(cards) == 32
    for rid in cards:
        lines = composed(rid).replace("{end}", "").split("{br}")
        assert len(lines) == (3 if rid == engtext.DISCLAIMER else 2), rid
        spans = []
        for line in lines:
            at = re.search(r"\{x:(\w\w)\}", line)
            left = 4 * int(at[1], 16) if at else 0
            spans.append(2 * left + engtext.pixels(re.sub(r"\{[^}]*\}", "", line)))
        assert max(spans) - min(spans) <= 4, rid


def test_battle_commands_stand_in_columns_in_every_module():
    found = [rid for rid, row in ROWS.items() if "{c06}攻撃 " in row["jp"]]
    assert len(found) == 15
    assert {tuple(re.findall(r"\{x:(\w\w)\}", composed(rid))) for rid in found} == {("00", "0A") * 3}


def test_the_silhouettes_positions_stay_numbers():
    assert "TITLE_00065C" in textbank.NOT_TEXT
