"""The dungeon events' packed English (tools/eventtext.py), unpacked by the assembled routine in Unicorn.

Needs work/disc, work/dat and armips.
"""
import sys
from functools import cache
from pathlib import Path
from struct import unpack_from

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import eventtext  # noqa: E402
import textbank  # noqa: E402
from textrefs import BASE  # noqa: E402

unicorn = pytest.importorskip("unicorn")
from unicorn import mips_const as mips  # noqa: E402

EXE = ROOT / "work/disc/SCPS_100.74"
MODULE = ROOT / "work/dat/ORE1/DEVMOD.BIN"
pytestmark = pytest.mark.skipif(not (EXE.exists() and MODULE.exists()), reason="needs the extracted disc (work/)")

CURSOR, DONE, STACK = 0x8008F6B8, 0x8001EBEC, 0x801FF000
# what a routine must give back: s0-s7, gp, sp, fp, ra
SAVED = [mips.UC_MIPS_REG_16 + i for i in range(8)] + [mips.UC_MIPS_REG_28 + i for i in range(4)]


def physical(address):
    return address & 0x1FFFFFFF


@cache
def built():
    exe = bytearray(EXE.read_bytes())
    script = textbank.Script(bytes(exe))
    modules = {MODULE: bytearray(MODULE.read_bytes())}
    eventtext.install(exe, modules, script)
    return unpack_from("<I", exe, eventtext.DISPATCH)[0], bytes(modules[MODULE]), script.strings("DEVMOD")


def machine(module):
    cpu = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    cpu.mem_write(physical(BASE), module)
    return cpu


def expand(cpu, routine, offset):
    """Run the routine as the interpreter calls it: the cursor behind the 1E. Returns the buffer and its text."""
    cpu.mem_write(physical(CURSOR), (BASE + offset + 1).to_bytes(4, "little"))
    for i, reg in enumerate(SAVED):
        cpu.reg_write(reg, 0x1000 + i)
    cpu.reg_write(mips.UC_MIPS_REG_29, STACK)
    before = [cpu.reg_read(reg) for reg in SAVED]
    cpu.emu_start(routine, DONE, count=20000)
    assert cpu.reg_read(mips.UC_MIPS_REG_PC) == DONE and cpu.reg_read(mips.UC_MIPS_REG_2) == 5  # go on printing
    assert [cpu.reg_read(reg) for reg in SAVED] == before
    buffer = int.from_bytes(cpu.mem_read(physical(CURSOR), 4), "little")
    raw = bytes(cpu.mem_read(physical(buffer), eventtext.SIZE))
    return buffer, raw[:raw.index(0) + 1]


def test_every_line_unpacks():
    routine, module, strings = built()
    cpu, packed = machine(module), 0
    for at, _, raw in strings:
        if module[at] != eventtext.CODE:
            assert module[at:at + len(raw)] == raw
            continue
        packed += 1
        assert expand(cpu, routine, at)[1] == raw, f"DEVMOD_{at:06X}"
    assert packed > 300
    code = bytes(cpu.mem_read(physical(BASE), eventtext.LINK_AT))
    turn = [i for i in range(len(code)) if code[i] != module[i]]
    assert len(turn) <= 1, "the routine writes only its turn and the buffers"


def test_a_line_stays_while_the_next_three_open():
    routine, module, strings = built()
    cpu = machine(module)
    lines = [(at, raw) for at, _, raw in strings if module[at] == eventtext.CODE][:12]
    buffers = [expand(cpu, routine, at)[0] for at, _ in lines]
    assert buffers[:4] == buffers[4:8] and len(set(buffers)) == eventtext.RING
    for buffer, (_, raw) in list(zip(buffers, lines))[-eventtext.RING:]:
        assert bytes(cpu.mem_read(physical(buffer), len(raw))) == raw
        assert BASE + eventtext.BUFFERS <= buffer < BASE + eventtext.REGION


def test_unpack_follows_links_and_pairs():
    strings = [(0, 8, b"abababababab\0"), (8, 40, b"abc\0"), (48, 6, b"ababababXYab\0"), (54, 6, b"abababab\0")]
    writes, link, pairs, _ = eventtext.lay_out(strings, (eventtext.END, 40))
    assert pairs and link not in b"abXYc"
    data = bytearray(eventtext.REGION)
    for at, raw in writes:
        assert not any(data[at:at + len(raw)])  # no two pieces on one place
        data[at:at + len(raw)] = raw
    data[eventtext.LINK_AT], data[eventtext.TABLE_AT] = link, 16
    for code in range(256):
        data[eventtext.END + 64 + 2 * code:][:2] = b""
        data[eventtext.END + 64 + 2 * code:eventtext.END + 66 + 2 * code] = bytes(pairs.get(code, (0, 0)))
    for at, _, raw in strings:
        assert eventtext.unpack(data, at) == raw
