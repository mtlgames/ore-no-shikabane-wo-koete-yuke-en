"""The English build's edits to a fresh disc tree: proportional font, script, redrawn pictures, window sizes."""
from struct import pack_into, unpack_from

import gfx_faces
import nameentry
import pilot
import textbank
import vwf


# Immediates of window sizes the game's code holds: (module, file offset, the original instruction, the new one)
WINDOWS = [
    ("MAIN", 0x215D4, 0x24060070, 0x240600B0),  # home command menu: 112 -> 176 px wide
    # the status screen's header (name, gender, age): 80 -> 96 px, up to the portrait
    *((name, at, 0x24060050, 0x24060060) for name, at in
      (("MAIN", 0x3A16C), ("CMDMOD", 0x6224), ("CMDMOD2", 0x6268), ("KOSIN", 0xDD70), ("YOSHI", 0x62F4))),
]
# The same header's format, a data row: name, column 16, gender. "Male" does not fit after column 16: the row takes the
# narrow font (code 04, one byte of the padding after it) and column 15, past the longest names.
HEADER = (b"\x0a\x14\x07\x10\x14\x0d\x20\x14\0\0", b"\x0a\x04\x14\x07\x0f\x14\x0d\x20\x14\0")
HEADERS = 5


STRLEN, MEASURE = 0x800418EC, 0x80049F90  # bank.asm's measure
# Calls of strlen that size a window, by module and address: they get the drawn width of the English instead.
MEASURED = [("MAIN", 0x800E98F8), ("TITLE", 0x800C35E0), ("MAIN2", 0x800C75A4),
            *((f"DMAP{i}", 0x80128DFC) for i in range(1, 10))]  # the dungeon location box


def jal(address):
    return 0x0C000000 | (address & 0x0FFFFFFF) >> 2


LABEL, LABEL_SIZED, ITSELF = 0x80128DF0, 0x80128E20, 0x80128E08  # DMAPn: place label(text) / (text, bytes)


def relabel(modules):
    """Some dungeon labels are drawn with the Japanese byte count in the code; let those measure the text too."""
    count = 0
    for path, data in modules.items():
        if not path.stem.startswith("DMAP") or path.suffix != ".BIN":
            continue
        for at in range(0, len(data) - 3, 4):
            if at != ITSELF - textbank.BASE and unpack_from("<I", data, at)[0] == jal(LABEL_SIZED):
                pack_into("<I", data, at, jal(LABEL))
                count += 1
    if not count:
        raise ValueError("no dungeon labels found")


def widen(modules):
    calls = [(name, address - textbank.BASE, jal(STRLEN), jal(MEASURE)) for name, address in MEASURED]
    for name, at, old, new in WINDOWS + calls:
        paths = [p for p in modules if p.stem == name and p.suffix == ".BIN"]
        for path in paths:
            if unpack_from("<I", modules[path], at)[0] != old:
                raise ValueError(f"{name} {at:#x}: not the expected instruction")
            pack_into("<I", modules[path], at, new)
        if not paths:
            raise ValueError(f"no module {name}")


# A table the extractor misses (the sound setting's values, in CMDMOD and its copies): 16x16 font, katakana. The
# English drops the 05 02 prefix, so it draws in the menu's proportional font like ON and OFF beside it.
SOUND = [(b"\x05\x02\xbd\xc3\xda\xb5\0\0", b"Stereo\0\0"), (b"\x05\x02\xd3\xc9\xd7\xd9\0\0", b"Mono\0\0\0\0")]


def sound_values(modules):
    for old, new in SOUND:
        hits = [data for path, data in modules.items() if path.suffix == ".BIN" and old in data]
        if not hits:
            raise ValueError("sound setting values not found")
        for data in hits:
            data[:] = data.replace(old, new)


def status_header(modules):
    old, new = HEADER
    hits = [data for path, data in modules.items() if path.suffix == ".BIN" and old in data]
    if len(hits) != HEADERS or any(data.count(old) != 1 for data in hits):
        raise ValueError(f"{len(hits)} status headers instead of {HEADERS}")
    for data in hits:
        at = data.find(old)
        data[at:at + len(new)] = new


def stage(exe, dat):
    spots = pilot.pictures()
    count = sum(map(len, spots.values()))
    image = bytearray(exe.read_bytes())
    vwf.install(image)
    pilot.place(image, spots.pop(exe.name, []))
    paths = sorted(p for p in dat.glob("*/*") if p.is_file())
    modules, sources = {}, {}
    for path in paths:
        name = f"{path.parent.name}/{path.name}"
        if path.suffix == ".BIN" or name in spots:
            sources[path] = path.read_bytes()
            modules[path] = bytearray(sources[path])
            pilot.place(modules[path], spots.pop(name, []))
    if spots:
        raise ValueError(f"no such files: {sorted(spots)}")
    sizes = textbank.install(image, modules)
    widen(modules)
    relabel(modules)
    sound_values(modules)
    status_header(modules)
    nameentry.patch(modules, textbank.SYMBOLS)
    faces = exe.parent / "ORECD" / "FACE.STD"  # the courtesan prints' name plates, outside the archives
    faces.write_bytes(gfx_faces.patched(faces.read_bytes()))
    exe.write_bytes(image)
    for path, data in modules.items():
        if data != sources[path]:
            path.write_bytes(data)
    print(f"{count} pictures placed; text banks (KB): "
          + ", ".join(f"{k} {v / 1024:.1f}" for k, v in sorted(sizes.items())))

