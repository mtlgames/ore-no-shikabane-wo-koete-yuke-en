"""Record screen title plates: the strokes clear of strokes.py, plus the paper's grain put back over the filled parts."""
import numpy as np
from PIL import Image

import gfx
import strokes


def draw(name, image, rows):
    canvas = np.asarray(image.convert("RGB"), float).copy()
    rng = np.random.default_rng(5)
    for row in rows:
        if row["clear"].startswith("strokes"):
            before = canvas.copy()
            x, y, w, h = box = tuple(map(int, row["box"].split(",")))
            strokes.clear(canvas, box, row["clear"])
            filled = np.abs(canvas - before).sum(axis=2) > 0
            blurred = before.copy()
            blurred[1:-1, 1:-1] = sum(before[1 + a:before.shape[0] - 1 + a, 1 + b:before.shape[1] - 1 + b]
                                      for a in (-1, 0, 1) for b in (-1, 0, 1)) / 9
            paper = np.zeros_like(filled)
            paper[y:y + h, x:x + w] = True
            grain = (before - blurred)[paper & ~strokes.grow(filled, 1)]
            canvas[filled] += grain[rng.integers(0, len(grain), int(filled.sum()))]
            row = dict(row, clear="none")
        gfx.step(canvas, row)
    return Image.fromarray(np.clip(np.round(canvas), 0, 255).astype(np.uint8), "RGB")
