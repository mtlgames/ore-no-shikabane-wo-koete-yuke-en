"""Windows too narrow for their English: every window the game's code opens with a constant width, and the text it prints.

    python -X utf8 tools/windows.py [--all|--unknown]        exit 1 when a line is wider than its window
    python -X utf8 tools/windows.py --fit                    after a text change: rewrite tools/windows.tsv (new widths,
                                                             which tools/insert.py puts in the code); says what it can't

A line that passes its window's edge goes on in the next row, mid-word; in a window of one row that also scrolls by a
VRAM copy of height 0, which is 512 to the GPU, and ruins the pictures around it. The width gate knows each text group's
box; this looks at the code instead: win_rect(x, y, w, h), then the prints of constant strings after it, read from the
original modules with the build's new window sizes. --all lists every pair, --unknown the windows whose width or text
comes from a table or a branch: those are left to the scene tour. docs/windows-ok.tsv lists pairs that only look too
wide, each with its reason.
"""
import json
import re
import sys
from functools import cache
from pathlib import Path
from struct import unpack_from

import engtext
import insert
import textbank

ROOT = Path(__file__).resolve().parents[1]
KNOWN = ROOT / "docs/windows-ok.tsv"
EXE = "SCPS_100"
RECT, PRINTS = 0x80021CA4, {0x8001E418, 0x8001E44C}
BACK, LOOK = 24, 80  # instructions read before a window's call, and followed after it
SCRATCH = (*range(1, 16), 24, 25, 31)  # registers a call does not keep


def step(regs, w):
    """One instruction's effect on the known registers (None or missing: unknown)."""
    op, rs, rt, rd, fn, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w & 63, w & 0xFFFF
    low = imm - 0x10000 if imm & 0x8000 else imm
    a, b = regs.get(rs), regs.get(rt)
    if op == 15:
        regs[rt] = imm << 16
    elif op in (8, 9):
        regs[rt] = None if a is None else a + low
    elif op == 13:
        regs[rt] = None if a is None else a | imm
    elif op == 0 and fn in (0x21, 0x25):
        regs[rd] = None if a is None or b is None else a + b
    elif op == 0 and fn not in (8, 9):
        regs[rd] = None
    elif op in (10, 11, 12, 14, *range(0x20, 0x27)):
        regs[rt] = None
    regs[0] = 0


def forget(regs):
    for r in SCRATCH:
        regs.pop(r, None)


def after(words, i):
    """The state at the call words[i] (its delay slot done), then (function, registers) of each call that follows it."""
    regs = {0: 0}
    for w in words[max(0, i - BACK):i]:
        step(regs, w)
        if w >> 26 == 3:
            forget(regs)
    step(regs, words[i + 1])
    yield RECT, dict(regs)
    forget(regs)
    at = i + 2
    for _ in range(LOOK):
        if not 0 <= at < len(words) - 1:
            return
        w = words[at]
        if w == 0x03E00008:
            return
        if w >> 26 in (2, 3):
            step(regs, words[at + 1])
            target = 0x80000000 | (w & 0x3FFFFFF) << 2
            if w >> 26 == 2:
                at = (target - textbank.BASE) // 4
                continue
            if target == RECT:
                return
            yield target, dict(regs)
            forget(regs)
            at += 2
            continue
        step(regs, w)
        at += 1


def widest(text):
    """Pixels of the widest line, with {x:NN} columns."""
    best = 0
    narrow = text.startswith("{narrow}")
    # what the game fills in, as the tokens engtext reserves room for
    text = re.sub(r"\{c13:(\w\w)\}", lambda m: f"<n:{int(m[1], 16) & 15}>", text).replace("{c14}", "<s>")
    text = re.sub(r"\{name:(\w\w)\}", r"<name:\1>", text.replace("{name:80}", "<clan>"))
    for line in re.split(r"\{(?:br|lf|wait|clear)\}", text):
        x = 0
        for part in re.split(r"(\{x:\w\w\})", line):
            m = re.fullmatch(r"\{x:(\w\w)\}", part)
            x = 4 * int(m[1], 16) if m else x + engtext.pixels(part.replace("{c06}", ""), narrow)
            best = max(best, x)
    return best


@cache
def known():
    """Ids that only look too wide, their repeats in other modules included."""
    ids = {line.split("\t")[0] for line in KNOWN.read_text(encoding="utf8").splitlines()[1:]}
    rows = {rid: row for rid, (row, _) in english()}
    return {rid for rid, row in rows.items() if rid in ids or row.get("same") in ids or
            any(rows[i].get("same") == rid or row.get("same") and rows[i].get("same") == row["same"] for i in ids if i in rows)}


def built_words(name, data, fitted=True):
    """The module's code with the window sizes the build writes."""
    data = bytearray(data)
    for module, at, old, new in insert.WINDOWS if fitted else insert.WINDOWS_BY_HAND:
        if module == name:
            data[at:at + 4] = new.to_bytes(4, "little")
    return [unpack_from("<I", data, i)[0] for i in range(0, len(data) - 3, 4)]


def english():
    rows = {r["id"]: r for p in (ROOT / "script").glob("*.json") for r in json.loads(p.read_text(encoding="utf8"))}
    for r in rows.values():
        en = r["en"] or (rows[r["same"]]["en"] if r.get("same") else "")
        if en and engtext.shown(r) and r["id"] not in textbank.NOT_TEXT:
            yield r["id"], (r, en)


def windows(fitted=True):
    """(module, call's file offset, width or None, height, [(row id, pixels, text)], the module's words, the registers)
    for each window opened."""
    texts = dict(english())
    for path in sorted((ROOT / "work/dat").glob("*/*.BIN")):
        name = path.stem
        words = built_words(name, path.read_bytes(), fitted)
        for i, w in enumerate(words):
            if w != insert.jal(RECT):
                continue
            calls = after(words, i)
            _, regs = next(calls)
            found = []
            for function, now in calls:
                at = now.get(4)
                if function not in PRINTS or at is None:
                    continue
                rid = f"{name}_{at - textbank.BASE:06X}" if at >= textbank.BASE else f"{EXE}_{at - 0x8000F800:06X}"
                if rid in texts:
                    row, en = texts[rid]
                    text = engtext.compose(row, engtext.row_boxes(row), en)
                    found.append((rid, widest(text), text))
            yield name, 4 * i, regs.get(6), regs.get(7), found, words, regs


def setter(words, i):
    """Index of the `li a2, width` for the call words[i], or None when the width is set another way or read again."""
    for j in (i + 1, *range(i - 1, i - BACK, -1)):
        w = words[j]
        op, rs, rt, rd, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w & 63
        if op == 0 and w and 6 in (rs, rt) and fn in (0x21, 0x25):
            return None  # `move a3, a2`: a square window
        if op == 9 and rt == 6 or op == 0 and w and rd == 6:
            return j if w >> 16 == 0x2406 else None
    return None


def fit():
    """Rewrite tools/windows.tsv: each too narrow window as wide as its widest text, in steps of 8 px."""
    rows, problems, wanted = [], [], {}
    cards = {rid for rid, (row, _) in english() if engtext.centred(row)}
    for name, at, width, height, found, words, regs in windows(fitted=False):
        # A title card is centred by its window, so that is narrowed to the text too.
        over = [(px, rid) for rid, px, _ in found if width and rid not in known()
                and (px > width or rid in cards and -(-px // 8) * 8 != width)]
        if not over:
            continue
        px, rid = max(over)
        new, j, x = -(-px // 8) * 8, setter(words, at // 4), regs.get(4)
        if new > 312:
            problems.append(f"{name}+{at:X} {rid}: {px} px is wider than the screen")
        elif j is None:
            problems.append(f"{name}+{at:X} {rid}: {px} px in {width}, and no `li a2` to change (insert.WINDOWS)")
        elif x is not None and x & 0xF000 in (0, 0x2000) and x < 0x4000 and (x & 0xFFF) + new + 8 > 320:
            problems.append(f"{name}+{at:X} {rid}: {new} px at x {x & 0xFFF} runs off the screen")
        elif wanted.setdefault((name, j), new) != new:
            problems.append(f"{name}+{at:X} {rid}: shares its `li a2` with another window")
        else:
            rows.append((name, f"{4 * j:X}", f"{words[j]:08X}", f"{0x24060000 | new:08X}", rid, str(px)))
    head = "module\tat\told\tnew\ttext\tpx"
    insert.FITTED.write_text("\n".join([head, *map("\t".join, sorted(rows))]) + "\n", encoding="utf8", newline="\n")
    print(*problems, f"{len(rows)} windows widened in {insert.FITTED.name}, {len(problems)} to do by hand", sep="\n")
    return 1 if problems else 0


def main():
    if "--fit" in sys.argv:
        return fit()
    count = pairs = bad = 0
    for name, at, width, height, found, *_ in windows():
        count += 1
        if "--unknown" in sys.argv and (not width or not found):
            print(f"{name}+{at:X}\t{width}x{height}\t{[rid for rid, *_ in found]}")
        for rid, px, text in found if width else ():
            pairs += 1
            over = px > width and rid not in known()  # win_rect adds the frame's margins to the width
            bad += over
            if over or "--all" in sys.argv:
                print(f"{name}+{at:X}\t{rid}\t{px} px in {width}x{height}\t{text[:110]}")
    print(f"{count} windows, {pairs} pairs of window and text, {bad} too narrow, {len(known())} known")
    return 1 if bad or not pairs else 0


if __name__ == "__main__":
    sys.exit(main())
