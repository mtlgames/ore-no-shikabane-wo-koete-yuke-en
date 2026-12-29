"""Stubs lead to their English: the layout of tools/textbank.py, decoded the way tools/asm/bank.asm decodes it."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import textbank  # noqa: E402

BASE = textbank.BASE


def number(raw):
    """Base-254 digits as bank.asm reads them."""
    n = 0
    for b in raw:
        n = n * 254 + b + (b < 0x25) - 2
    return n


def test_digits_skip_nul_and_percent():
    for n in (0, 1, 34, 35, 36, 253, 254, 64515):
        raw = textbank.digits(n)
        assert 0 not in raw and 0x25 not in raw and number(raw) == n
    assert number(textbank.digits(0x1B79F0, 3)) == 0x1B79F0
    with pytest.raises(ValueError):
        textbank.digits(254 * 254)


def test_stubs_lead_to_their_strings():
    class Script:
        def resident(self, key):
            strings = [(0, 40, b"a" * 60 + b"\0"), (40, 12, b"short\0"), (52, 4, b"Male\0"),
                       (56, 80, b"b" * 90 + b"\0"), (136, 8, b"tail fits this\0"), (144, 8, b"tail fits this\0")]
            return list(textbank.pack(strings, BASE))

    bank = textbank.Bank(Script())
    data = bytearray(152)
    textbank.write(data, bank.add("X"))

    def text(at):
        if data[at] == 0x1A:
            image, start = bank.data, number(data[at + 1:at + 3]) * 4
        elif data[at] == 0x1B:
            image, start = data, number(data[at + 1:at + 4]) + 0x80000000 - BASE
        else:
            image, start = data, at
        return bytes(image[start:image.index(0, start) + 1])

    assert [text(at) for at in (0, 40, 52, 56, 136, 144)] == [
        b"a" * 60 + b"\0", b"short\0", b"Male\0", b"b" * 90 + b"\0", b"tail fits this\0", b"tail fits this\0"]
    assert data[136] == 0x1B and data[144] == 0x1B  # moved behind another stub, once for both
    assert data[136:140] == data[144:148]
