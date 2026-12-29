"""Names in their stored form (tools/namecode.py), and the pools textbank.py packs them into."""
import json
import sys
from pathlib import Path
from struct import pack, unpack_from

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import namecode  # noqa: E402
import textbank  # noqa: E402


def pool_names():
    for key in textbank.POOLS:
        rows = json.loads((ROOT / f"script/{key}.json").read_text(encoding="utf8"))
        by_id = {r["id"]: r for r in rows}
        for row in rows:
            if textbank.is_name(row):
                yield row["en"] or by_id[row["same"]]["en"]


def test_every_pool_name_fits_and_reads_back():
    for name in pool_names():
        raw = namecode.encode(name)
        assert len(raw) <= namecode.LIMIT and namecode.decode(raw) == name, name


def test_a_name_ends_at_appended_text():
    assert namecode.decode(namecode.encode("Shichihonmatsu") + b" Blood") == "Shichihonmatsu"


def test_unit_bytes_and_slots():
    assert namecode.FIRST + len(namecode.UNITS) <= 0x100 and len(set(namecode.UNITS)) == len(namecode.UNITS)
    assert all(len(u) < namecode.SLOT for u in namecode.UNITS)
    with pytest.raises(ValueError):
        namecode.encode("Abcdefghijk")


def test_names_are_packed_and_repointed():
    class Script:
        banks = {"TITLE": [{"id": f"TITLE_{at:06X}", "max": 4, "en": en, "same": None, "ptr": [f"p{slot:X}"]}
                           for at, slot, en in ((0, 16, "Saki"), (8, 20, "Yoshitaka"))]}
        by_id = {}

    # the last word spells a name's address too, as compressed picture bytes can: it is not a recorded slot
    data = bytearray(16) + pack("<III", textbank.BASE, textbank.BASE + 8, textbank.BASE)
    named = textbank.is_name
    textbank.is_name = lambda row: True
    try:
        textbank.names(Script(), "TITLE", data)
    finally:
        textbank.is_name = named
    read = [data[at - textbank.BASE:data.index(0, at - textbank.BASE)] for at in unpack_from("<II", data, 16)]
    assert [namecode.decode(bytes(r)) for r in read] == ["Saki", "Yoshitaka"]
    assert unpack_from("<I", data, 24)[0] == textbank.BASE
