"""Banners: the five referee calls share one cloth, so each column's cloth is rebuilt from the other four; the rest is strokes.py."""
import numpy as np

import gfx
import strokes


def cloth(canvas):
    """One 48 px column of cloth with no lettering, taken from whichever of the five columns shows each pixel."""
    cols = np.stack([canvas[:, x:x + 48] for x in range(0, 240, 48)])
    h, w = cols.shape[1:3]
    r, g, b = cols[..., 0], cols[..., 1], cols[..., 2]
    coloured = ((r - g > 20) & (r - b > 10)) | ((b - r > 12) & (b > 90))  # the red cloth and the lavender one
    ink = (~coloured) & (cols.max(axis=3) > 0)
    pure = np.stack([coloured[i] & ~strokes.grow(ink[i], 1) for i in range(5)])
    out = np.zeros((h, w, 3))
    have = np.zeros((h, w), bool)
    for y in range(h):
        for x in range(w):
            found = [tuple(cols[i, y, x]) for i in range(5) if pure[i, y, x]]
            if not found:
                found = [tuple(cols[i, y, x]) for i in range(5) if coloured[i, y, x]]
            if found:
                out[y, x] = max(found, key=found.count)
                have[y, x] = True
    have[:, :3] = have[:, 24:] = False  # the cloth's own width; anything outside is a fringe of the old lettering
    have[:13] = False
    out[~have] = 0
    # holes inside the cloth that all five columns cover: between its top and bottom in each pixel column, fill from around
    inside = np.maximum.accumulate(have, 0) & np.maximum.accumulate(have[::-1], 0)[::-1]
    strokes.fill(out, inside & ~have)
    return out


def draw(name, image, rows):
    if name != "calls":
        return strokes.draw(name, image, rows)
    from PIL import Image
    canvas = np.asarray(image.convert("RGB"), float).copy()
    column = cloth(canvas)
    for x in range(0, 240, 48):
        canvas[:, x:x + 48] = column
    for row in rows:
        gfx.step(canvas, row)
    return Image.fromarray(np.clip(np.round(canvas), 0, 255).astype(np.uint8), "RGB")
