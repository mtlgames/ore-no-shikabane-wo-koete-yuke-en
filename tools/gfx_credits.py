"""Credit roll strips: white condensed text on index 0, one shared baseline (gfx.py calls draw()).

The originals are index = brightness masks which the game tints. A strip keeps its width when the text can be squeezed
into it down to MIN_SQUEEZE, else it grows to the next multiple of 8: phase 7 has to size and place those from the image.
Roles are left aligned (`l` in the table), names centred.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import gfx

SIZE, BASELINE, MIN_SQUEEZE, LEVELS = 15, 14, 0.8, 5


def line(text, size):
    face = ImageFont.truetype(str(gfx.ROOT / "fonts" / gfx.FONTS["bold"]), size)
    mask = Image.new("L", (int(face.getlength(text)) + 4, size * 2))
    ImageDraw.Draw(mask).text((2, size), text, font=face, fill=255, anchor="ls")
    box = mask.getbbox()
    return mask.crop((box[0], 0, box[2], mask.height))  # baseline stays at y = size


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
    steps = np.round(np.asarray(out, float) / 255 * LEVELS) / LEVELS  # few grey levels: half the compressed size
    pixels = steps * (top if top < 32 else 255)
    result = Image.fromarray(np.round(pixels).astype(np.uint8), "P")
    result.putpalette(image.getpalette())
    return result
