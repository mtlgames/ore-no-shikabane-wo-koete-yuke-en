"""Rebuild from a fresh disc extraction, optionally applying staged edits."""
import argparse
import hashlib
import subprocess
import tempfile
from pathlib import Path

import check_rom
import oredat

ROOT = check_rom.ROOT
SOURCE = ROOT / "rom" / "Ore no Shikabane wo Koete Yuke (Japan).bin"
TOOLS = ROOT / "tools" / "mkpsxiso" / "mkpsxiso-2.30-win64"


def verify(original, rebuilt):
    """Compare every raw sector, reporting the first mismatch even for a truncated image."""
    digest = hashlib.sha1()
    pos = 0
    with original.open("rb") as src, rebuilt.open("rb") as dst:
        while True:
            a, b = src.read(1024 * 1024), dst.read(1024 * 1024)
            if a != b:
                pos += next((i for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]), min(len(a), len(b)))
                raise ValueError(f"disc mismatch at byte {pos} (LBA {pos // 2352}, offset {pos % 2352})")
            if not b:
                break
            digest.update(b)
            pos += len(b)
    print(f"Byte-identical: {pos} bytes, SHA-1 {digest.hexdigest()}")


def build(output, edit=None):
    check_rom.check()
    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work, prefix="build-") as tmp:
        stage = Path(tmp)
        # Keep the XML paths relative to the staging directory, independent of work/disc.
        subprocess.run([TOOLS / "dumpsxiso.exe", "-x", "disc", "-s", "disc.xml", SOURCE.with_suffix(".cue")],
                       cwd=stage, check=True, stdout=subprocess.DEVNULL)
        archives = stage / "disc" / "ORECD"
        dat = stage / "dat"
        oredat.unpack(dat, archives)
        if edit:
            edit(stage / "disc" / "SCPS_100.74", dat)
        for arc in oredat.ARCHIVES:
            path = archives / f"{arc}.DAT"
            original = path.read_bytes()
            packed = oredat.repack(original, dat / arc)
            if not edit and packed != original:
                raise ValueError(f"{path.name} did not roundtrip")
            path.write_bytes(packed)
            print(f"{path.name}: {len(oredat.entries(original))} entries")

        image = stage / "oreshika_en.bin"
        cue = image.with_suffix(".cue")
        subprocess.run([TOOLS / "mkpsxiso.exe", "-y", "-o", image.name, "-c", cue.name, "disc.xml"],
                       cwd=stage, check=True, stdout=subprocess.DEVNULL)
        if not edit:
            verify(SOURCE, image)
        output.mkdir(parents=True, exist_ok=True)
        image.replace(output / image.name)
        cue.replace(output / cue.name)
        print(output / cue.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity", action="store_true", help="test the unmodified build in build/identity/")
    parser.add_argument("--out", type=Path, help="write the image here instead of build/ (tests/test_disc.py)")
    args = parser.parse_args()
    if args.identity:
        build(args.out or ROOT / "build" / "identity")
    else:
        import insert  # imports this module
        build(args.out or ROOT / "build", insert.stage)
