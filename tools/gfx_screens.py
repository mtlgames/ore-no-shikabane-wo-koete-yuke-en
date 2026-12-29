"""Screens. Extra `clear` words: glow (the flame behind a column of white lettering), seal (the game over kanji),
flag (red lettering on the white flag), wood:N (dark lettering on a plate: brightest channel under N).
`rotate` tNN tilts a line NN degrees clockwise from horizontal, its centre at the centre of the box."""
import numpy as np
from PIL import Image, ImageDraw

import gfx
import strokes

WOOD = np.array([189.0, 165.0, 140.0])
# the seed letter's strokes behind the game over kanji, in thirds of a pixel from (70, 30)
LETTER = (
    ((190, 200), (326, 198), (328, 238), (190, 220)),
    ((205, 210), (242, 210), (238, 300), (226, 346), (206, 336)),
    ((286, 230), (328, 230), (323, 290), (302, 322), (270, 348), (242, 398), (228, 396), (244, 346), (264, 316), (290, 288)),
)


def glow(canvas):
    """Lettering and its shadow sit on a flame that varies slowly downwards: rebuild them from the clean rows."""
    h, w = canvas.shape[:2]
    letter = canvas[..., 1] > 45  # white and its soft edges
    near = strokes.grow(letter, 3)
    out = canvas.copy()
    for x in range(w):
        good = ~near[:, x]
        if good.sum() > 1 and near[:, x].any():
            column = np.stack([np.interp(np.arange(h), np.nonzero(good)[0], canvas[good, x, c]) for c in range(3)], 1)
            out[near[:, x], x] = column[near[:, x]]
    kernel = np.ones(9) / 9
    smooth = np.stack([[np.convolve(np.pad(out[:, x, c], 4, mode="edge"), kernel, "valid") for x in range(w)]
                       for c in range(3)], 2).transpose(1, 0, 2)
    wide = np.pad(smooth, ((0, 0), (2, 2), (0, 0)), mode="edge")
    smooth = sum(wide[:, i:i + w] for i in range(5)) / 5
    canvas[near] = smooth[near]


def seal(canvas, box, centre=(160.5, 116.5), ring=(43, 84)):
    """The kanji and their pink glow go. On the ring each pixel is copied round the circle from the clean pixels of
    the same radius on both sides; the rest is filled from around."""
    x, y, w, h = box
    r, g, b = canvas[..., 0], canvas[..., 1], canvas[..., 2]
    dirty = strokes.grow((canvas.min(axis=2) > 120) | ((b > g + 12) & (r > g + 20)), 3)
    mask = np.zeros_like(dirty)
    mask[y:y + h, x:x + w] = dirty[y:y + h, x:x + w]
    dirty |= strokes.grow((b > g + 7) & (r > g + 20), 1)
    mask[y:y + h, x:x + w] = dirty[y:y + h, x:x + w]
    source, rest = canvas.copy(), mask.copy()
    for py, px in zip(*np.nonzero(mask)):
        radius = np.hypot(px - centre[0], py - centre[1])
        if not ring[0] <= radius <= ring[1]:
            continue
        angle = np.arctan2(py - centre[1], px - centre[0])
        found = []
        for side in (1, -1):
            for turn in range(1, 90):
                a = angle + side * turn / radius
                sx, sy = int(round(centre[0] + radius * np.cos(a))), int(round(centre[1] + radius * np.sin(a)))
                if 0 <= sx < canvas.shape[1] and 0 <= sy < canvas.shape[0] and not dirty[sy, sx]:
                    found.append((turn, source[sy, sx]))
                    break
        if found:
            total = sum(1 / t for t, _ in found)
            canvas[py, px] = sum(c / t for t, c in found) / total
            rest[py, px] = False
    strokes.fill(canvas, rest)
    # inside the ring the big seed letter is light on dark: draw the hidden part of its strokes
    dark, light = np.array([44.0, 21.0, 17.0]), np.array([134.0, 108.0, 100.0])
    shape = Image.new("L", (canvas.shape[1] * 3, canvas.shape[0] * 3))
    for stroke in LETTER:
        ImageDraw.Draw(shape).polygon([(210 + px, 90 + py) for px, py in stroke], fill=255)
    tone = np.asarray(shape.resize((canvas.shape[1], canvas.shape[0]), Image.Resampling.BOX), float) / 255
    hard = dark + tone[..., None] * (light - dark)
    yy, xx = np.indices(rest.shape)
    inner = rest & (np.hypot(xx - centre[0], yy - centre[1]) < ring[0])
    canvas[inner] = hard[inner]
    for _ in range(3):  # as soft as the rest of the seal
        p = np.pad(canvas, ((1, 1), (1, 1), (0, 0)), mode="edge")
        soft = sum(p[i:i + canvas.shape[0], j:j + canvas.shape[1]] for i in range(3) for j in range(3)) / 9
        canvas[inner] = soft[inner]


def flag(canvas, box):
    x, y, w, h = box
    part = canvas[y:y + h, x:x + w]
    r, g, b = part[..., 0], part[..., 1], part[..., 2]
    red = (r - g > 35) & (r - b > 25) & (g < 170)  # the hair over the flag is a duller brown
    edge = strokes.grow(red, 2) & (r > 110) & (r - b > -40) & ((r - g > 15) | (part.min(axis=2) > 120))
    part[red | edge] = 255
    cloth = part[:18, 8:]  # right of the hair: any reddish speck left is a crumb of the lettering
    cloth[(cloth[..., 0] - cloth[..., 1] > 12) & (cloth[..., 0] > 40)] = 255
    top = part[:5, 3:8]
    top[(top[..., 0] - top[..., 1] > 30) & (top[..., 2] < 80)] = 255


def wood(canvas, box, level):
    x, y, w, h = box
    part = canvas[y:y + h, x:x + w]
    mask = np.zeros(canvas.shape[:2], bool)
    mask[y:y + h, x:x + w] = part.max(axis=2) < level
    mask = strokes.grow(mask, 1)
    mask[:y] = mask[y + h:] = False
    mask[:, :x] = mask[:, x + w:] = False
    strokes.fill(canvas, mask)


def tilt(canvas, row, box):
    from PIL import Image
    x, y, w, h = box
    parts = gfx.text_mask(row["text"], row["font"], int(row["size"]), float(row["xscale"] or 1), 0)
    mask = gfx.compose_lines(parts, "c", 0, 0)
    mask = mask.rotate(-float(row["rotate"][1:]), Image.BICUBIC, expand=True)
    mask = mask.crop(mask.getbbox())
    px, py = x + (w - mask.width) // 2, y + (h - mask.height) // 2
    cover = np.zeros(canvas.shape[:2])
    cover[py:py + mask.height, px:px + mask.width] = np.asarray(mask) / 255
    canvas[:] = canvas * (1 - cover[..., None]) + np.array(gfx.rgb(row["fill"])) * cover[..., None]


def draw(name, image, rows):
    canvas = np.asarray(image.convert("RGB"), float).copy()
    for row in rows:
        box = tuple(map(int, row["box"].split(",")))
        how, _, level = row["clear"].partition(":")
        if how == "glow":
            glow(canvas)
        elif how == "seal":
            seal(canvas, box)
        elif how == "flag":
            flag(canvas, box)
        elif how == "wood":
            wood(canvas, box, int(level))
        elif how == "strokes":
            strokes.clear(canvas, box, row["clear"])
        if how in ("glow", "seal", "flag", "wood", "strokes"):
            row = dict(row, clear="none")
        before = canvas.copy()
        if row["rotate"].startswith("t") and row["text"]:
            tilt(canvas, row, box)
        else:
            gfx.step(canvas, row)
        if name == "stereo" and row["text"]:  # her hair and hand stay in front of the plates
            wooden = np.abs(before - WOOD).max(axis=2) < 40
            canvas[~wooden] = before[~wooden]
    return Image.fromarray(np.clip(np.round(canvas), 0, 255).astype(np.uint8), "RGB")
