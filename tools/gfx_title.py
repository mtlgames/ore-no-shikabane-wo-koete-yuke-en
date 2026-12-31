"""Title screen graphics.

The menu's scroll labels are ink on paper: in their palette a light brown is the faintest ink and near-black the
strongest, so soft letter edges fade to the paper's colour, never to black (black round a brown letter reads as a
hollow outline on screen). `fill` in the table is the ink.
The MARS card's credit text is cut to a few greys so it compresses into the original's room.
"""
import numpy as np

import gfx
import strokes

PAPER = (198, 156, 140)
FAINTEST = 0.15  # less ink than this stays see-through


def scroll(image, rows):
    from PIL import Image
    canvas = np.zeros((image.height, image.width, 3))
    for row in rows:
        if not row["text"]:
            continue
        cover = np.zeros_like(canvas)
        gfx.step(cover, dict(row, clear="none", fill="#ffffff"))
        ink = np.minimum(1, cover[..., :1] / 255 * 1.25)
        shade = np.array(PAPER) * (1 - ink) + np.array(gfx.rgb(row["fill"])) * ink
        canvas = np.where(ink > FAINTEST, shade, canvas)
    return Image.fromarray(canvas.astype(np.uint8), "RGB")


def draw(name, image, rows):
    if name.startswith("scroll"):
        return scroll(image, rows)
    out = strokes.draw(name, image, rows)
    if name != "mars":
        return out
    from PIL import Image
    canvas = np.array(out, float)
    levels = np.array([82.0, 165.0, 255.0])
    text = canvas[88:138, 120:310]
    text[:] = levels[np.abs(text[..., :1] - levels).argmin(axis=2)][..., None]
    return Image.fromarray(canvas.astype(np.uint8), "RGB")
