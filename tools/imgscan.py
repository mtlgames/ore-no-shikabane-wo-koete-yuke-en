"""Render the game's own image format to contact sheets (graphics-text survey).

    python -X utf8 tools/imgscan.py OUTDIR [FILE ...]

An image is `u16 width, u16 height, u32 0 or 1, lzx streams` decoding to width*2*height bytes (width counts 16-bit
VRAM words; rendered as 8bpp); its palette, when present, follows as `u16 count, u16 0, count x BGR555`. Every 4-aligned offset of every file is tried, so images
inside .DAT archives and .BIN modules are both found. Writes OUTDIR/sheetNN.png and OUTDIR/index.tsv.
"""
import hashlib
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import lzx

ROOT = Path(__file__).resolve().parents[1]
SHEET_W, SHEET_H = 1280, 1600


def palette(data, pos):
    if pos + 4 > len(data):
        return None
    count, zero = struct.unpack_from("<HH", data, pos)
    if zero or count not in range(1, 257) or pos + 4 + 2 * count > len(data):
        return None
    out = []
    for v in struct.unpack_from("<%dH" % count, data, pos + 4):
        out += [(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3]
    return out


def scan(data):
    """Yield (offset, width, height, pixels, palette or None)."""
    pos = 0
    while pos + 12 <= len(data):
        width, height, flag = struct.unpack_from("<HHI", data, pos)
        if flag in (0, 1) and 4 <= width <= 512 and 8 <= height <= 512:
            want, pixels, end = width * 2 * height, b"", pos + 8
            try:
                while len(pixels) < want:
                    chunk, end = lzx.decompress(data, end, want - len(pixels))
                    if not chunk:
                        break
                    pixels += chunk
            except (ValueError, IndexError):
                pass
            if len(pixels) == want:
                pal = palette(data, end + (-end % 4)) or palette(data, end + (-end % 2))
                yield pos, width * 2, height, pixels, pal
                pos = end + (-end % 4)
                continue
        pos += 4


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    outdir = Path(argv[0])
    outdir.mkdir(parents=True, exist_ok=True)
    files = [Path(f) for f in argv[1:]] or sorted((ROOT / "work" / "dat").glob("*/*")) + [
        ROOT / "work" / "disc" / "SCPS_100.74"
    ]
    seen, cells = {}, []
    for f in files:
        data = f.read_bytes()
        name = f.resolve().relative_to(ROOT).as_posix()
        for pos, width, height, pixels, pal in scan(data):
            key = hashlib.sha1(struct.pack("<HH", width, height) + pixels).hexdigest()
            if key not in seen:
                seen[key] = len(cells)
                cells.append((width, height, pixels, pal, []))
            cells[seen[key]][4].append((name, pos))
    sheet, x, y, row_h, number, index = None, 0, 0, 0, 0, ["cell\tsheet\tfile\toffset\twidth\theight"]

    def flush():
        if sheet:
            sheet.crop((0, 0, SHEET_W, y + row_h)).save(outdir / f"sheet{number:02d}.png")

    for i, (width, height, pixels, pal, copies) in enumerate(cells):
        img = Image.frombytes("P", (width, height), pixels)
        img.putpalette(pal if pal else [v for k in range(256) for v in (k, k, k)])
        img = img.convert("RGB")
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
            index.append(f"{i}\t{number}\t{name}\t{pos:#x}\t{width}\t{height}")
    flush()
    (outdir / "index.tsv").write_text("\n".join(index) + "\n", encoding="utf-8")
    print(f"{len(cells)} distinct images, {len(index) - 1} copies, {number} sheets")


if __name__ == "__main__":
    main(sys.argv[1:])
