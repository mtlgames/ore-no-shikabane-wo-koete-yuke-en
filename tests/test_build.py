"""Disc roundtrip and failure cases for fixed-size edits."""
import struct

import pytest

import build
import oredat


@pytest.mark.slow
def test_identity_build():
    build.build(build.ROOT / "build" / "identity")


def test_repack_preserves_name_padding_and_updates_every_copy(tmp_path):
    original = bytearray(3 * 2048)
    struct.pack_into("<I", original, 0, 2)
    for i, offset in enumerate((2048, 4096)):
        struct.pack_into("<16sII", original, 4 + 24 * i, b"MOD.BIN\0junk", offset, 3)
        original[offset:offset + 3] = b"abc"
    member = tmp_path / "MOD.BIN"
    member.write_bytes(b"abc")
    assert oredat.repack(original, tmp_path) == original
    member.write_bytes(b"def")
    expected = original.copy()
    expected[2048:2051] = expected[4096:4099] = b"def"
    assert oredat.repack(original, tmp_path) == expected
    member.write_bytes(b"long")
    with pytest.raises(ValueError, match="expected 3 bytes"):
        oredat.repack(original, tmp_path)


@pytest.mark.parametrize("tail", [b"", b"b", b"aa"])
def test_verify_rejects_truncation_change_or_extension(tmp_path, tail):
    src, dst = tmp_path / "source", tmp_path / "rebuilt"
    src.write_bytes(bytes(2352) + b"a")
    dst.write_bytes(bytes(2352) + tail)
    with pytest.raises(ValueError, match="LBA 1"):
        build.verify(src, dst)
