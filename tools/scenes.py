"""Playback order of the script: which function prints a string, in what order, and which lines exclude each other.

    python -X utf8 tools/scenes.py dump      rewrite script/scenes.tsv from the unpacked disc (work/disc, work/dat)
    python -X utf8 tools/scenes.py stats     how each bank's rows were placed

The file order of the strings says nothing: many modules store a scene last line first. The code does. A voiced line is a
12-byte record `XA channel and position, length, text`; small print functions index such a table, and each talk is one
function that calls them with constants. Unvoiced text is loaded by address in the function that shows it. So:

  scene   the function that prints the line (`f` + file offset), else the table that lists it (`t` + offset, voiced: `v`)
  order   position of the call or load in that function, or of the record in the table
  alt     1 = the code can't show this line and the one before it in one pass (the two arms of an if/else or switch)
  voice   channel:position:length in 1/16 sector units, or empty

script/scenes.tsv is committed, so chapters can be written without the disc. docs/re/scenes.md has the details.
"""
import json
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path
from struct import unpack, unpack_from

import engtext

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "script/scenes.tsv"
SPEAK = {0x8002CF98}  # play voice and print: (position, length, text, args)
JR_RA = 0x03E00008


def image(bank):
    path = ROOT / "work/disc/SCPS_100.74" if bank == "SCPS_100" else next((ROOT / "work/dat").rglob(f"{bank}.BIN"))
    return path.read_bytes()


def load_base(bank):
    return 0x8000F800 if bank == "SCPS_100" else 0x800B5908 if bank == "DUEL" else 0x800B79F0


def signed(v):
    return v - 0x10000 if v & 0x8000 else v


def voice_at(data, at):
    """(channel, position, length) when a voice record's text pointer is at `at`."""
    if at < 8:
        return None
    where, length = unpack_from("<II", data, at - 8)
    if where >> 24 & 0x83 == 0x80 and where >> 26 & 31 == where & 15 and 0 < length < 0x1000 and not length % 16 \
            and where & 0x3FFFFF0 < 0x90000:
        return where & 15, where & 0x3FFFFF0, length
    return None


class Code:
    """Functions, table printers and their calls in one module."""

    def __init__(self, bank):
        self.data, self.base = image(bank), load_base(bank)
        self.words = unpack(f"<{len(self.data) // 4}I", self.data[:len(self.data) // 4 * 4])
        ends = [i for i, w in enumerate(self.words) if w == JR_RA]
        self.starts = [0] + [i + 2 for i in ends]  # a function starts after the last one's return and delay slot
        self.printers = {}  # function index -> file offset of the table it prints from
        for f, start in enumerate(self.starts):
            end = self.starts[f + 1] if f + 1 < len(self.starts) else len(self.words)
            if end - start > 80:
                continue
            body = range(start, end)
            if any(self.words[i] >> 26 == 3 and self.target(i) in SPEAK for i in body):
                bases = [t - self.base for i in body for t in self.address(i) if voice_at(self.data, t - self.base + 8)]
                # some printers also read a 16-byte list of replacement lines: the 12-byte table is the wanted one
                bases = [t for t in bases if voice_at(self.data, t + 20)] or bases
                if bases:
                    self.printers[self.base + start * 4] = bases[0]
        self.calls = defaultdict(list)  # file offset of a record's text pointer -> [word index of the call]
        for i, w in enumerate(self.words):
            table = self.printers.get(self.target(i)) if w >> 26 in (2, 3) else None
            if table is None:
                continue
            for j in (i + 1, *range(i - 1, max(-1, i - 12), -1)):
                if (index := self.first_argument(self.words[j])) is not None:
                    if index >= 0:
                        self.calls[table + index * 12 + 8].append(i)
                    break

    @staticmethod
    def first_argument(w):
        """What an instruction puts in a0: the constant, -1 for a value known only at run time, None if it leaves a0 alone.
        Index 0, which opens many talks, is not `addiu a0, zero, 0` but a move from the zero register."""
        op = w >> 26
        if w >> 16 in (0x2404, 0x3404):  # addiu/ori a0, zero, N
            return w & 0xFFFF
        if w in (0x00002021, 0x00002025):  # addu/or a0, zero, zero
            return 0
        written = w >> 11 & 31 if op == 0 else w >> 16 & 31 if 8 <= op <= 15 or 32 <= op <= 38 else None
        return -1 if written == 4 else None

    def target(self, i):
        return (self.words[i] & 0x3FFFFFF) << 2 | 0x80000000

    def address(self, i):
        """The address a lui at i and the addiu after it build, as a list of none or one."""
        w = self.words[i]
        if w >> 26 != 15:
            return []
        for j in range(i + 1, min(i + 8, len(self.words))):
            v = self.words[j]
            if v >> 26 == 9 and v >> 21 & 31 == w >> 16 & 31:
                return [((w & 0xFFFF) << 16) + signed(v & 0xFFFF)]
        return []

    def function(self, i):
        return self.starts[bisect_right(self.starts, i) - 1] * 4

    def exclusive(self, a, b):
        """An unconditional jump between two places that lands past the second: only one of them runs.
        The word after a jump still runs (delay slot): a jump just before `a` ends its arm, one just before `b` doesn't."""
        for i in range(max(a - 1, 0), b - 1):
            w = self.words[i]
            if w >> 26 == 2 and self.base <= (t := self.target(i)) and (t - self.base) // 4 > b:
                return True
            if w >> 16 == 0x1000 and i + 1 + signed(w & 0xFFFF) > b:
                return True
            if w == JR_RA:
                return True
        return False


def places(bank):
    """{row id: [(scene, order, alt, voice)]} for the rows the player sees."""
    rows = [r for r in json.loads((ROOT / f"script/{bank}.json").read_text(encoding="utf-8")) if engtext.shown(r)]
    code, found = Code(bank), {}
    owners = sorted(int(p[1:], 16) for r in rows for p in r["ptr"] if p.startswith("p"))
    run = {}  # pointer -> the first pointer of its table: neighbours at most 0x40 bytes apart
    for at in owners:
        run[at] = run.get(at) or (run[last] if run and at - last <= 0x40 else at)
        last = at
    for row in rows:
        out = []
        for p in row["ptr"]:
            if p.startswith("h"):
                i = int(p[1:].split("+")[1], 16) // 4
                out.append((f"f{code.function(i):06X}", i, None))
            elif p.startswith("p"):
                at = int(p[1:], 16)
                voice = voice_at(code.data, at)
                calls = code.calls.get(at, [])
                out += [(f"f{code.function(i):06X}", i, voice) for i in calls]
                if not calls:
                    out.append((f"{'v' if voice else 't'}{run[at]:06X}", at // 4, voice))
        found[row["id"]] = out or [("none", int(row["id"].rsplit("_", 1)[1], 16), None)]
    scenes = defaultdict(list)
    for rid, spots in found.items():
        for scene, i, voice in dict.fromkeys(spots):
            scenes[scene].append((i, rid, voice))
    result = []
    for scene, spots in scenes.items():
        last = None
        for i, rid, voice in sorted(spots, key=lambda s: s[:2]):
            alt = int(scene[0] == "f" and last is not None and code.exclusive(last, i))
            result.append((bank, scene, i * 4 if scene != "none" else i, rid, alt,
                           "{:X}:{:06X}:{:04X}".format(*voice) if voice else ""))
            last = i
    return sorted(result, key=lambda r: (r[1] == "none", int(r[1][1:], 16) if r[1] != "none" else 0, r[2]))


def banks():
    return sorted(p.stem for p in (ROOT / "script").glob("*.json"))


def dump():
    rows = [r for bank in banks() for r in places(bank)]
    text = "id\tscene\torder\talt\tvoice\n" + "".join(f"{i}\t{s}\t{o:X}\t{a}\t{v}\n" for _, s, o, i, a, v in rows)
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(rows)} places to {OUT.relative_to(ROOT)}")


@cache
def load():
    """{bank: [(id, scene, order, alt, voice or None)]} in playback order, from the committed table."""
    out = defaultdict(list)
    for line in OUT.read_text(encoding="utf-8").splitlines()[1:]:
        rid, scene, order, alt, voice = line.split("\t")
        c, at, length = (int(x, 16) for x in voice.split(":")) if voice else (0, 0, 0)
        out[rid.rsplit("_", 1)[0]].append((rid, scene, int(order, 16), alt == "1", (c, at, length) if voice else None))
    return dict(out)


def stats():
    for bank in banks():
        rows = places(bank)
        kinds = Counter(("voiced " if v else "") + {"f": "function", "t": "table", "v": "table", "n": "none"}[s[0]]
                        for _, s, _, _, _, v in rows)
        print(f"{bank}: {len({r[1] for r in rows})} scenes, {sum(r[4] for r in rows)} alternatives, {dict(kinds)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] not in (["dump"], ["stats"]):
        sys.exit(__doc__)
    globals()[sys.argv[1]]()
