"""Copy a file's raw 2352-byte sectors out of the original .bin, so ffmpeg's psxstr demuxer can read movies/XA.

    python -X utf8 tools/rawcut.py OUTDIR NAME [NAME ...]     NAME as on disc, e.g. ORE1.STR
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "rom" / "Ore no Shikabane wo Koete Yuke (Japan).bin"


def payload(f, lba):
    f.seek(lba * 2352 + 24)
    return f.read(2048)


def records(f, lba, size):
    """Yield (name, lba, size, is_dir) from the ISO9660 directory at lba."""
    for block in range((size + 2047) // 2048):
        data, pos = payload(f, lba + block), 0
        while pos < 2048 and data[pos]:
            length = data[pos]
            entry = data[pos : pos + length]
            name = entry[33 : 33 + entry[32]].split(b";")[0]
            if name not in (b"\0", b"\1"):
                yield name.decode("ascii"), struct.unpack_from("<I", entry, 2)[0], struct.unpack_from("<I", entry, 10)[0], bool(entry[25] & 2)
            pos += length


def files(f):
    """{name: (lba, size)} for the whole disc."""
    root = payload(f, 16)[156:190]
    out, todo = {}, [(struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0])]
    while todo:
        for name, lba, size, is_dir in records(f, *todo.pop()):
            if is_dir:
                todo.append((lba, size))
            else:
                out[name] = (lba, size)
    return out


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    outdir = Path(argv[0])
    outdir.mkdir(parents=True, exist_ok=True)
    with BIN.open("rb") as f:
        index = files(f)
        for name in argv[1:]:
            lba, size = index[name]
            f.seek(lba * 2352)
            (outdir / name).write_bytes(f.read((size + 2047) // 2048 * 2352))
            print(name, lba, size)


if __name__ == "__main__":
    main(sys.argv[1:])
