"""World maps and the patches laid over them.

gfx/maps.tsv: a row with text is a name plate (box = the clean inside of the plate, 9 px wide; the text may use
one more pixel on each side), a row without text is the capital's emblem (box = its inner disc).
Plates are cleared row by row with the row's own gradient pixels. A patch that shows a corner of another plate
gets that plate's English pixels at the same map position.
"""
import numpy as np
from PIL import Image

import gfx

# where each patch lies on the map (the number after the name is the season)
AT = {"crimson": (0, 168), "oblivion": (216, 280), "prince": (88, 136)}
INK = np.array((40, 16, 8), float)
NAVY = (24, 24, 112)
WHITE = (255, 255, 255)
GATE = ("......#......",
        "....#####....",
        "..#########..",
        "#############",
        "..#.......#..",
        "..#########..",
        "..#..#.#..#..",
        "..#..#.#..#..",
        "..#..#.#..#..",
        ".###########.")


def clear_plate(canvas, x, y, w, h):
    area = canvas[y:y + h, x:x + w].copy()
    bright = area.max(axis=2) > 185
    for r in range(h):
        half = 1
        near = slice(max(0, r - half), r + half + 1)
        while not bright[near].any():
            half += 1
            near = slice(max(0, r - half), r + half + 1)
        ref = np.median(area[near][bright[near]], axis=0)
        clean = np.abs(area[r] - ref).max(axis=1) <= 34
        pool, reach = area[r][clean], 1
        while len(pool) < 2:
            rows = area[max(0, r - reach):r + reach + 1]
            pool, reach = rows[np.abs(rows - ref).max(axis=2) <= 34 + 4 * reach], reach + 1
        for i in np.nonzero(~clean)[0]:
            canvas[y + r, x + i] = pool[(i * 3 + r) % len(pool)]


def plate(canvas, row):
    x, y, w, h = map(int, row["box"].split(","))
    clear_plate(canvas, x, y, w, h)
    xscale = float(row["xscale"] or 1)
    mask = gfx.compose_lines(gfx.text_mask(row["text"], "bold", int(row["size"]), xscale, 0), "c", 0, 0)
    mask = mask.transpose(Image.ROTATE_270)
    if mask.width > w + 2 or mask.height > h:
        raise ValueError(f"{row['name']}: {row['text']!r} is {mask.height}x{mask.width}, box {h}x{w + 2}")
    px, py = x + (w - mask.width + 1) // 2, y + (h - mask.height) // 2
    # a little heavier than plain smoothing, so that 1 px strokes stay dark
    cover = (np.asarray(mask, float) / 255) ** 0.75
    part = canvas[py:py + mask.height, px:px + mask.width]
    part[:] = part * (1 - cover[..., None]) + INK * cover[..., None]


def emblem(canvas, row):
    x, y, w, h = map(int, row["box"].split(","))
    yy, xx = np.mgrid[0:h, 0:w]
    disc = ((xx - (w - 1) / 2) / (w / 2)) ** 2 + ((yy - (h - 1) / 2) / (h / 2)) ** 2 <= 1
    canvas[y:y + h, x:x + w][disc] = NAVY
    left, top = x + (w - len(GATE[0])) // 2, y + (h - len(GATE)) // 2
    for r, line in enumerate(GATE):
        for c, dot in enumerate(line):
            if dot == "#":
                canvas[top + r, left + c] = WHITE


def at(name):
    return AT.get(name[:-1], (0, 0))


def carry(canvas, name):
    """Copy into a patch whatever it shows of the other patches' and the map's plates."""
    season = name[-1]
    left, top = at(name)
    height, width = canvas.shape[:2]
    rows = gfx.read_table(gfx.GFX / "maps.tsv", gfx.STEP)
    images = {r["name"]: r for r in gfx.manifest(["maps"])}
    for row in rows:
        other = row["name"]
        if other == name or other[-1] != season or not row["text"]:
            continue
        x, y, w, h = map(int, row["box"].split(","))
        ox, oy = at(other)
        # one column wider each side than the box: the text may reach it
        x0, x1 = max(x - 1 + ox, left), min(x + w + 1 + ox, left + width)
        y0, y1 = max(y + oy, top), min(y + h + oy, top + height)
        if x0 >= x1 or y0 >= y1:
            continue
        source = np.asarray(gfx.original(images[other]).convert("RGB"), float).copy()
        before = source.copy()
        plate(source, row)
        here = np.s_[y0 - top:y1 - top, x0 - left:x1 - left]
        there = np.s_[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        changed = np.abs(source[there] - before[there]).max(axis=2) > 0.5
        canvas[here][changed] = source[there][changed]


def draw(name, image, rows):
    canvas = np.asarray(image.convert("RGB"), float).copy()
    for row in rows:
        (plate if row["text"] else emblem)(canvas, row)
    if name[:-1] in AT:
        carry(canvas, name)
    return Image.fromarray(np.clip(canvas, 0, 255).round().astype(np.uint8), "RGB")
