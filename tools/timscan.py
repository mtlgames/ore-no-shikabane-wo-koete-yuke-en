"""Find PS1 TIM images in the unpacked disc files and render them to contact sheets (graphics-text survey).

    python -X utf8 tools/timscan.py OUTDIR [FILE ...]

Writes OUTDIR/sheetNN.png (labelled cells), OUTDIR/index.tsv (cell -> file, offset, mode, size) and prints totals.
Default files: every unpacked archive member (tools/oredat.py unpack work/dat), the EXE and FACE.STD.
A TIM stored more than once is rendered once; the index lists every copy. Needs Pillow.
"""
import hashlib
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SHEET_W, SHEET_H = 1280, 1600


def parse(data, pos):
    """(mode, width, height, clut, pixels, end) for the TIM at pos, or None."""
    if data[pos : pos + 4] != b"\x10\0\0\0" or pos + 20 > len(data):
        return None
    (flags,) = struct.unpack_from("<I", data, pos + 4)
    if flags not in (0, 1, 2, 3, 8, 9):
        return None
    mode, at, clut = flags & 3, pos + 8, None
    if flags & 8:
        size, x, y, w, h = struct.unpack_from("<IHHHH", data, at)
        if size != 12 + w * h * 2 or not 0 < w <= 256 or not 0 < h <= 512 or at + size > len(data):
            return None
        clut = struct.unpack_from("<%dH" % (w * h), data, at + 12)
        at += size
    if at + 12 > len(data):
        return None
    size, x, y, w, h = struct.unpack_from("<IHHHH", data, at)
    if size != 12 + w * h * 2 or not 0 < w <= 1024 or not 0 < h <= 512 or at + size > len(data):
        return None
    width = (w * 4, w * 2, w, w * 2 // 3)[mode]
    return mode, width, h, clut, data[at + 12 : at + size], at + size


def rgb(v):
    return ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3)


def render(tim):
    mode, width, height, clut, raw, _ = tim
    stride = len(raw) // height
    out = Image.new("RGB", (width, height))
    px = out.load()
    colours = [rgb(c) for c in clut] if clut else [(i * 17,) * 3 for i in range(16)]
    for y in range(height):
        row = raw[y * stride : (y + 1) * stride]
        for x in range(width):
            if mode == 0:
                i = row[x // 2] >> (4 * (x & 1)) & 15
            elif mode == 1:
                i = row[x]
            elif mode == 2:
                px[x, y] = rgb(row[x * 2] | row[x * 2 + 1] << 8)
                continue
            else:
                px[x, y] = tuple(row[x * 3 : x * 3 + 3])
                continue
            px[x, y] = colours[i] if i < len(colours) else (255, 0, 255)
    return out


def scan(data):
    pos = data.find(b"\x10\0\0\0")
    while pos >= 0:
        tim = parse(data, pos) if pos % 4 == 0 else None
        if tim:
            yield pos, tim
        pos = data.find(b"\x10\0\0\0", tim[5] if tim else pos + 1)


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    outdir = Path(argv[0])
    outdir.mkdir(parents=True, exist_ok=True)
    files = [Path(f) for f in argv[1:]] or sorted((ROOT / "work" / "dat").glob("*/*")) + [
        ROOT / "work" / "disc" / "SCPS_100.74",
        ROOT / "work" / "disc" / "ORECD" / "FACE.STD",
    ]
    seen, cells = {}, []
    for f in files:
        data = f.read_bytes()
        name = f.resolve().relative_to(ROOT).as_posix()
        for pos, tim in scan(data):
            key = hashlib.sha1(data[pos : tim[5]]).hexdigest()
            if key not in seen:
                seen[key] = len(cells)
                cells.append((tim, []))
            cells[seen[key]][1].append((name, pos))
    sheet, x, y, row_h, number, index = None, 0, 0, 0, 0, ["cell\tsheet\tfile\toffset\tmode\twidth\theight"]

    def flush():
        if sheet:
            sheet.crop((0, 0, SHEET_W, y + row_h)).save(outdir / f"sheet{number:02d}.png")

    for i, (tim, copies) in enumerate(cells):
        img = render(tim)
        if img.width > SHEET_W:
            img = img.resize((SHEET_W, max(1, img.height * SHEET_W // img.width)))
        cw, ch = max(img.width, 40) + 4, img.height + 14
        if sheet and x + cw > SHEET_W:
            x, y, row_h = 0, y + row_h, 0
        if not sheet or y + ch > SHEET_H:
            flush()
            number += 1
            sheet = Image.new("RGB", (SHEET_W, SHEET_H), (64, 0, 64))
            x, y, row_h = 0, 0, 0
        ImageDraw.Draw(sheet).text((x + 1, y), str(i), fill=(255, 255, 0))
        sheet.paste(img, (x, y + 12))
        x, row_h = x + cw, max(row_h, ch)
        for name, pos in copies:
            index.append(f"{i}\t{number}\t{name}\t{pos:#x}\t{tim[0]}\t{tim[1]}\t{tim[2]}")
    flush()
    (outdir / "index.tsv").write_text("\n".join(index) + "\n", encoding="utf-8")
    print(f"{len(cells)} distinct TIMs, {len(index) - 1} copies, {number} sheets")


if __name__ == "__main__":
    main(sys.argv[1:])
