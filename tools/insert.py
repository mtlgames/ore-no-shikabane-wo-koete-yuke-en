"""The English build's edits to a fresh disc tree: proportional font, script, redrawn pictures, window sizes."""
from struct import pack_into, unpack_from

import gfx_faces
import pilot
import textbank
import vwf


# Immediates of window sizes the game's code holds: (module, file offset, the original instruction, the new one)
WINDOWS = [
    ("MAIN", 0x215D4, 0x24060070, 0x240600B0),  # home command menu: 112 -> 176 px wide
]


def widen(modules):
    for name, at, old, new in WINDOWS:
        paths = [p for p in modules if p.stem == name]
        for path in paths:
            if unpack_from("<I", modules[path], at)[0] != old:
                raise ValueError(f"{name} {at:#x}: not the expected instruction")
            pack_into("<I", modules[path], at, new)
        if not paths:
            raise ValueError(f"no module {name}")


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
    faces = exe.parent / "ORECD" / "FACE.STD"  # the courtesan prints' name plates, outside the archives
    faces.write_bytes(gfx_faces.patched(faces.read_bytes()))
    exe.write_bytes(image)
    for path, data in modules.items():
        if data != sources[path]:
            path.write_bytes(data)
    print(f"{count} pictures placed; text banks (KB): "
          + ", ".join(f"{k} {v / 1024:.1f}" for k, v in sorted(sizes.items())))

