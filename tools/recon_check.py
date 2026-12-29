"""Phase-1 check: the recon notes exist and their main findings hold on the original disc.

    python -X utf8 tools/recon_check.py

Unpacks the disc into work/ first when that is missing. Exit 0 = pass.
"""
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUE = "rom/Ore no Shikabane wo Koete Yuke (Japan).cue"
NOTES = ("disc.md", "text.md", "graphics.md", "prior-work.md")


def run(*command):
    subprocess.run(command, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)


def main():
    run(sys.executable, "tools/check_rom.py")
    if not (ROOT / "work" / "disc" / "SCPS_100.74").exists():
        dumpsxiso = next((ROOT / "tools" / "mkpsxiso").rglob("dumpsxiso*"))
        run(str(dumpsxiso), "-x", "work/disc", "-s", "work/disc.xml", CUE)
    if not (ROOT / "work" / "dat" / "ORE3" / "TITLE.BIN").exists():
        run(sys.executable, "tools/oredat.py", "unpack", "work/dat")

    sys.path.append(str(ROOT / "tools"))
    import gametext
    import imgscan

    for name in NOTES:
        assert (ROOT / "docs" / "re" / name).stat().st_size > 200, name

    # Encoding: the new-game question, as shown on screen.
    title = (ROOT / "work" / "dat" / "ORE3" / "TITLE.BIN").read_bytes()
    text, _ = gametext.decode(title, 0x4940, gametext.tables())
    plain = "".join(c for c in _strip_controls(text) if c not in " \u3000")
    assert plain.startswith("最初に性別を教えてください\\nあなたは大和撫子（女性）"), plain

    # Pointers: the module base makes TITLE.BIN words land on the new-game question.
    words = struct.unpack("<%dI" % (len(title) // 4), title[: len(title) // 4 * 4])
    assert 0x800B79F0 + 0x4940 in words, "no pointer to the question"

    # Graphics: the boot cards decode.
    cards = list(imgscan.scan((ROOT / "work" / "dat" / "ORE3" / "LOGO.DAT").read_bytes()))
    assert len(cards) >= 4, len(cards)
    print("recon check passed")


def _strip_controls(text):
    while "{" in text:
        start = text.index("{")
        text = text[:start] + text[text.index("}", start) + 1 :]
    return text


if __name__ == "__main__":
    main()
