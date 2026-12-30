"""The Latin name entry: three letter grids in place of the kana pages and the kanji search (tools/asm/entry.asm).

The entry screen is in TITLE (the family's names) and MAIN (the babies'). See docs/re/english.md §Name entry.
"""
import subprocess
import tempfile
from pathlib import Path
from struct import pack_into, unpack_from

import namecode
import textbank
from textrefs import BASE

ROOT = Path(__file__).resolve().parents[1]
MODULES = {
    "TITLE": dict(DRAW=0x800C3464, MENU_KANJI=0x800C30D8, MENU_WINDOW=0x800C2FAC, FULL=0x800C3218,
                  RANDOM=0x800C30C8, CLEARED=0x800C31D0, OPENED=0x800C3630, DONE=0x800C31E0,
                  DEST=0x80150A98, POS=0x80150AA0),
    "MAIN": dict(DRAW=0x800E977C, MENU_KANJI=0x800E9420, MENU_WINDOW=0x800E92E8, FULL=0x800E9560,
                 RANDOM=0x800E9410, CLEARED=0x800E9518, OPENED=0x800E9948, DONE=0x800E9528,
                 DEST=0x8016B744, POS=0x8016B74C),
}
# The pages, by the grid routine's argument: the menu's かな passes 1, カナ 0, and 漢字 now 2.
PAGES = (("abcdefghijklm", "nopqrstuvwxyz"), ("ABCDEFGHIJKLM", "NOPQRSTUVWXYZ"), ("0123456789", "-'"))
PADDED = b"%s\x81\x40\x81\x40\0"
CELLS = 32 # per page in the table: page_table shifts by 6
# What the patched places held: (offset from a module address, the word) - the same in both modules, or the build stops
EXPECTED = {("DRAW", 0x2C): 0x0C007906, ("DRAW", 0x3C): 0x8FBF0010, ("DRAW", 0x248): 0x27BDFFE8, ("DRAW", 0x41C): 0x27BDFFD0,
            ("DRAW", 0xBDC): 0x27BDFFD8, ("MENU_WINDOW", 0): 0x24060018, ("FULL", 0): 0x28420006}
# The surname's menu (and in TITLE its check) is picked by comparing the prompt with "あなたの", which the English does
# not start with: compare the prompt's address with the surname prompt's instead. Per module, at each test:
# lui/addiu a1, jal strncmp, a2 = 8  ->  lui/addiu a1 = the surname prompt, v0 = prompt register ^ a1, nop
_TITLE = ((0x3C05800C, 0x24A5A90C, 0x0C010657, 0x24060008), (0x3C05800B, 0x24A57F0C, 0x02C51026, 0))  # $s6
_MAIN = ((0x3C05800C, 0x24A56DB8, 0x0C010657, 0x24060008), (0x3C05800D, 0x24A5F838, 0x02051026, 0))  # $s0
SURNAME_TESTS = {"TITLE": ((0x800C2FE0, 0x800C326C), _TITLE), "MAIN": ((0x800E931C,), _MAIN)}


def pages():
    """pages.asm: the cells of each page (two bytes each, the grid's lookup) and the strings that print them."""
    tables, strings, lines = [], [], []
    for page, rows in enumerate(PAGES):
        cells = "".join(rows)
        if len(cells) > CELLS:
            raise ValueError("page too big")
        tables.append(b"".join(bytes([0, ord(c)]) for c in cells).ljust(2 * CELLS, b"\0"))
        # {color:0F}, then per cell {x:4*i}{c06}letter (16 px columns so up/down stays aligned between rows; skip x=0
        # so sprintf never sees a NUL byte, and multiples of 4 never hit 0x25 '%')
        strings.append(b"\x0e\x0f" + b"\x0d".join(
            b"".join((bytes([0x07, 4 * i]) if i else b"") + b"\x06" + c.encode() for i, c in enumerate(row))
            for row in rows) + b"\0")
    def data(raw):
        return ".byte " + ",".join(str(b) for b in raw)

    lines += [".align 4", "tables:"] + [data(t) for t in tables]
    lines += [".align 4", "grids:", ".word grid0,grid1,grid2"]
    for i, string in enumerate(strings):
        lines += [f"grid{i}:", data(string)]
    return "\n".join(lines) + "\n"


def places(key, data):
    """[(offset, bytes)] that patch() writes in the unpatched module `key` (tools/writes.py)."""
    at = MODULES[key]
    draw = at["DRAW"]
    # entry.asm's .org places: from the draw routine (offset, instructions), then the module's own
    spans = [(draw + 0x3C, 2), (draw + 0xCC, 1), (draw + 0xF4, 1), (draw + 0x58, 5), (draw + 0x198, 1),
             (draw + 0x248, 2), (draw + 0x300, 2), (draw + 0x320, 2), (draw + 0x398, 2), (at["FULL"], 1),
             (at["MENU_KANJI"], 2), (at["MENU_WINDOW"], 1), (draw + 0xBDC + 0x1C, 1), (draw + 0xBDC + 0x24, 2),
             (draw + 0xBDC + 0x64, 2), (draw + 0x41C, (0xBDC - 0x41C) // 4), (draw + 0x20, 1), (draw + 0x28, 2)]
    spans += [(at[name], 1) for name in ("RANDOM", "CLEARED", "OPENED", "DONE")]
    spans += [(test, 4) for test in SURNAME_TESTS[key][0]]
    return [(a - BASE, 4 * n) for a, n in spans] + [(data.index(PADDED), len(PADDED))]


def word(data, address):
    return unpack_from("<I", data, address - BASE)[0]


def patch(modules, symbols):
    """Patch TITLE and MAIN in {path: bytearray}; symbols are bank.asm's (name_decode, name_units)."""
    armips = next((ROOT / "tools/armips").rglob("armips.exe"))
    done = set()
    for path, data in modules.items():
        key = path.stem
        if path.suffix != ".BIN" or key not in MODULES:
            continue
        at = MODULES[key]
        jal = lambda target: 0x0C000000 | (target & 0x0FFFFFFF) >> 2
        calls = {(name, 0): jal(at["DRAW"]) for name in ("RANDOM", "CLEARED", "OPENED")}
        calls[("DONE", 0)] = jal(at["DRAW"] + 0x2C4)
        for (name, offset), old in {**EXPECTED, **calls}.items():
            if word(data, at[name] + offset) != old:
                raise ValueError(f"{key} {at[name] + offset:#x}: not the expected instruction")
        # the draw loads the name pointer: lui v1 / lw a2 of DEST
        if word(data, at["DRAW"] + 0x28) != 0x8C660000 | at["DEST"] & 0xFFFF:
            raise ValueError(f"{key}: the draw does not load the name there")
        defines = {**at, "NAME_DECODE": symbols["name_decode"], "BANK_BASE": symbols["bank_base"],
                   "UNITS_OFF": textbank.UNITS_OFF, "UNIT_COUNT": len(namecode.UNITS)}
        with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
            image = Path(tmp) / "module.bin"
            image.write_bytes(data)
            (Path(tmp) / "pages.asm").write_text(pages(), encoding="ascii")
            args = [armips, ROOT / "tools/asm/entry.asm", "-erroronwarning", "-root", tmp,
                    "-strequ", "MODFILE", "module.bin"]
            for name, value in defines.items():
                args += ["-equ", name, f"0x{value:X}"]
            run = subprocess.run(args, capture_output=True, text=True)
            if run.returncode:
                raise ValueError(run.stdout + run.stderr)
            data[:] = image.read_bytes()
        tests, (old, new) = SURNAME_TESTS[key]
        for test in tests:
            offset = test - BASE
            if unpack_from("<4I", data, offset) != old:
                raise ValueError(f"{key} {test:#x}: not the surname test")
            pack_into("<4I", data, offset, *new)
        # The random pick prints "%s" and two full-width blanks and cuts at 6 bytes: after a coded name the first
        # blank's 81 reads as one more unit.
        padded = data.find(PADDED)
        if padded < 0 or data.find(PADDED, padded + 1) >= 0:
            raise ValueError(f"{key}: the random name's format is not there once")
        data[padded:padded + len(PADDED)] = b"%s".ljust(len(PADDED), b"\0")
        done.add(key)
    if done != set(MODULES):
        raise ValueError(f"name entry: only {sorted(done)} found")
