import json
import struct

import pytest

import extract
import gametext
import textrefs
from jpcodec import Codec


@pytest.fixture
def codec(monkeypatch):
    monkeypatch.setattr(gametext, "tables", lambda _: {32: "　", 0xA0: "　", 0xB1: "あ", 0x64: "げ"})
    return Codec(b"")


def test_alphabets_aliases_controls_and_padding(codec):
    data = b"\xa0\xb1\x02\xb1\x01\x82\xa0\x18\x80\x13\x00\x1d%d%s\x20\x00\xff"
    source, end = codec.decode(data)
    assert source == " あ{kata}ア{hira}{sj}あ{name:80}{c13:00}[1D]%d%s　{end}"
    assert end == len(data)-1
    assert codec.encode(source) == data[:-1]


def test_plain_sjis_and_dangling_lead(codec):
    data = "あ%d\n".encode("cp932") + b"\0"
    source, end = codec.decode(data, literal=True)
    assert source == "あ%d{lf}{end}"
    assert codec.encode(source, literal=True) == data[:end]
    assert codec.decode(b"\x80\0") == ("[80]{end}", 2)
    with pytest.raises(ValueError, match="unterminated"):
        codec.decode(b"\x18\0\xb1\0", limit=2)


def test_refs_include_unaligned_word_and_signed_low():
    address = 0x800B9120
    data = struct.pack("<II", 0x3C04800C, 0x24849120) + b"\x00" + struct.pack("<I", address)
    assert set(textrefs.references(data)[address]) == {"p9", "h0+4"}


def test_source_is_immutable_but_translation_can_change():
    bank = json.loads((extract.SCRIPT / "MAIN.json").read_text(encoding="utf8"))
    assert bank[0]["id"] == "MAIN_000058"
    assert "そして歳月が 流れた" in bank[0]["jp"]
    changed = [dict(bank[0], en="Time passed.", status="draft"), *bank[1:]]
    extract.verify_rows("MAIN", bank, changed, "en")
    with pytest.raises(ValueError, match="strings"):
        extract.verify_rows("MAIN", bank, changed[:-1], "en")
    changed[0]["jp"] = ""
    with pytest.raises(ValueError, match="jp differs"):
        extract.verify_rows("MAIN", bank, changed, "en")


@pytest.mark.slow
def test_original_text_roundtrip(monkeypatch):
    monkeypatch.setattr("sys.argv", ["extract.py", "check"])
    extract.main()
