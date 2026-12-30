"""Lettering in pictures that have no palette of their own (4bpp greys): battle status words, the dungeon warnings,
the spell effects' frames and kanji, the nine-character charm, a rock carving and a signpost.

gfx/effects.tsv holds the ordinary steps. Three pictures need more than a box of one colour, done here first:
  words   the stat spells' kanji, the same 29 in three sizes: the cells and their words are listed below
  stones  the charm's stones: each kanji gives way to the stone's own grain, then the table writes the reading
  rock    the carving: the kanji are covered with a strip of clean rock from beside them
"""
import numpy as np
from PIL import Image

import gfx

# the words, by the kanji they stand for
WORDS = dict(zip("俊迅強奮防気呪空無土弱固力闘勇火降下昇上崩虚動風隙疾軽水鋼",
                 ("Keen Swift Might Zeal Ward Ki Hex Void Null Earth Weak Hard Power Fight Brave Fire Fall Down Rise Up "
                  "Ruin Sap Move Air Gap Rush Light Water Steel").split(), strict=True))
# (top, cell width, cell height, the kanji of the row from x 0)
ROWS = [
    (48, 16, 16, "俊迅強奮防気呪空無土"), (64, 16, 16, "弱固力闘勇火降下昇上"), (80, 16, 16, "崩虚動風隙疾軽水鋼"),
    (96, 24, 24, "勇闘力固崩昇下降火上"), (120, 24, 24, "動隙疾鋼俊迅弱水軽風"), (144, 24, 24, "奮強気防空呪土無虚"),
    (168, 16, 16, "強迅弱俊奮防気呪空土虚風水軽"), (184, 16, 16, "力固崩闘勇火疾降下上動隙鋼"),
]
BIG = {2: "ATK", 48: "DEF", 90: "SPD", 138: "EVA"}  # 攻守速避 by the x of what the game cuts out for each, 44 px or less


def cell(x, y, w, h, text, size="", stroke=""):
    return {"name": "words", "box": f"{x},{y},{w},{h}", "clear": "#000000", "text": text, "font": "bold",
            "size": size, "fill": "#ffffff", "stroke": stroke, "align": "cm", "xscale": "", "rotate": ""}


def fitted(canvas, x, y, w, h, text):
    """The word as large as the cell takes, squeezed sideways when it must be."""
    for xscale in (1.0, 0.85, 0.72, 0.62, 0.56):
        for size in range({16: 12, 24: 16}.get(h, 24), 8, -1):  # short words no larger than the rest
            row = cell(x, y, w, h, text, str(size))
            row["xscale"] = str(xscale)
            try:
                gfx.step(canvas, row)
                return
            except ValueError:
                pass
    raise ValueError(f"words: {text!r} does not fit {w}x{h}")


def grain(canvas, x, y, size):
    """Replace the white kanji and its dark edge in a stone's middle with the stone's own greys."""
    rng = np.random.default_rng(x * 1000 + y)
    block = canvas[y:y + size, x:x + size]
    grey = block[..., 0]
    yy, xx = np.mgrid[:size, :size]
    middle = (xx - size / 2 + 0.5) ** 2 + (yy - size / 2 + 0.5) ** 2 <= (size * 0.36) ** 2
    pool = grey[(grey >= 50) & (grey <= 160)]
    block[middle] = rng.choice(pool, int(middle.sum()))[:, None]


def draw(name, image, rows):
    canvas = np.asarray(image.convert("RGB"), float).copy()
    if name == "words":
        canvas[4:44, :192] = 0
        for x, text in BIG.items():
            fitted(canvas, x, 4, 42 if x == 48 else 44, 40, text)
        for top, w, h, kanji in ROWS:
            for i, k in enumerate(kanji):
                canvas[top:top + h, w * i:w * i + w] = 0
                fitted(canvas, w * i, top, w - w // 16, h, WORDS[k])  # the game cuts a cell's last column off
        return Image.fromarray(canvas.astype(np.uint8), "RGB")
    if name == "stones":
        for x, y in [(144, 32 * i) for i in range(7)] + [(0, 224), (32, 224)]:
            grain(canvas, x, y, 32)
    if name == "rock":
        canvas[6:170, 172:212] = canvas[6:170, 214:254]
    for row in rows:
        gfx.step(canvas, row)
    return Image.fromarray(np.clip(np.round(canvas), 0, 255).astype(np.uint8), "RGB")
