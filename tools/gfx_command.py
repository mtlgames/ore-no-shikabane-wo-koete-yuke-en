"""Command menu atlas, plates, badges and the small command pictures.

Rows of gfx/command.tsv go to gfx.step, except when `clear` names one of the helpers below: tab (metal plate: rebuild
the gradient, pixel lettering), parch, white (pixel lettering on a white tile), slot:<pictogram>, badge:<kind>,
gold (red button: lift the yellow letters), gtext (yellow pixel lettering), oval, card, missing.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import gfx
import strokes

# Hand-drawn pixel letters: 11 rows, capitals in rows 0-8, small letters in rows 2-8, descenders in rows 9-10.
WIDE = {
    "A": ".##.|#..#|#..#|#..#|####|#..#|#..#|#..#|#..#",
    "C": ".##.|#..#|#...|#...|#...|#...|#...|#..#|.##.",
    "G": ".##.|#..#|#...|#...|#.##|#..#|#..#|#..#|.##.",
    "I": "###|.#.|.#.|.#.|.#.|.#.|.#.|.#.|###",
    "L": "#...|#...|#...|#...|#...|#...|#...|#...|####",
    "R": "###.|#..#|#..#|#..#|###.|##..|#.#.|#..#|#..#",
    "S": ".###|#...|#...|#...|.##.|...#|...#|...#|###.",
    "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..|..#..|..#..",
    "a": "....|....|.##.|...#|.###|#..#|#..#|#..#|.###",
    "b": "#...|#...|###.|#..#|#..#|#..#|#..#|#..#|###.",
    "c": "....|....|.###|#...|#...|#...|#...|#...|.###",
    "d": "...#|...#|.###|#..#|#..#|#..#|#..#|#..#|.###",
    "e": "....|....|.##.|#..#|#..#|####|#...|#...|.###",
    "g": "....|....|.###|#..#|#..#|#..#|#..#|#..#|.###|...#|###.",
    "h": "#...|#...|###.|#..#|#..#|#..#|#..#|#..#|#..#",
    "i": "#|.|#|#|#|#|#|#|#",
    "m": ".....|.....|####.|#.#.#|#.#.#|#.#.#|#.#.#|#.#.#|#.#.#",
    "n": "....|....|###.|#..#|#..#|#..#|#..#|#..#|#..#",
    "o": "....|....|.##.|#..#|#..#|#..#|#..#|#..#|.##.",
    "p": "....|....|###.|#..#|#..#|#..#|#..#|#..#|###.|#...|#...",
    "r": "...|...|#.#|##.|#..|#..|#..|#..|#..",
    "s": "....|....|.###|#...|#...|.##.|...#|...#|###.",
    "t": "...|.#.|###|.#.|.#.|.#.|.#.|.#.|..#",
    "u": "....|....|#..#|#..#|#..#|#..#|#..#|#..#|.###",
}
NARROW = {
    "p": "...|...|##.|#.#|#.#|#.#|#.#|#.#|##.|#..|#..",
    "u": "...|...|#.#|#.#|#.#|#.#|#.#|#.#|.##",
    "C": ".##|#..|#..|#..|#..|#..|#..|#..|.##",
    "L": "#..|#..|#..|#..|#..|#..|#..|#..|###",
    "S": ".##|#..|#..|#..|.#.|..#|..#|..#|##.",
    "T": "###|.#.|.#.|.#.|.#.|.#.|.#.|.#.|.#.",
    "a": "...|...|##.|..#|.##|#.#|#.#|#.#|.##",
    "b": "#..|#..|##.|#.#|#.#|#.#|#.#|#.#|##.",
    "c": "...|...|.##|#..|#..|#..|#..|#..|.##",
    "e": "...|...|.#.|#.#|#.#|###|#..|#..|.##",
    "g": "...|...|.##|#.#|#.#|#.#|#.#|#.#|.##|..#|##.",
    "h": "#..|#..|##.|#.#|#.#|#.#|#.#|#.#|#.#",
    "i": "#|.|#|#|#|#|#|#|#",
    "m": ".....|.....|####.|#.#.#|#.#.#|#.#.#|#.#.#|#.#.#|#.#.#",
    "n": "...|...|##.|#.#|#.#|#.#|#.#|#.#|#.#",
    "o": "...|...|.#.|#.#|#.#|#.#|#.#|#.#|.#.",
    "r": "..|..|##|#.|#.|#.|#.|#.|#.",
    "s": "...|...|.##|#..|#..|.#.|..#|..#|##.",
    "t": "...|.#.|###|.#.|.#.|.#.|.#.|.#.|..#",
}
SMALL = {  # 5 rows, for the two-line plate
    "S": ".###|#...|.##.|...#|###.",
    "E": "###|#..|##.|#..|###",
    "L": "#..|#..|#..|#..|###",
    "F": "###|#..|##.|#..|#..",
    "T": "###|.#.|.#.|.#.|.#.",
    "U": "#..#|#..#|#..#|#..#|.##.",
    "D": "###.|#..#|#..#|#..#|###.",
    "Y": "#.#|#.#|.#.|.#.|.#.",
    "-": "..|..|##|..|..",
}
TINY = {  # the "New" badge: 7 rows
    "N": "#..#|##.#|##.#|#.##|#.##|#..#|#..#",
    "e": "...|...|.#.|#.#|###|#..|.##",
    "w": ".....|.....|#...#|#...#|#.#.#|#.#.#|.#.#.",
}
PICTURES = {  # 12x12, '#' dark ink, '+' grey
    "sword": ["..........##", ".........###", "........###.", ".......###..", "......###...", ".#...###....",
              ".##.###.....", "..####......", "...##.......", "..####......", ".###.##.....", "###........."],
    "ring": ["....####....", "...#++++#...", "....#++#....", ".....##.....", "...######...", "..##....##..",
             ".##......##.", ".##......##.", ".##......##.", ".##......##.", "..##....##..", "...######..."],
    "armor": [".##......##.", "####....####", "############", "##.######.##", "...##++##...", "...######...",
              "...#++++#...", "...######...", "...#++++#...", "..########..", "..########..", "..##....##.."],
    "bag": ["....#..#....", "....####....", ".....##.....", "....####....", "...##++##...", "..##++++##..",
            ".##++++++##.", "##++++++++##", "##++++++++##", "##++++++++##", ".##++++++##.", "..########.."],
    "helmet": ["##........##", ".##......##.", "..##.##.##..", "...#.##.#...", "...######...", "..###++###..",
               ".####++####.", ".##########.", "############", "###++++++###", "###......###", "##........##"],
}
STAR = [".....#.....", ".....#.....", "....###....", "....###....", "###########", ".#########.", "..#######..",
        "...#####...", "..###.###..", "..##...##..", ".##.....##."]


def mask_of(text, table, gap=1):
    """Boolean image of the text in one of the pixel alphabets."""
    glyphs = [np.array([[c == "#" for c in line] for line in table[ch].split("|")]) for ch in text]
    height = max(len(g) for g in glyphs)
    out = np.zeros((height, sum(g.shape[1] for g in glyphs) + gap * (len(glyphs) - 1)), bool)
    x = 0
    for g in glyphs:
        out[:len(g), x:x + g.shape[1]] = g
        x += g.shape[1] + gap
    return out


def fitted(text, room):
    """The wide letters if the word fits, else the narrow ones."""
    for table, gap in ((WIDE, 1), (NARROW, 1), (NARROW, 0)):
        if all(c in table for c in text):
            m = mask_of(text, table, gap)
            if m.shape[1] <= room:
                return m
    raise ValueError(f"{text!r} does not fit {room} px")


def put(canvas, mask, x, y, colour):
    h, w = mask.shape
    canvas[y:y + h, x:x + w][mask] = colour


def plates(image_path, ys):
    """[(rgb of one 32x16 plate, its indices)]"""
    image = Image.open(gfx.JP / "command" / image_path)
    pixels = np.asarray(image)
    return [pixels[y:y + 16, 0:32].astype(int) for y in ys]


def plate_ranks():
    """The shared geometry of the metal plates: each pixel's step on its 7-colour ramp, without the lettering."""
    stack = []
    for part in plates("atlas.png", (0, 16, 32, 48)) + plates("buttons.png", (0, 16, 32, 48, 64)):
        rank = (part - part[1, 1]).astype(float)
        rank[(rank < 0) | (rank > 6)] = np.nan
        stack.append(rank)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ranks = np.nanmedian(np.array(stack), axis=0)
    inner = ranks[2:14, 2:30]
    while np.isnan(inner).any():
        for y, x in zip(*np.nonzero(np.isnan(inner))):
            near = inner[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
            if not np.isnan(near).all():
                inner[y, x] = np.nanmedian(near)
    return np.round(inner).astype(int)


def tab(canvas, image, box, text):
    x, y, w, h = box
    pal = np.array(image.getpalette(), float).reshape(-1, 3)
    base = int(np.asarray(image)[y + 1, x + 1])
    canvas[y + 2:y + 14, x + 2:x + 30] = pal[base + plate_ranks()]
    canvas[y + 14, x + 2:x + 30] = pal[base]  # some kanji reach into the edge
    canvas[y + 2:y + 14, x + 30] = pal[base]
    shadow, white = (33, 33, 33), (255, 255, 255)
    if "\\n" in text:
        lines = [mask_of(t, SMALL) for t in text.split("\\n")]
        spots = [(x + (33 - m.shape[1]) // 2, y + 2 + 6 * i, m) for i, m in enumerate(lines)]
    else:
        m = fitted(text, 29)
        spots = [(x + (32 - m.shape[1]) // 2, y + 3, m)]
    for px, py, m in spots:
        put(canvas, m, px + 1, py + 1, shadow)
    for px, py, m in spots:
        put(canvas, m, px, py, white)


def parch(canvas, box, text):
    x, y, w, h = box
    part = canvas[y + 2:y + 14, x + 2:x + 30]
    light = part.sum(axis=2) > 560
    paper = part[light]
    noise = np.random.default_rng(x * 31 + y).integers(0, len(paper), light.shape)
    part[~light] = paper[noise][~light]
    m = fitted(text, 28)
    put(canvas, m, x + 2 + (28 - m.shape[1]) // 2, y + 3, (16, 8, 0))


def white(canvas, box, text):
    x, y, w, h = box
    canvas[y:y + h, x:x + w] = 255
    m = fitted(text, 30)
    px, py = x + (w - m.shape[1]) // 2, y + 3
    put(canvas, m, px + 1, py + 1, (189, 189, 189))
    put(canvas, m, px, py, (16, 16, 16))


def slot(canvas, box, kind):
    x, y, w, h = box
    canvas[y + 1:y + 15, x + 1:x + 15] = 255
    art = np.array([list(line) for line in PICTURES[kind]])
    put(canvas, art == "#", x + 2, y + 2, (41, 41, 41))
    put(canvas, art == "+", x + 2, y + 2, (156, 156, 156))


def badge(canvas, box, kind):
    x, y, w, h = box
    canvas[y:y + 16, x:x + 16] = 0
    ink = (239, 255, 123) if kind == "e" else (255, 148, 74)
    frame = np.zeros((15, 16), bool)
    cut = 4 if kind == "star" else 1
    for i in range(15):
        inset = max(0, cut - i, cut - (14 - i))
        frame[i, inset] = frame[i, 15 - inset] = True
    frame[0, cut:16 - cut] = frame[14, cut:16 - cut] = True
    for i in range(cut + 1):
        for r in (i, 14 - i):
            frame[r, cut - i] = frame[r, 15 - cut + i] = True
    put(canvas, frame, x, y, ink)
    if kind == "star":
        put(canvas, np.array([[c == "#" for c in line] for line in STAR]), x + 2, y + 2, ink)
    elif kind == "new":
        m = mask_of("New", TINY)
        put(canvas, m, x + 1 + (14 - m.shape[1]) // 2, y + 4, ink)
    else:
        m = np.zeros((9, 7), bool)
        m[:, :2] = True
        m[:2, :] = m[-2:, :] = True
        m[3:5, :6] = True
        put(canvas, m, x + 5, y + 3, ink)


def gold(canvas, box):
    """Yellow letters on a red button: fill them and their shadow from the plate around them."""
    x, y, w, h = box
    part = canvas[y:y + h, x:x + w]
    letters = (part[..., 1] > 60) & (part[..., 2] < 190) & (part[..., 1] > part[..., 0] * 0.55)
    mask = np.zeros(canvas.shape[:2], bool)
    mask[y:y + h, x:x + w] = letters
    keep = np.zeros_like(mask)
    keep[y:y + h, x:x + w] = True
    strokes.fill(canvas, strokes.grow(mask, 2) & keep)


def gtext(canvas, box, text):
    """Yellow pixel lettering with a dark outline, for the button too narrow for smooth type."""
    x, y, w, h = box
    m = mask_of(text, WIDE)
    px, py = x + (w - m.shape[1]) // 2, y + (h - 9) // 2
    ring = strokes.grow(np.pad(m, 1), 1)
    put(canvas, ring, px - 1, py - 1, (33, 0, 0))
    put(canvas, m, px, py, (255, 255, 41))


def oval(canvas, box):
    """Growth: the pale letters leave the gold oval, rebuilt as the ramp of each column's clean rows."""
    x, y, w, h = box
    part = canvas[y:y + h, x:x + w]
    letters = (part[..., 1] > 150) | (part.sum(axis=2) < 90) | (part[..., 1] > part[..., 0] * 0.7)
    mask = np.zeros(canvas.shape[:2], bool)
    mask[y:y + h, x:x + w] = letters
    yy, xx = np.mgrid[:canvas.shape[0], :canvas.shape[1]]
    inside = ((xx - 23.5) / 18.5) ** 2 + ((yy - 11.5) / 8) ** 2 <= 1  # the rim stays
    work = canvas.copy()
    work[~inside] = (123, 41, 0)  # so the rim's gold does not bleed in
    strokes.fill(work, strokes.grow(mask, 1) & inside)
    canvas[inside] = work[inside]


def card(canvas):
    """Lift the three kanji off the leather with leather from the clean left side, then letter it."""
    area = canvas[12:217, 26:104]
    mask = area[..., 0] < 66
    mask = strokes.grow(mask, 2)
    rng = np.random.default_rng(7)
    for by in range(0, area.shape[0], 8):
        for bx in range(0, area.shape[1], 8):
            block = mask[by:by + 8, bx:bx + 8]
            if not block.any():
                continue
            h, w = block.shape
            for _ in range(60):
                sy, sx = rng.integers(14, 200), rng.integers(9, 28 - 8)
                sample = canvas[sy:sy + h, sx:sx + w]
                if sample[..., 0].min() >= 60:
                    break
            area[by:by + h, bx:bx + w][block] = sample[block]


def missing(canvas, text):
    """The seal is round, so its own quarter turn fills the column the Japanese covered; then lettering and glow."""
    r, g, b = canvas[..., 0], canvas[..., 1], canvas[..., 2]
    mask = (b > g + 4) & (b > 20) | (canvas.min(axis=2) > 60) & (b >= r * 0.75)
    mask[:, :26] = mask[:, 70:] = False
    mask = strokes.grow(mask, 2)
    before = canvas.copy()
    cx, cy = 48, 50
    yy, xx = np.mgrid[:96, :96]
    ring = (xx - cx) ** 2 + (yy - cy) ** 2 <= 36 ** 2
    rng = np.random.default_rng(3)
    for y in range(96):  # the lit background above and below the seal: blend along each row, keep some grain
        clean = np.nonzero(~mask[y])[0]
        for x in np.nonzero(mask[y] & ~ring[y])[0]:
            value = [np.interp(x, clean, before[y, clean, k]) for k in range(3)]
            canvas[y, x] = np.array(value) * rng.uniform(0.85, 1.15)
    for y, x in zip(*np.nonzero(mask & ring)):
        for sy, sx in ((cy - (x - cx), cx + (y - cy)), (cy + (x - cx), cx - (y - cy))):
            if 0 <= sy < 96 and 0 <= sx < 96 and not mask[sy, sx]:
                canvas[y, x] = before[sy, sx]
                break
        else:
            sx = (x + 30) % 96
            canvas[y, x] = before[y, sx]
    smooth = np.asarray(Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3)), float)
    canvas[mask] = smooth[mask]  # hide the seams between the turned pieces
    face = ImageFont.truetype(str(gfx.ROOT / "fonts" / gfx.FONTS["brush"]), 27)
    layer = Image.new("L", (96, 96))
    pen = ImageDraw.Draw(layer)
    pen.text((47, 49), text, font=face, fill=255, anchor="mm")
    glow = np.asarray(layer.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2)), float)[..., None] / 255
    glow = np.clip(glow * 1.3, 0, 1)
    canvas[:] = canvas * (1 - glow) + np.array((66, 24, 173)) * glow
    cover = np.asarray(layer, float)[..., None] / 255
    canvas[:] = canvas * (1 - cover) + 255 * cover


def draw(name, image, rows):
    canvas = np.asarray(image.convert("RGB"), float).copy()
    for row in rows:
        kind, _, arg = row["clear"].partition(":")
        box = tuple(map(int, row["box"].split(",")))
        text = row["text"]
        if kind == "tab":
            tab(canvas, image, box, text)
        elif kind == "parch":
            parch(canvas, box, text)
        elif kind == "white":
            white(canvas, box, text)
        elif kind == "slot":
            slot(canvas, box, arg)
        elif kind == "badge":
            badge(canvas, box, arg)
        elif kind == "card":
            card(canvas)
        elif kind == "missing":
            missing(canvas, text)
        elif kind == "gtext":
            gtext(canvas, box, text)
        elif kind in ("gold", "oval"):
            (gold if kind == "gold" else oval)(canvas, box)
        else:
            gfx.step(canvas, row)
    return Image.fromarray(np.clip(np.round(canvas), 0, 255).astype(np.uint8), "RGB")
