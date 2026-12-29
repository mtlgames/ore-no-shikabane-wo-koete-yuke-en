"""Credit roll strips: white condensed text on index 0, one shared baseline (gfx.py calls draw()).

The originals are index = brightness masks which the game tints and draws at twice their width, so the text is drawn
at half its width. A strip keeps its width when the text fits it (MIN_SQUEEZE: all names at one width), else it grows to
the next multiple of 8 (the roll places it from the image; tools/creditroll.py). Roles are left aligned (`l` in the
table), names centred.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import gfx

SIZE, BASELINE, MIN_SQUEEZE, LEVELS, STRETCH = 17, 14, 1, 5, 2
GAMMA = 0.6  # brightens the thin strokes that halving the width leaves grey


def line(text, size):
    face = ImageFont.truetype(str(gfx.ROOT / "fonts" / gfx.FONTS["bold"]), size)
    mask = Image.new("L", (int(face.getlength(text)) + 4, size * 2))
    ImageDraw.Draw(mask).text((2, size), text, font=face, fill=255, anchor="ls")
    box = mask.getbbox()
    mask = mask.crop((box[0], 0, box[2], mask.height))  # baseline stays at y = size
    return mask.resize(((mask.width + 1) // STRETCH, mask.height), Image.BOX)


def draw(name, image, rows):
    row = rows[0]
    parts = row["text"].split("\\n")
    top = int(np.asarray(image).max())
    pitch = image.height // len(parts)
    size = int(row["size"] or SIZE)
    masks = [line(p, size) for p in parts]
    need = max(m.width for m in masks)
    width = image.width
    if need * MIN_SQUEEZE > width - 2:
        width = -(-round(need * MIN_SQUEEZE + 2) // 8) * 8
    squeeze = min(1, (width - 2) / need)
    out = Image.new("L", (width, image.height))
    base = BASELINE + (pitch - 18) // 2 if len(parts) > 1 or image.height > 20 else min(BASELINE, image.height - 4)
    for i, m in enumerate(masks):
        m = m.resize((max(1, round(m.width * squeeze)), m.height), Image.LANCZOS) if squeeze < 1 else m
        x = 1 if row["align"] == "l" else (width - m.width) // 2
        y = i * pitch + base - size
        out.paste(m, (x, y), m)
    steps = np.round((np.asarray(out, float) / 255) ** GAMMA * LEVELS) / LEVELS  # few grey levels: half the compressed size
    pixels = steps * (top if top < 32 else 255)
    result = Image.fromarray(np.round(pixels).astype(np.uint8), "P")
    result.putpalette(image.getpalette())
    return result
