"""Every voiced line through the game's own line player (8002CF98), run in Unicorn on the English modules.

The player copies the line and takes the wait 09 out, so that the button is asked for when the voice has ended. It must
get the English, not a stub (tools/textbank.py) or packed text (tools/eventtext.py). Needs work/disc, work/dat, armips.
"""
import sys
from collections import defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import eventtext  # noqa: E402
import textbank  # noqa: E402
import vwf  # noqa: E402
from gametext import ONE_ARG  # noqa: E402
from textrefs import BASE  # noqa: E402

unicorn = pytest.importorskip("unicorn")
from unicorn import mips_const as mips  # noqa: E402

EXE, DAT = ROOT / "work/disc/SCPS_100.74", ROOT / "work/dat"
pytestmark = pytest.mark.skipif(not (EXE.exists() and DAT.exists()), reason="needs the extracted disc (work/)")

PLAY, PRINT, START_VOICE, PROG_READ, MODULE = 0x8002CF98, 0x8001E44C, 0x8002D0D0, 0x80019E18, 0x80061C90
GP, STACK, STOP = 0x80060A38, 0x801FF000, 0x801F0200
WAIT = 9


def physical(address):
    return address & 0x1FFFFFFF


def without_waits(raw):
    """The line as the player prints it, and whether it had a wait; 09 as another code's argument is not one."""
    out, i = bytearray(), 0
    while i < len(raw):
        step = 1 + (raw[i] in ONE_ARG)
        if raw[i] != WAIT:
            out += raw[i:i + step]
        i += step
    return bytes(out), len(out) < len(raw)


def voiced():
    out = defaultdict(set)
    for line in (ROOT / "script/scenes.tsv").read_text(encoding="utf8").splitlines()[1:]:
        cells = line.split("\t")
        if len(cells) > 4 and cells[4]:
            bank, at = cells[0].rsplit("_", 1)
            out[bank].add(int(at, 16))
    return out


def machine(exe, module):
    cpu = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    cpu.mem_write(physical(0x80010000), exe[0x800:textbank.HI])
    cpu.mem_write(physical(BASE), module)

    def back(cpu, address, size, user):
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_31))

    for stub in (PROG_READ, START_VOICE):
        cpu.hook_add(unicorn.UC_HOOK_CODE, back, begin=stub, end=stub)
    return cpu


def run(cpu, start, stop):
    cpu.reg_write(mips.UC_MIPS_REG_28, GP)
    cpu.reg_write(mips.UC_MIPS_REG_29, STACK)
    cpu.reg_write(mips.UC_MIPS_REG_31, STOP)
    cpu.emu_start(start, stop, count=2_000_000)
    assert cpu.reg_read(mips.UC_MIPS_REG_PC) == stop


def test_the_player_gets_every_voiced_line():
    image = EXE.read_bytes()
    exe, script = bytearray(image), textbank.Script(image)
    modules = {p: bytearray(p.read_bytes()) for p in sorted(DAT.glob("*/*.BIN"))}
    vwf.install(exe)
    textbank.install(exe, modules)
    eventtext.install(exe, modules, script)
    files, lines, wrong, behind = {p.stem: bytes(d) for p, d in modules.items()}, voiced(), [], 0
    for key in sorted(set(lines) & set(files) & set(script.banks)):
        cpu = machine(bytes(exe), files[key])
        if key in textbank.MODULES:  # the bank goes to the heap's top as after a real load
            cpu.mem_write(physical(MODULE), (textbank.MODULES.index(key) << 4).to_bytes(4, "little"))
            run(cpu, textbank.SYMBOLS["load_hook"], STOP)
        for at, _, raw in script.strings(key):
            if at not in lines[key]:
                continue
            behind += files[key][at] in (0x1A, 0x1B, eventtext.CODE)
            cpu.reg_write(mips.UC_MIPS_REG_6, BASE + at)
            run(cpu, PLAY, PRINT)
            copy = physical(cpu.reg_read(mips.UC_MIPS_REG_4))
            want, wait = without_waits(raw)
            text = bytes(cpu.mem_read(copy, len(want)))
            # s1: ask for the button after the voice. The player's scratch copy has 256 bytes
            if text != want or cpu.reg_read(mips.UC_MIPS_REG_17) != wait or len(want) > 0x100:
                wrong.append(f"{key}_{at:06X}")
    assert not wrong, f"{len(wrong)}: {wrong[:20]}"
    assert behind > 1500
