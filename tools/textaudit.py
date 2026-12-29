"""Independent unmasked sweep of work/disc and each detected LZ image.

Report repeated Japanese strings outside the script, including unaligned names
embedded in records. Print long kana/kanji runs separately for inspection.
"""
import json
import re
from collections import Counter
from pathlib import Path

import gametext
import imgscan
import oredat
from textrefs import EXE

JP = rb"(?:[\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|\x82[\x9f-\xf1]|\x83[\x40-\x96]|[\xa0-\xdf\x61-\x7a])"
RUN = re.compile(JP + rb"{10,}")
TAIL = re.compile(rb"[\x40-\x7e\x80-\xfc]{4,}")


def blocks():
    yield EXE, gametext.EXE.read_bytes()
    for archive, name, data in oredat.members():
        yield (Path(name).stem if name.endswith(".BIN") else archive + "/" + name), data


def main():
    names, covered = {}, {}
    for key, data in blocks():
        if "/" in key:
            continue
        mask = covered[key] = bytearray(len(data))
        for row in json.loads((gametext.ROOT / "script" / f"{key}.json").read_text(encoding="utf8")):
            p = int(row["id"].rsplit("_", 1)[1], 16)
            end = p + row["max"] + 1
            mask[p:end] = b"\1" * (end-p)
            raw = data[p:end].rstrip(b"\0")
            if len(raw) >= 4 and re.fullmatch(JP + rb"+", raw) and max(raw) >= 128:
                names[raw] = row["id"]

    counts = Counter()
    lengths = sorted({len(name) for name in names})
    table = gametext.tables()

    def scan(label, data):
        counts["blocks"] += 1
        mask = covered.get(label)
        for m in TAIL.finditer(data):
            end = m.end()
            if end == len(data) or data[end]:
                continue
            for size in lengths:
                p = end-size
                if p < m.start():
                    break
                if data[p:end] in names and (mask is None or not mask[p]):
                    print(f"copy {label}+{p:X} {names[data[p:end]]}")
                    counts["copies"] += 1
        for m in RUN.finditer(data):
            if m.end() == len(data) or data[m.end()]:
                continue
            p = m.start()
            if mask is None or not mask[p]:
                counts["runs"] += 1
                if len(set(m[0])) > 5:
                    print(f"run {label}+{p:X} {gametext.decode(data, p, table)[0][:30]}")

    for label, data in blocks():
        scan(label, data)
        for offset, _, _, pixels, _ in imgscan.scan(data):
            scan(f"{label}@{offset:X}", pixels)
    print(f"{len(names)} distinct names and short strings. {dict(counts)}")


if __name__ == "__main__":
    main()
