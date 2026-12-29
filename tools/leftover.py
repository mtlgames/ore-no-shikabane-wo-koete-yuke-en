"""Japanese a program file can still print: strings its own pointers reach, read from the bytes as they are.

The skill's jp_left.py finds prose anywhere in a file. This finds what that misses: names and labels of two characters
or more, text mixed with format codes, and the game's own text, where kana are the single bytes A1-DF. The string starts
are the file's pointer words and lui/addiu pairs, read from the file being scanned, so a pointer the build added or moved
counts; tools/writes.py adds the places of the script's rows. Nothing is compared with the original disc.

    python -X utf8 tools/leftover.py FILE.BIN ..      what is found, e.g. in the original's work/dat/ORE3/INFO.BIN
"""
import re
import sys
from pathlib import Path
from struct import iter_unpack

import textrefs
from gametext import ONE_ARG

LONGEST = 0x4000  # bytes; the kanji search's tables have 6,756
NAME = 0x1D  # namecode.py: a name's units, 80-FF, follow
STUBS = {0x1A: 2, 0x1B: 3}  # textbank.py: digits
PACKED = 0x1E  # eventtext.py
FREQUENT = frozenset("ｱｲｳｶｷｸｹｺｻｼｽｾｿﾀﾁﾃﾄﾅﾆﾈﾉﾊﾏﾐﾑﾒﾓﾔﾖﾗﾘﾙﾚﾛﾜｦﾝｯｬｭｮ".encode("cp932"))


def targets(data):
    """The addresses `data` holds as aligned words or builds with lui and a second instruction."""
    out = {word for word, in iter_unpack("<I", data[:len(data) & ~3]) if 0x80010000 <= word < 0x80200000}
    out |= {address for address, sites in textrefs.references(data).items() if any(s[0] == "h" for s in sites)}
    return out


def pair(data, i):
    """A Shift-JIS character of kana or first-level kanji, what the game writes in (rarer kanji are mostly data)."""
    if i + 1 >= len(data) or not 0x40 <= data[i + 1] <= 0xFC or data[i + 1] == 0x7F:
        return False
    code = data[i] << 8 | data[i + 1]
    return 0x829F <= code <= 0x8396 or 0x889F <= code <= 0x9872


def in_name(data, at):
    """`at` lies among the units of a coded name (1D, then bytes from 80 up), not at a string's start."""
    while at > 0 and data[at - 1] >= 0x80:
        at -= 1
    return at > 0 and data[at - 1] == NAME


def string(data, start):
    """[(offset, size, two-byte characters)] of the Japanese runs from `start` to the NUL, and whether it got there."""
    i, end, runs, run, wide = start, min(len(data), start + LONGEST), [], None, 0

    def close():
        nonlocal run, wide
        if run is not None:
            runs.append((run, i - run, wide))
        run, wide = None, 0

    while i < end:
        byte = data[i]
        if pair(data, i) or 0xA1 <= byte <= 0xDF:
            run = i if run is None else run
            wide += not 0xA1 <= byte <= 0xDF
            i += 1 if 0xA1 <= byte <= 0xDF else 2
            continue
        close()
        if byte == 0:
            return runs, True
        if byte == NAME:
            i += 1
            while i < end and data[i] >= 0x80:
                i += 1
        elif byte in STUBS or byte == PACKED:
            return runs, True
        elif byte < 0x20:
            i += 1 + (byte in ONE_ARG)
        elif byte < 0x7F or byte == 0xA0:
            i += 1
        elif byte == 0x81 or 0x824F <= (byte << 8 | data[min(i + 1, end - 1)]) <= 0x829A:  # punctuation, letters
            i += 2
        else:
            return runs, False
    close()
    return runs, False


def found(data, starts):
    """[(offset, "12B", text)] of the Japanese reached from `starts` (file offsets): a string in the game's own text
    from its first Japanese character to its last, a Shift-JIS run by itself."""
    out = {}  # end: the earliest offset seen (another start may point into the middle)
    for start in starts:
        if not 0 <= start < len(data):
            continue
        runs, whole = string(data, start)
        single = [data[k] for at, size, _ in runs for k in singles(data, at, size)]
        words = max((size - wide for _, size, wide in runs), default=0)  # characters of the longest run
        game = whole and words >= 2 and len(set(single)) >= 3 \
            and sum(b in FREQUENT for b in single) >= 0.8 * len(single) \
            and sum(size - wide for _, size, wide in runs) >= 5
        if game:
            runs = [(runs[0][0], sum(runs[-1][:2]) - runs[0][0], 0)]
        for at, size, wide in runs:
            if game or wide >= 2 and size == 2 * wide and (whole or at + size < len(data) and data[at + size] < 0x7F):
                out[at + size] = min(at, out.get(at + size, at))
    return sorted((at, f"{end - at}B", re.sub(r"[\x00-\x1f]+", " ", data[at:end].decode("cp932", "replace")))
                  for end, at in out.items())


def singles(data, at, size):
    i = at
    while i < at + size:
        if 0xA1 <= data[i] <= 0xDF:
            yield i
            i += 1
        else:
            i += 2


if __name__ == "__main__":
    for name in sys.argv[1:]:
        raw = Path(name).read_bytes()
        key = textrefs.EXE if name.endswith("SCPS_100.74") else Path(name).stem
        for at, size, text in found(raw, {a - textrefs.base(key) for a in targets(raw)}):
            print(f"{Path(name).name} {at:X} {size} {text}")
