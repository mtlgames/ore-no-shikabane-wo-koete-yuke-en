"""List NUL-terminated Shift-JIS strings in the unpacked disc files (recon; the phase-4 extractor replaces it).

    python -X utf8 tools/sjisscan.py                  per-file totals
    python -X utf8 tools/sjisscan.py FILE [N]         first N strings of one file, with offsets

FILE is a path such as work/dat/ORE3/BTL.BIN. Needs `tools/oredat.py unpack work/dat`.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def is_japanese(ch):
    return "぀" <= ch <= "ヿ" or "一" <= ch <= "鿿"


def strings(data):
    """Yield (offset, text): the longest valid cp932 tail of each NUL-terminated run holding 2+ kana/kanji."""
    pos = 0
    for run in data.split(b"\0"):
        for skip in range(len(run)):
            try:
                text = run[skip:].decode("cp932")
            except UnicodeDecodeError:
                continue
            if any(c < " " and c not in "\n\r\t" or "" <= c <= "" for c in text):
                continue
            if sum(map(is_japanese, text)) >= 2:
                yield pos + skip, text
            break
        pos += len(run) + 1


def main(argv):
    if argv:
        limit = int(argv[1]) if len(argv) > 1 else 40
        for n, (offset, text) in enumerate(strings(Path(argv[0]).read_bytes())):
            if n >= limit:
                break
            print(f"{offset:06x} {text!r}")
        return
    files = sorted((ROOT / "work" / "dat").glob("*/*")) + [ROOT / "work" / "disc" / "SCPS_100.74"]
    for f in files:
        found = list(strings(f.read_bytes()))
        chars = sum(sum(map(is_japanese, t)) for _, t in found)
        if chars > 60 or f.suffix == ".BIN":
            print(f"{f.relative_to(ROOT).as_posix()}\t{len(found)}\t{chars}")


if __name__ == "__main__":
    main(sys.argv[1:])
