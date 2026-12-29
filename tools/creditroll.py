"""The redrawn credit strips into END.BIN.

The roll draws from two packs: u16 count, u16 flags, `count` offsets from the pack's start, then the entries. The game
takes every strip's size from its own header and places it by that width (roles from the left, names right-aligned), so
a wider strip needs no code change: each pack is laid out again in the room it had. The script of the roll is at file
offset 0x489d0 (722 rows of image number, command, palette; image number = pack * 256 + entry).
"""
from concurrent.futures import ProcessPoolExecutor
from struct import pack_into, unpack_from

from PIL import Image

import gfx

# (start, end) of each pack in the original END.BIN; the second runs to the end of the original file. The end is a
# number, never len(data): the build appends the text bank to the file, and a pack must not reach into it.
END_SIZE = 0x926C0
PACKS = ((0x49D04, 0x779AC), (0x779AC, END_SIZE))


def packed(row):
    return gfx.pack(row, Image.open(gfx.english(row)))


def strips():
    """{offset in the original END.BIN: the English picture, packed}."""
    waived = gfx.keep()
    rows = [r for r in gfx.manifest(["credits"]) if r["name"] not in waived]
    with ProcessPoolExecutor(6) as pool:
        raws = list(pool.map(packed, rows, chunksize=4))
    out = {}
    for row, raw in zip(rows, raws):
        out[row["offset"]] = raw
        for copy in row["copies"].split(";"):
            if copy not in ("", "-"):
                name, offset = copy.split(":")
                if name != row["file"]:
                    raise ValueError(f"{row['name']}: a copy outside the roll ({copy})")
                out[int(offset, 16)] = raw
    return out


def repack(data, pictures):
    """Replace `pictures` ({offset: bytes}) in the packs of `data` (a bytearray, changed in place, same size)."""
    left = dict(pictures)
    if len(data) < END_SIZE:
        raise ValueError(f"END.BIN is {len(data):#x} bytes, the credit packs end at {END_SIZE:#x}")
    for start, end in PACKS:
        count = unpack_from("<H", data, start)[0]
        offsets = list(unpack_from(f"<{count}I", data, start + 4))
        if offsets != sorted(offsets) or offsets[0] != 4 + 4 * count:
            raise ValueError(f"no pack at {start:#x}")
        entries = []
        for a, b in zip(offsets, offsets[1:] + [end - start]):
            raw = left.pop(start + a, None)
            entries.append(bytes(data[start + a:start + b]) if raw is None else raw + bytes(-len(raw) % 4))
        body = b"".join(entries)
        room = end - start - offsets[0]
        if len(body) > room:
            raise ValueError(f"pack at {start:#x}: {len(body)} bytes, room for {room}")
        at = offsets[0]
        for i, entry in enumerate(entries):
            pack_into("<I", data, start + 4 + 4 * i, at)
            at += len(entry)
        data[start + offsets[0]:end] = body.ljust(room, b"\0")
    if left:
        raise ValueError(f"not in a pack: {[hex(o) for o in sorted(left)][:5]}")


def place(modules):
    data = next(d for path, d in modules.items() if path.name == "END.BIN")
    pictures = strips()
    repack(data, pictures)
    print(f"{len(pictures)} credit strips placed")
