"""The 3x7 letters a typed name too wide for its cell is drawn with, in two rows (tools/asm/bank.asm's tiny).

Drawn for this project. Rows 0-1 hold ascenders, 2-5 the small letters' body, 6 the descenders; capitals fill 0-5.
The table is a word a letter, a-z then A-Z: bits 28-31 the advance, bits 18-20 the top row, bits 0-2 the bottom one.
"""
from struct import pack

ROW = 46  # pixels of advances a row holds: 45 of ink, so a 48 px label still takes the "!" after the name

GLYPHS = {
    "a": "... ... ##. ..# ### ### ...", "b": "#.. #.. ##. #.# #.# ##. ...", "c": "... ... .## #.. #.. .## ...",
    "d": "..# ..# .## #.# #.# .## ...", "e": "... ... .#. ### #.. .## ...", "f": ".## #.. ##. #.. #.. #.. ...",
    "g": "... ... .## #.# .## ..# ##.", "h": "#.. #.. ##. #.# #.# #.# ...", "i": "# . # # # # .",
    "j": "..# ... ..# ..# ..# ..# ##.", "k": "#.. #.. #.# ##. ##. #.# ...", "l": "# # # # # # .",
    "m": "... ... ##. ### ### #.# ...", "n": "... ... ##. #.# #.# #.# ...", "o": "... ... .#. #.# #.# .#. ...",
    "p": "... ... ##. #.# ##. #.. #..", "q": "... ... .## #.# .## ..# ..#", "r": "... ... #.# ##. #.. #.. ...",
    "s": "... ... .## ##. ..# ##. ...", "t": ".#. .#. ### .#. .#. ..# ...", "u": "... ... #.# #.# #.# .## ...",
    "v": "... ... #.# #.# #.# .#. ...", "w": "... ... #.# ### ### ### ...", "x": "... ... #.# .#. .#. #.# ...",
    "y": "... ... #.# #.# .## ..# ##.", "z": "... ... ### ..# .#. ### ...",
    "A": ".#. #.# #.# ### #.# #.# ...", "B": "##. #.# ##. #.# #.# ##. ...", "C": ".## #.. #.. #.. #.. .## ...",
    "D": "##. #.# #.# #.# #.# ##. ...", "E": "### #.. ##. #.. #.. ### ...", "F": "### #.. ##. #.. #.. #.. ...",
    "G": ".## #.. #.. #.# #.# .## ...", "H": "#.# #.# ### #.# #.# #.# ...", "I": "### .#. .#. .#. .#. ### ...",
    "J": "..# ..# ..# ..# #.# .#. ...", "K": "#.# #.# ##. ##. #.# #.# ...", "L": "#.. #.. #.. #.. #.. ### ...",
    "M": "#.# ### ### #.# #.# #.# ...", "N": "##. #.# #.# #.# #.# #.# ...", "O": ".#. #.# #.# #.# #.# .#. ...",
    "P": "##. #.# #.# ##. #.. #.. ...", "Q": ".#. #.# #.# #.# ##. .## ...", "R": "##. #.# #.# ##. #.# #.# ...",
    "S": ".## #.. .#. ..# ..# ##. ...", "T": "### .#. .#. .#. .#. .#. ...", "U": "#.# #.# #.# #.# #.# ### ...",
    "V": "#.# #.# #.# #.# #.# .#. ...", "W": "#.# #.# #.# ### ### #.# ...", "X": "#.# #.# .#. .#. #.# #.# ...",
    "Y": "#.# #.# .#. .#. .#. .#. ...", "Z": "### ..# .#. .#. #.. ### ...",
}


def advance(letter):
    return len(GLYPHS[letter].split()[0]) + 1


def rows(letter):
    """Seven rows of 3 bits, the left column the high one."""
    return [int(row.ljust(3, ".").replace("#", "1").replace(".", "0"), 2) for row in GLYPHS[letter].split()]


def table():
    words = []
    for letter in GLYPHS:  # a-z then A-Z, the order above
        word = advance(letter) << 28
        for i, row in enumerate(rows(letter)):
            word |= row << 18 - 3 * i
        words.append(word)
    return pack("<52I", *words)


def layout(name):
    """[(letter, x, y)] as the game places them, and the width drawn."""
    out, x, y, widest = [], 0, 0, 0
    for letter in name:
        if not y and x + advance(letter) > ROW:
            x, y = 0, 8
        out.append((letter, x, y))
        x += advance(letter)
        widest = max(widest, x)
    return out, widest - 1
