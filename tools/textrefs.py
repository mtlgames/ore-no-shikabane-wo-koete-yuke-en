"""Retail file offsets. Pools end before code. All intervals are half-open."""
import re
import struct
from collections import defaultdict

EXE = "SCPS_100"
BASE = 0x800B79F0


def base(key):
    return {EXE: 0x8000F800, "DUEL": 0x800B5908}.get(key, BASE)


POOLS = {
    EXE: [(0x800, 0x8278), (0xA81F0, 0xBE800)],
    "BTLMOD": [(0, 0x3A04)],
    "BTLMOD2": [(0, 0x36F0)],
    "CMDMOD": [(0, 0x1BF8)],
    "CMDMOD2": [(0, 0x1C1C)],
    "DEVMOD": [(0, 0x867C)],
    "FIELD": [(0, 0x6CA4)],
    "GOZEN": [(0, 0x36F0), (0x65090, 0x668FC)],
    "KOSIN": [(0, 0xDD8)],
    "MAIN": [(0, 0x19A50)],
    "MAIN2": [(0, 0xBD5C)],
    "TOWN": [(0, 0xA0)],
    "BTL": [(0, 0x2560), (0x1C3F0, 0x1FDF4)],
    "DINTER": [(0, 0xA9C)],
    "DUEL": [(0, 0x3560), (0x61FB8, 0x634DC)],
    "END": [(0, 0x1874)],
    "INFO": [(0, 0xE38)],
    "OPEN": [(0, 0x11D4), (0x21A10, 0x25414)],
    "TITLE": [(0, 0x5078)],
    "YOSHI": [(0, 0x1628)],
}
for i, end in enumerate((0x88248, 0x888E4, 0x88838, 0x888C4, 0x8844C,
                         0x88C60, 0x88C8C, 0x89270, 0x88DA4), 1):
    POOLS[f"DMAP{i}"] = [(0, 0x3A04), (0x66A90, 0x677FC), (0x87D60, end)]


def references(data):
    """Index possible RAM references by target, without assuming word alignment for pointers."""
    refs = defaultdict(list)
    for match in re.finditer(rb"[\x00-\x1f]\x80", data):
        p = match.start() - 2
        if p >= 0:
            addr = struct.unpack_from("<I", data, p)[0]
            refs[addr].append(f"p{p:X}")
    for match in re.finditer(rb"[\x00-\x20]\x80[\x01-\x1f]\x3c", data):
        hi = match.start()
        if hi % 4:
            continue
        reg = data[hi+2]
        delay = False
        for lo in range(hi+4, min(hi+68, len(data)-3), 4):
            w = struct.unpack_from("<I", data, lo)[0]
            op = w >> 26
            if (w >> 21) & 31 == reg and op in (9, 13, 32, 33, 35, 36, 37, 40, 41, 43):
                delta = struct.unpack_from("<H" if op == 13 else "<h", data, lo)[0]
                target = ((0x8000 + data[hi]) << 16) + delta
                refs[target].append(f"h{hi:X}+{lo:X}")
            if delay:
                break
            delay = op in (2, 3) or (op == 0 and w & 63 in (8, 9))
            if op == 0 and (w >> 11) & 31 == reg:
                break
            if (w >> 16) & 31 == reg and (8 <= op <= 15 or 32 <= op <= 38):
                break
    return refs
