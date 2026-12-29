"""Family and member names in the few bytes the game has for them. See docs/re/english.md §Names.

A name field holds 6 bytes and its NUL (the Japanese: three kanji or kana). A name of up to 6 letters may lie there as
letters; a longer one is `1D u u u u u`, up to five units of romaji from UNITS, which the interpreter spells out again
with a capital first letter (tools/asm/bank.asm). Unit bytes are 80-FF, so a name ends at whatever text is appended
to it (the card's campaign title is "<name> ..."). The bytes go into the save: UNITS is FROZEN once released.
"""
CODE = 0x1D  # the interpreter's dispatch entry was unused
FIRST = 0x80  # first unit byte; any byte below it ends the name
LIMIT, UNITS_MAX, SLOT = 6, 5, 6  # bytes of a name, units of an encoded one, bytes of a table slot

UNITS = """
a i u e o ka ki ku ke ko ga gi gu ge go sa shi su se so za ji zu ze zo ta chi tsu te to da de do na ni nu ne no
ha hi fu he ho ba bi bu be bo pa pi pu pe po ma mi mu me mo ya yu yo ra ri ru re ro wa n
kya kyu kyo gya gyu gyo sha shu sho ja ju jo cha chu cho nya nyu nyo hya hyu hyo bya byu byo pya pyo mya myo
rya ryu ryo
b c d f g h j k l m p r s t w y z
maru toin hon machi taka yana ban naka tachi man shin nishi
""".split()


def encode(name):
    """The bytes a name field holds (without the NUL); ValueError when the name does not fit."""
    if not name or not name.isascii():
        raise ValueError(f"not a name: {name!r}")
    if len(name) <= LIMIT:
        return name.encode("ascii")
    text = name.lower()
    if text.capitalize() != name:
        raise ValueError(f"only the first letter of a long name is a capital: {name!r}")
    best = [()] + [None] * len(text)  # fewest units that spell each prefix
    for end in range(1, len(text) + 1):
        for index, unit in enumerate(UNITS):
            start = end - len(unit)
            if start >= 0 and text[start:end] == unit and best[start] is not None:
                if best[end] is None or len(best[start]) + 1 < len(best[end]):
                    best[end] = best[start] + (index,)
    if best[-1] is None or len(best[-1]) > UNITS_MAX:
        raise ValueError(f"name too long to store: {name!r}")
    return bytes([CODE, *(FIRST + i for i in best[-1])])


def decode(raw):
    if raw[:1] != bytes([CODE]):
        return raw.decode("ascii")
    end = next((i for i in range(1, len(raw)) if raw[i] < FIRST), len(raw))
    return "".join(UNITS[b - FIRST] for b in raw[1:end]).capitalize()


def table():
    """UNITS as the fixed slots bank.asm reads."""
    return b"".join(u.encode("ascii").ljust(SLOT, b"\0") for u in UNITS)
