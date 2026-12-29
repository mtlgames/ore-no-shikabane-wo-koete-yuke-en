"""Dungeon cards: a vertical name in white brush over a coloured stroke, and a subtitle strip cut in two halves.

gfx/dungeons.tsv has two rows per card: first the name (box = where it runs, rotate 90), then the strip
(box empty; the geometry of its halves is CARDS below). The game shows the first half left of the second, so the
subtitle is drawn once on a canvas two halves wide and cut in the middle.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import gfx
from strokes import grow

# half width, then for each half: cell top, cell bottom, left edge, baseline
CARDS = {
    "oe": (48, (168, 184, 0, 180), (184, 200, 0, 196)),
    "soyokuin": (64, (144, 168, 0, 160), (168, 192, 0, 184)),
    "kujuro": (48, (144, 168, 0, 164), (168, 192, 0, 188)),
    "torii": (80, (224, 240, 0, 236), (240, 256, 0, 252)),
    "oblivion": (96, (0, 24, 56, 16), (24, 48, 64, 40)),
    "hakkotsu": (72, (160, 184, 0, 176), (184, 208, 0, 200)),
    "crimson": (80, (200, 224, 0, 215), (224, 248, 0, 239)),
    "prince": (88, (224, 240, 0, 236), (240, 256, 0, 252)),
    "hell": (64, (200, 224, 0, 211), (224, 248, 0, 235)),
}
# strokes whose edge the kanji hide too much of to be measured
OUTLINES = {
    "torii": [(22, 2), (28, 2), (32, 14), (35, 50), (37, 100), (36, 150), (33, 185), (28, 210), (25, 221), (22, 221),
              (17, 195), (13, 150), (13, 90), (15, 45), (19, 15)],
    "crimson": [(27, 6), (31, 7), (40, 18), (47, 34), (48, 52), (43, 75), (37, 100), (30, 120), (24, 140), (22, 160),
                (23, 180), (20, 192), (14, 192), (8, 176), (3, 160), (2, 140), (6, 124), (12, 103), (19, 84),
                (27, 58), (29, 34)],
}
WHITE = np.array((255, 255, 255), float)
SHADOW = np.array((40, 40, 40), float)


def clean_colour(a, least):
    """Pixels that are certainly the coloured stroke: saturated, and not at the edge of white lettering."""
    high, low = a.max(axis=2), a.min(axis=2)
    return (high - low > least) & (high > 45) & (low < 170) & ~grow(low > 140, 1)


def close_extents(known):
    """Per row, the stroke's left and right edge, closed over the rows where lettering covers it."""
    rows = np.nonzero(known.sum(axis=1) >= 2)[0]
    if not len(rows):
        return {}
    every = np.arange(rows.min(), rows.max() + 1)
    left = np.interp(every, rows, [np.nonzero(known[r])[0].min() for r in rows])
    right = np.interp(every, rows, [np.nonzero(known[r])[0].max() for r in rows])

    def closed(v, inner, outer, by=5):
        wide = np.pad(v, by, mode="edge")
        out = np.array([outer(wide[i:i + 2 * by + 1]) for i in range(len(v))])
        wide = np.pad(out, by, mode="edge")
        return np.array([inner(wide[i:i + 2 * by + 1]) for i in range(len(v))])

    left = closed(left, np.max, np.min)
    right = closed(right, np.min, np.max)
    return {int(r): (int(round(x0)), int(round(x1))) for r, x0, x1 in zip(every, left, right)}


def rebuild(area, known, shape, seed):
    """Give every pixel of `shape` that isn't `known` the colour around it, with the stroke's own grain."""
    value = np.where(known[..., None], area, 0.0)
    have, todo = known.copy(), shape & ~known
    near = [(0, 1), (2, 1), (1, 0), (1, 2), (0, 0), (0, 2), (2, 0), (2, 2)]
    h, w = known.shape
    while todo.any():
        weight = np.pad(have.astype(float), 1)
        colour = np.pad(value, ((1, 1), (1, 1), (0, 0))) * weight[..., None]
        total = sum(weight[a:a + h, b:b + w] for a, b in near)
        summed = sum(colour[a:a + h, b:b + w] for a, b in near)
        ring = todo & (total > 0)
        if not ring.any():
            break
        value[ring] = summed[ring] / total[ring][:, None]
        have |= ring
        todo &= ~ring
    fill = shape & ~known
    for _ in range(12):
        p = np.pad(value, ((1, 1), (1, 1), (0, 0)), mode="edge")
        value[fill] = ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)[fill]
    # grain: what differs between neighbouring clean pixels, scattered over the filled ones
    pairs = known[:, 1:] & known[:, :-1]
    steps = (area[:, 1:] - area[:, :-1])[pairs] / 2
    if len(steps):
        rng = np.random.default_rng(seed)
        value[fill] += 0.5 * np.clip(steps[rng.integers(0, len(steps), int(fill.sum()))], -16, 16)
    area[fill] = np.clip(value[fill], 0, 255)


def clear_stroke(area, name):
    """The name's part of the card: kanji and furigana go, the coloured stroke stays."""
    known = clean_colour(area, 22 if name == "oe" else 45)
    if name == "prince":
        return clear_rings(area, known)
    shape = np.zeros(known.shape, bool)
    if name in OUTLINES:
        mask = Image.new("1", (known.shape[1], known.shape[0]))
        ImageDraw.Draw(mask).polygon(OUTLINES[name], fill=1)
        shape = np.array(mask) | known
    else:
        for r, (x0, x1) in close_extents(known).items():
            shape[r, x0:x1 + 1] = True
    area[~shape] = 0
    rebuild(area, known, shape, len(name))


def clear_rings(area, known):
    """Tomb of the Prince has no solid stroke: thin yellow lines and a ring on black, drawn again from their pixels."""
    gold = known & (area[..., 0] > 90) & (area[..., 1] > 80) & (area[..., 2] < 110)
    h, w = gold.shape
    ys, xs = np.nonzero(gold[:110])
    # the ring: the circle through most gold pixels
    best = max((((np.abs(np.hypot(xs - cx, ys - cy) - r) < 1.6).sum(), cx, cy, r)
                for cx in range(30, 56) for cy in range(22, 60) for r in range(24, 40)), key=lambda t: t[0])
    _, cx, cy, r = best
    yy, xx = np.mgrid[0:h, 0:w]
    away = np.hypot(xx - cx, yy - cy)
    ring = np.abs(away - r) <= 1.6
    colour = np.median(area[gold], axis=0)
    out = np.zeros_like(area)
    # the upright lines: columns that are gold over a long stretch below the ring
    below = gold[110:]
    columns = np.nonzero(below.sum(axis=0) > 0.3 * below.shape[0])[0]
    for x in columns:
        rows = np.nonzero(gold[:, x])[0]
        span = np.arange(rows.min(), rows.max() + 1)
        inside = away[span, x] < r - 1.6
        full = span[~inside] if rows.min() < cy - r else span[span > cy + r - 2]
        clean = rows
        for k in range(3):
            out[full, x, k] = np.interp(full, clean, area[clean, x, k])
    out[ring] = colour
    out[ring & gold] = area[ring & gold]
    area[:] = out


def name_text(canvas, row):
    x, y, w, h = map(int, row["box"].split(","))
    xscale = float(row["xscale"] or 1)
    for size in [int(row["size"])] if row["size"] else range(40, 9, -1):
        mask = gfx.compose_lines(gfx.text_mask(row["text"], "brush", size, xscale, 0), "c", 0, 0)
        if mask.width <= h and mask.height <= w:
            break
    else:
        raise ValueError(f"{row['name']}: {row['text']!r} is {mask.height}x{mask.width}, box {w}x{h}")
    mask = mask.transpose(Image.ROTATE_270)
    px, py = x + (w - mask.width) // 2, y + (h - mask.height) // 2
    cover = np.zeros(canvas.shape[:2])
    cover[py:py + mask.height, px:px + mask.width] = np.asarray(mask) / 255
    shadow = np.zeros_like(cover)
    for d in (1, 2):
        shadow = np.maximum(shadow, np.roll(np.roll(cover, d, 0), d, 1))
    canvas[:] = canvas * (1 - shadow[..., None]) + SHADOW * shadow[..., None]
    canvas[:] = canvas * (1 - cover[..., None]) + WHITE * cover[..., None]


def clear_strip(canvas, name):
    """Take the romaji off both halves; the coloured band behind it stays."""
    half, *cells = CARDS[name]
    for y0, y1, left, _ in cells:
        x0, x1 = (56, canvas.shape[1]) if name == "oblivion" else (0, canvas.shape[1])
        area = canvas[y0:y1, x0:x1]
        high, low = area.max(axis=2), area.min(axis=2)
        letters = grow(low > 150, 2)
        known = (high - low > (22 if name == "oe" else 45)) & (high > 60) & (low < 150) & ~grow(low > 150, 1)
        shape = np.zeros(known.shape, bool)
        for r in range(len(known)):
            xs = np.nonzero(known[r])[0]
            if len(xs) >= 3:
                shape[r, xs.min():xs.max() + 1] = True
        # rows of the band that a letter covers to its end
        for r in range(1, len(known) - 1):
            above, below = shape[:r].any(axis=0), shape[r + 1:].any(axis=0)
            shape[r] |= above & below & letters[r]
        # the lettering's shadow falls down and to the right: those band pixels are too dark to copy
        cast = np.roll(np.roll(grow(low > 150, 1), 2, 0), 2, 1)
        known &= shape & ~(cast & (high < 0.8 * np.percentile(high[known], 60)))
        if name == "torii":
            # a solid bar: copy only what is well away from the old letters and their shadow
            known &= ~grow(low > 150, 2) & (high > 0.75 * np.percentile(high[known], 60))
        area[~shape] = 0
        rebuild(area, known, shape, y0)
        if name == "prince":
            # a 1 px gold line, which the measuring above breaks into dashes
            gold = (area[..., 0] > 90) & (area[..., 1] > 80) & (area[..., 2] < 90)
            colour = np.median(area[gold], axis=0)
            for r in np.nonzero(gold.sum(axis=1) > 12)[0]:
                xs = np.nonzero(gold[r])[0]
                area[r, xs.min():xs.max() + 1] = colour


def strip_text(canvas, row):
    name = row["name"]
    half, *cells = CARDS[name]
    face = ImageFont.truetype(str(gfx.ROOT / "fonts" / gfx.FONTS["bold"]), int(row["size"] or 16))
    xscale = float(row["xscale"] or 1)
    ascent, descent = face.getmetrics()
    line = Image.new("L", (int(face.getlength(row["text"])) + 4, ascent + descent))
    ImageDraw.Draw(line).text((2, 0), row["text"], font=face, fill=255)
    box = line.getbbox()
    line = line.crop((box[0], 0, box[2], line.height))
    if xscale != 1:
        line = line.resize((round(line.width * xscale), line.height), Image.LANCZOS)
    if line.width > 2 * half - 4:
        raise ValueError(f"{name}: {row['text']!r} is {line.width} wide, strip {2 * half}")
    # one long strip with the baseline at row 32, then cut
    wide = np.zeros((64, 2 * half))
    top = 32 - ascent
    ink = np.asarray(line, float) / 255
    x = half - line.width // 2
    for r in range(ink.shape[0]):
        if 0 <= r + top < 64:
            wide[r + top, x:x + ink.shape[1]] = ink[r]
    shadow = np.roll(np.roll(wide, 1, 0), 1, 1)
    for i, (y0, y1, left, base) in enumerate(cells):
        rows = slice(32 + y0 - base, 32 + y1 - base)
        for layer, colour in ((shadow, SHADOW), (wide, WHITE)):
            cover = layer[rows, i * half:(i + 1) * half][..., None]
            part = canvas[y0:y1, left:left + half]
            part[:] = part * (1 - cover) + colour * cover


def draw(name, image, rows):
    canvas = np.asarray(image.convert("RGB"), float).copy()
    vertical, strip = rows
    top = canvas.shape[0] if name == "oblivion" else CARDS[name][1][0]
    clear_stroke(canvas[:top, :56] if name == "oblivion" else canvas[:top], name)
    if name == "oblivion":
        canvas[48:, 56:] = 0
    clear_strip(canvas, name)
    name_text(canvas, vertical)
    strip_text(canvas, strip)
    return Image.fromarray(np.clip(canvas, 0, 255).round().astype(np.uint8), "RGB")
