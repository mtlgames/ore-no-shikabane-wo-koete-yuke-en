"""Proportional English font: metrics for the text checks, and the engine patch (tools/asm/vwf.asm).

    python -X utf8 tools/vwf.py width "text"          pixels in the normal and the narrow font
    python -X utf8 tools/vwf.py subset SRC.bdf DST    keep printable ASCII of a font (how fonts/*.bdf were made)
    python -X utf8 tools/vwf.py sheet OUT.png         both fonts, zoomed

Normal: Ark Pixel 12px. Narrow: Ark Pixel 10px, for table cells where the normal font does not fit.
"""
import re
import subprocess
import sys
import tempfile
from functools import cache
from pathlib import Path
from struct import pack_into, unpack_from

ROOT = Path(__file__).resolve().parents[1]
FONTS = {False: ROOT / "fonts/ark-pixel-12px-ascii.bdf", True: ROOT / "fonts/ark-pixel-10px-ascii.bdf"}
BASE = 0x8000F800
FONT = 0x80048F48 - BASE
DISPATCH = 0x80011994 - BASE
BASELINE = 13  # rows above the baseline, as the game's own capitals
SPACE = {False: 4, True: 3}
PAD = "`"  # code 13 pads its numbers with it (vwf.asm); no English line uses the character (tests/test_english.py)

# Drawings that replace a glyph wider than the 7 ink columns a slot has: first row, MSB-left scanlines.
OVERRIDE = {
    (False, "W"): (4, "828292929292aa4444"),
    (False, "@"): (4, "3844829ab2aa9c4038"),
    (False, "%"): (4, "62949468102c52528c"),
    (False, "&"): (4, "304848502052948c72"),
    (False, "~"): (7, "62928c"),
    (True, "@"): (6, "384494b4a89040"),
}


def parse(path):
    """{char: (advance, w, h, x, y, rows)}"""
    glyphs = {}
    for block in path.read_text(encoding="utf8").split("STARTCHAR")[1:]:
        code = int(re.search(r"^ENCODING (-?\d+)", block, re.M)[1])
        if 32 <= code < 127:
            advance = int(re.search(r"^DWIDTH (\d+)", block, re.M)[1])
            box = [int(n) for n in re.search(r"^BBX (.+)", block, re.M)[1].split()]
            rows = block.split("BITMAP")[1].split("ENDCHAR")[0].split()
            glyphs[chr(code)] = (advance, *box, [int(r.ljust(4, "0")[:4], 16) for r in rows])
    return glyphs


@cache
def font(narrow=False):
    """{char: (advance, 15 row bytes)}; ink is moved to column 0 so every glyph has one free column on its right."""
    result = {}
    for char, (advance, w, h, x, y, rows) in parse(FONTS[narrow]).items():
        if char == " ":
            result[char] = (SPACE[narrow], bytes(15))
            continue
        if (narrow, char) in OVERRIDE:
            top, data = OVERRIDE[narrow, char]
            rows = [b << 8 for b in bytes.fromhex(data)]
        else:
            top = BASELINE - y - h
        ink = 0
        for r in rows:
            ink |= r
        left = 16 - ink.bit_length()
        width = 16 - left - ((ink & -ink).bit_length() - 1)
        if width > 7 or top < 0 or top + len(rows) > 15:
            raise ValueError(f"{char!r} does not fit a slot: {width} columns, rows {top}..{top + len(rows)}")
        cells = bytes(top) + bytes((r << left & 0xFFFF) >> 8 for r in rows)
        result[char] = (width + 1, cells.ljust(15, b"\0"))
    if len(result) != 95:
        raise ValueError(f"{FONTS[narrow]}: {len(result)} glyphs")
    # Numbers stand in columns: every digit as wide as a 0, and so is PAD, the blank before a right-aligned number
    digit = result["0"][0]
    for char in "123456789":
        advance, cells = result[char]
        result[char] = (digit, bytes(b >> (digit - advance) // 2 for b in cells))
    result[PAD] = (digit, bytes(15))
    return result


def width(text, narrow=False):
    table = font(narrow)
    return sum(table[c][0] for c in text)


# "yr" in one 8 px slot: a three-column y and r, first row and MSB-left scanlines.
YEAR = (8, "aaacaa6828c0")


def signs(exe):
    """The six small glyphs code 16 draws (codes 80-85 of the game's font), from the untouched EXE: the years sign
    becomes "yr", the two signs of the months "m" and "o", the three arrows stay. The narrow font takes their slots."""
    top, data = YEAR
    year = (bytes(top) + bytes.fromhex(data)).ljust(15, b"\0") + bytes([8])
    month = b"".join(cells + bytes([advance]) for advance, cells in (font(True)[c] for c in "mo"))
    arrows = b"".join(exe[FONT + 16 * i:FONT + 16 * i + 15] + bytes([8]) for i in range(0x63, 0x66))
    return year + month + arrows


def install(exe):
    """Patch the resident EXE image (a bytearray): font slots, dispatch table, renderer."""
    small = signs(exe)
    for i in range(192):
        code = 32 + i % 96
        advance, cells = font(i >= 96).get(chr(code), (1, bytes(15)))
        at = FONT + 16 * i
        exe[at:at + 16] = cells + bytes([advance])
    for b in range(32, 127):
        at = DISPATCH + 4 * b
        if unpack_from("<I", exe, at)[0] != (0x8001EB94 if b == 96 else 0x8001EBA4):
            raise ValueError(f"unexpected dispatch entry for {b}")
        pack_into("<I", exe, at, 0x8001EB94)
    if unpack_from("<II", exe, 0x8001EB94 - BASE) != (0x0C006CBD, 0x240400A4):
        raise ValueError("unexpected half-width handler")
    armips = next((ROOT / "tools/armips").rglob("armips.exe"))
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
        image = Path(tmp) / "exe.bin"
        image.write_bytes(exe)
        (Path(tmp) / "signs.bin").write_bytes(small)
        done = subprocess.run([armips, ROOT / "tools/asm/vwf.asm", "-erroronwarning", "-strequ", "EXEFILE", "exe.bin",
                               "-root", tmp], capture_output=True, text=True)
        if done.returncode:
            raise ValueError(done.stdout + done.stderr)
        exe[:] = image.read_bytes()


def sheet(out):
    from PIL import Image
    chars = "".join(map(chr, range(32, 127)))
    rows = [(narrow, t) for narrow in (False, True) for t in
            (chars[:48], chars[48:], "The Shuten Doji's curse -- \"Go forth, over my dead body!\"")]
    im = Image.new("L", (400, 17 * len(rows)))
    for i, (narrow, text) in enumerate(rows):
        x = 0
        for c in text:
            advance, cells = font(narrow)[c]
            for r, bits in enumerate(cells):
                for k in range(8):
                    if bits >> (7 - k) & 1:
                        im.putpixel((x + k, 17 * i + r), 255)
            x += advance
    im.resize((im.width * 3, im.height * 3), 0).save(out)


def main(argv):
    if len(argv) == 2 and argv[0] == "width":
        print(f"normal {width(argv[1])} px, narrow {width(argv[1], True)} px")
    elif len(argv) == 3 and argv[0] == "subset":
        head, *blocks = Path(argv[1]).read_text(encoding="utf8").split("STARTCHAR")
        keep = [b.split("ENDCHAR")[0] for b in blocks if 32 <= int(re.search(r"^ENCODING (-?\d+)", b, re.M)[1]) < 127]
        head = re.sub(r"^CHARS \d+", f"CHARS {len(keep)}", head, flags=re.M)
        Path(argv[2]).write_text(head + "".join(f"STARTCHAR{b}ENDCHAR\n" for b in keep) + "ENDFONT\n",
                                 encoding="utf8", newline="\n")
        print(f"{len(keep)} glyphs")
    elif len(argv) == 2 and argv[0] == "sheet":
        sheet(argv[1])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
