"""Which redrawn pictures did the walks show? Looks for each picture's own pixels in the frames of tools/tour.py.

    python -X utf8 tools/gfxseen.py [FRAMES ..]     folders of frames (default work/qa/walks*); writes work/qa/gfxseen.tsv

The game picks the palette, so colours are not compared: two neighbouring pixels are alike or they are not, and rows of
24 pixels are looked up by that pattern. A picture is found where FOUND rows of it, from the places where the English
differs from the Japanese, stand in a frame as they stand in the picture. A scaled, rotated or translucent picture is
not found this way: docs/gfx-seen.tsv says where such a one was seen by eye, or why it can't be (group/name, how, note).

    python -X utf8 tools/gfxseen.py check           every picture found or listed there; exit 1 if not
"""
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import blas  # noqa: F401  before numpy
import numpy as np
from PIL import Image

import gfx

ROOT = Path(__file__).resolve().parents[1]
OUT, BY_EYE = ROOT / "work/qa/gfxseen.tsv", ROOT / "docs/gfx-seen.tsv"
SIZE, SPAN, EDGES, FOUND = (320, 240), 24, 6, 14


def codes(pixels):
    """For every SPAN pixels in a row: a number with one bit a neighbour pair, set where the two differ."""
    differs = (pixels[:, 1:] != pixels[:, :-1]).astype(np.int64)
    out = np.zeros((pixels.shape[0], pixels.shape[1] - SPAN + 1), np.int64)
    for i in range(SPAN - 1):
        out = out << 1 | differs[:, i:i + out.shape[1]]
    return out


def edges(values):
    return sum((values >> i & 1) for i in range(SPAN - 1))


def pictures():
    waived = gfx.keep()
    return [r for r in gfx.manifest() if r["group"] != "credits" and r["name"] not in waived]


INDEX = None


def index():
    """{code: [(picture, y, x)]}, and the codes sorted."""
    places = defaultdict(list)
    for i, row in enumerate(pictures()):
        en, jp = np.asarray(Image.open(gfx.english(row))), np.asarray(gfx.original(row))
        if en.shape[1] < SPAN:
            continue
        changed = np.cumsum(np.pad(en != jp, ((0, 0), (1, 0))), axis=1)
        changed = changed[:, SPAN:] - changed[:, :-SPAN]
        found = codes(en)
        for y, x in zip(*np.nonzero((edges(found) >= EDGES) & (changed > 0))):
            if x % 4 == 0:
                places[int(found[y, x])].append((i, int(y), int(x)))
    places = {code: where for code, where in places.items() if len(where) < 40}  # not a dither pattern
    return places, np.array(sorted(places))


def look(path):
    """{picture: rows of it that stand together} in one frame."""
    global INDEX
    INDEX = INDEX or index()
    places, known = INDEX
    shot = Image.open(path).convert("RGB")
    shot = shot if shot.size == SIZE else shot.resize(SIZE, Image.NEAREST)
    found = codes(np.asarray(shot).astype(np.int64) @ np.array([65536, 256, 1]))
    hits = Counter()
    for y, x in zip(*np.nonzero(np.isin(found, known))):
        for i, py, px in places[int(found[y, x])]:
            hits[i, int(y) - py, int(x) - px] += 1
    best = {}
    for (i, _, _), n in hits.items():
        best[i] = max(best.get(i, 0), n)
    return best


TILE, LIKE = (16, 40), 0.93  # second pass: the share of a tile's opaque neighbour pairs that must agree
SPECTRA = {}


def tiles(row):
    """Two tiles of the picture with the most detail, opaque pixels only: weights that give 1.0 for a full match."""
    en = np.asarray(Image.open(gfx.english(row))).astype(int)
    jp = np.asarray(gfx.original(row)).astype(int)
    rim = np.concatenate([en[0], en[-1], en[:, 0], en[:, -1]])
    clear = np.bincount(rim).argmax()
    h, w = min(TILE[0], en.shape[0]), min(TILE[1], en.shape[1])
    solid = (en[:, 1:] != clear) & (en[:, :-1] != clear)
    differs = solid & (en[:, 1:] != en[:, :-1])
    alike = solid & ~differs
    ranked = []
    for y in range(0, en.shape[0] - h + 1, max(1, h // 2)):
        for x in range(0, en.shape[1] - w + 1, max(1, w // 2)):
            part = slice(y, y + h), slice(x, x + w - 1)
            a, b = int(differs[part].sum()), int(alike[part].sum())
            if min(a, b) >= 30 and (en[y:y + h, x:x + w] != jp[y:y + h, x:x + w]).any():
                ranked.append((min(a, b), y, x))
    out = []
    for _, y, x in sorted(ranked, reverse=True)[:2]:
        part = slice(y, y + h), slice(x, x + w - 1)
        canvas = np.zeros((SIZE[1], SIZE[0]), np.float32)
        canvas[:h, :w - 1] = alike[part] * (0.5 / alike[part].sum()) - differs[part] * (0.5 / differs[part].sum())
        out.append(np.conj(np.fft.rfft2(canvas)))
    return out


def look_again(job):
    """{picture: agreement} in one frame, for the pictures the first pass did not find."""
    path, wanted = job
    if not SPECTRA:
        rows = pictures()
        SPECTRA.update({i: np.stack(t) for i in wanted if (t := tiles(rows[i]))})
    shot = Image.open(path).convert("RGB")
    shot = shot if shot.size == SIZE else shot.resize(SIZE, Image.NEAREST)
    pixels = np.asarray(shot).astype(np.int64) @ np.array([65536, 256, 1])
    frame = np.ones((SIZE[1], SIZE[0]), np.float32)
    frame[:, :-1] = np.where(pixels[:, 1:] == pixels[:, :-1], 1, -1)
    spectrum = np.fft.rfft2(frame)
    return {i: float(np.fft.irfft2(s * spectrum, (SIZE[1], SIZE[0])).max()) for i, s in SPECTRA.items()}


def find(folders):
    frames = {}
    for folder in folders:
        for path in sorted(folder.rglob("f*.png")):
            frames.setdefault(path.read_bytes(), path)
    frames = list(frames.values())
    rows = pictures()
    best = [(0, "")] * len(rows)
    with ProcessPoolExecutor(8) as pool:
        for path, scores in zip(frames, pool.map(look, frames, chunksize=16)):
            for i, n in scores.items():
                best[i] = max(best[i], (n, path.relative_to(ROOT).as_posix()))
    wanted = tuple(i for i, (n, _) in enumerate(best) if n < FOUND)
    again = {i: (0.0, "") for i in wanted}
    with ProcessPoolExecutor(8) as pool:
        for path, scores in zip(frames, pool.map(look_again, [(f, wanted) for f in frames], chunksize=16)):
            for i, share in scores.items():
                again[i] = max(again[i], (share, path.relative_to(ROOT).as_posix()))
    lines = []
    for i, (row, (n, path)) in enumerate(zip(rows, best)):
        share, where = again.get(i, (1.0, path))
        lines.append(f"{row['group']}/{row['name']}\t{'found' if n >= FOUND or share >= LIKE else 'no'}\t{n}\t{share:.2f}\t{where}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"{len(frames)} frames; {sum('\tfound\t' in line for line in lines)} of {len(rows)} pictures found")


def check():
    by_eye = {line.split("\t")[0] for line in BY_EYE.read_text(encoding="utf8").splitlines() if line[:1] not in ("", "#")}
    missing = []
    for line in OUT.read_text(encoding="utf8").splitlines():
        name, found, n, share, path = line.split("\t")
        if found != "found" and name not in by_eye:
            missing.append(f"{name}: {n} rows, {share} alike at best, in {path}")
    print("\n".join(missing + [f"{len(missing)} pictures neither found on a frame nor in docs/gfx-seen.tsv"]))
    return 1 if missing else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        sys.exit(check())
    find([Path(p).resolve() for p in sys.argv[1:]] or sorted((ROOT / "work/qa").glob("walks*")))
