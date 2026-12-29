"""Title screen graphics: the MARS card's credit text is cut to a few greys so it compresses into the original's room."""
import numpy as np

import strokes


def draw(name, image, rows):
    out = strokes.draw(name, image, rows)
    if name != "mars":
        return out
    from PIL import Image
    canvas = np.array(out, float)
    levels = np.array([82.0, 165.0, 255.0])
    text = canvas[88:138, 120:310]
    text[:] = levels[np.abs(text[..., :1] - levels).argmin(axis=2)][..., None]
    return Image.fromarray(canvas.astype(np.uint8), "RGB")
