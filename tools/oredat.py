"""The game's ORE1/2/3.DAT archives: u32 count, then count x (char name[16], u32 offset, u32 size).

    python -X utf8 tools/oredat.py list                 every member of every archive
    python -X utf8 tools/oredat.py unpack OUTDIR        write OUTDIR/ORE1/<name> ...

Member offsets are sector aligned. See docs/re/disc.md.
"""
import struct
import sys
from pathlib import Path

DISC = Path(__file__).resolve().parents[1] / "work" / "disc" / "ORECD"
ARCHIVES = ("ORE1", "ORE2", "ORE3")


def entries(data):
    """[(name, offset, size)] in table order."""
    (count,) = struct.unpack_from("<I", data)
    out = []
    for i in range(count):
        raw, offset, size = struct.unpack_from("<16sII", data, 4 + 24 * i)
        out.append((raw.split(b"\0")[0].decode("ascii"), offset, size))
    return out


def members(disc=DISC):
    """Yield every table entry, checking that a shared filename means identical content."""
    for arc in ARCHIVES:
        data = (Path(disc) / f"{arc}.DAT").read_bytes()
        seen = {}
        for name, offset, size in entries(data):
            if offset + size > len(data):
                raise ValueError(f"{arc}/{name}: member extends beyond archive")
            payload = data[offset : offset + size]
            if seen.setdefault(name, payload) != payload:
                raise ValueError(f"{arc}/{name}: conflicting copies")
            yield arc, name, payload


def unpack(outdir, disc=DISC):
    for arc, name, data in members(disc):
        out = Path(outdir) / arc / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)


def repack(original, directory):
    """Rebuild a DAT from its table and unpacked files, including repeated entries. While every file keeps its size
    the layout is the original's; a grown file moves everything after it, on sector boundaries."""
    rows = entries(original)
    payloads = [(directory / name).read_bytes() for name, _, _ in rows]
    offsets = [offset for _, offset, _ in rows]
    if any(len(p) != size for p, (_, _, size) in zip(payloads, rows)):
        order = sorted(range(len(rows)), key=offsets.__getitem__)
        at = offsets[order[0]]
        for i in order:
            offsets[i] = at
            at = at + len(payloads[i]) + 2047 & ~2047
        length = at
    else:
        length = len(original)
    image = bytearray(length)
    struct.pack_into("<I", image, 0, len(rows))
    for i, payload in enumerate(payloads):
        # Some 16-byte fields contain nonzero bytes after the NUL. Keep those verbatim.
        pos = 4 + 24 * i
        struct.pack_into("<16sII", image, pos, original[pos:pos + 16], offsets[i], len(payload))
        image[offsets[i]:offsets[i] + len(payload)] = payload
    return image


def main(argv):
    if argv == ["list"]:
        for arc in ARCHIVES:
            data = (DISC / f"{arc}.DAT").read_bytes()
            for name, offset, size in entries(data):
                print(f"{arc}\t{name}\t{offset:#x}\t{size}")
    elif len(argv) == 2 and argv[0] == "unpack":
        unpack(argv[1])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
