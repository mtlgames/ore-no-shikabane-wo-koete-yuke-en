"""Photo frames. christmas: the ribbon behind the greeting is painted again (opaque backdrop above it, the see-through
window below) and each letter of the English bobs like the kana did. japan: paper is restored, then the table writes."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import gfx
from strokes import fill, grow

BACKDROP, WINDOW = (8, 0, 0), (0, 0, 0)
TOP = [(50, 17), (80, 14), (120, 14), (140, 19), (165, 23), (200, 20), (240, 16), (270, 18), (286, 20)]
BOTTOM = [(50, 30), (95, 31), (120, 27), (142, 35), (170, 36), (200, 36), (240, 33), (270, 33), (286, 33)]


def disc(mask, radius):
    out = mask.copy()
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx * dx + dy * dy <= radius * radius + 1:
                out |= np.roll(np.roll(mask, dy, 0), dx, 1)
    return out


def ribbon(canvas):
    xs = np.arange(50, 287)
    top = np.interp(xs, *zip(*TOP))
    bottom = np.interp(xs, *zip(*BOTTOM))
    for x, t, b in zip(xs, top, bottom):
        t, b = int(round(t)), int(round(b))
        column = canvas[:, x]
        if x > 268:
            column[:t] = BACKDROP
            column[b:46] = WINDOW
        else:
            column[:t] = BACKDROP
            column[b:52] = WINDOW
        fold = 0.5 + 0.5 * np.sin(x / 17.0)
        base = np.array([150, 52, 52]) + fold * np.array([80, 50, 50])
        for y in range(t, b):
            column[y] = base * (1.08 - 0.3 * (y - t) / max(1, b - t))
        column[t] = column[b - 1] = (40, 16, 16)
        column[t - 1] = column[b] = (190, 182, 182)


def greeting(canvas, text, centre, middle, width):
    zoom, gap = 4, 1.2  # drawn large and reduced, for smooth edges; the gap keeps the fat letters apart
    for size in range(44, 12, -1):
        face = ImageFont.truetype(str(gfx.ROOT / "fonts" / gfx.FONTS["brush"]), size * zoom)
        total = face.getlength(text) / zoom + gap * (len(text) - 1)
        if total <= width:
            break
    height, across = canvas.shape[:2]
    big = Image.new("L", (across * zoom, height * zoom))
    pen = ImageDraw.Draw(big)
    x = (centre - total / 2) * zoom
    box = face.getbbox(text)
    base = middle * zoom - (box[1] + box[3]) / 2
    for i, c in enumerate(text):
        at = x + face.getlength(text[:i]) + gap * zoom * i
        pen.text((at, base + (-1, 1, 0)[i % 3] * zoom), c, font=face, fill=255)
    red = disc(np.asarray(big) > 128, 2)
    white = disc(red, 3 * zoom)
    for mask, colour in ((white, (255, 247, 247)), (red, (148, 41, 41))):
        small = Image.fromarray(mask.astype(np.uint8) * 255).resize((across, height), Image.BOX)
        cover = np.asarray(small, float)[..., None] / 255
        canvas[:] = canvas * (1 - cover) + np.array(colour) * cover


def christmas(canvas, rows):
    # past the ribbon's end only the old white outline and red ink go
    tail = canvas[:46, 286:294]
    old = (tail.min(axis=2) > 200) | ((tail[..., 0] > 130) & (tail[..., 0] < 165) & (tail[..., 1] < 55))
    for y, x in zip(*np.nonzero(old)):
        tail[y, x] = (222, 99, 99) if 20 <= y < 33 else BACKDROP
    ribbon(canvas)
    for rows_ in (slice(2, 17), slice(37, 46)):  # grey fringe of the old outline, above and below the tail
        part = canvas[rows_, 286:293]
        part[(part.min(axis=2) > 60) & (np.ptp(part, axis=2) < 25)] = BACKDROP
    row = rows[0]
    x, y, w, h = map(int, row["box"].split(","))
    greeting(canvas, row["text"], x + w / 2, y + h / 2, w)


def japan(canvas, rows):
    for box, level in (((8, 13, 30, 93), 170), ((0, 138, 12, 45), 215)):
        x, y, w, h = box
        mask = np.zeros(canvas.shape[:2], bool)
        mask[y:y + h, x:x + w] = canvas[y:y + h, x:x + w].mean(axis=2) < level
        keep = np.zeros_like(mask)
        keep[y:y + h, x:x + w] = True
        keep[98:108, :16] = False  # the red seal
        mask = grow(mask & keep, 2) & keep
        fill(canvas, mask)
        patch = canvas[101:112, 20:36].mean(axis=2)
        ys, xs = np.nonzero(mask)
        canvas[ys, xs] += (patch - patch.mean())[ys % 11, xs % 16][:, None] * 0.8
    for row in rows:
        gfx.step(canvas, row)


def grave(canvas, rows):
    """The family name cut in the stone: the stone's shade hardly changes from column to column."""
    x, y, w, h = map(int, rows[0]["box"].split(","))
    part = canvas[y:y + h, x:x + w]
    stone = np.percentile(part, 80, axis=0)
    dark = part.sum(2) < stone.sum(1) - 24
    part[dark] = np.broadcast_to(stone, part.shape)[dark]
    gfx.step(canvas, dict(rows[0], clear="none"))


def draw(name, image, rows):
    canvas = np.asarray(image.convert("RGB"), float).copy()
    globals()[name](canvas, rows)
    return Image.fromarray(np.clip(np.round(canvas), 0, 255).astype(np.uint8), "RGB")
