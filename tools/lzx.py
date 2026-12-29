"""The game's LZ scheme (`lzxdecode`, EXE 0x80019914). See docs/re/graphics.md.

Flag bits come LSB first from a flag byte fetched whenever the previous one is used up:
  1              literal byte
  0 1  b         match: length (b >> 6) + 2, distance 64 - (b & 0x3F)
  0 0  hh ll     match: v = hhll; length (v >> 12) + 2, distance 0x1000 - (v & 0xFFF);
                 length nibble 0: one more byte n, length n + 2, n == 0 ends the stream
"""


def decompress(data, pos=0, limit=1 << 21):
    """(output, end position). Raises ValueError/IndexError on data that is not a stream."""
    out = bytearray()
    flags, bits = 0, 0

    def bit():
        nonlocal flags, bits, pos
        if not bits:
            flags, bits = data[pos], 8
            pos += 1
        value = flags & 1
        flags >>= 1
        bits -= 1
        return value

    while len(out) <= limit:
        if bit():
            out.append(data[pos])
            pos += 1
            continue
        if bit():
            b = data[pos]
            pos += 1
            length, distance = (b >> 6) + 2, 64 - (b & 0x3F)
        else:
            v = data[pos] << 8 | data[pos + 1]
            pos += 2
            length, distance = v >> 12, 0x1000 - (v & 0xFFF)
            if not length:
                length = data[pos]
                pos += 1
                if not length:
                    return bytes(out), pos
            length += 2
        if distance > len(out):
            raise ValueError("match before the start of the output")
        for _ in range(length):
            out.append(out[-distance])
    raise ValueError("output over limit")


def compress(raw, tries=48):
    """A stream decompress() turns back into raw: cheapest parse over the longest matches at each position."""
    n = len(raw)
    heads, chain, found = {}, [0] * n, []
    for i in range(n):
        best, near = (0, 0), (0, 0)  # longest match at any distance; longest within 64
        key = raw[i:i + 2]
        if len(key) == 2:
            at, left = heads.get(key, -1), tries
            top = min(257, n - i)
            while at >= 0 and i - at <= 4096 and left:
                size = 2
                while size < top and raw[at + size] == raw[i + size]:
                    size += 1
                if size > best[0]:
                    best = size, i - at
                if i - at <= 64 and size > near[0]:
                    near = size, i - at
                if size == top:
                    break
                at, left = chain[at], left - 1
            chain[i] = heads.get(key, -1)
            heads[key] = i
        found.append((best, near))
    cost, choice = [0] * (n + 1), [None] * n
    for i in range(n - 1, -1, -1):
        cost[i], choice[i] = cost[i + 1] + 9, (1, 0)
        (size, far), (short, close) = found[i]
        for m in range(2, min(short, 5) + 1):
            if cost[i + m] + 10 < cost[i]:
                cost[i], choice[i] = cost[i + m] + 10, (m, close)
        for m in {*range(3, min(size, 17) + 1), size} if size >= 3 else ():
            c = cost[i + m] + (18 if m <= 17 else 26)
            if c < cost[i]:
                cost[i], choice[i] = c, (m, far)
    out, flag_at, used = bytearray(), 0, 8

    def flag(value):
        nonlocal flag_at, used
        if used == 8:
            flag_at, used = len(out), 0
            out.append(0)
        out[flag_at] |= value << used
        used += 1

    i = 0
    while i < n:
        size, distance = choice[i]
        if not distance:
            flag(1)
            out.append(raw[i])
        elif size <= 5 and distance <= 64:
            flag(0)
            flag(1)
            out.append((size - 2) << 6 | 64 - distance)
        else:
            flag(0)
            flag(0)
            nibble = size - 2 if size <= 17 else 0
            v = nibble << 12 | (0x1000 - distance & 0xFFF)
            out += bytes([v >> 8, v & 0xFF])
            if not nibble:
                out.append(size - 2)
        i += size
    flag(0)
    flag(0)
    out += b"\0\0\0"
    return bytes(out)
