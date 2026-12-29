"""Read the disc's PsyQ symbol file (ORECD/MAIN.SYM).

    python -X utf8 tools/sym.py REGEX        symbols whose name matches
    python -X utf8 tools/sym.py 0x80012345   the symbol at or before an address (all overlays)
    python -X utf8 tools/sym.py --retail [REGEX]
                                             EXE functions with their addresses in the retail build

The symbol file is from a different build, so its raw addresses are only approximate: use --retail.

The file is dumped by `dumpsxiso -x work/disc` (see docs/re/disc.md).
"""
import difflib
import re
import struct
import sys
from pathlib import Path

SYM = Path(__file__).resolve().parents[1] / "work" / "disc" / "ORECD" / "MAIN.SYM"


def load(path=SYM):
    """[(address, name)] from an MND v1 symbol file. Only label records (tags 1 and 2) are read."""
    data = Path(path).read_bytes()
    assert data[:3] == b"MND", "not a PsyQ SYM file"
    pos, out = 8, []
    while pos + 6 <= len(data):
        value, tag, length = struct.unpack_from("<IBB", data, pos)
        if tag not in (1, 2, 5, 6):
            raise ValueError(f"unhandled SYM tag {tag:#x} at {pos:#x}")
        name = data[pos + 6 : pos + 6 + length].decode("cp932", "replace")
        out.append((value, name))
        pos += 6 + length
    return out


def exe_functions():
    """Function start addresses of the retail EXE: jal targets and the word after each `jr ra; delay`."""
    exe = (SYM.parents[1] / "SCPS_100.74").read_bytes()
    words = struct.unpack("<%dI" % ((len(exe) - 0x800) // 4), exe[0x800:])
    starts = {0x80000000 | ((w & 0x3FFFFFF) << 2) for w in words if w >> 26 == 3}
    starts |= {0x80010000 + 4 * (i + 2) for i, w in enumerate(words) if w == 0x03E00008}
    return sorted(a for a in starts if 0x800176C0 <= a < 0x80048000)


def align(symbols):
    """[(retail address, name)]: the symbol file is from another build, so match by function-size sequence.

    Only runs of 3+ equal sizes are trusted; names outside them are not reported.
    """
    named = dict(sorted((a, n) for a, n in symbols if 0x800176C0 <= a < 0x80048000))
    old, new = sorted(named), exe_functions()
    sizes = lambda addrs: [b - a for a, b in zip(addrs, addrs[1:])]
    matcher = difflib.SequenceMatcher(None, sizes(old), sizes(new), autojunk=False)
    return [(new[b + i], named[old[a + i]]) for a, b, n in matcher.get_matching_blocks() if n >= 3 for i in range(n)]


def main(argv):
    if argv[:1] == ["--retail"]:
        rx = re.compile(argv[1] if len(argv) > 1 else "", re.I)
        for value, name in align(load()):
            if rx.search(name):
                print(f"{value:08x} {name}")
        return
    if len(argv) != 1:
        raise SystemExit(__doc__)
    symbols = load()
    if argv[0].lower().startswith("0x"):
        want = int(argv[0], 16)
        below = [s for s in symbols if want - 0x2000 <= s[0] <= want]
        for value, name in sorted(below)[-12:]:
            print(f"{value:08x} {name} +{want - value:#x}")
    else:
        rx = re.compile(argv[0], re.I)
        for value, name in sorted(symbols):
            if rx.search(name):
                print(f"{value:08x} {name}")


if __name__ == "__main__":
    main(sys.argv[1:])
