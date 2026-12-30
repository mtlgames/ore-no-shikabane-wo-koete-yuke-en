"""Text coverage: print every translated string of the built disc through the game's own window and print routines.

    python -X utf8 tools/textwall.py run [MODULE ..] [--jobs 3] [--again]   the emulator runs -> work/qa/wall/MODULE/
    python -X utf8 tools/textwall.py sheets                                 labelled contact sheets -> work/qa/tour/wall_*
    python -X utf8 tools/textwall.py cover                                  exit 0 when every string was shown

Each run boots the disc, lets the game load one module with its text bank and set it up, then prints the module's strings
from their own addresses (tools/debug/textwall.lua), so stubs, banks, packed text and coded names are followed by the
game itself. A string gets a window it fits in: whether it fits the game's own is the width gate's and the tour's job.
A text that several places share is pictured once and printed everywhere. The logs are read by the skill's
textcover.py; strings no module's interpreter prints are in docs/text_unshown.tsv, each with its reason.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from struct import unpack_from

import engtext
import eventtext
import oredat
import textbank
import vwf
from gametext import ONE_ARG
from skill import SCRIPTS
from textlayout import EXE

ROOT = Path(__file__).resolve().parents[1]
DISC = ROOT / "build/oreshika_en.cue"
WALL, TOUR = ROOT / "work/qa/wall", ROOT / "work/qa/tour"
WAIVED = ROOT / "docs/text_unshown.tsv"
DUMP = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64/dumpsxiso.exe"
BASE, EXE_BASE = 0x800B79F0, 0x8000F800
ENTRY = {"MAIN2": 2, "TITLE": 2}  # the dispatcher entry of a module, 0 unless its warp needs another (TITLE: at boot)
WITH = {"MAIN": (EXE,)}  # printed with that module: strings in memory at all times
LOADED = {"DMAP1": ("BTLMOD", "CMDMOD", eventtext.KEY), "GOZEN": ("BTLMOD2", "CMDMOD2")}  # overlays, a run each
LEFT, TOP, RIGHT, BOTTOM, GAP = 8, 8, 312, 232, 12
AREA = 60000  # window pixels a screen, within the VRAM the game keeps for them
PLAIN = 24  # strings a screen when no picture is wanted
SHEET, ZOOM = (1280, 1200), 2
INSERT = 64  # pixels of an inserted name: textwall.lua's "Yoshimitsu" is 59


def ids():
    """{id: number} of every string the player can see: the numbers stand for addresses in textcover.py's files."""
    rows = [r for p in sorted((ROOT / "script").glob("*.json")) for r in json.loads(p.read_text(encoding="utf8"))]
    english = {r["id"]: r["en"] for r in rows}
    stale = f"{EXE}_{textbank.HI:06X}"  # the EXE's strings from here on lie under the modules' load address
    names = sorted(r["id"] for r in rows if engtext.shown(r) and (r["en"] or english.get(r.get("same")))
                   and not (r["id"].startswith(EXE) and r["id"] >= stale))
    return {rid: n for n, rid in enumerate(names, 1)}


def disc_files():
    """The built disc's files, unpacked once per build."""
    stamp = hashlib.sha1(DISC.with_suffix(".bin").read_bytes()).hexdigest()
    out = WALL / "disc"
    if not (out / "sha1").exists() or (out / "sha1").read_text() != stamp:
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        subprocess.run([DUMP, "-x", "disc", "-s", "disc.xml", DISC], cwd=out, check=True, stdout=subprocess.DEVNULL)
        oredat.unpack(out / "dat", out / "disc/ORECD")
        shutil.rmtree(out / "disc/ORECD", ignore_errors=True)
        (out / "sha1").write_text(stamp)
    return {p.stem: p for p in (out / "dat").glob("*/*.BIN")}, stamp


def codes(raw):
    """The string's bytes without arguments and two-byte characters."""
    i = 0
    while i < len(raw):
        yield raw[i]
        i += 1 + (raw[i] in ONE_ARG or 0x80 <= raw[i] < 0xA0 or raw[i] >= 0xE0)


def spec(raw):
    """What the string's codes 13 (a number) and 14 (a string) insert, in turn: they read the print call's arguments."""
    return "".join({0x13: "d", 0x14: "s"}.get(c, "") for c in codes(raw)) or "-"


def pages(raw):
    """How many pages the string has: a wait (09) ends one, and the last may end with the string."""
    waits = [c for c in codes(raw) if c == 9]
    return max(1, len(waits) + (raw[-2:] != b"\x09\0"))


def extent(raw):
    """(widest line in pixels, lowest line, counted from 1) of the string as the wall prints it, inserts included."""
    x, line, wide, low, i = 0, 1, 0, 1, 0
    while i < len(raw):
        c = raw[i]
        two = 0x80 <= c < 0xA0 or c >= 0xE0
        arg = raw[i + 1] if (c in ONE_ARG or two) and i + 1 < len(raw) else 0
        if c in (0x09, 0x0A):
            x, line = 0, 1
        elif c == 0x0D:
            x, line = 0, line + 1
        elif c == 0x07:
            x = arg * 4
        elif c == 0x08:
            line = (arg + 15) // 16 + 1  # a row between two lines reaches into the next
        elif c in (0x11, 0x13):
            x += 8 * max(2, arg & 15)
        elif c in (0x12, 0x14, 0x15, 0x16, 0x17, 0x18):
            x += INSERT
        elif c == 0x06 or two:
            x += 16
        elif c == 0xA0 or 0x20 <= c < 0x7F:
            x += vwf.width(" " if c == 0xA0 else chr(c))
        elif c > 0x7F:
            x += 16
        wide, low = max(wide, x), max(low, line)
        i += 1 + (c in ONE_ARG or two)
    return wide, low


def size(row, raw):
    """The interior of the window the string is printed in: the dialogue window for a dialogue, else its box, made as
    wide and high as the text needs. The width gate and the scene tour judge what fits in the game's own cells; a line
    that wraps in a window of one line makes the game scroll by a VRAM copy of height 0, which is 512 to the GPU and
    ruins every texture (the window's too)."""
    box = engtext.row_boxes(row)[0]
    px, lines, _ = engtext.BOXES[box]
    if (px, lines, False) == engtext.DIALOGUE:
        return box, 288, 48  # the English is wrapped at 272 to keep clear of the wait cursor
    px = engtext.wider().get((row["jp"], box), px)
    wide, low = extent(raw)
    px = max(px, wide) + 8
    if px > 296:
        low += -(-px // 296)
    return box, min(-(-px // 8) * 8, 296), min(low, 13) * 16


def items(key, script, files, numbers):
    """[(id, address, raw, box, w, h)] of one file."""
    base = EXE_BASE if key == EXE else BASE
    rows = {r["id"]: r for r in script.banks[key]}
    out = []
    for at, _, raw in script.strings(key):
        row = rows[f"{key}_{at:06X}"]
        if row["id"] in numbers and row["id"] not in textbank.FULLWIDTH:
            out.append((row["id"], base + at, raw, *size(row, raw)))
    if key in textbank.POOLS:
        built, original = files[key].read_bytes(), (ROOT / "work/dat" / files[key].parent.name / files[key].name).read_bytes()
        for row in rows.values():
            slots = textbank.name_slots(row, original, int(row["id"].rsplit("_", 1)[1], 16)) if textbank.is_name(row) else ()
            if slots and row["id"] in numbers:
                raw = row["id"].encode()  # one picture a name
                out.append((row["id"], unpack_from("<I", built, next(iter(slots)))[0], raw, "surname", 112, 16))
    return out


def screens(entries, seen):
    """Lay the strings out: windows side by side for the ones to picture, then the repeats in one place."""
    new, repeats, here = [], [], set()
    for e in entries:
        text = (e[2], e[3])
        console = e[2].rstrip(b"\0").endswith(b"\n")  # a developer's console line: its newline clears a game window
        (repeats if console or text in seen or text in here else new).append(e)
        here.add(text)
    seen |= here
    out, x, y, row, area = [], LEFT, TOP, 0, AREA
    for rid, at, raw, box, w, h in sorted(new, key=lambda e: (e[5], e[4], e[3], e[0])):
        if x > LEFT and x + w > RIGHT:
            x, y, row = LEFT, y + row + GAP, 0
        if y + h > BOTTOM or area + w * h > AREA or not out or len(out[-1]) == 24:
            out.append([])
            x, y, row, area = LEFT, TOP, 0, 0
        out[-1].append((rid, x, y, w, h, at, pages(raw), raw, box))
        x, row, area = x + w + GAP, max(row, h), area + w * h
    for i in range(0, len(repeats), PLAIN):
        out.append([(rid, LEFT, TOP, w, h, at, 0, raw, box) for rid, at, raw, box, w, h in repeats[i:i + PLAIN]])
    return out


def assemble():
    code, sym = WALL / "textwall.bin", WALL / "textwall.sym"
    armips = next((ROOT / "tools/armips").rglob("armips.exe"))
    subprocess.run([armips, ROOT / "tools/debug/textwall.asm", "-strequ", "OUTFILE", code, "-sym", sym], check=True)
    return code, int(next(l.split()[0] for l in sym.read_text().splitlines() if l.split()[1:] == ["wait"]), 16)


def plan(wanted, files, numbers):
    """{run: (dispatcher value, overlay path or None, screens)}, the same texts pictured in the same run every time."""
    script = textbank.Script((ROOT / "work/disc/SCPS_100.74").read_bytes())
    runs, seen = {}, set()
    for i, module in enumerate(textbank.MODULES):
        if module not in files or module not in script.banks or module == "DUEL":
            continue
        mode = i << 4 | ENTRY.get(module, 0)
        own = [e for key in (*WITH.get(module, ()), module) for e in items(key, script, files, numbers)]
        runs[module] = mode, None, screens(own, seen)
        for key in LOADED.get(module, ()):
            runs[key] = mode, files[key], screens(items(key, script, files, numbers), seen)
    return {name: run for name, run in runs.items() if run[2] and (not wanted or name in wanted)}


def play(name, mode, overlay, laid, code, wait, stamp, numbers, again):
    out = WALL / name
    text = ([f"O {overlay.as_posix()}"] if overlay else [])
    for screen in laid:
        text.append("S")
        text += [f"I {rid} {x} {y} {w} {h} {at:08x} {shot} {spec(raw)}" for rid, x, y, w, h, at, shot, raw, _ in screen]
    listing = "\n".join(text) + "\n"
    key = hashlib.sha1((stamp + listing + code.read_bytes().hex() + (ROOT / "tools/debug/textwall.lua").read_text()).encode())
    done = out / "done"
    if not again and done.exists() and done.read_text() == key.hexdigest():
        return name, "unchanged"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    (out / "list.txt").write_text(listing, encoding="utf8", newline="\n")
    order = [(rid, w, h, x, y, shot, box) for s in laid for rid, x, y, w, h, _, shot, _, box in s]
    screen_of = [i for i, s in enumerate(laid) for _ in s]
    (out / "items.json").write_text(json.dumps({"order": order, "screen": screen_of}), encoding="utf8")
    run = subprocess.run(
        [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", DISC, "--out", out / "run", "--script", ROOT / "tools/debug/warp.lua",
         "--script", ROOT / "tools/debug/textwall.lua", "--var", f"MODE={mode}", "--var", f"CODE='{code.as_posix()}'",
         "--var", f"WAIT={wait}", "--var", f"LIST='{(out / 'list.txt').as_posix()}'", "--frames", "400000",
         "--timeout", "1500"], capture_output=True, text=True, encoding="utf8", stdin=subprocess.DEVNULL)
    (out / "emu.log").write_text(run.stdout + run.stderr, encoding="utf8")
    log = (out / "run/log.txt").read_text(encoding="utf8", errors="replace") if (out / "run/log.txt").exists() else ""
    printed = [int(n) for n in re.findall(r"PRINTED (\d+)$", log, re.M)]
    cover = out / "cover"
    cover.mkdir()
    (cover / "log.txt").write_text("".join(f"TEXT {numbers[order[n - 1][0]]:x}\n" for n in printed), newline="\n")
    (cover / "strings.tsv").write_text("".join(f"{rid}\t{n:x}\n" for rid, n in numbers.items()), newline="\n")
    ended = re.search(r"END \d+", log)
    if ended and len(printed) == len(order):
        done.write_text(key.hexdigest())
    stuck = re.findall(r"STUCK.*|NOWINDOW.*", log)
    return name, f"{len(printed)} of {len(order)} printed, {log.count('SHOT ')} pictures" + "".join("; " + s for s in stuck[:5])


def sheets():
    """Crop every picture to its string's window and lay the crops out by box, each under its id."""
    from PIL import Image, ImageDraw
    crops = {}
    for folder in sorted(p.parent for p in WALL.glob("*/items.json")):
        data = json.loads((folder / "items.json").read_text(encoding="utf8"))
        log = (folder / "run/log.txt").read_text(encoding="utf8", errors="replace")
        for name, screen, page, n, kind in re.findall(r"SHOT (s(\d+)_(\d+)) (\d+) (\w+)", log):
            picture = next(iter((folder / "run").glob(f"{name}*.png")), None)
            if not picture:
                sys.exit(f"{folder.name}: no picture {name}")
            image = Image.open(picture).convert("RGB")
            here = [int(n) - 1] if kind == "page" else [i for i, s in enumerate(data["screen"]) if s == int(screen) - 1]
            for i in here:
                rid, w, h, x, y, shot, box = data["order"][i]
                if shot:
                    part = image.crop((max(x - 6, 0), max(y - 6, 0), min(x + w + 14, 320), min(y + h + 14, 240)))
                    if max(high for _, high in part.crop((4, 4, 24, 24)).getextrema()) < 32:
                        sys.exit(f"{rid}: no window on {picture}")
                    crops.setdefault(box, []).append((rid, part.resize((part.width * ZOOM, part.height * ZOOM), 0)))
    TOUR.mkdir(parents=True, exist_ok=True)
    for old in TOUR.glob("wall_*.png"):
        old.unlink()
    total = 0
    for box, parts in sorted(crops.items()):
        sheet, x, y, row, count = None, 0, 0, 0, 0
        for rid, part in parts:
            if sheet and x + part.width > SHEET[0]:
                x, y, row = 0, y + row + 4, 0
            if not sheet or y + part.height + 12 > SHEET[1]:
                if sheet:
                    sheet.save(TOUR / f"wall_{box}_{count:02d}_sheet.png")
                sheet, x, y, row, count = Image.new("RGB", SHEET, (60, 0, 60)), 0, 0, 0, count + 1
                draw = ImageDraw.Draw(sheet)
            draw.text((x + 2, y), rid, fill=(255, 255, 0))
            sheet.paste(part, (x, y + 12))
            x, row = x + part.width + 4, max(row, part.height + 12)
        sheet.save(TOUR / f"wall_{box}_{count:02d}_sheet.png")
        total += count
        print(f"{box}: {len(parts)} crops, {count} sheets")
    print(f"{total} sheets")


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("what", choices=("run", "sheets", "cover"))
    args.add_argument("modules", nargs="*")
    args.add_argument("--jobs", type=int, default=3)
    args.add_argument("--again", action="store_true")
    a = args.parse_args()
    if a.what == "sheets":
        return sheets()
    numbers = ids()
    if a.what == "cover":
        table = WALL / "strings.tsv"
        table.write_text("".join(f"{rid}\t{n:x}\n" for rid, n in numbers.items()), newline="\n")
        return subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/textcover.py", WALL, table, "--waive", WAIVED]).returncode
    files, stamp = disc_files()
    code, wait = assemble()
    runs = plan(a.modules, files, numbers)
    with ThreadPoolExecutor(a.jobs) as pool:
        jobs = [pool.submit(play, name, *run, code, wait, stamp, numbers, a.again) for name, run in runs.items()]
        for job in jobs:
            print(*job.result(), sep=": ", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
