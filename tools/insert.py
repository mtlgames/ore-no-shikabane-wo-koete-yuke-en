"""The English build's edits to a fresh disc tree: proportional font, script, redrawn pictures."""
import pilot
import textbank
import vwf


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
    exe.write_bytes(image)
    for path, data in modules.items():
        if data != sources[path]:
            path.write_bytes(data)
    print(f"{count} pictures placed; text banks (KB): "
          + ", ".join(f"{k} {v / 1024:.1f}" for k, v in sorted(sizes.items())))

