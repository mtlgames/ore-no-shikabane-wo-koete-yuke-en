"""The English of DEVMOD, the dungeon events (Kitsuto's talks, the bosses, the story in the dungeons).

A dungeon loads one of three modules over the same 180,224 bytes: BTLMOD (battle), CMDMOD (menus) or DEVMOD (8012DD74
loads it, then calls the event's function). The English is 53 KB where the Japanese had 34, the region has 2.8 KB to
spare and the dungeons' text banks are full, so the strings that do not fit their place are packed: a byte the text
never uses stands for a pair of codes, a pair may hold such bytes again. `1E` starts a packed string; tools/asm/event.asm
unpacks it into a buffer when it is printed. A packed string fills its own place first and goes on, after a link, in
what other strings left over and behind the module's end.
"""
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from struct import pack_into

import textbank
from textrefs import BASE, POOLS

ROOT = Path(__file__).resolve().parents[1]
KEY = "DEVMOD"
CODE = 0x1E  # the interpreter's dispatch entry was unused
DISPATCH = 0x80011994 - 0x8000F800 + 4 * CODE
END = 177332  # the module's own size
REGION = textbank.OVERLAY
POOL = POOLS[KEY][0][1]
DELTA = END - POOL
RING, SIZE = 4, 192  # buffers: a string stays readable while the next three are opened
BUFFERS = REGION - RING * SIZE
DEPTH = 0x40  # event.asm's stack of second halves


def train(strings):
    """(the code left for links, {code: (first, second)}, the packed strings) of a list of byte strings."""
    used = set(b"".join(strings))
    link, *free = [c for c in range(1, 256) if c not in used]
    rest, pairs = [list(s) for s in strings], {}
    for code in free:
        counts = Counter()
        for s in rest:
            counts.update(zip(s, s[1:]))
        pair, n = max(counts.items(), key=lambda item: (item[1], item[0]))
        if n < 4:
            break
        pairs[code] = pair
        for k, s in enumerate(rest):
            out, i = [], 0
            while i < len(s):
                double = tuple(s[i:i + 2]) == pair
                out.append(code if double else s[i])
                i += 2 if double else 1
            rest[k] = out
    return link, pairs, [bytes(s) for s in rest]


def depth(pairs, code):
    """How many second halves wait at most while `code` is unpacked."""
    if code not in pairs:
        return 0
    first, second = pairs[code]
    return max(1 + depth(pairs, first), depth(pairs, second))


def lay_out(strings, tail):
    """strings: (offset, room, bytes with NUL); tail: (offset, size) free behind the module.
    Returns ([(offset, bytes)] to write, link code, pairs)."""
    long = sorted({raw[:-1] for _, room, raw in strings if len(raw) > room})
    if max(map(len, long)) >= SIZE:
        raise ValueError(f"an event line of {max(map(len, long))} bytes, the buffers hold {SIZE - 1}")
    link, pairs, packed = train(long)
    if max(depth(pairs, code) for code in pairs) > DEPTH:
        raise ValueError("pairs nested too deep")
    packed = {raw: bytes([CODE]) + text + b"\0" for raw, text in zip(long, packed)}
    writes, free, waiting = [], [], []
    for at, room, raw in strings:
        text = raw if len(raw) <= room else packed[raw[:-1]]
        if len(text) <= room:
            writes.append((at, text))
            free.append((at + len(text), room - len(text)))
        elif room < 5:
            raise ValueError(f"{KEY}_{at:06X}: no room for a link")
        else:
            waiting.append((at, room, text))
    free = [f for f in free if f[1] > 8] + [tail]
    free.sort(key=lambda f: -f[1])
    for at, room, text in waiting:
        while len(text) > room:
            if not free:
                raise ValueError("the events' English does not fit, even packed")
            head, text = text[:room - 3], text[room - 3:]
            # the smallest gap that takes all of the rest, else the largest
            index = next((i for i in range(len(free) - 1, -1, -1) if free[i][1] >= len(text)), 0)
            where, size = free.pop(index)
            place = where if where < POOL else where - DELTA
            writes.append((at, head + bytes([link]) + place.to_bytes(2, "big")))
            at, room = where, size
        writes.append((at, text))
        if room - len(text) > 8:
            free.append((at + len(text), room - len(text)))
            free.sort(key=lambda f: -f[1])
    return writes, link, pairs, sum(size for _, size in free)


def unpack(data, at, pieces=None):
    """The string at `at` of the built module as the game reads it, with its NUL (what event.asm does). The packed
    stretches it read, (start, end), are added to the list `pieces`."""
    if data[at] != CODE:
        return bytes(data[at:data.index(0, at) + 1])
    pieces = [] if pieces is None else pieces
    link, table = data[LINK_AT], END + data[TABLE_AT] * 4
    out, start, at = bytearray(), at, at + 1
    while data[at]:
        if data[at] == link:
            pieces.append((start, at + 3))
            place = int.from_bytes(data[at + 1:at + 3], "big")
            start = at = place if place < POOL else place + DELTA
            continue
        stack = [data[at]]
        while stack:
            code = stack.pop()
            first, second = data[table + 2 * code], data[table + 2 * code + 1]
            if first:
                stack += [second, first]
            else:
                out.append(code)
        at += 1
    pieces.append((start, at + 1))
    return bytes(out) + b"\0"


# The last two bytes before the buffers tell unpack() (the build's own check) the link code and the table's place.
LINK_AT, TABLE_AT = BUFFERS - 2, BUFFERS - 1


def assemble(data, link, pairs):
    """Put event.asm behind the module (already as long as the region); returns its symbols."""
    armips = next((ROOT / "tools/armips").rglob("armips.exe"))
    table = b"".join(bytes(pairs.get(code, (0, 0))) for code in range(256))
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
        (Path(tmp) / "module.bin").write_bytes(data)
        (Path(tmp) / "pairs.bin").write_bytes(table)
        values = dict(TAIL=BASE + END, BUFFERS=BASE + BUFFERS, RING=RING, SIZE=SIZE, LINK=link, POOL=POOL, DELTA=DELTA)
        done = subprocess.run([armips, ROOT / "tools/asm/event.asm", "-erroronwarning", "-strequ", "MODFILE", "module.bin",
                               *(arg for name, value in values.items() for arg in ("-equ", name, str(value))),
                               "-root", tmp, "-sym", "event.sym"], capture_output=True, text=True)
        if done.returncode:
            raise ValueError(done.stdout + done.stderr)
        data[:] = (Path(tmp) / "module.bin").read_bytes()
        symbols = {}
        for line in (Path(tmp) / "event.sym").read_text().splitlines():
            address, _, label = line.partition(" ")
            if label.strip():
                symbols[label.strip().lower()] = int(address, 16)
    return symbols


def install(exe, modules, script):
    """Write the events' English into every DEVMOD in {path: bytearray} and its routine into the EXE's dispatch table."""
    strings = script.strings(KEY)
    count = 0
    for path, data in modules.items():
        if path.stem != KEY or path.suffix != ".BIN":
            continue
        if len(data) != END or strings[-1][0] + strings[-1][1] > POOL:
            raise ValueError("DEVMOD is not the module this was written for")
        data.extend(bytes(REGION - END))
        link, pairs = lay_out(strings, (END, BUFFERS - END))[1:3]  # the same whatever the tail holds
        symbols = assemble(data, link, pairs)
        text = symbols["text_tail"] - BASE
        writes, _, _, left = lay_out(strings, (text, LINK_AT - text))
        for at, room, _ in strings:
            data[at:at + room] = bytes(room)
        for at, raw in writes:
            data[at:at + len(raw)] = raw
        offset = symbols["pairs"] - BASE - END
        if offset % 4 or not 0 < offset // 4 < 256:
            raise ValueError("the pair table is out of unpack()'s reach")
        data[LINK_AT], data[TABLE_AT] = link, offset // 4
        for at, _, raw in strings:
            if unpack(data, at) != raw:
                raise ValueError(f"{KEY}_{at:06X} does not unpack to its English")
        pack_into("<I", exe, DISPATCH, symbols["expand"])
        count += 1
        print(f"dungeon events: {len(strings)} lines, {len(pairs)} pairs, {left} bytes left")
    if count != 1:
        raise ValueError(f"{count} event modules")
