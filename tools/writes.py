"""Does the English build change only what it means to? Runs the build's edit stage on a copy of the disc files and
compares: every changed byte must lie in a translated string's place, a redrawn picture's old place, the font, a hook,
a widened window or, for a module, past its old end (its text bank).

    python -X utf8 tools/writes.py          exit 0 when nothing else changed (needs work/disc and work/dat)
"""
import re
import shutil
import sys
import tempfile
from pathlib import Path
from struct import unpack_from

import numpy as np

import creditroll
import gfx
import gfx_faces
import insert
import marsmovie
import nameentry
import pilot
import textbank
import vwf

ROOT = Path(__file__).resolve().parents[1]
DISC, DAT = ROOT / "work/disc", ROOT / "work/dat"
# code and tables the hooks replace, as addresses: tools/asm/vwf.asm and tools/asm/bank.asm
EXE_CODE = [(0x80011994 + 4 * 0x1A, 8), (0x8001EB94, 8), (0x8001B2F4, 0x8001B5B4 - 0x8001B2F4), (0x8001B5E8, 4), (0x80017B30, 4),
            (0x8001DD34, 4), (0x8002ACF0, 8), (0x80049E6C, 35 * 32), (0x80011994 + 4 * 0x1D, 4),
            (textbank.CARD_NAME, textbank.VARIANTS * 32), (textbank.GLYPHS + vwf.BASE, textbank.VARIANTS * 2),
            (0x80049E6C - textbank.STORY * 32, textbank.STORY * 32),  # panel_wrap and its glyphs' list entries
            (textbank.GLYPHS + vwf.BASE - 2 * textbank.STORY_FIRST, 2 * textbank.STORY)]


def allowed_exe(data):
    spans = [(at - vwf.BASE, size) for at, size in EXE_CODE]
    spans.append((vwf.FONT, 192 * 16))
    spans += [(vwf.DISPATCH + 4 * b, 4) for b in range(32, 127)]
    return spans


def stray(before, after, spans, grows=False):
    """Offsets that changed outside spans; a file may only grow where `grows` says so."""
    if len(after) != len(before) and not (grows and len(after) > len(before)):
        return [min(len(before), len(after))]
    changed = np.frombuffer(before, np.uint8) != np.frombuffer(after[:len(before)], np.uint8)
    for at, size in spans:
        changed[at:at + size] = False
    return np.flatnonzero(changed).tolist()


def main():
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="writes-") as tmp:
        disc, dat = Path(tmp) / "disc", Path(tmp) / "dat"
        (disc / "ORECD").mkdir(parents=True)
        shutil.copy(DISC / "SCPS_100.74", disc)
        shutil.copy(DISC / "ORECD/FACE.STD", disc / "ORECD")
        shutil.copy(DISC / "ORECD/MARS.STR", disc / "ORECD")
        shutil.copytree(DAT, dat)
        insert.stage(disc / "SCPS_100.74", dat)

        original = (DISC / "SCPS_100.74").read_bytes()
        script, pictures = textbank.Script(original), pilot.pictures()

        def spans(name, key, data):
            out = [(at, gfx.decode(data, at)[3] - at) for at, _ in pictures.get(name, [])]
            if key in script.banks:
                out += [(at, room) for at, room, _ in script.strings(key)]
            out += [(at - textbank.BASE, 4) for module, at in insert.MEASURED if module == key]
            if key and key.startswith("DMAP"):
                sized = insert.jal(insert.LABEL_SIZED).to_bytes(4, "little")
                out += [(at, 4) for at in range(0, len(data), 4) if data[at:at + 4] == sized]
            if key:
                out += [(m.start(), len(old)) for old, _ in insert.SOUND for m in re.finditer(re.escape(old), data)]
            if key:
                out += [(m.start(), 8) for m in re.finditer(re.escape(textbank.CARD_COPY), data)]
            if name.rsplit("/", 1)[-1] in insert.GEAR_FILES:
                out += [(at, 4) for at, _ in insert.icon_places(data)]
            at = data.find(insert.HEADER[0]) if key else -1
            if at >= 0:
                out.append((at, len(insert.HEADER[0])))
            if key in textbank.POOLS:  # the name pools and the pointers into them
                rows = [(int(r["id"].rsplit("_", 1)[1], 16), r["max"]) for r in script.banks[key] if textbank.is_name(r)]
                pointers = {(textbank.BASE + at).to_bytes(4, "little") for at, _ in rows}
                out += [(at, size + 4 & ~3) for at, size in rows]
                out += [(at, 4) for at in range(0, len(data) - 3, 4) if data[at:at + 4] in pointers]
            if key == "END":  # the credit roll's two packs are laid out again
                out += [(start + 4, (end or len(data)) - start - 4) for start, end in creditroll.PACKS]
            if key in insert.CAPTIONERS:
                setter, epilogue, delay, _, _ = insert.caption_places(data)
                out += [(setter, 44), (epilogue, 40), (delay, 4)]
            if key in nameentry.MODULES:
                out += nameentry.places(key, data)
            out += [(at, len(new)) for module, at, _, new in insert.PATCHES if module == key]
            if key:  # the battle panel: its name row and its window's width
                out += [(m.start(), 8) for m in re.finditer(re.escape(insert.NAME_ROW[0]), data)]
                out += [(at, 4) for at in insert.panel_places(data)]
                out += [(m.start(), 5) for m in re.finditer(re.escape(insert.GEAR_ROW[0]), data)]
            if key:
                out += [(at, 4) for places in insert.item_list_places(data) for at in places]
                out += [(at, len(new)) for at, new in insert.reel_places(data) + insert.gear_places(data)]
            if key == "TITLE":  # the fire screen's title: its window and the glyph loop's start
                out += [(at, 4) for at, *_ in insert.FIRE_WINDOW] + [(insert.FIRE_LOOP[0], 16)]
            return out + [(at, 4) for module, at, *_ in insert.WINDOWS if module == key]

        exe = DISC / "SCPS_100.74"
        results = {exe.name: stray(original, (disc / exe.name).read_bytes(),
                                   allowed_exe(original) + spans(exe.name, textbank.EXE, original))}
        for path in sorted(p for p in DAT.glob("*/*") if p.is_file()):
            name, before = f"{path.parent.name}/{path.name}", path.read_bytes()
            after = (dat / path.parent.name / path.name).read_bytes()
            key = path.stem if path.suffix == ".BIN" else None
            results[name] = stray(before, after, spans(name, key, before), grows=key in textbank.MODULES)
        faces = (DISC / "ORECD/FACE.STD").read_bytes()
        records = [((gfx_faces.FIRST + int(n[1:])) * gfx_faces.RECORD, gfx_faces.RECORD) for n, *_ in gfx_faces.table()]
        results["FACE.STD"] = stray(faces, (disc / "ORECD/FACE.STD").read_bytes(), records)
        movie = (DISC / "ORECD/MARS.STR").read_bytes()
        frames = []  # the user data of the redrawn frames' video sectors
        for at in range(0, len(movie), marsmovie.SECTOR):
            magic, kind, _, _, number = unpack_from("<4HI", movie, at + 8)
            if (magic, kind) == (0x160, 0x8001) and marsmovie.FIRST <= number <= marsmovie.LAST:
                frames.append((at + 8, 2048))
        results["MARS.STR"] = stray(movie, (disc / "ORECD/MARS.STR").read_bytes(), frames)

    bad = {name: hits for name, hits in results.items() if hits}
    for name, hits in bad.items():
        print(f"{name}: {len(hits)} bytes changed outside the allowed places, first at {[hex(h) for h in hits[:6]]}")
    print(f"{len(results)} files compared, {len(bad)} with stray writes")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
