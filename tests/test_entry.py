"""The name entry's assembled routines (tools/asm/entry.asm), run in Unicorn for both modules that have the screen.

Every pool name is typed letter by letter, confirmed, edited and confirmed again: what the screen draws must be the
letters typed, and what Done puts in the field must read back as the name. Needs work/disc, work/dat and armips.
"""
import json
import sys
from functools import cache
from pathlib import Path
from struct import unpack_from

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import namecode  # noqa: E402
import nameentry  # noqa: E402
import textbank  # noqa: E402
import vwf  # noqa: E402
from textrefs import BASE  # noqa: E402

unicorn = pytest.importorskip("unicorn")
from unicorn import mips_const as mips  # noqa: E402

EXE = ROOT / "work/disc/SCPS_100.74"
MODULES = {"TITLE": ROOT / "work/dat/ORE3/TITLE.BIN", "MAIN": ROOT / "work/dat/ORE2/MAIN.BIN"}
pytestmark = pytest.mark.skipif(not EXE.exists(), reason="needs the extracted disc (work/)")

PRINT, SOUND = 0x8001E418, 0x800277D0
STUBS = (PRINT, SOUND, 0x80026800, 0x800267D0)  # the print, the error sound, the window's select and restore
FIELD, PROMPT, STACK, STOP = 0x801F0000, 0x801F0100, 0x801FF000, 0x801F0200
HEAD = 0x801C0000  # where the test puts the bank's head, which holds the name units


def physical(address):
    return address & 0x1FFFFFFF


@cache
def built():
    exe = bytearray(EXE.read_bytes())
    vwf.install(exe)  # the widths the screen measures
    textbank.hooks(exe)
    modules = {path: bytearray(path.read_bytes()) for path in MODULES.values()}
    nameentry.patch(modules, textbank.SYMBOLS)
    return bytes(exe), {path.stem: bytes(data) for path, data in modules.items()}


class Screen:
    def __init__(self, key):
        exe, modules = built()
        self.at = nameentry.MODULES[key]
        self.code = modules[key]
        self.cpu = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
        self.cpu.mem_map(0, 0x200000)
        self.cpu.mem_write(physical(0x80010000), exe[0x800:])
        self.cpu.mem_write(physical(BASE), self.code)
        self.cpu.mem_write(physical(HEAD), textbank.HEAD)
        self.cpu.mem_write(physical(textbank.SYMBOLS["bank_base"]), HEAD.to_bytes(4, "little"))
        self.cpu.mem_write(physical(self.at["DEST"]), FIELD.to_bytes(4, "little"))
        self.drawn, self.sounds = None, []
        for stub in STUBS:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.stub, begin=stub, end=stub)

    def stub(self, cpu, address, size, user):
        if address == PRINT:  # printf(format, prompt, name)
            drawn = self.string(cpu.reg_read(mips.UC_MIPS_REG_6))
            self.narrow, self.drawn = drawn.startswith("\x04"), drawn.lstrip("\x04")
            assert self.narrow == (vwf.width(self.drawn) > 88), drawn  # entry.asm's WIDE
        if address == SOUND:
            self.sounds.append(cpu.reg_read(mips.UC_MIPS_REG_4))
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_31))

    def string(self, address):
        return bytes(self.cpu.mem_read(physical(address), 32)).split(b"\0")[0].decode("latin1")

    def call(self, function, a0=0):
        self.cpu.reg_write(mips.UC_MIPS_REG_4, a0)
        self.cpu.reg_write(mips.UC_MIPS_REG_29, STACK)
        self.cpu.reg_write(mips.UC_MIPS_REG_31, STOP)
        self.cpu.emu_start(function, STOP, count=200000)
        assert self.cpu.reg_read(mips.UC_MIPS_REG_PC) == STOP, f"{function:#x} did not return"
        return self.cpu.reg_read(mips.UC_MIPS_REG_2)

    def target(self, site):
        """Where the patched jal at `site` goes."""
        word = unpack_from("<I", self.code, site - BASE)[0]
        assert word >> 26 == 3, f"no call at {site:#x}"
        return 0x80000000 | (word & 0x03FFFFFF) << 2

    def field(self):
        return bytes(self.cpu.mem_read(physical(FIELD), 7)).split(b"\0")[0]

    def game_writes(self, raw, site="CLEARED"):
        """The game puts a name in the field (open, Auto, Clear) and calls what stands in for the draw."""
        self.cpu.mem_write(physical(FIELD), raw.ljust(7, b"\0"))
        self.call(self.target(self.at[site]))

    def type(self, text):
        for letter in text:
            assert self.call(self.at["DRAW"] + 0x248, ord(letter)) == 0

    def delete(self):
        self.call(self.at["DRAW"] + 0x398)

    def done(self):
        return self.call(self.target(self.at["DONE"]))


def pool_names(key):
    rows = json.loads((ROOT / f"script/{key}.json").read_text(encoding="utf8"))
    by_id = {r["id"]: r for r in rows}
    return sorted({row["en"] or by_id[row["same"]]["en"] for row in rows if textbank.is_name(row)})


@pytest.mark.parametrize("key", MODULES)
def test_every_pool_name_is_typed_edited_and_saved(key):
    screen = Screen(key)
    for name in pool_names(key):
        screen.game_writes(b"")
        for end in range(1, len(name) + 1):
            screen.type(name[end - 1])
            assert screen.drawn == name[:end]
        assert screen.done(), name
        assert namecode.decode(screen.field()) == name
        screen.delete()
        assert screen.drawn == name[:-1]
        screen.type(name[-1])
        assert screen.done() and namecode.decode(screen.field()) == name, name
    assert not screen.sounds


@pytest.mark.parametrize("key", MODULES)
def test_a_stored_name_is_edited_letter_by_letter(key):
    screen = Screen(key)
    name = "Shichihonmatsu"
    screen.game_writes(namecode.encode(name), "OPENED")
    assert screen.drawn == name
    for end in range(len(name) - 1, -1, -1):
        screen.delete()
        assert screen.drawn == name[:end]
    assert screen.done() == 0  # nothing typed
    screen.game_writes(namecode.encode("Kanninmaru"), "RANDOM")
    assert screen.drawn == "Kanninmaru" and screen.done()


@pytest.mark.parametrize("key", MODULES)
@pytest.mark.parametrize("name", ("Nishimachishiro", "Shishishishishi", "Machimachimachimachimachi",
                                  "Tachinishitachinishiyana"))
def test_every_name_the_save_can_hold_is_typed_opened_and_edited(key, name):
    """Five units spell up to 25 letters: typed, confirmed, reopened, deleted from and confirmed again."""
    screen = Screen(key)
    screen.game_writes(b"")
    screen.type(name)
    assert screen.drawn == name and screen.done()
    stored = screen.field()
    assert stored == namecode.encode(name)
    screen.game_writes(stored, "OPENED")
    assert screen.drawn == name
    screen.delete()
    screen.delete()
    assert screen.drawn == name[:-2]
    screen.type(name[-2:])
    assert screen.done() and screen.field() == stored and not screen.sounds


@pytest.mark.parametrize("key", MODULES)
def test_letters_without_a_stored_form_are_refused_on_done(key):
    screen = Screen(key)
    screen.game_writes(b"Saki")
    screen.type("q" * 23)  # 27 letters wanted, 25 can be typed
    assert screen.drawn == "Saki" + "q" * 21 and screen.sounds == [9, 9]
    assert screen.done() == 0
    assert screen.field() == b"Saki"
