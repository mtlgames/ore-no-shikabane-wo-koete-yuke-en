"""Shop banners: each background is rebuilt after its own pattern (stripes, wood grain, paper, sunburst, cloth folds),
then gfx/shops.tsv draws the lettering (`clear` = none there)."""
import numpy as np
from PIL import Image

import gfx
from strokes import fill, grow


def area(shape, x0, y0, x1, y1):
    mask = np.zeros(shape[:2], bool)
    mask[y0:y1, x0:x1] = True
    return mask


def along(canvas, mask, axis):
    """Fill masked pixels by blending the nearest clean ones along one axis (0 = down columns, 1 = along rows)."""
    view = canvas if axis == 0 else canvas.swapaxes(0, 1)
    gone = mask if axis == 0 else mask.T
    for i in range(view.shape[1]):
        holes = np.nonzero(gone[:, i])[0]
        if not len(holes):
            continue
        good = np.nonzero(~gone[:, i])[0]
        for c in range(3):
            view[holes, i, c] = np.interp(holes, good, view[good, i, c])


def grain(canvas, mask, sample, strength=1.0):
    """Give filled pixels the dither of a clean patch (x0, y0, x1, y1) of the same material."""
    x0, y0, x1, y1 = sample
    patch = canvas[y0:y1, x0:x1].mean(axis=2)
    pad = np.pad(patch, 1, mode="edge")
    smooth = sum(pad[a:a + patch.shape[0], b:b + patch.shape[1]] for a in range(3) for b in range(3)) / 9
    noise = patch - smooth
    ys, xs = np.nonzero(mask)
    canvas[ys, xs] += strength * noise[ys % noise.shape[0], xs % noise.shape[1]][:, None]


def weapons(a):
    light = a.max(axis=2) < 135
    mask = light & (area(a.shape, 281, 6, 313, 89) | area(a.shape, 278, 40, 313, 60))
    mask = grow(mask, 1) & (area(a.shape, 280, 6, 313, 89) | area(a.shape, 278, 40, 313, 60))
    fill(a, mask)
    grain(a, mask, (218, 66, 238, 86), 0.7)


def armor(a):
    before = a.copy()
    mask = np.zeros(a.shape[:2], bool)
    for box in ((11, 36, 38, 88), (50, 28, 102, 73), (229, 11, 260, 91), (283, 35, 310, 88)):
        mask |= (before.min(axis=2) > 85) & area(a.shape, *box)
    mask = grow(mask, 3)
    along(a, mask, 0)
    wide = np.median([np.roll(a, shift, 1) for shift in range(-3, 4)], axis=0)  # even out streaks, keep stripe edges
    a[mask] = wide[mask]
    grain(a, mask, (20, 8, 45, 30), 0.8)


def clinic(a):
    patch = a[20:80, 13:27].copy()  # blank paper of the left panel
    wide = np.concatenate([patch, patch[:, ::-1]] * 4, axis=1)
    tall = np.concatenate([wide, wide[::-1]], axis=0)
    a[8:88, 116:206] = tall[:80, :90]
    mask = grow((a.max(axis=2) < 135) & area(a.shape, 89, 9, 102, 51), 1) & area(a.shape, 89, 9, 102, 51)
    fill(a, mask)
    grain(a, mask, (13, 20, 27, 80), 0.7)
    a[9:52, 285:310] = wide[:43, 3:28]  # the right caption and the ends of the squiggles beside it


def market(a):
    box = area(a.shape, 136, 2, 186, 94)
    mask = grow((a.max(axis=2) < 75) & box, 2) & box
    along(a, mask, 1)
    grain(a, mask, (124, 10, 136, 85), 0.6)


def fund(a):
    """Rays run from one point: find it, then repaint the lettering's box by angle."""
    red, cream = np.array([175.0, 74, 49]), np.array([255.0, 247, 214])
    light = a[..., 1] > 160
    gone = area(a.shape, 68, 17, 256, 61)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(float)
    clean = area(a.shape, 0, 2, a.shape[1], a.shape[0] - 2) & ~gone

    def table(cx, cy):
        angle = np.arctan2(cy - yy, xx - cx)
        use = clean & (np.hypot(xx - cx, yy - cy) > 46)
        bins = ((angle + np.pi) * 180).astype(int)
        n = bins.max() + 2
        total = np.bincount(bins[use], minlength=n).astype(float)
        hits = np.bincount(bins[use], weights=light[use], minlength=n)
        error = np.minimum(hits, total - hits).sum() / total.sum()
        return error, bins, total, hits

    cx, cy = min(((x, y) for x in range(225, 266, 1) for y in range(70, 116, 1)), key=lambda p: table(*p)[0])
    _, bins, total, hits = table(cx, cy)
    known = np.nonzero(total)[0]
    share = np.interp(np.arange(len(total)), known, hits[known] / total[known])
    weight = np.clip((share[bins] - 0.5) * 2 + 0.5, 0, 1)[..., None]
    paint = red * (1 - weight) + cream * weight
    paint[np.hypot(xx - cx, yy - cy) <= 43] = red
    a[gone] = paint[gone]


def cords(a, before):
    """The curtain ties hang in front of the lettering."""
    for x in (160, 216, 272):
        a[34:, x - 1:x + 2] = np.where((before[34:, x - 1:x + 2].sum(axis=2) < 150)[..., None],
                                       before[34:, x - 1:x + 2], a[34:, x - 1:x + 2])


def accessory(a):
    before = a.copy()
    r, g, b = before[..., 0], before[..., 1], before[..., 2]
    box = area(a.shape, 163, 50, 311, 80)
    tail = np.zeros(a.shape[:2], bool)  # the long tail of the "y" crosses the kanji
    for y in range(44, 90):
        mid = 194.5 - (y - 30) * 21.5 / 58
        tail[y, int(mid) - 4:int(mid) + 6] = True
    redink = tail & (r > 130) & (g < 100) & (b < 90)
    green = (g > r + 8) & (g > b) & (area(a.shape, 150, 76, 320, 96) | area(a.shape, 278, 30, 300, 59))
    orange = (r > 130) & (b < 90) & area(a.shape, 195, 77, 216, 96)
    beads = grow(green | orange, 1)  # they hang behind the lettering
    ties = area(a.shape, 215, 34, 218, 96) | area(a.shape, 271, 34, 274, 96)
    near = area(a.shape, 160, 47, 314, 84)
    pale = (before.min(axis=2) > 100) & tail  # the tail's own outline must not bleed into the cloth
    gone = box | ((beads | ties | redink | pale) & near)
    cloth = a.copy()
    cloth[80:90, 163:311] = np.median(a[34:48, 225:262], axis=(0, 1))  # so that no bead bleeds up into the cloth
    cloth[beads & ~gone] = np.median(a[34:48, 225:262], axis=(0, 1))
    fill(cloth, gone)
    a[gone] = cloth[gone]
    grain(a, box, (225, 34, 262, 48), 0.8)
    a[beads] = before[beads]
    yy, xx = np.mgrid[-6:7, -6:7]
    disc = xx ** 2 + yy ** 2 <= 31
    bead = before[86 - 6:86 + 7, 192 - 6:192 + 7]  # a whole bead, to finish the ones the lettering cut in half
    for x, y in ((225, 83), (235, 82), (245, 81), (256, 80), (265, 79), (286, 54)):
        a[y - 6:y + 7, x - 6:x + 7][disc] = bead[disc]
    ring = grow(redink, 2) & ~redink & tail
    a[ring] = (196, 172, 172)
    cords(a, before)
    return redink


def new(a):
    before = a.copy()
    box = area(a.shape, 136, 22, 304, 79)
    mask = grow((before[..., 1] < 125) & (before[..., 0] > 45) & box, 2) & box
    ties = area(a.shape, 159, 34, 162, 80) | area(a.shape, 215, 34, 218, 80) | area(a.shape, 271, 34, 274, 80)
    fill(a, mask | (ties & box))
    grain(a, mask, (282, 24, 312, 50), 0.8)
    cords(a, before)


def draw(name, image, rows):
    canvas = np.asarray(image.convert("RGB"), float).copy()
    before = canvas.copy()
    keep = globals()[name](canvas)
    cloth = canvas.copy()
    for row in rows:
        gfx.step(canvas, row)
    changed = np.abs(canvas - cloth).max(axis=2) > 0.5
    if name in ("new", "armor"):  # lettering follows the folds
        light = cloth.sum(axis=2)
        if name == "armor":  # folds only, not the stripe colours: compare each pixel with its column
            base = np.median(light, axis=0, keepdims=True)
        else:
            base = np.median(light)
        shade = np.clip(1 + (light / base - 1) * 0.6, 0.75, 1.2)
        canvas[changed] *= shade[changed][:, None]
    if name in ("accessory", "new"):
        cords(canvas, before)
    if keep is not None:
        canvas[keep] = before[keep]
    return Image.fromarray(np.clip(np.round(canvas), 0, 255).astype(np.uint8), "RGB")
