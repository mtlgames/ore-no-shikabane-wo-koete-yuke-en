"""Does the English build change only what it means to, and does the disc hold it?

Runs the build's edit stage on a copy of the disc files with a journal of every step's bytes, and checks each step
against its own bounded places: a translated string's room, a redrawn picture's old place, the font, a hook, a widened
window, a module's text bank (exactly its bytes, past the old end). Two steps changing one byte fail unless listed in
SHARED. With --disc the built disc is unpacked and checked: every file equals what the stage meant, every redrawn
picture and credit strip decodes to its approved redraw, every translated string is reached through its place (the
installed bank table and stubs) as the composed English, every random name through its pointers, no unreviewed
Japanese is left in a program file (docs/jp-left.tsv) and every text group has a measured box (the skill's boxes.py).

    python -X utf8 tools/writes.py                              the stage alone (needs work/disc and work/dat)
    python -X utf8 tools/writes.py --disc build/oreshika_en.cue after tools/build.py
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from struct import unpack_from

import blas  # noqa: F401  before numpy
import numpy as np

import creditroll
import engtext
import eventtext
import gfx
import gfx_faces
import insert
import journal
import leftover
import marsmovie
import namecode
import nameentry
import oredat
import pilot
import textbank
import textrefs
import vwf
from skill import SKILL
from textrefs import BASE, EXE

SCRIPTS = Path(SKILL) / "scripts"
ROOT = Path(__file__).resolve().parents[1]
DISC, DAT = ROOT / "work/disc", ROOT / "work/dat"
DUMP = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64/dumpsxiso.exe"
# code and tables the hooks replace, as addresses: tools/asm/vwf.asm and tools/asm/bank.asm
EXE_CODE = [(0x80011994 + 4 * 0x1A, 8), (0x8001EB84, 4), (0x8001EB94, 8), (0x8001B2F4, 0x8001B5B4 - 0x8001B2F4), (0x8001B5E8, 4),
            (0x8001EEA0, 4), (0x80028FC0, 16), (0x80018284, 4), (0x800291FC, 8), (0x80021E80, 144), (0x800283A8, 124),  # menu highlight
            (0x80017B30, 4), (0x8001DD34, 4), (0x8002ACF0, 8), (0x8002CFCC, 4), (0x80049E6C, 35 * 32), (0x80011994 + 4 * 0x1D, 4),
            (textbank.CARD_NAME, textbank.VARIANTS * 32), (textbank.GLYPHS + vwf.BASE, textbank.VARIANTS * 2),
            (0x80049B4C, 0x80049E6C - 0x80049B4C),  # reel_full, panel_wrap and their neighbours, over kanji glyphs
            (textbank.GLYPHS + vwf.BASE - 2 * textbank.STORY_FIRST, 2 * textbank.STORY),
            (textbank.GLYPHS + vwf.BASE - 2 * textbank.VARIANT_FIRST, 2 * 8)]  # reel_full's glyphs
# (first writer, second writer): why both may change the same bytes
SHARED = {("font", "text bank"): "bank.asm replaces vwf.asm's hooks with ones that follow stubs",
          ("text bank", "market list"): "the right half's rows lie behind a stub, in the room its string left"}


def exe_spans():
    return [(at - vwf.BASE, size) for at, size in EXE_CODE]


def places(script, pictures, name, data):
    """{writer: [(offset, size)]} of the file `name`, from its original bytes."""
    exe = name == DISC.joinpath("SCPS_100.74").name
    key = textbank.EXE if exe else Path(name).stem if name.endswith(".BIN") else None
    out = {"pictures": [(at, gfx.decode(data, at)[3] - at) for at, _ in pictures.get(name, [])]}
    if exe:
        out["font"] = exe_spans() + [(vwf.FONT, 192 * 16)] + [(vwf.DISPATCH + 4 * b, 4) for b in range(32, 127)]
    bank = out["text bank"] = exe_spans() if exe else []
    if exe:
        out["event text"] = [(eventtext.DISPATCH, 4)]
    if key == eventtext.KEY:
        out["event text"] = [(at, room) for at, room, _ in script.strings(key)]
    elif key in script.banks:
        bank += [(at, room) for at, room, _ in script.strings(key)]
    if key:
        bank += [(m.start(), 8) for m in re.finditer(re.escape(textbank.CARD_COPY), data)]
    if key in textbank.POOLS:  # the name pools and the recorded pointers into them
        for row in script.banks[key]:
            if textbank.is_name(row):
                bank.append((int(row["id"].rsplit("_", 1)[1], 16), row["max"] + 4 & ~3))
                bank += [(slot, 4) for slot in textbank.name_slots(row, data, int(row["id"].rsplit("_", 1)[1], 16))]
    screen = insert.gear_places(data) if name.endswith(".BIN") else []
    if name.rsplit("/", 1)[-1] in insert.GEAR_FILES:  # DUEL's frame is in its data file
        screen = screen + insert.icon_places(data)
    out["gear screen"] = [(at, len(new)) for at, new in screen]
    if not key:
        return out
    out["window sizes"] = [(at, 4) for module, at, *_ in insert.WINDOWS if module == key] + [
        (at - BASE, 4) for module, at in insert.MEASURED if module == key]
    if key.startswith("DMAP"):
        words = np.frombuffer(data[:len(data) & ~3], "<u4")
        out["dungeon labels"] = [(4 * int(i), 4) for i in np.flatnonzero(words == insert.jal(insert.LABEL_SIZED))]
    out["sound values"] = [(m.start(), len(old)) for old, _ in insert.SOUND for m in re.finditer(re.escape(old), data)]
    out["patches"] = [(at, len(new)) for module, at, _, new in insert.PATCHES if module == key]
    out["reel names"] = [(at, len(new)) for at, new in insert.reel_places(data)]
    out["reel window"] = [(at, len(new)) for at, new in insert.reel_window_places(data, textbank.SYMBOLS)]
    if key in insert.GEAR_PAGE_MODULES:
        out["gear pages"] = [(at, len(new)) for at, new in insert.gear_page_places(data, textbank.SYMBOLS)]
    out["item lists"] = [(at, 4) for found in insert.item_list_places(data) for at in found]
    if key == "MAIN":
        out["market list"] = [(at, len(new)) for at, new in insert.MARKET_ROWS] + [
            (at, 4 * len(new)) for at, _, new in insert.MARKET_CODE]
    out["status header"] = [(data.find(old), len(old)) for (old, _), *_ in insert.FORMATS if old in data]
    out["page marks"] = [(at, len(new)) for at, new in insert.page_mark_places(data)]
    out["name rows"] = [(m.start(), len(old)) for old, _ in (insert.NAME_ROW, insert.GEAR_ROW)
                        for m in re.finditer(re.escape(old), data)]
    out["panel window"] = [(at, 4) for at in insert.panel_places(data)]
    if key in insert.CAPTIONERS:
        setter, epilogue, delay, _, _ = insert.caption_places(data)
        out["captions"] = [(setter, 44), (epilogue, 40), (delay, 4)]
    if key == "TITLE":  # the fire screen's title: its window and the glyph loop's start
        out["fire title"] = [(at, 4) for at, *_ in insert.FIRE_WINDOW] + [(insert.FIRE_LOOP[0], 16)]
    if key == "END":  # the credit roll's two packs are laid out again
        out["credit roll"] = [(start + 4, end - start - 4) for start, end in creditroll.PACKS]
    if key in nameentry.MODULES:
        out["name entry"] = nameentry.places(key, data)
    return out


def check_journal(log, originals, script, sizes):
    pictures, bad = pilot.pictures(), []
    allowed = {name: places(script, pictures, name, data) for name, data in originals.items()}
    writers = [None]  # byte -> number of the writer that last changed it, 0 none
    owner = {name: np.zeros(max(len(data), len(log.files[name])), np.uint16) for name, data in originals.items()}
    for writer, name, start, end, _, new in log.writes:
        before = len(originals[name])
        if start >= before:  # growth: only a module's text, once, exactly the bank and its alignment
            key = Path(name).stem
            grower, want = "text bank", (before + 3 & ~3) - before + sizes.get(key, -1 << 30)
            if key == eventtext.KEY:
                grower, want = "event text", eventtext.REGION - before
            if writer != grower or start != before or end - start != want:
                bad.append(f"{name}: {writer} grew the file by {end - start} bytes at {start:#x}")
            continue
        inside = np.zeros(end - start, bool)
        for at, size in allowed[name].get(writer, []):
            inside[max(at - start, 0):max(at + size - start, 0)] = True
        final = np.frombuffer(log.files[name], np.uint8, end - start, start)
        changed = np.frombuffer(originals[name][start:end], np.uint8) != final
        outside = np.flatnonzero(~inside & (np.frombuffer(new[:end - start], np.uint8) !=
                                            np.frombuffer(originals[name][start:end], np.uint8)) & changed)
        if len(outside):
            bad.append(f"{name}: {writer} wrote {len(outside)} bytes outside its places, first {start + outside[0]:#x}")
        if writer not in writers:
            writers.append(writer)
        span = owner[name][start:end]
        for first in np.unique(span):
            if first and writers[first] != writer and (writers[first], writer) not in SHARED:
                bad.append(f"{name}: {writer} overwrote {writers[first]} at {start + int(np.argmax(span == first)):#x}")
        span[:] = writers.index(writer)
    return bad


def stage(tmp):
    """Run the build's edits on a copy in tmp; returns (problems, the journal, the copy's disc and dat folders)."""
    disc, dat = tmp / "disc", tmp / "dat"
    (disc / "ORECD").mkdir(parents=True)
    shutil.copy(DISC / "SCPS_100.74", disc)
    shutil.copy(DISC / "ORECD/FACE.STD", disc / "ORECD")
    shutil.copy(DISC / "ORECD/MARS.STR", disc / "ORECD")
    shutil.copytree(DAT, dat)
    log = journal.Journal()
    insert.stage(disc / "SCPS_100.74", dat, log)
    original = (DISC / "SCPS_100.74").read_bytes()
    originals = {name: original if name == "SCPS_100.74" else (DAT / name).read_bytes() for name in log.files}
    table = (disc / "SCPS_100.74").read_bytes()
    sizes = {module: unpack_from("<I", table, textbank.TABLE + 12 * i + 4)[0]
             for i, module in enumerate(textbank.MODULES)}
    bad = check_journal(log, originals, textbank.Script(original), sizes)
    # nothing outside the journal's files may change, and the two files outside the archives only where redrawn
    for path in sorted(p for p in DAT.glob("*/*") if p.is_file()):
        name = f"{path.parent.name}/{path.name}"
        if name not in log.files and (dat / name).read_bytes() != path.read_bytes():
            bad.append(f"{name}: changed outside the journal")
    records = [((gfx_faces.FIRST + int(n[1:])) * gfx_faces.RECORD, gfx_faces.RECORD) for n, *_ in gfx_faces.table()]
    movie = (DISC / "ORECD/MARS.STR").read_bytes()
    frames = []  # the user data of the redrawn frames' video sectors
    for at in range(0, len(movie), marsmovie.SECTOR):
        magic, kind, _, _, number = unpack_from("<4HI", movie, at + 8)
        if (magic, kind) == (0x160, 0x8001) and marsmovie.FIRST <= number <= marsmovie.LAST:
            frames.append((at + 8, 2048))
    for name, spans in (("FACE.STD", records), ("MARS.STR", frames)):
        before, after = (DISC / "ORECD" / name).read_bytes(), (disc / "ORECD" / name).read_bytes()
        if len(before) != len(after):
            bad.append(f"{name}: size changed")
            continue
        changed = np.frombuffer(before, np.uint8) != np.frombuffer(after, np.uint8)
        for at, size in spans:
            changed[at:at + size] = False
        if changed.any():
            bad.append(f"{name}: {changed.sum()} bytes changed outside the redraws")
    print(f"{len(log.writes)} writes in {len(log.files)} files journalled")
    return bad, log, disc, dat


def number(raw):
    """textbank.digits backwards."""
    n = 0
    for byte in raw:
        n = n * 254 + byte - (1 if byte < 0x25 else 2)
    return n


def check_pictures(leaf):
    """Every redraw, decoded from the disc's files, equals the approved picture."""
    bad, count = [], 0
    for name, spots in pilot.pictures().items():
        data = leaf(name)
        for at, raw in spots:
            want, got = gfx.decode(raw, 0), gfx.decode(data, at)
            count += 1
            if any(not np.array_equal(a, b) for a, b in zip(want[:3], got[:3])):
                bad.append(f"{name} {at:#x}: the picture on the disc is not the approved redraw")
    end = leaf("ORE3/END.BIN")
    original = (DAT / "ORE3/END.BIN").read_bytes()
    strips = creditroll.strips()
    for start, _ in creditroll.PACKS:
        count_ = unpack_from("<H", original, start)[0]
        old = unpack_from(f"<{count_}I", original, start + 4)
        new = unpack_from(f"<{count_}I", end, start + 4)
        for a, b in zip(old, new):
            raw = strips.pop(start + a, None)
            if raw is None:
                continue
            count += 1
            if bytes(end[start + b:start + b + len(raw)]) != raw:
                bad.append(f"END.BIN: credit strip {start + a:#x} is not the approved redraw")
    if strips:
        bad.append(f"END.BIN: {len(strips)} credit strips in no pack")
    print(f"{count} pictures and credit strips compared")
    return bad


def check_strings(leaf, exe, log):
    """Follow every translated string's place on the disc as the game does, and compare with the composed English."""
    script = textbank.Script((DISC / "SCPS_100.74").read_bytes())
    textbank.hooks(bytearray((DISC / "SCPS_100.74").read_bytes()))
    later = {}  # bytes a later step rewrote on purpose (name rows' columns)
    for writer, name, start, end, *_ in log.writes:
        if writer not in ("font", "pictures", "text bank", "event text"):
            later.setdefault(name, []).append((start, end))
    files = {path.stem: f"{path.parent.name}/{path.name}" for path in DAT.glob("*/*.BIN")
             if path.stem in script.banks}
    bad, followed, checked = [], 0, {eventtext.KEY}
    events = leaf(files[eventtext.KEY])
    for at, room, raw in script.strings(eventtext.KEY):
        followed += 1
        if eventtext.unpack(events, at) != raw:
            bad.append(f"{eventtext.KEY}_{at:06X} does not unpack to its English")
    if unpack_from("<I", exe, eventtext.DISPATCH)[0] != BASE + eventtext.END or len(events) != eventtext.REGION:
        bad.append("code 1E does not lead to the routine behind DEVMOD")
    for i, module in enumerate(textbank.MODULES):
        source, size, _ = unpack_from("<III", exe, textbank.TABLE + 12 * i)
        if module not in files:
            continue
        own = leaf(files[module])
        bank = own[source - BASE:source - BASE + size] if size else b""
        keys = [EXE, *textbank.UNDER.get(module, textbank.OVERLAYS.get(module, ())), module]
        for key in keys:
            checked.add(key)
            name = EXE if key == EXE else files[key]
            data = exe if key == EXE else leaf(name)
            base = vwf.BASE if key == EXE else BASE
            for at, room, raw in script.strings(key):
                followed += 1
                if any(start < at + room and at < end for start, end in later.get(name, [])):
                    continue
                head = data[at:at + 5]
                if len(raw) <= room:
                    got = data[at:at + len(raw)]
                elif head[0] == 0x1A:
                    got = bank[4 * number(head[1:3]):][:len(raw)]
                elif head[0] == 0x1B:
                    where = 0x80000000 + number(head[1:4]) - base
                    got = data[where:where + len(raw)]
                else:
                    got = None
                if got != raw:
                    bad.append(f"{module}: {key}_{at:06X} does not reach its English")
    bad += [f"{key}: its translated strings are in no module's text" for key in sorted(set(script.banks) - checked)
            if script.strings(key)]
    for key in textbank.POOLS:
        data = leaf(files[key])
        original = (DAT / files[key]).read_bytes()
        for row in script.banks[key]:
            if not textbank.is_name(row):
                continue
            source = script.by_id[row["same"]] if row.get("same") and not row["en"] else row
            want = namecode.encode(source["en"]) + b"\0"
            for slot in textbank.name_slots(row, original, int(row["id"].rsplit("_", 1)[1], 16)):
                followed += 1
                where = unpack_from("<I", data, slot)[0] - BASE
                if data[where:where + len(want)] != want:
                    bad.append(f"{key}: the name pointer at {slot:#x} does not reach {source['en']!r}")
    print(f"{followed} string places followed")
    return bad


def jp_left(path):
    """[(offset, what, text)] of the skill's jp_left.py: `what` is the run's size ("12B") or "spaced". Every run of the
    file counts, changed by the build or not."""
    run = subprocess.run([sys.executable, "-X", "utf8", SCRIPTS / "jp_left.py", path, "--sjis", "--limit", "0"],
                         capture_output=True, text=True, encoding="utf8", stdin=subprocess.DEVNULL)
    lines = run.stdout.strip().splitlines()
    if not lines or "Japanese runs" not in lines[-1]:
        raise ValueError(f"jp_left.py {path}: {run.stdout}{run.stderr}")
    out = []
    for line in lines[:-1]:
        found = re.match(r"\s*0x(\w+)\s+(?:(\d+B)|(spaced), every \d+B)\s+(.*?)(\s+<- 0x.*)?$", line)
        if not found:
            raise ValueError(f"jp_left.py {path}: unread line {line!r}")
        out.append((int(found[1], 16), found[2] or found[3], found[4].strip()))
    return out


def reached(name, data, addresses):
    """leftover.py's pass: what `addresses`, read from the built files, and the script's rows lead to in `data`. The EXE
    from textbank.HI on lies under the modules and is never shown."""
    exe = name == "SCPS_100.74"
    key = textbank.EXE if exe else Path(name).stem
    starts = {address - textrefs.base(key) for address in addresses}
    starts |= {at for at in rows(key) if not leftover.in_name(data, at)}  # the name pools were laid out again
    return leftover.found(data, {at for at in starts if not exe or at < textbank.HI})


def rows(key):
    """Where the script's strings began in the original file."""
    script = ROOT / f"script/{key}.json"
    if not script.exists():
        return set()
    return {int(r["id"].rsplit("_", 1)[1], 16) for r in json.loads(script.read_text(encoding="utf8"))}


def packed(name, data):
    """[(start, end)] of the event text in a built DEVMOD: codes, not characters. check_strings unpacks every line."""
    pieces = []
    if Path(name).stem == eventtext.KEY and len(data) == eventtext.REGION:
        for at in rows(eventtext.KEY):
            if data[at] == eventtext.CODE:
                eventtext.unpack(data, at, pieces)
    return pieces


def reviewed_runs():
    """docs/jp-left.tsv: {(file, offset, size, first SHOWN characters): why}."""
    with (ROOT / "docs/jp-left.tsv").open(encoding="utf8", newline="") as table:
        return {(r["file"], int(r["offset"], 16), r["size"], r["text"]): r["why it stays"]
                for r in csv.DictReader(table, delimiter="\t", quoting=csv.QUOTE_NONE)}


SHOWN = 40  # characters of a run the list quotes (the kanji board's tables are thousands long)


def unreviewed(found, reviewed):
    """Every run {(file, offset, size, text)} found must have its own reviewed line, and every line its run."""
    keys = {(name, at, what, text[:SHOWN]) for name, at, what, text in found}
    ok = {key for key, why in reviewed.items() if why}
    return ([f"{name}: unreviewed Japanese at {at:#x} ({what}) {text!r}" for name, at, what, text in sorted(keys - ok)]
            + [f"docs/jp-left.tsv: nothing matches {name} {at:#x} {text!r}"
               for name, at, what, text in sorted(set(reviewed) - keys)])


def japanese_runs(paths):
    """Every run in the files {name: path} as they are; nothing is looked up in the original disc. Any program may
    point into the EXE, so its strings are reached from all of them."""
    data = {name: path.read_bytes() for name, path in paths.items()}
    targets = {name: leftover.targets(raw) for name, raw in data.items()}
    everything = set().union(*targets.values())
    with ThreadPoolExecutor(8) as pool:
        prose = dict(zip(paths, pool.map(jp_left, paths.values())))
    found = set()
    for name, raw in data.items():
        runs = prose[name] + reached(name, raw, everything if name == "SCPS_100.74" else targets[name])
        codes = packed(name, raw)
        found |= {(name, *run) for run in runs if not any(start <= run[0] < end for start, end in codes)}
    return sorted(found)


def check_japanese(paths):
    """Japanese in a built program file, against the reviewed list."""
    found = japanese_runs(paths)
    print(f"{len(paths)} program files scanned, {len(found)} Japanese runs")
    return unreviewed(found, reviewed_runs())


def files_under(folder, pattern="**/*"):
    return {p.relative_to(folder).as_posix(): p for p in Path(folder).glob(pattern) if p.is_file()}


def compare(built, expected, what):
    """built: {name: path}, expected: {name: bytes}. A file missing, added or different is a problem."""
    bad = [f"{what} {name}: not on the built disc" for name in sorted(set(expected) - set(built))]
    bad += [f"{what} {name}: the original disc has no such file" for name in sorted(set(built) - set(expected))]
    for name in sorted(set(built) & set(expected)):
        got, want = built[name].read_bytes(), expected[name]
        if name == "ORECD/MARS.STR" and len(got) == len(want):  # mkpsxiso rewrites each sector's EDC/ECC
            got, want = (b"".join(raw[at:at + 8 + 2048] for at in range(0, len(raw), marsmovie.SECTOR))
                         for raw in (got, want))
        if got != want:
            bad.append(f"{what} {name}: the built disc does not hold what it should (rebuild?)")
    return bad


def expected_disc(disc, dat):
    """What the built disc's files and archive leaves must be: the original's, with what the stage wrote."""
    files = {}
    for name, path in files_under(DISC).items():
        staged = disc / name
        files[name] = (staged if staged.exists() else path).read_bytes()
    for arc in oredat.ARCHIVES:
        files[f"ORECD/{arc}.DAT"] = oredat.repack(files[f"ORECD/{arc}.DAT"], dat / arc)
    return files, {name: path.read_bytes() for name, path in files_under(dat, "*/*").items()}


def check_boxes(tmp):
    """Every translated string's box has a measured row and shot (widths are batches.py check's, in pixels)."""
    script = textbank.Script((DISC / "SCPS_100.74").read_bytes())
    text = []
    for rows in script.banks.values():
        for row in rows:
            if row["en"] and engtext.shown(row):
                for n, box in enumerate(engtext.row_boxes(row)):
                    jp = engtext.view(row).replace("\t", " ")
                    en = row["en"].replace("\t", " ")
                    text.append(f"{row['id']}#{n}\t{box}\t{jp}\t{en}")
    (tmp / "text.tsv").write_text("\n".join(text) + "\n", encoding="utf8")
    boxes = [line if line.startswith("#") else "\t".join([(f := line.split("\t"))[0], "px", *f[2:]])
             for line in (ROOT / "docs/boxes.tsv").read_text(encoding="utf8").splitlines()]
    # the stat panels' labels are no marker group (a lone 16 px kanji each): their shot is the status screen's
    boxes.append("panel\tpx\t36\twork/qa/marker/tour/menu_family.png\tstat labels of the status and battle panels")
    (tmp / "boxes.tsv").write_text("\n".join(boxes) + "\n", encoding="utf8")
    run = subprocess.run([sys.executable, "-X", "utf8", SCRIPTS / "boxes.py", tmp / "text.tsv",
                          tmp / "boxes.tsv", "--root", ROOT], capture_output=True, text=True, encoding="utf8")
    print(f"boxes.py: {len(text)} strings, exit {run.returncode}")
    return [] if run.returncode == 0 else ["boxes.py:\n" + run.stdout + run.stderr]


def check_disc(cue, tmp, log, disc, dat):
    out = tmp / "built"
    out.mkdir()
    subprocess.run([DUMP, "-x", "disc", "-s", "disc.xml", cue], cwd=out, check=True, stdout=subprocess.DEVNULL)
    oredat.unpack(out / "dat", out / "disc/ORECD")
    files, leaves = expected_disc(disc, dat)
    bad = compare(files_under(out / "disc"), files, "file")
    bad += compare(files_under(out / "dat", "*/*"), leaves, "archive entry")
    if set(leaves) != set(files_under(DAT, "*/*")):
        bad.append("the stage added or removed an archive entry")
    print(f"{len(files)} files and {len(leaves)} archive entries of the built disc compared")

    def leaf(name):
        return (out / "disc" / name if name == "SCPS_100.74" else out / "dat" / name).read_bytes()

    exe = leaf("SCPS_100.74")
    bad += check_pictures(leaf)
    bad += check_strings(lambda name: exe if name == textbank.EXE else leaf(name), exe, log)
    programs = {name: out / "dat" / name for name in leaves if name.endswith(".BIN")}
    programs["SCPS_100.74"] = out / "disc/SCPS_100.74"
    bad += check_japanese(programs)
    return bad


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--disc", type=Path, help="the built .cue, to verify what is on it")
    disc_path = args.parse_args().disc
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="writes-") as folder:
        tmp = Path(folder)
        bad, log, disc, dat = stage(tmp)
        bad += check_boxes(tmp)
        if disc_path:
            bad += check_disc(disc_path.resolve(), tmp, log, disc, dat)
    print("\n".join(bad))
    print(f"{len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
