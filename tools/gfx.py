"""Redrawn graphics text: originals -> English PNGs -> the game's own image format.

    python -X utf8 tools/gfx.py extract            originals of gfx/manifest.tsv to work/gfx/jp/<group>/<name>.png
    python -X utf8 tools/gfx.py draw GROUP [NAME]  gfx/<group>.tsv -> gfx/out/<group>/<name>.png
    python -X utf8 tools/gfx.py compare GROUP OUT.png [NAME ..]   original beside English, zoomed (needs both)
    python -X utf8 tools/gfx.py check [GROUP ..]   every manifest row drawn, right size, palette-exact, compresses
    python -X utf8 tools/gfx.py copies             refill the manifest's `copies` column from the unpacked disc

gfx/manifest.tsv: group, name, file, offset, width, height, bpp, palette, copies. width in pixels at bpp; palette is
`next` (it follows the image), FILE:OFFSET, or `gray`; copies lists the same image stored elsewhere (FILE:OFFSET;..).
A name may carry a `keep` note in gfx/keep.tsv (name TAB reason) when the original stays.

gfx/<group>.tsv, one drawing step per row, applied top to bottom (empty cell = default):
  name    the image
  box     x,y,w,h: where the text goes (and what is cleared)
  clear   how the Japanese goes first: `#rrggbb` fill, `inpaint` (from the surroundings), `none`; default #000000
  text    English; \\n breaks lines; empty = only clear
  font    brush, bold (condensed sans), ark12, ark10 (pixel fonts, never smoothed), hand (HAND's letters); default bold
  size    pixels; empty = the largest that fits the box
  fill, stroke   #rrggbb; stroke empty = none, else 1 px (`2:#rrggbb` for 2 px)
  align   l c r + t m b, e.g. `lt`; default `cm`
  xscale  horizontal squeeze, e.g. 0.85
  rotate  90 = reads downwards
A step can also be a function in tools/gfx_<group>.py: draw(name, image, rows) -> RGB(A) image, replacing the table.
Only pixels a step touches change; they take the nearest colour of the image's own palette.
"""
import importlib
import struct
import sys
from pathlib import Path

import blas  # noqa: F401  before numpy
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import lzx

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / "gfx"
JP = ROOT / "work/gfx/jp"
COLUMNS = ["group", "name", "file", "offset", "width", "height", "bpp", "palette", "copies"]
STEP = ["name", "box", "clear", "text", "font", "size", "fill", "stroke", "align", "xscale", "rotate"]
FONTS = {"brush": "KaushanScript-Regular.ttf", "bold": "ArchivoNarrow-Bold.ttf"}
CHUNK = 0xFF00


def read_table(path, columns):
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf8").splitlines()):
        if not n or not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if len(cells) > len(columns):
            raise ValueError(f"{path.name}:{n + 1}: {len(cells)} columns, at most {len(columns)}")
        rows.append(dict(zip(columns, cells + [""] * (len(columns) - len(cells)))))
    return rows


def manifest(groups=()):
    rows = read_table(GFX / "manifest.tsv", COLUMNS)
    for r in rows:
        r.update(offset=int(r["offset"], 16), width=int(r["width"]), height=int(r["height"]), bpp=int(r["bpp"]))
    unknown = set(groups) - {r["group"] for r in rows}
    if unknown:
        raise SystemExit(f"no such group: {sorted(unknown)}")
    return [r for r in rows if not groups or r["group"] in groups]


def keep():
    path = GFX / "keep.tsv"
    return dict(line.split("\t", 1) for line in path.read_text(encoding="utf8").splitlines()[1:]) if path.exists() else {}


def source(name):
    return ROOT / "work/disc" / name if name.startswith("SCPS") else ROOT / "work/dat" / name


def decode(data, offset):
    """(words per line, height, raw bytes, end offset of the compressed data)"""
    words, height, flag = struct.unpack_from("<HHI", data, offset)
    want, raw, end = words * 2 * height, b"", offset + 8
    while len(raw) < want:
        part, end = lzx.decompress(data, end, want - len(raw))
        if not part:
            break
        raw += part
    if len(raw) != want or flag not in (0, 1):
        raise ValueError(f"no image at {offset:#x}")
    return words, height, raw, end


def encode(words, height, raw, flag):
    """flag: the original's (0 or 1). With the wrong one the game shows the image with false colours, or stretched."""
    out = struct.pack("<HHI", words, height, flag)
    return out + b"".join(lzx.compress(raw[i:i + CHUNK]) for i in range(0, len(raw), CHUNK))


def colour_words(row, data, end):
    """The console's own 16-bit colours of the image's palette."""
    at = end + (-end % 4)
    if row["palette"] != "next":
        name, pos = row["palette"].split(":")
        data, at = source(name).read_bytes(), int(pos, 16)
    count, zero = struct.unpack_from("<HH", data, at)
    if zero or not 0 < count <= 256:
        raise ValueError(f"{row['name']}: no palette at {at:#x}")
    return struct.unpack_from(f"<{count}H", data, at + 4)


def colours(row, data, end):
    """[(r, g, b)] of the image's palette, or a gray ramp."""
    if row["palette"] == "gray":
        n = 1 << row["bpp"]
        return [(i * 255 // (n - 1),) * 3 for i in range(n)]
    return [((v & 31) << 3 | (v & 31) >> 2, (v >> 5 & 31) << 3 | (v >> 5 & 31) >> 2, (v >> 10 & 31) << 3 | (v >> 10 & 31) >> 2)
            for v in colour_words(row, data, end)]


def original(row):
    data = source(row["file"]).read_bytes()
    words, height, raw, end = decode(data, row["offset"])
    pixels = np.frombuffer(raw, np.uint8).reshape(height, -1)
    if row["bpp"] == 4:
        pixels = np.stack([pixels & 15, pixels >> 4], axis=2).reshape(height, -1)
    if pixels.shape != (row["height"], row["width"]):
        raise ValueError(f"{row['name']}: image is {pixels.shape[1]}x{pixels.shape[0]}, manifest says otherwise")
    image = Image.fromarray(pixels.copy(), "P")
    pal = colours(row, data, end)[:1 << row["bpp"]]
    image.putpalette([v for c in pal for v in c])
    image.info["colours"] = len(pal)
    image.info["clear"] = [] if row["palette"] == "gray" else [
        i for i, v in enumerate(colour_words(row, data, end)[:len(pal)]) if v == 0]
    return image


def see_through(image, pixels):
    """How many pixels are see-through on screen in a picture whose original is solid everywhere. The console leaves out
    a pixel whose colour word is 0000, so a black taken from there shows what stood on the screen before."""
    clear = image.info["clear"]
    return 0 if np.isin(np.asarray(image), clear).any() else int(np.isin(pixels, clear).sum())


def pack(row, image):
    """An indexed English image -> the compressed bytes that replace the original."""
    pixels = np.asarray(image, np.uint8)
    if row["bpp"] == 4:
        pixels = pixels[:, ::2] | pixels[:, 1::2] << 4
    flag = struct.unpack_from("<I", source(row["file"]).read_bytes(), row["offset"] + 4)[0]
    return encode(pixels.shape[1] // 2, pixels.shape[0], pixels.tobytes(), flag)


def english(row):
    return GFX / "out" / row["group"] / f"{row['name']}.png"


def extract():
    for row in manifest():
        path = JP / row["group"] / f"{row['name']}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        original(row).save(path)
    print(f"{len(manifest())} originals in {JP}")


def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))


def ark(text, narrow):
    import vwf
    table = vwf.font(narrow)
    mask = Image.new("L", (max(1, vwf.width(text, narrow)), 16))
    x = 0
    for c in text:
        advance, cells = table[c]
        for r, bits in enumerate(cells):
            for k in range(8):
                if bits >> (7 - k) & 1:
                    mask.putpixel((x + k, r), 255)
        x += advance
    return mask.crop((0, 0, mask.width, 16))


# Letters drawn by hand for a word that a smoothed font smears in its box: "Aptitude" in 32 px (rows top to bottom).
HAND = {
    "A": "..#.. ..#.. .#.#. .#.#. .#.#. .###. #...# #...# #...# ..... .....",
    "p": "... ... ... ##. #.# #.# #.# #.# ##. #.. #..",
    "t": "... .#. .#. ### .#. .#. .#. .#. .## ... ...",
    "i": ". # . # # # # # # . .",
    "u": "... ... ... #.# #.# #.# #.# #.# .## ... ...",
    "d": "..# ..# ..# .## #.# #.# #.# #.# .## ... ...",
    "e": "... ... ... .#. #.# ### #.. #.# .#. ... ...",
}


def hand(text):
    glyphs = [HAND[c].split() for c in text]
    mask = Image.new("L", (sum(len(g[0]) + 1 for g in glyphs) - 1, len(glyphs[0])))
    x = 0
    for rows in glyphs:
        for r, row in enumerate(rows):
            for k, dot in enumerate(row):
                mask.putpixel((x + k, r), 255 * (dot == "#"))
        x += len(rows[0]) + 1
    return mask


def text_mask(text, font, size, xscale, stroke, gap=0):
    """(fill mask, stroke mask), both L and the same size, trimmed to the ink with room for the stroke."""
    parts = []
    for line in text.split("\\n"):
        if font == "hand":
            parts.append(hand(line))
            continue
        if font in ("ark12", "ark10"):
            parts.append(ark(line, font == "ark10"))
            continue
        face = ImageFont.truetype(str(ROOT / "fonts" / FONTS[font]), size)
        ascent, descent = face.getmetrics()
        m = Image.new("L", (int(face.getlength(line)) + 4 + size, ascent + descent), 0)  # the last glyph may overhang
        ImageDraw.Draw(m).text((2, 0), line, font=face, fill=255)
        box = m.getbbox() or (0, 0, 1, 1)
        m = m.crop((box[0], 0, box[2], m.height))
        if xscale != 1:
            m = m.resize((max(1, round(m.width * xscale)), m.height), Image.LANCZOS)
        parts.append(m)
    return parts


def compose_lines(parts, align, stroke, gap):
    width = max(p.width for p in parts)
    tops = [p.getbbox() or (0, 0, 1, 1) for p in parts]
    step = max(p.height for p in parts) + gap
    height = step * (len(parts) - 1) + tops[-1][3] - tops[0][1]
    mask = Image.new("L", (width + 2 * stroke, height + 2 * stroke))
    for i, p in enumerate(parts):
        x = {"l": 0, "c": (width - p.width) // 2, "r": width - p.width}[align]
        mask.paste(p.crop((0, 0, p.width, tops[-1][3])) if i == len(parts) - 1 else p,
                   (x + stroke, i * step - tops[0][1] + stroke), p.crop((0, 0, p.width, tops[-1][3])) if i == len(parts) - 1 else p)
    return mask


def inpaint(px, box):
    """Fill the box from its border, row and column blends weighted by distance."""
    x, y, w, h = box
    H, W = px.shape[:2]
    left = px[y:y + h, x - 1] if x > 0 else px[y:y + h, min(W - 1, x + w)]
    right = px[y:y + h, x + w] if x + w < W else left
    top = px[y - 1, x:x + w] if y > 0 else px[min(H - 1, y + h), x:x + w]
    bottom = px[y + h, x:x + w] if y + h < H else top
    u = (np.arange(w) + 1)[None, :, None] / (w + 1)
    v = (np.arange(h) + 1)[:, None, None] / (h + 1)
    across = left[:, None] * (1 - u) + right[:, None] * u
    down = top[None] * (1 - v) + bottom[None] * v
    near_x, near_y = np.minimum(u, 1 - u), np.minimum(v, 1 - v)
    k = near_y / (near_x + near_y)
    px[y:y + h, x:x + w] = across * k + down * (1 - k)


def step(canvas, row):
    """Apply one table row to an RGB float array. Returns nothing; raises when the text can't fit."""
    x, y, w, h = map(int, row["box"].split(","))
    clear = row["clear"] or "#000000"
    if clear == "inpaint":
        inpaint(canvas, (x, y, w, h))
    elif clear != "none":
        canvas[y:y + h, x:x + w] = rgb(clear)
    if not row["text"]:
        return
    font, align = row["font"] or "bold", row["align"] or "cm"
    xscale = float(row["xscale"] or 1)
    stroke, ink = 0, None
    if row["stroke"]:
        weight, _, colour = row["stroke"].rpartition(":")
        stroke, ink = int(weight or 1), rgb(colour)
    turn = row["rotate"] == "90"
    room = (h, w) if turn else (w, h)
    sizes = [16] if font.startswith("ark") else [int(row["size"])] if row["size"] else range(64, 5, -1)
    for size in sizes:
        mask = compose_lines(text_mask(row["text"], font, size, xscale, stroke), align[0], stroke, 0)
        if mask.width <= room[0] and mask.height <= room[1]:
            break
    else:
        raise ValueError(f"{row['name']}: {row['text']!r} is {mask.width}x{mask.height}, box {room[0]}x{room[1]}")
    if turn:
        mask = mask.transpose(Image.ROTATE_270)
        align = {"l": "c", "c": "c", "r": "c"}[align[0]] + {"l": "t", "c": "m", "r": "b"}[align[0]]
    px = x + {"l": 0, "c": (w - mask.width) // 2, "r": w - mask.width}[align[0]]
    py = y + {"t": 0, "m": (h - mask.height) // 2, "b": h - mask.height}[align[1]]
    cover = np.zeros(canvas.shape[:2])
    cover[py:py + mask.height, px:px + mask.width] = np.asarray(mask) / 255
    if stroke:
        ring = cover.copy()
        for dx in range(-stroke, stroke + 1):
            for dy in range(-stroke, stroke + 1):
                if dx * dx + dy * dy <= stroke * stroke + 1:
                    ring = np.maximum(ring, np.roll(np.roll(cover, dy, 0), dx, 1))
        canvas[:] = canvas * (1 - ring[..., None]) + np.array(ink) * ring[..., None]
    fill = np.array(rgb(row["fill"] or "#ffffff"))
    canvas[:] = canvas * (1 - cover[..., None]) + fill * cover[..., None]


def quantize(image, canvas):
    """Changed pixels take the nearest colour of the image's own palette; the rest keep their index."""
    pal = np.array(image.getpalette()[:3 * image.info["colours"]], float).reshape(-1, 3)
    before = np.asarray(image)
    old = pal[np.minimum(before, len(pal) - 1)]
    new = np.clip(np.asarray(canvas, float), 0, 255)
    result = before.copy()
    changed = np.abs(old - new).max(axis=2) > 0.5
    if changed.any():
        dist = ((new[changed][:, None] - pal[None]) ** 2 * (3, 4, 2)).sum(axis=2)
        if not np.isin(before, image.info["clear"]).any():
            dist[:, image.info["clear"]] = np.inf
        result[changed] = dist.argmin(axis=1)
    out = Image.fromarray(result, "P")
    out.putpalette(image.getpalette())
    return out


def draw(group, names=()):
    rows = manifest([group])
    table = GFX / f"{group}.tsv"
    steps = read_table(table, STEP) if table.exists() else []
    unknown = {s["name"] for s in steps} - {r["name"] for r in rows}
    if unknown:
        raise SystemExit(f"{table.name}: not in the manifest: {sorted(unknown)}")
    module = importlib.import_module(f"gfx_{group}") if (ROOT / f"tools/gfx_{group}.py").exists() else None
    done, bad = 0, 0
    for row in rows:
        mine = [s for s in steps if s["name"] == row["name"]]
        if names and row["name"] not in names or not mine:
            continue
        image = original(row)
        try:
            if module:
                result = module.draw(row["name"], image, mine)
                out = result if result.mode == "P" else quantize(image, result.convert("RGB"))
            else:
                canvas = np.asarray(image.convert("RGB"), float).copy()
                for s in mine:
                    step(canvas, s)
                out = quantize(image, canvas)
        except ValueError as error:
            print(error)
            bad += 1
            continue
        path = english(row)
        path.parent.mkdir(parents=True, exist_ok=True)
        out.save(path)
        done += 1
    print(f"{group}: {done} drawn, {bad} failed, {len(rows)} in the manifest")
    return 1 if bad else 0


def compare(group, out, names=()):
    pairs = [(Image.open(JP / group / f"{r['name']}.png").convert("RGB"), Image.open(english(r)).convert("RGB"), r["name"])
             for r in manifest([group]) if english(r).exists() and (not names or r["name"] in names)]
    zoom = 1 if len(pairs) > 12 else 2
    cells = [(a.resize((a.width * zoom, a.height * zoom), 0), b.resize((b.width * zoom, b.height * zoom), 0), n) for a, b, n in pairs]
    x = y = row_h = 0
    spots = []
    for a, b, n in cells:
        w = a.width + b.width + 12
        if x and x + w > 1400:
            x, y, row_h = 0, y + row_h, 0
        spots.append((x, y))
        x, row_h = x + w, max(row_h, max(a.height, b.height) + 16)
    sheet = Image.new("RGB", (1400, y + row_h), (64, 0, 64))
    pen = ImageDraw.Draw(sheet)
    for (a, b, n), (x, y) in zip(cells, spots):
        pen.text((x + 1, y), n, fill=(255, 255, 0))
        sheet.paste(a, (x, y + 12))
        sheet.paste(b, (x + a.width + 4, y + 12))
    sheet.save(out)
    print(f"{len(pairs)} pairs in {out}")


def spelling(groups=()):
    """Spellings from the glossary's Avoid column in the pictures' text. The Japanese isn't at hand, so any use counts."""
    import re

    import batches
    avoid = sorted({a for _, _, forms in batches.glossary() for a in forms})
    out = []
    for group in sorted({r["group"] for r in manifest(groups)}):
        table = GFX / f"{group}.tsv"
        for r in read_table(table, STEP) if table.exists() else []:
            text = r["text"].replace("\\n", " ")
            out += [f"{group}/{r['name']}: glossary Avoid: {a}" for a in avoid if re.search(rf"\b{re.escape(a)}\b", text)]
    return out


def check(groups=()):
    bad, sizes, pool, waived = spelling(groups), [0, 0], [0, 0], keep()
    for row in manifest(groups):
        label = f"{row['group']}/{row['name']}"
        if row["name"] in waived:
            continue
        path = english(row)
        if not path.exists():
            bad.append(f"{label}: not drawn")
            continue
        image, before = Image.open(path), original(row)
        if image.mode != "P" or image.height != before.height or (image.width != before.width and row["group"] != "credits"):
            bad.append(f"{label}: {image.mode} {image.size}, want P {before.size}")
            continue
        n = before.info["colours"]
        if image.getpalette()[:3 * n] != before.getpalette()[:3 * n] or np.asarray(image).max() >= max(n, 1 << row["bpp"]):
            bad.append(f"{label}: palette differs from the original")
        if see_through(before, np.asarray(image)):
            bad.append(f"{label}: {see_through(before, np.asarray(image))} see-through pixels, the original has none")
        if image.size == before.size and np.array_equal(np.asarray(image), np.asarray(before)):
            bad.append(f"{label}: same pixels as the Japanese")
            continue
        packed = pack(row, image)
        words, height, raw, _ = decode(packed, 0)
        data = source(row["file"]).read_bytes()
        if packed[2:8] != data[row["offset"] + 2:row["offset"] + 8]:
            bad.append(f"{label}: header (height, flag) differs from the original")
        room = decode(data, row["offset"])[3] - row["offset"]
        sizes[0] += len(packed)
        sizes[1] += room
        if row["group"] == "credits":  # one run of images behind an offset table: only the total has to fit
            pool[0] += len(packed)
            pool[1] += room
        elif len(packed) > room:
            bad.append(f"{label}: {len(packed)} bytes compressed, the original has {room}")
    if pool[0] > pool[1]:
        bad.append(f"credits: {pool[0]} bytes compressed, the originals have {pool[1]}")
    print(f"{len(manifest(groups))} images, {len(bad)} problems, {sizes[0]} of {sizes[1]} bytes")
    print("\n".join(bad[:120]))
    return 1 if bad else 0


def copies():
    import imgscan
    rows, seen = manifest(), {}
    for path in sorted((ROOT / "work/dat").glob("*/*")):
        name = path.relative_to(ROOT / "work/dat").as_posix()
        for pos, width, height, pixels, _ in imgscan.scan(path.read_bytes()):
            seen.setdefault((width, height, pixels), []).append((name, pos))
    lines = ["\t".join(COLUMNS)]
    for r in rows:
        words, height, raw, _ = decode(source(r["file"]).read_bytes(), r["offset"])
        others = [f"{n}:{p:#x}" for n, p in seen.get((words * 2, height, raw), []) if (n, p) != (r["file"], r["offset"])]
        lines.append("\t".join([r["group"], r["name"], r["file"], f"{r['offset']:#x}", str(r["width"]), str(r["height"]),
                                str(r["bpp"]), r["palette"], ";".join(others) or "-"]))
    (GFX / "manifest.tsv").write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")
    print(f"{len(rows)} images, {sum(len(x.split(chr(9))[-1].split(';')) for x in lines[1:] if not x.endswith('-'))} copies")


def main(argv):
    sys.path.insert(0, str(ROOT / "tools"))
    if argv[:1] == ["extract"]:
        extract()
    elif argv[:1] == ["draw"] and len(argv) > 1:
        return draw(argv[1], argv[2:])
    elif argv[:1] == ["compare"] and len(argv) > 2:
        compare(argv[1], argv[2], argv[3:])
    elif argv[:1] == ["check"]:
        return check(argv[1:])
    elif argv[:1] == ["copies"]:
        copies()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
