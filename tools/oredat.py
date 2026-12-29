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
    """Rebuild a fixed-layout DAT from its table and unpacked files, including repeated entries."""
    rows = entries(original)
    image = bytearray(len(original))
    struct.pack_into("<I", image, 0, len(rows))
    for i, (name, offset, size) in enumerate(rows):
        payload = (directory / name).read_bytes()
        if len(payload) != size:
            raise ValueError(f"{directory.name}/{name}: expected {size} bytes, got {len(payload)}")
        # Some 16-byte fields contain nonzero bytes after the NUL. Keep those verbatim.
        pos = 4 + 24 * i
        struct.pack_into("<16sII", image, pos, original[pos:pos + 16], offset, size)
        image[offset:offset + size] = payload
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
