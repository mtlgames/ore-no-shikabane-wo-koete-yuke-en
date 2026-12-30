"""bank.asm's run-time word wrap (space_wrap), run on a fake window: at a space the word after it, with what the game
fills in, must fit the line, else a new line starts in place of the space."""
import faulthandler
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import namecode  # noqa: E402
import textbank  # noqa: E402
import tinyfont  # noqa: E402
import vwf  # noqa: E402

unicorn = pytest.importorskip("unicorn")
from unicorn import mips_const as mips  # noqa: E402

faulthandler.disable()  # unicorn handles its own Windows exceptions; pytest would print a traceback for each
EXE = ROOT / "work/disc/SCPS_100.74"
WINDOW, TEXT, ARGS, ITEM, STOP = 0x80100000, 0x80101000, 0x80102000, 0x80103000, 0x80104000
SAVE, HEAD = 0x80110000, 0x80120000
NEWLINE, SCROLL, PUT, CURSOR = 0x8001AE40, 0x8001AEB4, 0x8001B2F4, 0x8008F6B8


@pytest.fixture(scope="module")
def exe():
    if not EXE.exists() or not (ROOT / "tools/armips").exists():
        pytest.skip("needs the extracted disc (work/disc) and armips")
    image = bytearray(EXE.read_bytes())
    vwf.install(image)
    textbank.hooks(image)
    return bytes(image)


def run(exe, text, x, right=272, args=(), left=0, save=None, narrow=False, letter=" "):
    """The space (or `letter`) before `text` printed at x: ("wrap" | "space" | "tight", a letter drawn a pixel closer)."""
    mu = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
    mu.mem_map(0, 0x200000)  # kseg0 addresses reach the same memory

    def put(address, data):
        mu.mem_write(address & 0x1FFFFFFF, data)

    put(0x8000F800, exe)  # armips' view: the file's first byte at 8000F800
    put(HEAD, textbank.HEAD)  # a module's bank, which names are spelled from
    put(textbank.SYMBOLS["bank_base"], struct.pack("<I", HEAD))
    for stub in (NEWLINE, SCROLL, PUT):
        put(stub, struct.pack("<II", 0x03E00008, 0))  # jr ra; nop
    window = bytearray(0x40)
    struct.pack_into("<H", window, 0x18, left)
    struct.pack_into("<H", window, 0x1C, right)
    struct.pack_into("<H", window, 0x24, x)
    put(WINDOW, bytes(window))
    put(TEXT, text + b"\0")
    for i, value in enumerate(args):
        put(ITEM + 64 * i, value + b"\0")
        put(ARGS + 4 + 4 * i, struct.pack("<I", ITEM + 64 * i))
    put(CURSOR, struct.pack("<I", TEXT))
    put(CURSOR + 0x48, struct.pack("<I", ARGS))
    put(CURSOR + 0x51, bytes([narrow]))
    gp = 0x80061000
    put(gp + 0x11B0, struct.pack("<I", WINDOW))
    put(gp + 0x11E0, struct.pack("<I", SAVE))
    for at, field in (save or {}).items():
        put(SAVE + at, field + b"\0")
    called = []
    for stub in (NEWLINE, PUT):
        mu.hook_add(unicorn.UC_HOOK_CODE, lambda *a, s=stub: called.append(s), begin=stub, end=stub)
    mu.reg_write(mips.UC_MIPS_REG_GP, gp)
    mu.reg_write(mips.UC_MIPS_REG_SP, 0x801F0000)
    mu.reg_write(mips.UC_MIPS_REG_A0, ord(letter))
    mu.reg_write(mips.UC_MIPS_REG_RA, STOP)
    mu.emu_start(textbank.SYMBOLS["panel_wrap"], STOP, count=20000)  # it hands other windows to space_wrap
    assert len(called) == 1
    assert mu.reg_read(mips.UC_MIPS_REG_PC) == STOP and mu.reg_read(mips.UC_MIPS_REG_SP) == 0x801F0000
    if called[0] == PUT and mu.reg_read(mips.UC_MIPS_REG_A1):
        return "tight"
    return "wrap" if called[0] == NEWLINE else "space"


def width(text, narrow=False):
    return vwf.width(text, narrow)


def test_the_card_header_takes_the_family_name(exe):
    """The English campaign title is long: the memory card header gets the family name, a Japanese title stays."""

    def header(title, family):
        mu = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
        mu.mem_map(0, 0x200000)
        for address, data in ((0x8000F800, exe), (TEXT, title + b"\0"), (ARGS + 4, family + b"\0"),
                              (0x80061C18, struct.pack("<I", ARGS))):
            mu.mem_write(address & 0x1FFFFFFF, data)
        for reg, value in ((mips.UC_MIPS_REG_A0, ITEM), (mips.UC_MIPS_REG_A1, TEXT), (mips.UC_MIPS_REG_RA, STOP),
                           (mips.UC_MIPS_REG_SP, 0x801F0000)):
            mu.reg_write(reg, value)
        mu.emu_start(textbank.CARD_NAME, STOP, count=2000)
        return bytes(mu.mem_read(ITEM & 0x1FFFFFFF, 24)).split(b"\0")[0].decode("shift_jis")

    assert header(b"Eerie\xa0Ayako\xa0War\xa0Tales", b"Abe") == "Ａｂｅ"
    assert header("妖説桝田戦記".encode("shift_jis"), b"Abe") == "妖説桝田戦記"


def test_the_interpreter_calls_it(exe):
    """English letters and the space reach the wrap (vwf.asm's dispatch), or none of this runs in the game."""
    word = lambda address: struct.unpack_from("<I", exe, address - 0x8000F800)[0]
    handlers = {word(0x80011994 + 4 * code) for code in range(0x20, 0x7F)}
    assert handlers == {0x8001EB94}
    assert word(0x8001EB94) == 0x0C000000 | (textbank.SYMBOLS["panel_wrap"] & 0x0FFFFFFF) >> 2


def test_the_status_panel_never_wraps(exe):
    """Its two columns are placed by jumps: a space there stays a space, however long the word after it."""
    assert run(exe, b"Counter", 200, right=210) == "space"


def test_plain_words(exe):
    at = 272 - width(" Kyoto")
    assert run(exe, b"Kyoto now", at) == "space"
    assert run(exe, b"Kyoto now", at + 1) == "wrap"
    assert run(exe, b"Kyoto\x0dnow", at + 1) == "wrap"
    assert run(exe, b"Kyoto", 0) == "space"  # the line's start: nowhere better to go
    assert run(exe, b" Kyoto", 270) == "space"  # no word follows
    assert run(exe, b"\x0dKyoto", 270) == "space"


def test_a_narrow_row_that_just_fits_stays_whole(exe):
    """The world map's "Charge Oni Records Treasures Back" is as wide as its window: with the wide font's blank before
    "Back" the row broke there, and its one-row window scrolled the other three commands away."""
    at = 160 - width(" Back", True)
    assert (width(" "), width(" ", True)) == (4, 3)  # what the routine adds for the blank
    assert run(exe, b"Back", at, right=160, narrow=True) == "space"
    assert run(exe, b"Back", at + 1, right=160, narrow=True) == "wrap"
    at = 272 - width(" ") - width("Back", True)  # the blank is still in the font before the word's own code
    assert run(exe, b"\x04Back", at) == "space"
    assert run(exe, b"\x04Back", at + 1) == "wrap"


def test_a_name_too_wide_for_a_portrait_label_is_drawn_tighter(exe):
    """The camp's cards showed only "u" of Todoromaru: the label's one row wrapped. Whatever module prints it, a 48 px
    label in the narrow font draws a wide name with its letters a pixel closer, and leaves a short one alone."""
    assert run(exe, b"odoromaru", 0, right=48, narrow=True, letter="T") == "tight"
    assert run(exe, b"enta", 0, right=48, narrow=True, letter="G") == "space"
    assert run(exe, b"odoromaru", 0, right=48, letter="T") == "space"  # a menu 48 px wide, in the regular font
    assert run(exe, b"odoromaru", 0, right=96, narrow=True, letter="T") == "space"


def test_a_colour_pop_takes_no_argument(exe):
    """The god list's element ends {pop}{br}: the word stops at that line end, not in the next row."""
    at = 184 - width(" Fire")
    assert run(exe, b"\x0e\x01Fire\x0f\x0dTatarajinnai", at, right=184) == "space"


def test_values_the_game_fills_in(exe):
    item = b"Heavenly"
    at = 272 - width(" " + item.decode() + "!")
    assert run(exe, b"\x14! Good", at, args=(item + b" Sword",)) == "space"
    assert run(exe, b"\x14! Good", at + 1, args=(item + b" Sword",)) == "space"  # the "!" follows the whole value
    assert run(exe, b"\x14! Good", at + 1, args=(item,)) == "wrap"
    assert run(exe, b"\x13\x04 ryo", 272 - width(" ") - 24, args=(b"",)) == "space"
    assert run(exe, b"\x13\x04 ryo", 272 - width(" ") - 23, args=(b"",)) == "wrap"
    # 18 xx: the name is measured where the save holds it (the clan 80, the leader 81, member slot 1)
    for code, place in ((0x80, 4), (0x81, 0xC), (1, 0x4EC2 + 8)):
        for field, drawn in ((b"Saki", width("Saki")), (namecode.encode("Shichihonmatsu"), width("Shichihonmatsu")),
                             (namecode.encode("Machimachimachimachimachi"), tinyfont.layout("Machimachimachimachimachi")[1])):
            text, save = bytes([0x18, code]) + b" Clan", {place: field}
            assert run(exe, text, 272 - width(" ") - drawn, save=save) == "space", (code, field)
            assert run(exe, text, 273 - width(" ") - drawn, save=save) == "wrap", (code, field)
    assert run(exe, b"\x18\x82 Clan", 272 - width(" ") - 54) == "space"  # the game works 82 out: an estimate
    assert run(exe, b"\x18\x82 Clan", 273 - width(" ") - 54) == "wrap"


def test_narrow_and_stubbed_values(exe):
    word = "Kyoto"
    assert run(exe, b"\x04" + word.encode(), 272 - width(" ") - width(word, True)) == "space"
    # a stub 1B a b c 00 (a resident string, here the second argument's) is followed to its word
    stub = b"\x1b" + textbank.digits(ITEM + 64 - 0x80000000, 3)
    at = 272 - width(" " + word)
    assert run(exe, b"\x14", at, args=(stub, word.encode())) == "space"
    assert run(exe, b"\x14", at + 1, args=(stub, word.encode())) == "wrap"


def test_nested_value(exe):
    at = 272 - width(" ab")
    assert run(exe, b"\x14 x", at, args=(b"\x14", b"ab")) == "space"
    assert run(exe, b"\x14 x", at + 1, args=(b"\x14", b"ab")) == "wrap"
