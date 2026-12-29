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
