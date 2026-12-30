"""The boot sting MARS.STR with the English design credit of the `title/mars` card.

The movie is that card: the logo (frames 6-13), the credit wiping in (14-22), held, then fading (47-49). Frames 14-49
are drawn again from the redrawn card and encoded as STR version 2 MDEC into the original's sectors (8 or 9 a frame). Every
AC coefficient is written as an escape code, which the format allows, so no Huffman table is needed; a flat card stays
far below the room.
"""
from struct import pack, unpack_from

import blas  # noqa: F401  before numpy
import numpy as np
from PIL import Image

import gfx

SECTOR, DATA = 2336, 2016  # dumpsxiso's sector: 8-byte subheader, then the user data (32-byte header + DATA)
WIDTH, HEIGHT = 320, 240
# frame -> the original's right edge of the revealed credit (frames 14-22; full from 23), and brightness (47-49)
WIPE = {14: 144, 15: 162, 16: 180, 17: 198, 18: 215, 19: 235, 20: 251, 21: 270, 22: 289}
FADE = {47: 219 / 255, 48: 146 / 255, 49: 73 / 255}
FIRST, LAST, LEFT, FULL = 14, 49, 125, 293  # LEFT: where the credit starts

QUANT = np.array([
    2, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38,
    22, 22, 26, 27, 29, 34, 37, 40, 22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58,
    26, 27, 29, 34, 38, 46, 56, 69, 27, 29, 35, 38, 46, 56, 69, 83], float).reshape(8, 8)
ZIGZAG = sorted(range(64), key=lambda i: (i // 8 + i % 8, i // 8 if (i // 8 + i % 8) % 2 else i % 8))
DCT = np.array([[np.cos((2 * x + 1) * u * np.pi / 16) * (np.sqrt(1 / 8) if u == 0 else 0.5) for x in range(8)]
                for u in range(8)])


def planes(image):
    """(Cr, Cb, Y) centred on zero; the chroma at half size."""
    r, g, b = np.moveaxis(np.asarray(image.convert("RGB"), float), 2, 0)
    y = 0.299 * r + 0.587 * g + 0.114 * b
    half = lambda p: (p[0::2, 0::2] + p[1::2, 0::2] + p[0::2, 1::2] + p[1::2, 1::2]) / 4
    return half((r - y) * 0.713), half((b - y) * 0.564), y - 128


def encode(image, qscale):
    """(bitstream as the stream's little-endian 16-bit words, MDEC code count)."""
    cr, cb, y = planes(image)
    bits, codes = [], 0
    for mx in range(WIDTH // 16):  # macroblocks run down the columns
        for my in range(HEIGHT // 16):
            blocks = [p[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8] for p in (cr, cb)]
            blocks += [y[my * 16 + dy:my * 16 + dy + 8, mx * 16 + dx:mx * 16 + dx + 8]
                       for dy in (0, 8) for dx in (0, 8)]
            for block in blocks:
                coef = DCT @ block @ DCT.T
                levels = np.rint(coef * 8 / (QUANT * qscale)).astype(int)
                levels[0, 0] = int(round(coef[0, 0] / QUANT[0, 0]))
                levels = levels.clip(-512, 511).flatten()[ZIGZAG]
                bits.append(format(int(levels[0]) & 0x3FF, "010b"))
                run = 0
                for level in levels[1:]:
                    if level:
                        bits.append("000001" + format(run, "06b") + format(int(level) & 0x3FF, "010b"))
                        run, codes = 0, codes + 1
                    else:
                        run += 1
                bits.append("10")
                codes += 2  # the DC and the end of block
    text = "".join(bits)
    text += "0" * (-len(text) % 32)
    words = [int(text[i:i + 16], 2) for i in range(0, len(text), 16)]
    return pack(f"<{len(words)}H", *words), codes


def frame_data(image, room):
    for qscale in range(1, 64):
        stream, codes = encode(image, qscale)
        halves = (codes + 1) // 2  # 32-bit words of MDEC input, sent in blocks of 32
        head = pack("<4H", (halves + 31) // 32 * 32, 0x3800, qscale, 2)
        data = head + stream
        if len(data) <= room:
            return data + bytes(-len(data) % 4), head
    raise ValueError("frame does not fit")


def frame(card, number):
    image = card.copy()
    if number in WIPE:
        dark = np.asarray(card.convert("L"))[:, LEFT - 5:] < 200
        right = LEFT - 5 + int(np.nonzero(dark.any(0))[0].max())
        edge = LEFT + (WIPE[number] - LEFT) * (right - LEFT) // (FULL - LEFT) + 1
        image.paste((255, 255, 255), (edge, 80, WIDTH, 146))  # the credit's rows, inside the black bars
    if number in FADE:
        image = image.point(lambda v: round(v * FADE[number]))
    return image


def place(path):
    row = next(r for r in gfx.manifest(["title"]) if r["name"] == "mars")
    card = Image.open(gfx.english(row)).convert("RGB")
    movie = bytearray(path.read_bytes())
    sectors = {}
    for at in range(0, len(movie), SECTOR):
        magic, kind, chunk, chunks, number = unpack_from("<4HI", movie, at + 8)
        if (magic, kind) == (0x160, 0x8001) and FIRST <= number <= LAST:
            sectors.setdefault(number, {})[chunk] = at + 8
    if len(sectors) != LAST - FIRST + 1:
        raise ValueError(f"MARS.STR: {len(sectors)} frames to redraw")
    done = {}
    for number, places in sorted(sectors.items()):
        room = DATA * len(places)
        if sorted(places) != list(range(len(places))):
            raise ValueError(f"frame {number}: sectors missing")
        key = (WIPE.get(number), FADE.get(number), room)
        if key not in done:
            done[key] = frame_data(frame(card, number), room)
        data, head = done[key]
        for chunk, at in places.items():
            movie[at + 12:at + 16] = pack("<I", len(data))
            movie[at + 20:at + 28] = head
            movie[at + 32:at + 32 + DATA] = data[chunk * DATA:(chunk + 1) * DATA].ljust(DATA, b"\0")
    path.write_bytes(movie)
    print(f"MARS.STR: {len(sectors)} frames redrawn")
