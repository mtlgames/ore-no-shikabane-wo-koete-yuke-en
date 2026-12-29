"""Name plates of the 24 courtesan prints in ORECD/FACE.STD, redrawn with the names in English.

    python -X utf8 tools/gfx_faces.py draw          gfx/faces.tsv -> gfx/out/faces/<name>.png
    python -X utf8 tools/gfx_faces.py compare OUT   the plates before and after, enlarged
    python -X utf8 tools/gfx_faces.py check         all drawn, palette-exact, nothing changed off the plate

FACE.STD is 248 records of 0x4800 bytes: nine 2048-byte sectors, each a 32-byte header (the record's name at +0x10)
and a slice of one 128x128 TIM. `patched(data)` puts the PNGs' pixels into a copy of the file for the build.

gfx/faces.tsv: name, plate (x,y,w,h inside the border: where the name goes), clear (the part with brush marks), text.
The original plate gives the name and "Dayu" in cursive kana; the text beside the print has the full name, the plate
has room for the name alone.
"""
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import gfx
import timscan

ROOT = Path(__file__).resolve().parents[1]
FACES = ROOT / "work/disc/ORECD/FACE.STD"
OUT = ROOT / "gfx/out/faces"
RECORD, SECTOR, HEADER, FIRST = 0x4800, 0x800, 32, 187


def table():
    lines = (ROOT / "gfx/faces.tsv").read_text(encoding="utf8").splitlines()[1:]
    rows = [line.split("\t") for line in lines]
    return [(n, tuple(map(int, p.split(","))), tuple(map(int, c.split(","))), t) for n, p, c, t in rows]


def record(data, name):
    """(record offset, 128x128 palette image, colours); also proves the record is the one meant."""
    at = (FIRST + int(name[1:])) * RECORD
    assert data[at + 0x10:at + 0x14].decode("ascii") == name, f"{name} is not at {at:#x}"
    tim = b"".join(data[at + s + HEADER:at + s + SECTOR] for s in range(0, RECORD, SECTOR))
    mode, width, height, clut, raw, end = timscan.parse(tim, 0)
    assert (mode, width, height) == (1, 128, 128)
    image = Image.frombytes("P", (width, height), raw)
    image.putpalette([v for c in clut[:256] for v in timscan.rgb(c)])
    return at, end - len(raw), image, len(clut)


def lum(px):
    return px[..., :3] @ np.array([.3, .59, .11])


def clean(px, box):
    """Fill the dark brush marks from the paper left and right of them, in the same row."""
    x, y, w, h = box
    part = px[y:y + h, x:x + w].astype(float)
    light = lum(part)
    ink = np.zeros((h, w), bool)
    for r in range(h):
        near = light[max(0, r - 4):r + 5]
        paper = np.percentile(near, 65)
        ink[r] = light[r] < paper - max(16, paper * .17)
    grown = ink.copy()  # the smoothed edge of a stroke
    grown[:, 1:] |= ink[:, :-1] & (light[:, 1:] < light[:, 1:].mean())
    grown[:, :-1] |= ink[:, 1:] & (light[:, :-1] < light[:, :-1].mean())
    for r in range(h):
        good = np.flatnonzero(~grown[r])
        rows = [r]
        while len(good) < 3:  # a row that is nearly all ink takes the closest clean row
            rows = [q for q in (rows[0] - 1, rows[-1] + 1) if 0 <= q < h and (~grown[q]).sum() >= 3] or \
                   [max(0, rows[0] - 1), min(h - 1, rows[-1] + 1)]
            good = np.flatnonzero(~grown[rows[0]])
        for c in np.flatnonzero(grown[r]):
            side = good[np.argsort(abs(good - c), kind="stable")[:2]]
            part[r, c] = part[rows[0], side].mean(0)
    px[y:y + h, x:x + w] = part.round()


def stack(lines, narrow):
    """The lines under each other; turned to read downwards, the first one is the right-hand column."""
    masks = [gfx.ark(line, narrow) for line in lines]
    out = Image.new("L", (max(m.width for m in masks), 16 + 8 * (len(masks) - 1)))
    for i, m in enumerate(masks):
        out.paste(255, ((out.width - m.width) // 2, 8 * i), m)
    return out.crop(out.getbbox())


def draw():
    data = FACES.read_bytes()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, plate, clear, text in table():
        _, _, image, _ = record(data, name)
        before = np.asarray(image.convert("RGB"))
        px = before.astype(int)
        clean(px, clear)
        x, y, w, h = plate
        cx, cy, cw, ch = clear if clear[3] < h - 15 else plate  # beside a printed emblem, not over it
        for lines, narrow in (([text], False), ([text], True), (text.split(), True)):
            mask = stack(lines, narrow)
            if mask.width <= ch and mask.height <= cw:
                break
        else:
            sys.exit(f"{name}: {text} is {mask.width}x{mask.height}, the plate has {ch - 2}x{cw}")
        mask = np.asarray(mask.rotate(-90, expand=True)) > 0
        mh, mw = mask.shape
        left, top = cx + (cw - mw + 1) // 2, cy + (ch - mh) // 2
        paper = lum(px[top:top + mh, left:left + mw]).mean()
        spot = px[top:top + mh, left:left + mw]
        spot[mask] = (16, 12, 16) if paper > 95 else (255, 248, 224)
        colours = np.asarray(image.getpalette(), int).reshape(-1, 3)[:256]
        out = np.asarray(image).copy()
        changed = (px != before).any(2)
        for r, c in zip(*np.nonzero(changed)):
            out[r, c] = ((colours - px[r, c]) ** 2).sum(1).argmin()
        done = Image.fromarray(out, "P")
        done.putpalette(image.getpalette())
        done.save(OUT / f"{name}.png")
    print(f"{len(table())} prints drawn")
    return 0


def patched(data):
    data = bytearray(data)
    for name, *_ in table():
        at, start, _, _ = record(data, name)
        raw = Image.open(OUT / f"{name}.png").tobytes()
        for i, value in enumerate(raw, start):
            data[at + i // (SECTOR - HEADER) * SECTOR + HEADER + i % (SECTOR - HEADER)] = value
    return bytes(data)


def check():
    data, bad = FACES.read_bytes(), []
    for name, (x, y, w, h), _, text in table():
        path = OUT / f"{name}.png"
        if not path.exists():
            bad.append(f"faces/{name}: not drawn")
            continue
        _, _, before, _ = record(data, name)
        image = Image.open(path)
        if image.mode != "P" or image.size != before.size or image.getpalette() != before.getpalette():
            bad.append(f"faces/{name}: mode, size or palette differs")
            continue
        changed = np.asarray(image) != np.asarray(before)
        if not changed[y:y + h, x:x + w].any():
            bad.append(f"faces/{name}: the plate is unchanged")
        changed[y:y + h, x:x + w] = False
        if changed.any():
            bad.append(f"faces/{name}: {changed.sum()} pixels changed off the plate")
    if not bad:
        after = patched(data)
        wrong = [n for n, *_ in table() if record(after, n)[2].tobytes() != Image.open(OUT / f"{n}.png").tobytes()]
        heads = all(data[s:s + HEADER] == after[s:s + HEADER] for s in range(0, len(data), SECTOR))
        if wrong or not heads or len(after) != len(data):
            bad.append(f"FACE.STD does not read back: {wrong}, headers kept: {heads}")
    print("\n".join([*bad, f"{len(table())} prints, {len(bad)} problems"]))
    return 1 if bad else 0


def compare(out):
    data, zoom, side = FACES.read_bytes(), 4, 36
    sheet = Image.new("RGB", (8 * (2 * side * zoom + 12), 3 * (80 * zoom + 8)), (64, 0, 64))
    for i, (name, (x, *_), _, _) in enumerate(table()):
        left = 0 if x < 64 else 128 - side
        for k, image in enumerate((record(data, name)[2], Image.open(OUT / f"{name}.png"))):
            cut = image.convert("RGB").crop((left, 0, left + side, 80)).resize((side * zoom, 80 * zoom), 0)
            sheet.paste(cut, (i % 8 * (2 * side * zoom + 12) + k * (side * zoom + 2), i // 8 * (80 * zoom + 8)))
    sheet.save(out)
    return 0


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command not in ("draw", "check", "compare"):
        sys.exit(__doc__)
    sys.exit({"draw": draw, "check": check}[command]() if command != "compare" else compare(sys.argv[2]))
