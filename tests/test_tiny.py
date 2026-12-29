"""bank.asm's tiny rows (tiny_fit, tiny_draw), run in Unicorn: no name a player can have loses a letter in a cell."""
import faulthandler
import struct
import sys
from itertools import product
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import namecode  # noqa: E402
import textbank  # noqa: E402
import tinyfont  # noqa: E402
import vwf  # noqa: E402
from test_names import pool_names  # noqa: E402
from test_wrap import EXE, HEAD, STOP, WINDOW, exe  # noqa: E402,F401

unicorn = pytest.importorskip("unicorn")
from unicorn import mips_const as mips  # noqa: E402

faulthandler.disable()
NAME, GP, PUT, FONT = 0x80101000, 0x80061000, 0x8001B2F4, 0x80048F48
MODE = 0x8008F709
CELLS = (48, 96, 112, 128, 184, 232, 288)  # the widths of the windows that print names
CUSTOM = "Machimachimachimachimachi"


def machine(exe, name, window, narrow=True):
    mu = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
    mu.mem_map(0, 0x200000)

    def put(address, data):
        mu.mem_write(address & 0x1FFFFFFF, data)

    put(0x8000F800, exe)
    put(HEAD, textbank.HEAD)
    put(textbank.SYMBOLS["bank_base"], struct.pack("<I", HEAD))
    frame = bytearray(0x40)
    struct.pack_into("<H", frame, 0x1C, window)
    put(WINDOW, bytes(frame))
    put(GP + 0x11B0, struct.pack("<I", WINDOW))
    put(NAME, name.encode("ascii") + b"\0")
    put(MODE, bytes([narrow]))
    put(PUT, struct.pack("<II", 0x03E00008, 0))  # moji816_put: jr ra
    mu.reg_write(mips.UC_MIPS_REG_GP, GP)
    mu.reg_write(mips.UC_MIPS_REG_SP, 0x801F0000)
    return mu


def call(mu, symbol, register, value):
    mu.reg_write(register, value)
    mu.reg_write(mips.UC_MIPS_REG_RA, STOP)
    mu.emu_start(textbank.SYMBOLS[symbol], STOP, count=100000)
    assert mu.reg_read(mips.UC_MIPS_REG_PC) == STOP
    return mu.reg_read(mips.UC_MIPS_REG_V0)


def fit(exe, name, window):
    return call(machine(exe, name, window), "tiny_fit", mips.UC_MIPS_REG_A0, NAME)


def drawn(exe, name, window, narrow=True):
    """The pixels of the glyphs tiny_draw hands to moji816_put, joined at their advances: 16 rows of bits."""
    mu = machine(exe, name, window, narrow)
    width = call(mu, "tiny_fit", mips.UC_MIPS_REG_A0, NAME)
    rows, x = [0] * 16, [0]
    slot = FONT + (0xBF if narrow else 0x5F) * 16

    def take(*_):
        assert mu.reg_read(mips.UC_MIPS_REG_A0) == 0x7F and mu.reg_read(mips.UC_MIPS_REG_A1) == 0
        glyph = bytes(mu.mem_read(slot & 0x1FFFFFFF, 16))
        for row in range(15):
            rows[row] |= glyph[row] << 56 >> x[0]
        x[0] += glyph[15]

    mu.hook_add(unicorn.UC_HOOK_CODE, take, begin=PUT, end=PUT)
    call(mu, "tiny_draw", mips.UC_MIPS_REG_V0, width)
    assert mu.reg_read(mips.UC_MIPS_REG_SP) == 0x801F0000 and x[0] == width
    return rows


def expected(name):
    rows = [0] * 16
    for letter, x, y in tinyfont.layout(name)[0]:
        for i, bits in enumerate(tinyfont.rows(letter)):
            rows[y + i] |= bits << 61 >> x
    return rows


def test_pool_names_keep_their_font_in_every_cell(exe):
    """Given names in the cells beside a column and the labels, surnames in the headers."""
    members = [n for n in pool_names() if vwf.width(n, True) <= 57]
    assert not [n for n in members for cell in CELLS if fit(exe, n, cell)]
    surnames = [n for n in pool_names() if vwf.width(n, True) > 57]
    assert surnames and not [n for n in surnames for cell in (112, 128, 184 + 8, 288) if fit(exe, n, cell)]


@pytest.mark.parametrize("narrow", (True, False))
@pytest.mark.parametrize("name", (CUSTOM, "Shichihonmatsu", "Yamamachihonma", "Nishimachishiro", "Shishishishishi",
                                  "Tachinishitachinishiyana", "Kyogyagyugyobya"))
def test_a_long_typed_name_is_drawn_whole_in_two_rows(exe, name, narrow):
    assert namecode.decode(namecode.encode(name)) == name
    assert drawn(exe, name, 48, narrow) == expected(name)


def test_the_widest_names_the_save_can_hold_fit_every_cell():
    """Five units, each among the widest: the two rows stay inside a 48 px label with the "!" after them."""
    widest = sorted(namecode.UNITS, key=lambda u: -sum(map(tinyfont.advance, u)))[:12]
    for units in product(widest, repeat=5):
        name = "".join(units).capitalize()
        placed, width = tinyfont.layout(name)
        assert width <= 45 and len(placed) == len(name), name
        assert max(x + tinyfont.advance(c) for c, x, _ in placed) <= tinyfont.ROW, name


def test_every_letter_has_a_tiny_glyph():
    letters = "abcdefghijklmnopqrstuvwxyz"
    assert list(tinyfont.GLYPHS) == list(letters + letters.upper())
    assert all(len(set(map(len, g.split()))) == 1 and len(g.split()) == 7 for g in tinyfont.GLYPHS.values())
    assert textbank.UNITS_OFF == textbank.TINY_SLICES + len(tinyfont.table())
