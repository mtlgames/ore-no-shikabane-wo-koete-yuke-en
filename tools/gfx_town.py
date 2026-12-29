"""Town map shop signs: a 14 px sign is too small for words, so each kanji becomes a pictogram in its own colour.
In gfx/town.tsv `box` is the 11x11 cell of the pictogram and `text` its name."""
import numpy as np
from PIL import Image

import gfx
from strokes import fill, grow

ART = {  # '#' the kanji's colour, '+' halfway to the sign
    "swords": ("##.......##",
               "###.....###",
               ".###...###.",
               "..###.###..",
               "...#####...",
               "....###....",
               "...#####...",
               "#+###.###+#",
               ".###...###.",
               ".###...###.",
               "##+#...#+##"),
    "shield": ("...........",
               ".#########.",
               ".####+####.",
               ".####+####.",
               ".#+++++++#.",
               ".####+####.",
               ".####+####.",
               "..###+###..",
               "...##+##...",
               "....###....",
               ".....#....."),
    "bag": ("..##...##..",
            "...##.##...",
            "....###....",
            "...+++++...",
            "....###....",
            "..#######..",
            ".#########.",
            "####+++####",
            "###########",
            ".#########.",
            "..#######.."),
}


def draw(name, image, rows):
    canvas = np.asarray(image.convert("RGB"), float).copy()
    for row in rows:
        x, y, w, h = map(int, row["box"].split(","))
        cell = canvas[y:y + h, x:x + w]
        ink = cell.max(axis=2) > 70
        colour = np.median(cell[cell.sum(axis=2) >= np.percentile(cell.sum(axis=2)[ink], 50)], axis=0)
        mask = np.zeros(canvas.shape[:2], bool)
        mask[y:y + h, x:x + w] = ink
        mask = grow(mask, 1)
        fill(canvas, mask)
        colour = np.clip(colour * 1.15, 0, 255)
        plate = canvas[y:y + h, x:x + w] * 0.6  # a darker sign makes the shape stand out
        art = np.array([[{".": 0.0, "+": 0.5, "#": 1.0}[c] for c in line] for line in ART[row["text"]]])[..., None]
        canvas[y:y + h, x:x + w] = plate * (1 - art) + colour * art
    return Image.fromarray(np.clip(np.round(canvas), 0, 255).astype(np.uint8), "RGB")
