"""Offline checks for the marker disc. No emulator, source disc or plugin required."""
from collections import Counter
import json
import struct

import pytest

import halfwidth
import marker
from marker_windows import groups, item_fields, visible


def test_dispatch_has_no_new_code_or_other_control_changes():
    font = halfwidth.FONT
    data = bytearray(font + 192 * 16)
    data[font+16:] = b"\x80" * (191 * 16)
    site = 0x8001EB94 - 0x8000F800
    struct.pack_into("<II", data, site, 0x0C006CBD, 0x240400A4)
    table = halfwidth.DISPATCH
    for i in range(32, 127):
        struct.pack_into("<I", data, table+4*i, 0x8001EB94 if i == 96 else 0x8001EBA4)
    before = bytes(data)
    halfwidth.install(data)
    assert len(before) == len(data)
    assert data[site:site+8] == struct.pack("<II", 0x0C006CBD, 0)
    assert struct.unpack_from("<95I", data, table+128) == (0x8001EB94,)*95
    allowed = set(range(table+128, table+127*4)) | set(range(site+4, site+8))
    for c in halfwidth.GLYPHS:
        pos = font + (ord(c)-32)*16
        allowed.update(range(pos, pos+16))
    assert all(i in allowed for i, (x, y) in enumerate(zip(before, data)) if x != y)
    glyphs = {bytes(data[i:i+16]) for i in range(font+65*16, font+91*16, 16)}
    assert len(glyphs) == 26
    with pytest.raises(ValueError):
        halfwidth.install(data)


def test_mark_ignores_control_arguments_printf_and_sjis_trails():
    raw = b"\x18\x00\x1c\x09\x8a\xbf\x93\xfa\x0d%3d\x16\x41\xa1%s\x09"
    assert list(marker.ink(raw, False)) == [4, 5, 6, 7, 14]
    code, marked, letters = marker.mark(raw, False, Counter())
    assert code == "AAA" and letters == "[AAA]"
    assert marked == b"\x18\x00\x1c\x09[AAA\x0d%3d\x16\x41]%s\x09"
    with pytest.raises(ValueError):
        list(marker.ink(b"\x18", False))
    with pytest.raises(ValueError):
        list(marker.ink(b"\x82", True))


def test_compact_tags_do_not_alias():
    tags = {marker.tag(i, n) for n, count in ((1, 67), (2, 1046), (3, 22446)) for i in range(count)}
    assert len(tags) == 23559
    assert not any(set(tag) & set("%[]\\") for tag in tags)
    with pytest.raises(ValueError):
        marker.tag(len(marker.ALPHABET), 1)


def test_item_record_columns_and_projection():
    assert item_fields({"ptr": ["p4216C"]}) == ["detail-name", "inventory", "loot"]
    assert item_fields({"ptr": ["p42170"]}) == ["reading"]
    assert item_fields({"ptr": ["p42174"]}) == ["effect"]
    assert "equipment" in item_fields({"ptr": ["p42C7C"]})
    assert visible("{color:01}A{br}{c13:03}{name:80}{wait}{end}") == r"A\n888MMMMMM\n"


def test_box_inventory():
    groups_seen = set()
    for bank in (marker.ROOT / "script").glob("*.json"):
        for row in json.loads(bank.read_text(encoding="utf8")):
            groups_seen.update(groups(row))
    lines = (marker.ROOT / "docs/boxes.tsv").read_text(encoding="utf8").splitlines()
    table = [line.split("\t") for line in lines if line and not line.startswith("#")]
    assert all(len(row) == 5 and int(row[2]) > 0 and row[3].endswith(".png") for row in table)
    assert len(table) == len(groups_seen)
    assert {row[0] for row in table} == groups_seen
