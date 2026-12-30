"""Two more ways to clear Japanese lettering, for tools/gfx_<group>.py: `from strokes import draw`.

`clear` in the table may then also be
  strokes:N[:G]  only the lettering goes: pixels of the box whose darkest channel is over N (N < 0: whose brightest
                 channel is under -N, for dark lettering), grown by G pixels (default 2) for the shadow, are filled
                 from what surrounds them
  band[:#rrggbb] the box becomes one flat colour, by default the most common colour of its middle columns
"""
import blas  # noqa: F401  before numpy
import numpy as np

import gfx


def grow(mask, by):
    for _ in range(by):
        wide = mask.copy()
        wide[1:] |= mask[:-1]
        wide[:-1] |= mask[1:]
        wide[:, 1:] |= mask[:, :-1]
        wide[:, :-1] |= mask[:, 1:]
        mask = wide
    return mask


def fill(canvas, mask):
    """Replace the masked pixels: spread inwards from the edge of the mask, then smooth."""
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return
    window = np.s_[max(0, ys.min() - 1):ys.max() + 2, max(0, xs.min() - 1):xs.max() + 2]
    canvas, mask = canvas[window], mask[window]
    known, todo = canvas.copy(), mask.copy()
    known[todo] = 0
    while todo.any() and not todo.all():
        weight = np.pad((~todo).astype(float), 1)
        value = np.pad(known, ((1, 1), (1, 1), (0, 0)))
        near = [(0, 1), (2, 1), (1, 0), (1, 2), (0, 0), (0, 2), (2, 0), (2, 2)]
        h, w = todo.shape
        total = sum(weight[a:a + h, b:b + w] for a, b in near)
        colour = sum(value[a:a + h, b:b + w] * weight[a:a + h, b:b + w, None] for a, b in near)
        ring = todo & (total > 0)
        known[ring] = colour[ring] / total[ring][:, None]
        todo &= ~ring
    for _ in range(40):
        p = np.pad(known, ((1, 1), (1, 1), (0, 0)), mode="edge")
        known[mask] = ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)[mask]
    canvas[mask] = known[mask]


def clear(canvas, box, how):
    x, y, w, h = box
    part = canvas[y:y + h, x:x + w]
    kind, _, rest = how.partition(":")
    if kind == "band":
        colour = gfx.rgb(rest) if rest else None
        if colour is None:
            middle = part[:, w // 4:3 * w // 4].reshape(-1, 3)
            middle = (middle[(middle.min(axis=1) < 150) & (middle.max(axis=1) > 40)] // 8).astype(int)  # not lettering
            shades, counts = np.unique(middle, axis=0, return_counts=True)
            colour = shades[counts.argmax()] * 8 + 4
        part[:] = colour
        return
    level, _, by = rest.partition(":")
    level = int(level)
    lettering = part.min(axis=2) > level if level >= 0 else part.max(axis=2) < -level
    mask = np.zeros(canvas.shape[:2], bool)
    mask[y:y + h, x:x + w] = lettering
    mask = grow(mask, int(by or 2))
    keep = np.zeros_like(mask)
    keep[y:y + h, x:x + w] = True
    fill(canvas, mask & keep)


def draw(name, image, rows):
    from PIL import Image
    canvas = np.asarray(image.convert("RGB"), float).copy()
    for row in rows:
        if row["clear"].startswith(("strokes", "band")):
            clear(canvas, tuple(map(int, row["box"].split(","))), row["clear"])
            row = dict(row, clear="none")
        gfx.step(canvas, row)
    return Image.fromarray(np.clip(np.round(canvas), 0, 255).astype(np.uint8), "RGB")
