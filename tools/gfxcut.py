"""Is a redrawn word cut on the screen? The game draws parts of its pictures as sprites of a fixed width: a word drawn past
that width loses its end ("Arts" of the status screen lost half its s and passed every reviewer).

    python -X utf8 tools/gfxcut.py [FRAMES ..]     folders of frames (default work/qa/walks, walks_stress)

For every word of gfx/<group>.tsv: finds it in the frames of tools/tour.py by its pattern (colours differ by palette), then
looks at each inked pixel of its box: the same palette index must have the same colour everywhere in the word. Prints the
words that were found but in no frame whole, with the share seen at best and the side that is missing.
"""
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import blas  # noqa: F401  before numpy
import numpy as np
from PIL import Image

import gfx

ROOT = Path(__file__).resolve().parents[1]
W, H = 320, 240
LIKE, WHOLE = 0.75, 0.985
WORDS = None


def words():
    """[(name, indexed pixels of the word's box, inked mask, fft)]: only boxes that fit a screen and have some detail."""
    out, seen = [], set()
    for row in gfx.manifest():
        table = gfx.GFX / f"{row['group']}.tsv"
        if row["group"] == "credits" or not gfx.english(row).exists() or not table.exists():
            continue
        en, jp = np.asarray(Image.open(gfx.english(row))), np.asarray(gfx.original(row))
        for step in gfx.read_table(table, gfx.STEP):
            if step["name"] != row["name"] or not step["text"]:
                continue
            x, y, w, h = map(int, step["box"].split(","))
            part, old = en[y:y + h, x:x + w].astype(int), jp[y:y + h, x:x + w]
            if part.shape != (h, w) or w > W or h > H or w < 12 or (part.tobytes(), h) in seen:
                continue
            seen.add((part.tobytes(), h))
            rim = np.concatenate([part[0], part[-1], part[:, 0], part[:, -1]])
            ink = (part != np.bincount(rim).argmax()) & (part != old)
            solid = ink[:, 1:] & ink[:, :-1]
            differs = solid & (part[:, 1:] != part[:, :-1])
            alike = solid & ~differs
            if min(differs.sum(), alike.sum()) < 12:
                continue
            canvas = np.zeros((H, W), np.float32)
            canvas[:h, :w - 1] = alike * (0.5 / alike.sum()) - differs * (0.5 / differs.sum())
            out.append((f"{row['group']}/{row['name']} {step['text']}", part, ink, np.conj(np.fft.rfft2(canvas))))
    return out


def judge(part, ink, view):
    """The inked pixels that show the colour their palette index has in most of the word."""
    good = np.zeros(ink.shape, bool)
    for value in np.unique(part[ink]):
        at = ink & (part == value)
        good |= at & (view == Counter(view[at].tolist()).most_common(1)[0][0])
    return good


def look(path):
    """{word: (share of its ink seen, sides missing)} in one frame."""
    global WORDS
    WORDS = WORDS or words()
    shot = Image.open(path).convert("RGB")
    shot = shot if shot.size == (W, H) else shot.resize((W, H), Image.NEAREST)
    pixels = np.asarray(shot).astype(np.int64) @ np.array([65536, 256, 1])
    frame = np.ones((H, W), np.float32)
    frame[:, :-1] = np.where(pixels[:, 1:] == pixels[:, :-1], 1, -1)
    spectrum, out = np.fft.rfft2(frame), {}
    for i, (_, part, ink, word) in enumerate(WORDS):
        score = np.fft.irfft2(word * spectrum, (H, W))
        y, x = np.unravel_index(score.argmax(), score.shape)
        h, w = part.shape
        if score[y, x] < LIKE or y + h > H or x + w > W:
            continue
        good = judge(part, ink, pixels[y:y + h, x:x + w])
        lost = ink & ~good
        columns, rows = np.nonzero(ink.any(0))[0], np.nonzero(ink.any(1))[0]
        sides = {"left": lost[:, columns[:3]].sum() / ink[:, columns[:3]].sum(),
                 "right": lost[:, columns[-3:]].sum() / ink[:, columns[-3:]].sum(),
                 "top": lost[rows[:2]].sum() / ink[rows[:2]].sum(), "bottom": lost[rows[-2:]].sum() / ink[rows[-2:]].sum()}
        out[i] = float(good.sum() / ink.sum()), " ".join(f"{k} {v:.0%}" for k, v in sides.items() if v > 0.3)
    return out


def main():
    folders = [Path(p).resolve() for p in sys.argv[1:]] or [ROOT / "work/qa/walks", ROOT / "work/qa/walks_stress"]
    frames = {}
    for folder in folders:
        for path in sorted(folder.rglob("f*.png")):
            frames.setdefault(path.read_bytes(), path)
    frames, names, best = list(frames.values()), [w[0] for w in words()], {}
    with ProcessPoolExecutor(8) as pool:
        for path, found in zip(frames, pool.map(look, frames, chunksize=16)):
            for i, (share, sides) in found.items():
                if share > best.get(i, (0,))[0]:
                    best[i] = share, sides, path.relative_to(ROOT).as_posix()
    for i, (share, sides, path) in sorted(best.items(), key=lambda item: item[1][0]):
        if share < WHOLE:
            print(f"{share:.3f}  {names[i]}  missing: {sides or '-'}  {path}")
    print(f"{len(frames)} frames, {len(names)} words, {len(best)} found, {sum(b[0] < WHOLE for b in best.values())} never whole")


if __name__ == "__main__":
    main()
