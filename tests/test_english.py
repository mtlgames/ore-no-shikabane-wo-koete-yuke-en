"""The English side: LZ compressor, translator form and the way back to game codes. No disc needed."""
import random
import re

import pytest

import batches
import engtext
import gametext
import lzx
import vwf
from jpcodec import Codec

ROWS = [(row, e["boxes"]) for _, _, es in batches.docs() for e in es for row in e["rows"] if row.get("en")]


@pytest.fixture
def codec(monkeypatch):
    monkeypatch.setattr(gametext, "tables", lambda _: {32: "　", 0xA0: "　", 0xB1: "あ", 0x64: "げ"})
    return Codec(b"")


@pytest.mark.parametrize("raw", [b"", b"a", b"ab" * 3000, bytes(range(256)) * 3, b"\0" * 5000])
def test_lzx_round_trip(raw):
    assert lzx.decompress(lzx.compress(raw))[0] == raw


def test_lzx_round_trip_on_noise_with_repeats():
    rng = random.Random(5)
    words = [rng.randbytes(rng.randint(1, 40)) for _ in range(30)]
    raw = b"".join(rng.choice(words) for _ in range(900))
    packed = lzx.compress(raw)
    assert lzx.decompress(packed)[0] == raw
    assert len(packed) < len(raw)


def test_fonts_cover_ascii_within_the_glyph_slot():
    for narrow in (False, True):
        assert set(map(chr, range(33, 127))) <= set(vwf.font(narrow))
    assert vwf.width("iii") < vwf.width("WWW")
    assert vwf.width("Clan", True) < vwf.width("Clan")


def test_numbers_stand_in_columns():
    for narrow in (False, True):
        assert len({vwf.width(c, narrow) for c in "0123456789" + vwf.PAD}) == 1
    assert not [row["id"] for row, _ in ROWS if vwf.PAD in row["en"]]
    assert engtext.place_stops(" Attack <n:7> Vigor <n:7>", (12, 25, 36)) == " Attack{x:0C}<n:7>{x:19}Vigor{x:24}<n:7>"
    assert engtext.place_stops("Now or then Speed <n:3>", (9,), numbers=True) == "Now or then Speed{x:09}<n:3>"
    composed = {row["id"]: engtext.compose(row, boxes, row["en"]) for row, boxes in ROWS
                if engtext.stops_of(row, {**engtext.STOPS, **engtext.NUMBERS})}
    assert len(composed) > 40 and all("{x:" in text for text in composed.values())


def controls(source):
    """Codes that act on the game. Fonts and breaks belong to the layout; text speed changes between two voice sync
    points are dropped on purpose, because the next sync point brings the text back in time."""
    source = engtext.FONT_CODES.sub("", source)
    return ["{x:}" if c.startswith("{x:") else c  # a column may move: English columns are wider
            for c in re.findall(r"\{[^}]*\}|%[-+#0-9]*[a-zA-Z]", source)
            if c not in ("{br}", "{lf}") and not c.startswith("{pause:")]


def test_longer_english_types_faster():
    assert engtext.faster(0x08, 3) == 0x18
    assert engtext.faster(0x10, 4) == 0x50  # 64 = 16 << 2, past the five-bit range
    assert engtext.faster(0x50, 1) == 0x50
    assert engtext.faster(0xE0, 3) == 0xE0  # the player's own setting


def test_compose_keeps_every_control_code():
    wrong = []
    for row, boxes in ROWS:
        got, want = controls(engtext.compose(row, boxes, row["en"])), controls(row["jp"])
        # the composer places every cell of these itself, and pins the columns of a cursor menu (engtext.columns)
        if row["jp"].startswith(tuple(engtext.PLACED)) or "{c06}" in row["jp"] and "{x:" not in row["jp"]:
            got = [c for c in got if c != "{x:}"]
        if engtext.stops_of(row, {**engtext.STOPS, **engtext.NUMBERS}):  # and the stops of a status table
            got, want = ([c for c in codes if c != "{x:}"] for codes in (got, want))
        if engtext.centred(row):  # placed by engtext.centre
            got, want = ([c for c in codes if c[:3] not in ("{x:", "{y:")] for codes in (got, want))
        if sorted(got) != sorted(want):
            wrong.append(row["id"])
    assert not wrong, f"{len(wrong)} of {len(ROWS)}: {wrong[:20]}"


def test_composed_english_encodes_and_keeps_one_terminator(codec):
    wrong = []
    for row, boxes in ROWS:
        source = engtext.compose(row, boxes, row["en"])
        plain = engtext.SYMBOL.sub("", source)
        try:
            raw = codec.encode(plain, literal=row["kind"] == "sjis")
        except (KeyError, ValueError) as error:
            wrong.append((row["id"], str(error)[:60]))
            continue
        if raw.count(b"\0") < 1 or raw[-1:] != b"\0":
            wrong.append((row["id"], "terminator"))
    assert not wrong, f"{len(wrong)} of {len(ROWS)}: {wrong[:12]}"


def test_rows_that_share_their_japanese_hold_one_english():
    assert batches.divergent(batches.index()) == []
    entry = {"rows": [{"id": "A_1", "en": "Skip it"}, {"id": "B_1", "en": "Give it a miss"}]}
    assert len(batches.divergent({"A_1": entry})) == 1
