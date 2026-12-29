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
    """Yield (archive, name, bytes) for every member of every archive."""
    for arc in ARCHIVES:
        data = (Path(disc) / f"{arc}.DAT").read_bytes()
        for name, offset, size in entries(data):
            assert offset + size <= len(data), (arc, name)
            yield arc, name, data[offset : offset + size]


def main(argv):
    if argv == ["list"]:
        for arc in ARCHIVES:
            data = (DISC / f"{arc}.DAT").read_bytes()
            for name, offset, size in entries(data):
                print(f"{arc}\t{name}\t{offset:#x}\t{size}")
    elif len(argv) == 2 and argv[0] == "unpack":
        for arc, name, data in members():
            out = Path(argv[1]) / arc / name
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
