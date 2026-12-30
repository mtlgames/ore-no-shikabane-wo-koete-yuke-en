"""Lossless Japanese source codec. The interpreter changes alphabets mid-string."""
import re

import gametext
from tbl import Table, TOKEN

CONTROLS = {
    0: "end", 1: "hira", 2: "kata", 3: "font8", 4: "narrow", 5: "wide",
    6: "c06", 7: "x", 8: "y", 9: "wait", 10: "clear", 11: "nop",
    12: "pause", 13: "br", 14: "color", 15: "pop", 16: "c10", 17: "c11",
    18: "c12", 19: "c13", 20: "c14", 21: "c15", 22: "glyph", 23: "c17",
    24: "name", 25: "c19", 28: "c1C",
}
FORMAT = re.compile(rb"%[-+ #0]*[0-9*]*(?:\.[0-9*]*)?l?[dDiuoxXscpf%]")


def sjis_literal(raw):
    """Plain compiler literals, including the movie captions, use SJIS and ASCII."""
    try:
        text = raw.decode("cp932")
    except UnicodeDecodeError:
        return False
    # Movie captions also use the half-width comma A4.
    return (not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x80\uff61-\uff63\uff65-\uff9f\uf000-\uf8ff]", text)
            and (re.search("[ぁ-んァ-ン]", text) or re.search("[a-z]{3,}", text))
            and text.encode("cp932") == raw)


def alphabet(chars, kata):
    for b, name in CONTROLS.items():
        arg = ":1" if b in gametext.ONE_ARG else ""
        yield f"{b:02X}={{{name}{arg}}}"
    for b, ch in chars.items():
        if kata and "ぁ" <= ch <= "ん":
            ch = chr(ord(ch) + 0x60)
        yield f"{b:02X}=" + {0x60: "､", 0xA0: r"\s"}.get(b, ch)


class Codec:
    def __init__(self, exe):
        chars = gametext.tables(exe)
        self.tables = [Table(alphabet(chars, mode)) for mode in (False, True)]
        # 04 stands in no original literal: the longest English names take it
        self.ascii = Table(["00={end}", "04={narrow}", "0A={lf}", "09={tab}", "0D={cr}", "A4=､"] +
                           [f"{i:02X}={chr(i)}" for i in range(32, 127)])

    def decode(self, data, start=0, limit=None, literal=False):
        """Return (source, exclusive end), including the NUL even after a zero argument."""
        stop = len(data) if limit is None else limit
        pos, out = start, []
        table = self.ascii if literal else self.tables[0]
        while pos < stop:
            b = data[pos]
            if 0x80 <= b < 0xA0 or b >= 0xE0:
                raw = data[pos:pos+2]
                try:
                    ch = raw.decode("cp932")
                except UnicodeDecodeError:
                    ch = ""
                if len(ch) == 1 and ch.encode("cp932") == raw:
                    # Full SJIS and the compact alphabet can spell the same kana.
                    out.append(("{sj}" if ch in table.enc else "") + ch)
                else:
                    # A stray lead before the terminator must not consume the NUL.
                    out.append(f"[{b:02X}]")
                    pos += 1
                    continue
                pos += 2
                continue
            if not literal and b == 37 and (fmt := FORMAT.match(data, pos)):
                out.append(fmt[0].decode("ascii"))
                pos = fmt.end()
                continue
            token, used = table.decode(data, pos, length=1)
            out.append(token)
            pos += used
            if b == 0:
                return "".join(out), pos
            if not literal and b in (1, 2):
                table = self.tables[b-1]
        raise ValueError(f"unterminated text at {start:#x} before {stop:#x}")

    def encode(self, source, literal=False):
        table, out, i = self.ascii if literal else self.tables[0], bytearray(), 0
        while i < len(source):
            if source.startswith("{sj}", i):
                out += source[i+4].encode("cp932")
                i += 5
            elif m := TOKEN.match(source, i):
                out += table.encode(m[0])
                if m[1] in ("hira", "kata"):
                    table = self.tables[m[1] == "kata"]
                i = m.end()
            elif not literal and source[i] == "%":
                fmt = FORMAT.match(source[i:i+32].encode("ascii", "replace"))
                if not fmt:
                    raise ValueError(f"invalid format at {i} in {source!r}")
                out += fmt[0]
                i += len(fmt[0])
            else:
                ch = source[i]
                out += table.enc[ch] if ch in table.enc else ch.encode("cp932")
                i += 1
        return bytes(out)
