"""English half-width spike. All addresses here refer to the resident PS-X EXE."""
from struct import pack_into, unpack_from

from gametext import EXE_BASE

FONT = 0x80048F48 - EXE_BASE
DISPATCH = 0x80011994 - EXE_BASE

# Original 8x16 drawings, first ink row and MSB-left scanlines. The baseline
# matches the game's capitals at row 13. Keep the right column for spacing.
GLYPHS = {
    "\\": (3, "8080404020100808040202"),
    "`": (2, "402010"),
    "a": (6, "7884047c84848c74"),
    "b": (3, "808080b8c482828282c4b8"),
    "c": (6, "3c4280808080423c"),
    "d": (3, "0202023a4682828282463a"),
    "e": (6, "7c8282fe8080827c"),
    "f": (3, "0c12107010101010101010"),
    "g": (6, "3a46828282463a024438"),
    "h": (3, "808080b8c4828282828282"),
    "i": (3, "1000003010101010101038"),
    "j": (3, "08000018080808080808084830"),
    "k": (3, "80808082848890b0c88482"),
    "l": (3, "3010101010101010101038"),
    "m": (6, "ec92929292929292"),
    "n": (6, "b8c4828282828282"),
    "o": (6, "7c8282828282827c"),
    "p": (6, "b8c4828282c4b8808080"),
    "q": (6, "3a46828282463a020202"),
    "r": (6, "b8c4828080808080"),
    "s": (6, "7c82807c0202827c"),
    "t": (3, "202020f82020202020221c"),
    "u": (6, "828282828282867a"),
    "v": (6, "8282444428281010"),
    "w": (6, "828282929292926c"),
    "x": (6, "8244281010284482"),
    "y": (6, "828244442828101020c0"),
    "z": (6, "fe020408102040fe"),
    "{": (2, "0c10101010204020101010100c"),
    "|": (2, "10101010101010101010101010"),
    "}": (2, "60101010100804081010101060"),
    "~": (6, "62928c"),
}


def install(exe):
    # Reuse the interpreter's 0x60 path. It JALs moji816_put with a0
    # still holding the dispatched byte. Remove its hardcoded comma.
    site = 0x8001EB94 - EXE_BASE
    if unpack_from("<II", exe, site) != (0x0C006CBD, 0x240400A4):
        raise ValueError("unexpected half-width handler")
    pack_into("<I", exe, site + 4, 0)
    for b in range(32, 127):
        pos = DISPATCH + 4*b
        if unpack_from("<I", exe, pos)[0] != (0x8001EB94 if b == 96 else 0x8001EBA4):
            raise ValueError(f"unexpected dispatch entry for {b}")
        pack_into("<I", exe, pos, 0x8001EB94)
        start = FONT + (b - 32)*16
        if chr(b) in GLYPHS:
            top, rows = GLYPHS[chr(b)]
            glyph = bytes(top) + bytes.fromhex(rows)
            if len(glyph) > 16 or any(line & 1 for line in glyph):
                raise ValueError(f"glyph too large: {chr(b)}")
            exe[start:start+16] = glyph.ljust(16, b"\0")
        if any(exe[start:start+16]) != (b != 32):
            raise ValueError(f"bad ink for {b}")
