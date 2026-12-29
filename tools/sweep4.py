"""Graphics survey, second pass: every image with a 16-colour palette rendered as 4bpp (imgscan.py renders 8bpp,
where 4bpp lettering looks like noise).

    python -X utf8 tools/sweep4.py OUTDIR           images with a 16-colour palette, in their colours
    python -X utf8 tools/sweep4.py OUTDIR --grey    images with no palette of their own, as 4bpp greys

Images already in gfx/manifest.tsv (and their copies) are left out. Writes OUTDIR/sheetNN.png and OUTDIR/index.tsv.
"""
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import gfx

ROOT = Path(__file__).resolve().parents[1]
SHEET_W, SHEET_H = 1280, 1280
GREY = "--grey" in sys.argv


def palette(data, at):
    """The colours after an image, if it has exactly 16."""
    if at + 36 > len(data) or struct.unpack_from("<HH", data, at) != (16, 0):
        return None
    out = []
    for v in struct.unpack_from("<16H", data, at + 4):
        out += [(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3]
    return out


def main(outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    listed = set()
    for row in gfx.manifest():
        listed.add((row["file"], row["offset"]))
        for copy in row["copies"].split(";"):
            if copy not in ("", "-"):
                name, offset = copy.split(":")
                listed.add((name, int(offset, 16)))
    seen, found = set(), []
    for path in sorted((ROOT / "work/dat").glob("*/*")):
        data, name = path.read_bytes(), f"{path.parent.name}/{path.name}"
        for off in range(0, len(data) - 12, 4):
            words, height, flag = struct.unpack_from("<HHI", data, off)
            if flag not in (0, 1) or not 4 <= words <= 160 or not 8 <= height <= 256 or (name, off) in listed:
                continue
            try:
                _, _, raw, end = gfx.decode(data, off)
            except (ValueError, IndexError, struct.error):
                continue
            after = end + (-end % 4)
            colours = palette(data, after)
            if GREY:
                # only images with no palette of their own, 16 greys (index 0 black)
                if colours or data[after:after + 4] == struct.pack("<HH", 256, 0) or len(set(raw)) < 3:
                    continue
                colours = [v for i in range(16) for v in (min(255, i * 37),) * 3]
            if not colours or raw in seen:
                continue
            seen.add(raw)
            pixels = bytearray()
            for byte in raw:
                pixels += bytes((byte & 15, byte >> 4))
            image = Image.frombytes("P", (words * 4, height), bytes(pixels))
            image.putpalette(colours)
            found.append((name, off, image.convert("RGB")))
    index, sheet, x, y, row_h, number = ["cell\tsheet\tfile\toffset\twidth\theight"], None, 0, 0, 0, 0
    for cell, (name, off, image) in enumerate(found):
        w, h = max(image.width, 30) + 6, image.height + 14
        if x + w > SHEET_W:
            x, y, row_h = 0, y + row_h, 0
        if sheet is None or y + h > SHEET_H:
            if sheet is not None:
                sheet.save(out / f"sheet{number:02d}.png")
            sheet, number, x, y, row_h = Image.new("RGB", (SHEET_W, SHEET_H), (60, 0, 60)), number + 1, 0, 0, 0
        ImageDraw.Draw(sheet).text((x, y), str(cell), (255, 255, 0))
        sheet.paste(image, (x, y + 12))
        index.append(f"{cell}\t{number}\t{name}\t{off:#x}\t{image.width}\t{image.height}")
        x, row_h = x + w, max(row_h, h)
    if sheet is not None:
        sheet.save(out / f"sheet{number:02d}.png")
    (out / "index.tsv").write_text("\n".join(index) + "\n", encoding="utf8")
    print(f"{len(found)} distinct 4bpp images not in the manifest, {number} sheets")


if __name__ == "__main__":
    main(sys.argv[1])
