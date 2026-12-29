"""Decode the game's text bytes, following the interpreter print_line_one (EXE 0x8001E884). See docs/re/text.md.

    python -X utf8 tools/gametext.py FILE OFFSET [N]    decode N NUL-terminated strings from a file offset
    python -X utf8 tools/gametext.py --find TEXT        offsets of TEXT (hiragana/kanji as decoded) in all files

Recon tool: the phase-4 extractor owns the reversible encode/decode.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "work" / "disc" / "SCPS_100.74"
EXE_BASE = 0x8000F800
ONE_ARG = {0x07, 0x08, 0x0C, 0x0E, 0x10, 0x11, 0x13, 0x15, 0x16, 0x17, 0x18, 0x1C}


def tables(exe=None):
    """{byte: full-width character} from the EXE's two SJIS tables."""
    if exe is None:
        exe = EXE.read_bytes()
    out = {}
    for address, first, count in ((0x80011C18, 0x20, 96), (0x80011CD8, 0xA0, 64)):
        for i, code in enumerate(struct.unpack_from("<%dH" % count, exe, address - EXE_BASE)):
            if code:
                out[first + i] = code.to_bytes(2, "big").decode("cp932", "replace")
    return out


def decode(data, pos, table):
    """(text, position after the terminating NUL). Controls are written as {xx} or {xx:aa}."""
    out, katakana = [], False
    while pos < len(data) and data[pos]:
        b = data[pos]
        pos += 1
        if b == 0x0D:
            out.append("\\n")
        elif b == 0x09:
            out.append("{wait}")
        elif b in (0x01, 0x02):
            katakana = b == 0x02
        elif b < 0x20:
            if b in ONE_ARG:
                out.append("{%02x:%02x}" % (b, data[pos]))
                pos += 1
            else:
                out.append("{%02x}" % b)
        elif b == 0x60:
            out.append("､")
        elif b == 0xA0:
            out.append(" ")
        elif 0x80 <= b < 0xA0 or b >= 0xE0:
            out.append(data[pos - 1 : pos + 1].decode("cp932", "replace"))
            pos += 1
        else:
            c = table.get(b, "{%02x}" % b)
            out.append(chr(ord(c) + 0x60) if katakana and "ぁ" <= c <= "ん" else c)
    return "".join(out), pos + 1


def files():
    return sorted((ROOT / "work" / "dat").glob("*/*.BIN")) + [EXE]


def main(argv):
    table = tables()
    if len(argv) == 2 and argv[0] == "--find":
        reverse = {c: b for b, c in table.items()}
        needle = bytearray()
        for c in argv[1]:
            needle += bytes([reverse[c]]) if c in reverse else c.encode("cp932")
        for f in files():
            data = f.read_bytes()
            at = data.find(needle)
            while at >= 0:
                print(f"{f.relative_to(ROOT).as_posix()} {at:#x}")
                at = data.find(needle, at + 1)
    elif len(argv) in (2, 3):
        data, pos = Path(argv[0]).read_bytes(), int(argv[1], 0)
        for _ in range(int(argv[2]) if len(argv) == 3 else 1):
            text, end = decode(data, pos, table)
            print(f"{pos:06x} {text}")
            pos = end
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
