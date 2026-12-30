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
import vwf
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


def test_a_fighters_abilities_stand_in_columns():
    columns = {rid: re.findall(r"\{x:(\w\w)\}", composed(rid)) for rid in engtext.ABILITIES}
    assert all(found == ["06", "0E", "1A", "26", "32"] for found in columns.values()), columns
    ends = [(14 + 12 * i) * 4 + 20 for i in range(4)]  # four digits, 5 px each
    for rid in ("DMAP1_001AE0", "GOZEN_001864"):
        words = re.findall(r"\{x:(\w\w)\}\{color:\w\w\}(\w+)", composed(rid))
        for (at, word), end in zip(words, ends, strict=True):
            assert abs(4 * int(at, 16) + engtext.pixels(word) - end) <= 3, word


def test_what_a_fighter_gained_fits_before_its_arrows():
    old, new = insert.GAINS
    assert len(new) == len(old) and new.count(b"\x13\x03") == 4
    aptitude = insert.APTITUDE[1]
    assert len(aptitude) == len(insert.APTITUDE[0])
    assert max(vwf.width(f"{a} {b}", True) for a in ("Heart", "Mind") for b in ("Fire", "Water", "Air", "Earth")
               ) + 15 <= 4 * aptitude[aptitude.index(b"\x07") + 1] + 4  # the arrow's strokes start 5 px into it
    for rid, start in engtext.GAINS.items():
        text = composed(rid)
        assert text.startswith("{narrow}" + start) and text.count("{br}") == bool(start)
        label = re.sub(r"\{[^}]*\}", "", text)
        assert vwf.width(label, True) <= 4 * new[new.index(b"\x07") + 1] + 5, rid  # numbers have two digits of three


def test_the_markets_prices_stand_under_their_headings():
    goods = [vwf.width(ROWS[f"SCPS_100_{0x522EC + 4 * i:06X}"]["en"]) for i in range(8)
             if ROWS.get(f"SCPS_100_{0x522EC + 4 * i:06X}", {}).get("en")]
    assert goods and max(goods) <= 48
    for rid, (_, rows) in zip(("MAIN_00CA58", "MAIN_00CA70"), insert.MARKET_ROWS, strict=True):
        columns = [int(x, 16) * 4 for x in re.findall(r"\{x:(\w\w)\}", composed(rid))]
        goods_row, none_yet = rows[:23], rows[24:]
        assert rows[23] == 0 and [goods_row[i + 1] * 4 for i in range(len(goods_row) - 2)
                                  if goods_row[i] == 7 and goods_row[i + 2] == 0x13] == [columns[0], columns[0] + 32,
                                                                                         columns[0] + 64]
        assert none_yet.count(b"---") == 3
        for at, word, i in zip(columns, ("Now", "High", "Low"), range(3), strict=True):
            assert abs(at + vwf.width(word) - (columns[0] + 32 * i + 20)) <= 4, word


def test_the_price_charts_months_stand_24_pixels_apart():
    columns = [int(x, 16) for x in re.findall(r"\{x:(\w\w)\}", composed("MAIN_00CCB4"))]
    assert columns == list(range(10, 70, 6))


def test_equip_gears_list_has_rows_without_a_price():
    rows = {(name, at): new for name, at, _, new in insert.PATCHES}
    plain = rows["CMDMOD", 0x424]
    assert plain.endswith(b"\x14\0") and b"\x13" not in plain
    assert {rows["CMDMOD2", 0x424], rows["DUEL", 0x624E0], rows["MAIN", 0xCD30]} == {plain}
    new = insert.GEAR_LIST[2]
    assert len(new) == len(insert.GEAR_LIST[1]) and 0xCD04 + (new[25] & 0xFFFF) == 0xCD30
    for text in ("In storehouse: ", "In travel bag: "):
        assert vwf.width(text) + 2 * vwf.width("0") <= 112


def test_a_gods_gene_page_names_it_once():
    """The page prints name and reading, the same words in English: "Nikkoten Toki" stood there twice."""
    rows = {(name, at): new for name, at, _, new in insert.PATCHES}
    for module, at, text in (("KOSIN", 0xCDE0, 0xB98), ("YOSHI", 0x5364, 0x1414)):
        assert "{c14}{c14}{br}" in composed(f"{module}_{text:06X}")
        data = next((ROOT / "work/dat").glob(f"*/{module}.BIN"), None)
        if data is None:
            pytest.skip("needs the unpacked disc (work/dat)")
        data, reading = data.read_bytes(), int.from_bytes(rows[module, at][:2], "little")
        end = data.index(0, text)  # the reading sent is the last byte of the format's place, 00 whatever is written there
        assert text + reading == end | 3 and not any(data[end:(end | 3) + 1])


def test_an_icon_in_a_battle_list_hides_no_letter():
    # 131 px is the longest name, a spear: weapons stand on the left of the gear; the longest after it is 127
    for (_, new), longest in ((insert.FIGHT_GEAR, 127), (insert.FIGHT_BAG, 131)):
        first, second = new[:8], new[8:]  # the two strings of a row
        assert first.startswith(b"\x06\xa0\x07") and first[3] * 4 >= 16  # mark at 0, name 16 px on
        assert second[0] == second[3] == 7 and (second[4] - second[1]) * 4 >= 16
        assert second[4] * 4 + longest <= 288


def test_gear_in_the_battle_status_and_prizes_fit_their_columns():
    row = insert.PANEL_GEAR[1]
    assert (row[4] - row[1]) * 4 >= 131 and row[4] * 4 + 131 <= 288 - 8
    old, new = next((old, new) for name, at, old, new in insert.PATCHES if (name, at) == ("GOZEN", 0x65C88))
    assert len(old) == len(new) and new.count(b"\x14") == old.count(b"\x14") == 9
    first, second = insert.PRIZE_ROW[1] * 4, insert.PRIZE_ROW[5] * 4
    assert second - first == 144 and second + 131 <= 304 - 8


def test_repeats_of_a_row_in_another_module_get_the_same_columns():
    """The tournament's camp menu (CMDMOD2) repeats the dungeon's (CMDMOD); its rows had no stops and stood ragged."""
    by_text = {}
    for rid, row in ROWS.items():
        if row["en"] and rid.startswith(("CMDMOD", "MAIN_", "KOSIN", "YOSHI")) and engtext.stops_of(
                row, {**engtext.STOPS, **engtext.NUMBERS}):
            by_text[row["jp"], row["en"]] = composed(rid)
    ragged = [rid for rid, row in ROWS.items() if rid.startswith(("CMDMOD", "MAIN_", "KOSIN", "YOSHI"))
              and by_text.get((row["jp"], row["en"]), composed(rid) if row["en"] else None) != (composed(rid) if row["en"] else None)]
    assert len(by_text) > 15 and not ragged


def spans(rid):
    """(column, x, end) of each piece of the text after a jump, in pixels."""
    narrow = composed(rid).startswith(("{narrow}", "{clear}{narrow}")) or "{narrow}" in composed(rid)
    return [(4 * int(x, 16), 4 * int(x, 16) + vwf.width(re.sub(r"\{[^}]*\}", "", text), narrow))
            for x, text in re.findall(r"\{x:(\w\w)\}((?:(?!\{x:|\{br\}).)*)", composed(rid))]


def test_a_places_treasures_stand_apart():
    menus = {"FIELD_0006CC": 240, "FIELD_0007B4": 112, "FIELD_000700": 216}
    for rid, width in menus.items():
        found = spans(rid)
        assert all(b[0] - a[1] >= 5 for a, b in zip(found, found[1:]) if b[0] > a[0]), rid
        assert max(end for _, end in found) <= width, rid
    # "Body Armor" at 24, "Total Obtained" at 80
    for rid in ("FIELD_000774", "FIELD_0007D8"):
        assert 24 + vwf.width("Head Armor", True) < spans(rid)[1][0] and spans(rid)[1][1] < spans(rid)[2][0]
    for rank in ("FIELD_0007A4", "FIELD_0007AC", "FIELD_000808", "FIELD_000810", "FIELD_000818", "FIELD_000820"):
        assert re.fullmatch(r"\{narrow\}\{br\} \w+ \{end\}|\{br\}\{narrow\} \w+ \{end\}", composed(rank)), rank
    assert vwf.width(" 5th " + engtext.STRESS, True) < spans("FIELD_0007FC")[0][0]


def test_beaten_oni_fit_the_list_and_their_arts_the_page():
    listed = [composed(rid) for rid, r in ROWS.items() if "FIELD_0000E4" <= rid < "FIELD_000490" and r["en"]]
    assert len(listed) > 80 and max(map(windows.widest, listed)) <= 122
    for rid in ("FIELD_00022C", "FIELD_0001F0", "FIELD_0003AC"):
        assert windows.widest(composed(rid)) <= 112
    arts = [vwf.width(ROWS[rid]["en"], True) for rid in ROWS if "FIELD_000538" <= rid <= "FIELD_0006C0"]
    assert 4 * 0x2B + max(arts) <= 288


def test_the_camps_purse_ends_its_numbers_at_one_column():
    ends = [4 * int(x, 16) + 6 * int(n, 16) for x, n in re.findall(r"\{x:(\w\w)\}\{c13:(\w\w)\}", composed("CMDMOD_000254"))]
    assert ends == [128] * 3


def test_the_last_line_of_a_page_ends_before_the_advance_icon():
    for rid, row in ROWS.items():
        if row["en"] and "{wait}" in row["jp"]:
            for lines in engtext.layout(row, engtext.row_boxes(row), row["en"])[1]:
                if len(lines) >= 3:
                    assert engtext.pixels(re.sub(r"\{[^}]*\}|\|", "", lines[-1])) <= 272, rid


def test_the_silhouettes_positions_stay_numbers():
    assert "TITLE_00065C" in textbank.NOT_TEXT
