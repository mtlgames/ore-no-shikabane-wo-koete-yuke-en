"""Put the English into the EXE and the modules. See docs/re/english.md §Room.

A string that fits its place (with the word-alignment padding) is written there. A longer one leaves a stub in its
place, so no pointer changes and indexed or unknown references keep working:
  1B a b c 00   the English is at resident address 80000000 + abc, in the unused tail of another stubbed place of
                the same file (tried first);
  1A x y 00     the English is in the bank: one per module file, appended to it and copied to the top of the module's
                data heap after the load (tools/asm/bank.asm).
A swappable overlay's region (BTLMOD, CMDMOD) keeps its tails to its own strings: it is not always in memory.

A bank is laid out as: the EXE's strings, then the swappable overlays the module loads (BTLMOD, CMDMOD), then its
own. The EXE's and the overlays' offsets are therefore the same in every bank that holds them.
"""
import json
import subprocess
import tempfile
from pathlib import Path
from struct import pack_into, unpack_from

import engtext
import namecode
import tinyfont
from jpcodec import Codec
from marker_windows import groups
from textrefs import BASE, EXE

ROOT = Path(__file__).resolve().parents[1]
HEAP_TOP = 0x801E0000
TOPS = {"END": 0x801D0000}  # END keeps a second heap at 801D0000
TABLE = 0x80049E70 - 0x8000F800
HI = 0xA81F0  # EXE offsets from here on lie under the modules: stale copies of module strings, never shown
FIXED = ("spell", "deity", "adoption", "keyboard")
# Rows that are variables, not text, which code reads with lh/lhu instead of printing. Writing English over the first
# crashed the home module; the second holds the x positions of the new game's two silhouettes (male, female).
# work/scan/notext.py looked at every row's first use on 2026-12-30: no others.
NOT_TEXT = {"SCPS_100_051D50", "TITLE_00065C"}
# The memory card header's title and the game name in it: code copies these byte for byte into the save, which the
# console's card manager shows (Shift-JIS only) and the load screen compares. A stub or ASCII there breaks both.
CARD = {"TITLE_004D60", "TITLE_004D88", "DUEL_06246C", "MAIN_0193DC", "MAIN_019404", "END_00069C", "END_0006C4",
        "YOSHI_0015D4", "YOSHI_0015FC"}
MODULES = ("TITLE", "FIELD", "GOZEN", "MAIN", "BTL", "TOWN", "INFO", "OPEN", "KOSIN", *(f"DMAP{i}" for i in range(1, 10)),
           "DMAP0", "YOSHI", "DINTER", "MAIN2", "END", "DUEL")  # the dispatcher's order
OVERLAYS = {**{f"DMAP{i}": ("BTLMOD", "CMDMOD") for i in range(10)}, "GOZEN": ("BTLMOD2", "CMDMOD2")}
UNDER = {"BTLMOD": (), "CMDMOD": ("BTLMOD",), "BTLMOD2": (), "CMDMOD2": ("BTLMOD2",)}
# The room measured above each module's data heap with a first-month family (tools/debug/heap.lua); the build refuses
# a bank that would take more than this.
ROOM = {"TITLE": 0xE000, "FIELD": 0x40000, "MAIN": 0x23000, "MAIN2": 0x20000, "DMAP": 0xA800}


# Screens whose own routine reads Shift-JIS two bytes a character (the BIOS font): full-width English, in place.
# TITLE's halt screen (800C8174) is shown on a console its anti-modification check rejects.
FULLWIDTH = {"TITLE_004E04"}
WIDE = {**{c: c + 0xFEE0 for c in range(0x21, 0x7F)}, 0x20: 0x3000}
POOLS = ("MAIN", "TITLE")  # the modules with the random name pools
GLYPHS = 0x80048804 - 0x8000F800 + 2 * 61  # the 16x16 font's character list, from its first kanji variant
VARIANTS = 88
# entries 11-24 of that list (the variants are 61-148): story kanji under bank.asm's panel_wrap
STORY_FIRST, STORY = 50, 14
VARIANT_FIRST = 61  # the list's entries 0-7, story kanji too, lie under bank.asm's reel_full


CARD_NAME = 0x8004A2EC  # bank.asm's card_name, and the start of the converter it replaces:
CARD_COPY = bytes.fromhex("0000a2900000000018004010213880003f8109349e980834")
OVERLAY = 180224# bytes of the swappable region at the start of a DMAP or GOZEN module
# OPEN and BTL embed the battle overlay after their resident prologue/menu code; packing resident strings into its
# tails let OPEN_00077C ("Behind you!!") be overwritten when the prologue left battle for Shuten Palace (crash 800E2EA4).
OVERLAY_CUTS = {**{k: OVERLAY for k in OVERLAYS}, "OPEN": 0x21A10, "BTL": 0x1C3F0}


SYMBOLS = {}  # bank.asm's labels, filled by hooks()

# The head of every bank, read through bank_base: the slices bank.asm's tiny_fit draws a long name into (written at run
# time), the tiny letters, then the name units (name_decode).
TINY_SLICES = 7 * 16
HEAD = bytes(TINY_SLICES) + tinyfont.table() + namecode.table()
HEAD += bytes(-len(HEAD) % 4)
UNITS_OFF = TINY_SLICES + len(tinyfont.table())


def digits(n, count=2):
    """n in base 254, as bytes that are neither 0 nor '%'."""
    out = []
    for _ in range(count):
        n, d = divmod(n, 254)
        out.append(d + 1 if d + 1 < 0x25 else d + 2)
    if n:
        raise ValueError("offset too large")
    return bytes(reversed(out))


def pack(strings, base):
    """Move long strings into the tails behind other long strings' stubs. Returns (writes, those left for the bank).
    strings are (offset, room, bytes) of one resident stretch of one file, loaded at base + offset."""
    writes, long = [], []
    for s in strings:
        (long if len(s[2]) > s[1] else writes).append(s)
    free = [[at + 5, room - 5] for at, room, _ in long if room > 5]
    placed, left, seen = [], [], {}
    for at, room, raw in sorted(long, key=lambda s: (-len(s[2]), s[0])):
        if room < 5:
            left.append((at, room, raw))
            continue
        where = seen.get(raw)
        if where is None:
            slot = min((f for f in free if f[1] >= len(raw)), key=lambda f: (f[1], f[0]), default=None)
            if slot is None:
                left.append((at, room, raw))
                continue
            where = seen[raw] = slot[0]
            placed.append((where, raw))
            slot[0], slot[1] = slot[0] + len(raw), slot[1] - len(raw)
        writes.append((at, room, b"\x1b" + digits(base + where - 0x80000000, 3) + b"\0"))
    return writes, left, placed


class Script:
    def __init__(self, exe):
        self.codec = Codec(exe)
        self.banks = {p.stem: json.loads(p.read_text(encoding="utf8")) for p in (ROOT / "script").glob("*.json")}
        self.by_id = {r["id"]: r for rows in self.banks.values() for r in rows}
        self.cache = {}

    def strings(self, key):
        """[(offset, room, bytes)] of every translated string of one file."""
        if key in self.cache:
            return self.cache[key]
        out, rows = [], self.banks[key]
        starts = [int(r["id"].rsplit("_", 1)[1], 16) for r in rows]
        for i, row in enumerate(rows):
            at = starts[i]
            if row["status"] == "data" or row["id"] in NOT_TEXT | CARD or key == EXE and at >= HI or row["kind"] == "keyboard" \
                    or is_name(row):  # names() writes those
                continue
            source = self.by_id[row["same"]] if row.get("same") and not row["en"] else row
            if not source["en"]:
                continue
            if row["id"] in FULLWIDTH:
                raw = source["en"].replace("\\n", "\n").translate(WIDE).encode("cp932") + b"\0"
                if len(raw) > row["max"] + 1:
                    raise ValueError(f"{row['id']}: {len(raw)} bytes, this screen has {row['max'] + 1}")
            else:
                raw = self.codec.encode(engtext.compose(row, engtext.row_boxes(row), source["en"]), row["kind"] == "sjis")
            room = row["max"] + 1
            if row["kind"] not in FIXED:
                room = max(room, (at + room + 3 & ~3) - at)
                if i + 1 < len(starts):
                    room = min(room, starts[i + 1] - at)
            out.append((at, room, raw))
        self.cache[key] = out
        return out

    def resident(self, key):
        """(writes in place, strings left for the bank, strings moved into tails) of one file."""
        strings = self.strings(key)
        base = 0x8000F800 if key == EXE else BASE
        cut = OVERLAY_CUTS.get(key, 0)
        parts = [pack([s for s in strings if s[0] < cut], base), pack([s for s in strings if s[0] >= cut], base)]
        return [sum((p[i] for p in parts), []) for i in range(3)]


class Bank:
    def __init__(self, script):
        self.script, self.data, self.seen = script, bytearray(HEAD), {}

    def add(self, key):
        """Lay out one file's long strings; returns (what to write at (offset, room), what to write in tails)."""
        writes, left, placed = self.script.resident(key)
        writes = list(writes)
        for at, room, raw in left:
            if room < 4:
                raise ValueError(f"{key}_{at:06X}: no room for a stub")
            where = self.seen.get(raw)
            if where is None:
                where = self.seen[raw] = len(self.data)
                self.data += raw + b"\0" * (-len(raw) % 4)
            writes.append((at, room, b"\x1a" + digits(where // 4) + b"\0"))
        return writes, placed


def write(data, laid):
    writes, placed = laid
    for at, room, raw in writes:
        data[at:at + room] = raw.ljust(room, b"\0")
    for at, raw in placed:  # after the places they lie in have been cleared
        data[at:at + len(raw)] = raw


def hooks(exe):
    """Assemble tools/asm/bank.asm into the EXE image (a bytearray)."""
    armips = next((ROOT / "tools/armips").rglob("armips.exe"))
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
        image = Path(tmp) / "exe.bin"
        image.write_bytes(exe)
        done = subprocess.run([armips, ROOT / "tools/asm/bank.asm", "-erroronwarning", "-strequ", "EXEFILE", "exe.bin",
                               "-equ", "UNITS_OFF", str(UNITS_OFF), "-equ", "TINY_ROW", str(tinyfont.ROW),
                               "-equ", "TINY_SLICES", str(TINY_SLICES), "-root", tmp, "-sym", "bank.sym"], capture_output=True, text=True)
        if done.returncode:
            raise ValueError(done.stdout + done.stderr)
        exe[:] = image.read_bytes()
        for line in (Path(tmp) / "bank.sym").read_text().splitlines():
            address, _, label = line.partition(" ")
            if label.strip():  # the file ends with a lone ^Z
                SYMBOLS[label.strip().lower()] = int(address, 16)
    # the kanji variants' and 22 story kanji's glyphs are code now: no character may select them
    for i in [*range(-VARIANT_FIRST, -VARIANT_FIRST + 8),
              *range(-STORY_FIRST, -STORY_FIRST + STORY), *range(VARIANTS)]:
        at = GLYPHS + 2 * i
        if exe[at:at + 2] == b"\0\0":
            raise ValueError("glyph list shorter than expected")
        exe[at:at + 2] = b"\xff\xff"


def is_name(row):
    """A given name or surname of the random pools, which the game copies into the family's records."""
    return row["id"].rsplit("_", 1)[0] in POOLS and bool({"member", "surname"} & set(groups(row)))


def names(script, key, data):
    """Write the name pools in their stored form (namecode), packed into the pools' own space."""
    rows = script.banks[key]
    starts = [int(r["id"].rsplit("_", 1)[1], 16) for r in rows]
    pool, spans, slots = {}, [], {}
    for i, row in enumerate(rows):
        if not is_name(row):
            continue
        at = starts[i]
        slots[at] = name_slots(row, data, at)
        end = min(at + row["max"] + 4 & ~3, starts[i + 1] if i + 1 < len(starts) else len(data))
        source = script.by_id[row["same"]] if row.get("same") and not row["en"] else row
        pool[at] = namecode.encode(source["en"])
        if spans and at <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], end)
        else:
            spans.append([at, end])
    for at, end in spans:
        data[at:end] = bytes(end - at)
    where = {}
    for name in sorted(set(pool.values()), key=lambda n: (-len(n), n)):
        span = next((s for s in spans if s[1] - s[0] > len(name)), None)
        if span is None:
            raise ValueError(f"{key}: the name pool does not fit")
        where[name] = span[0]
        data[span[0]:span[0] + len(name)] = name
        span[0] += len(name) + 1
    # Only the pointer slots the extractor recorded: a scan of the whole module also hits pictures whose compressed
    # bytes happen to spell an address.
    for at, name in pool.items():
        for slot in slots[at]:
            pack_into("<I", data, slot, BASE + where[name])


def name_slots(row, data, at):
    """Offsets of the pointer words to a name, as the extractor recorded them; each must still hold its address."""
    slots = [int(ref[1:], 16) for ref in row["ptr"] if ref.startswith("p")]
    if not slots or len(slots) != len(row["ptr"]):
        raise ValueError(f"{row['id']}: a name is repointed through pointer words only, it has {row['ptr']}")
    for slot in slots:
        if unpack_from("<I", data, slot)[0] != BASE + at:
            raise ValueError(f"{row['id']}: {slot:#x} does not point at it")
    return slots


def card_titles(modules):
    """Send every module's copy of the card title converter to bank.asm's card_name."""
    count = 0
    for data in modules:
        at = data.find(CARD_COPY)
        while at >= 0:
            pack_into("<II", data, at, 0x08000000 | (CARD_NAME & 0x0FFFFFFF) >> 2, 0)
            count += 1
            at = data.find(CARD_COPY, at + 8)
    if count != 4:  # MAIN, TITLE, END, YOSHI
        raise ValueError(f"{count} card title converters instead of 4")


def install(exe, modules):
    """Write the English into the EXE image and {path: bytearray} of module files; returns {module: bank bytes}."""
    script = Script(bytes(exe))
    hooks(exe)
    done, sizes = {}, {}
    for path, data in modules.items():
        key = path.stem
        # code modules only: DUEL, GOZEN and OPEN also have a data file of the same name (pictures), not a text bank
        # DEVMOD's strings are packed: eventtext.py
        if path.suffix != ".BIN" or key not in script.banks or key == "DEVMOD":
            continue
        if key not in done:
            bank = Bank(script)
            bank.add(EXE)
            for under in UNDER.get(key, OVERLAYS.get(key, ())):
                bank.add(under)
            writes = bank.add(key)
            done[key] = writes, bytes(bank.data) if key in MODULES else b""
        writes, blob = done[key]
        length = len(data)
        write(data, writes)
        if key in POOLS:
            names(script, key, data)
        if not blob:
            continue
        blob = blob.ljust(len(blob) + 15 & ~15, b"\0")
        room = ROOM.get(key.rstrip("0123456789") if key.startswith("DMAP") else key, 0x10000)
        if len(blob) > room:
            raise ValueError(f"{key}: bank of {len(blob)} bytes, the data heap has room for {room}")
        start = length + 3 & ~3
        data.extend(bytes(start - length) + blob)
        top = TOPS.get(key, HEAP_TOP)
        pack_into("<III", exe, TABLE + 12 * MODULES.index(key), BASE + start, len(blob), top - len(blob))
        sizes[key] = len(blob)
    # names are spelled from the bank's head: a module without one cannot print them (DMAP0 has no file at all)
    bare = {path.stem for path in modules if path.suffix == ".BIN"} & set(MODULES) - set(sizes)
    if bare:
        raise ValueError(f"no text bank for {sorted(bare)}")
    bank = Bank(script)
    write(exe, bank.add(EXE))
    card_titles([data for path, data in modules.items() if path.suffix == ".BIN"])
    return sizes
