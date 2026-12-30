"""Phase 6 pilot disc: a sample of the real English and the redrawn pictures, seen in the game from a cold boot.

    python -X utf8 tools/pilot.py build     build/pilot/oreshika_en.cue
    python -X utf8 tools/pilot.py shots     cold boots; frames in work/qa/pilot/<scene>/, one sheet each (needs the build)

It answers "do the script format, the font and the pictures work in the game", not "does everything fit" (phase 7):
  text      every line of SCENES, composed as phase 7 will, placed in its own slot or moved into the slot of a line that
            these scenes don't show (DONORS); all pointers to it follow. Other text stays Japanese.
  pictures  every redrawn one except the credits, in its own place: the palette behind it does not move.
  font      tools/vwf.py install.
Not a base for the real build: donor lines are destroyed. What the shots showed: docs/re/pilot.md.
"""
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import cache
from pathlib import Path
from struct import pack_into, unpack_from

from PIL import Image

import build
import engtext
import gfx
import scenes
import vwf
from jpcodec import Codec

ROOT = build.ROOT
OUT = ROOT / "build/pilot"
QA = ROOT / "work/qa/pilot"
# bank -> the functions (script/scenes.tsv) whose lines go in; OPEN's are Genta and Orin's voiced talk before the movie,
# MAIN's is Itsuka's greeting in the home dialogue box
SCENES = {
    "OPEN": ["f00C044", "f00C700", "f00CCA8", "f00D418", "v00F0DC"],
    "MAIN": ["f027140"],
}
# scene -> (warp, extra buttons, frames, first frame of the sheet)
SHOTS = {
    "prologue": ("prologue", "", 20000, 6000),  # up to the first battle; any circle skips the whole prologue
    "home": ("home_first", "300 -;" + "6 circle;200 -;" * 12, 8600, 5200),
    "menu": ("home", "800 -;6 cross;150 -", 6800, 5600),
    "cards": ("world_map", "600 -;10 down;250 -;6 circle;500 -", 6800, 5400),
    "cards2": ("world_map", "600 -;10 right;250 -;6 circle;500 -", 6800, 5400),
    "cards3": ("world_map", "600 -;10 left;250 -;6 circle;500 -", 6800, 5400),
}


def rows_of(bank):
    return json.loads((ROOT / f"script/{bank}.json").read_text(encoding="utf8"))


def text(bank, data, codec):
    """Write the sample's lines into a module image. Returns (in place, moved)."""
    base, rows = scenes.load_base(bank), rows_of(bank)
    wanted = {r[0] for r in scenes.load()[bank] if r[1] in SCENES[bank]}
    slots, todo, stayed = [], [], 0
    for row in rows:
        at, room = int(row["id"].rsplit("_", 1)[1], 16), row["max"] + 1
        if row["id"] in wanted:
            raw = codec.encode(engtext.compose(row, engtext.row_boxes(row), row["en"]), row["kind"] == "sjis")
            if len(raw) <= room:
                data[at:at + room] = raw.ljust(room, b"\0")
                stayed += 1
            else:
                todo.append((row, raw))
                slots.append([at, room])
        elif row["kind"] == "text" and row["ptr"] and engtext.shown(row):
            slots.append([at, room])
    joined = []  # neighbouring slots, up to three padding bytes apart, make one longer slot
    for slot in sorted(slots):
        if joined and slot[0] - sum(joined[-1]) < 4:
            joined[-1][1] = sum(slot) - joined[-1][0]
        else:
            joined.append(slot)
    for row, raw in sorted(todo, key=lambda t: -len(t[1])):
        slot = min((s for s in joined if s[1] >= len(raw)), key=lambda s: s[1], default=None)
        if not slot:
            raise ValueError(f"{row['id']}: no slot of {len(raw)} bytes in {bank}")
        at = slot[0]
        data[at:at + len(raw)] = raw
        slot[0], slot[1] = at + len(raw), slot[1] - len(raw)
        old = base + int(row["id"].rsplit("_", 1)[1], 16)
        for p in row["ptr"]:
            where = int(p[1:], 16)
            if p[0] != "p" or unpack_from("<I", data, where)[0] != old:
                raise ValueError(f"{row['id']}: pointer {p} is not a plain word to it")
            pack_into("<I", data, where, base + at)
    return stayed, len(todo)


def packed(row):
    return gfx.pack(row, Image.open(gfx.english(row)))


PACKED = ROOT / "work/cache/pictures"  # packing takes half of a build: kept by picture, manifest row and packer


@cache
def packer():
    return b"".join((ROOT / "tools" / name).read_bytes() for name in ("gfx.py", "lzx.py", "pilot.py"))


def kept(row):
    return PACKED / hashlib.sha1(packer() + repr(sorted(row.items())).encode() + Path(gfx.english(row)).read_bytes()).hexdigest()


def packs(rows):
    """The packed pictures of these manifest rows, from the cache where they have not changed."""
    files = [kept(row) for row in rows]
    todo = [(row, file) for row, file in zip(rows, files) if not file.exists()]
    if todo:
        PACKED.mkdir(parents=True, exist_ok=True)
        with ProcessPoolExecutor(6) as pool:
            for (_, file), raw in zip(todo, pool.map(packed, [row for row, _ in todo], chunksize=4)):
                part = file.with_suffix(f".{os.getpid()}")  # another build may write the same one now
                part.write_bytes(raw)
                part.replace(file)
    return [file.read_bytes() for file in files]


def pictures():
    """{file: [(offset, packed picture)]} of every redrawn picture and its copies."""
    waived, places = gfx.keep(), {}
    rows = [r for r in gfx.manifest() if r["group"] != "credits" and r["name"] not in waived]
    for row, raw in zip(rows, packs(rows)):
        places.setdefault(row["file"], []).append((row["offset"], raw))
        for copy in row["copies"].split(";"):
            if copy not in ("", "-"):
                name, offset = copy.split(":")
                places.setdefault(name, []).append((int(offset, 16), raw))
    return places


def place(data, spots):
    for offset, raw in spots:
        room = gfx.decode(data, offset)[3] - offset
        if len(raw) > room:
            raise ValueError(f"picture at {offset:#x}: {len(raw)} bytes, room for {room}")
        data[offset:offset + len(raw)] = raw


def stage(exe, dat):
    codec, spots = Codec(exe.read_bytes()), pictures()
    count = sum(map(len, spots.values()))
    image = bytearray(exe.read_bytes())
    vwf.install(image)
    place(image, spots.pop(exe.name, []))
    exe.write_bytes(image)
    for path in sorted(p for p in dat.glob("*/*") if p.is_file()):
        source = path.read_bytes()
        data = bytearray(source)
        if path.suffix == ".BIN" and path.stem in SCENES:
            print(path.stem, "%d lines in place, %d moved" % text(path.stem, data, codec))
        place(data, spots.pop(f"{path.parent.name}/{path.name}", []))
        if len(data) != len(source):
            raise ValueError(f"{path.name} changed size")
        if data != source:
            path.write_bytes(data)
    if spots:
        raise ValueError(f"no such files: {sorted(spots)}")
    print(f"{count} pictures placed")


def shoot(name):
    warp, press, frames, first = SHOTS[name]
    args = [sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", str(OUT / "oreshika_en.cue"), "--out", str(QA / name),
            "--script", "tools/debug/warp.lua", "--var", f"SCENE='{warp}'", "--frames", str(frames), "--sheet",
            "--shots", ",".join(map(str, range(first, frames, 100)))]
    if press:
        args += ["--var", f"PRESS='{press}'"]
    run = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace")
    return name, run.returncode, (run.stdout + run.stderr).strip().splitlines()[-4:]


def main(argv):
    if argv == ["build"]:
        build.build(OUT, stage)
    elif argv[:1] == ["shots"]:
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(shoot, argv[1:] or SHOTS))
        for name, code, tail in results:
            print(name, "ok" if not code else f"exit {code}", *tail, sep="\n  ")
        return any(code for _, code, _ in results)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
