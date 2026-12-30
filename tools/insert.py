"""The English build's edits to a fresh disc tree: proportional font, script, redrawn pictures, window sizes."""
from pathlib import Path
from struct import pack, pack_into, unpack_from

import creditroll
import eventtext
import gfx_faces
import marsmovie
import nameentry
import pilot
import textbank
import vwf


# Immediates of window sizes the game's code holds: (module, file offset, the original instruction, the new one)
WINDOWS = [
    ("MAIN", 0x215D4, 0x24060070, 0x240600B0),  # home command menu: 112 -> 176 px wide
    ("MAIN", 0x2C864, 0x24060090, 0x240600B0),  # medicine list, one column: 144 -> 176 px
    ("MAIN", 0x2C83C, 0x24060120, 0x24060138),  # medicine list, two columns: 288 -> 312 px
    ("MAIN", 0x24E10, 0x240600A0, 0x24060108),  # shop's buy list: 160 -> 264 px (the price column moved)
    ("MAIN", 0x382C4, 0x24070040, 0x24070060),  # equip report, one item a line: 4 -> 6 rows
    ("MAIN", 0x43558, 0x240600D8, 0x240600E8),  # sortie party to confirm, four 56 px columns: "Vigor 100" wrapped
    ("MAIN", 0x24A3C, 0x24060050, 0x24060060),  # shops: 80 -> 96 px, the pointer's room and "General Store"
    ("MAIN", 0x24C50, 0x24060060, 0x24060080),  # weapons, two columns: 96 -> 128 px ("Halberd", "Hammer")
    ("MAIN", 0x24D38, 0x24060040, 0x24060060),  # armor: 64 -> 96 px ("Head Armor" wrapped)
    ("MAIN", 0x255E4, 0x24060040, 0x24060060),  # sell categories: 64 -> 96 px ("Accessories" wrapped)
    # sell list: 160 px centred -> 208 px at x 8, so names fit and the count beside it ("In storehouse: 13", its box
    # 64 -> 96 px) stays on the screen; the price column moved (PATCHES). a1 was copied from a0: it keeps "centred".
    ("MAIN", 0x256E0, 0x24041000, 0x24040008),
    ("MAIN", 0x256E4, 0x00802821, 0x24051000),
    ("MAIN", 0x256E8, 0x240600A0, 0x240600D0),
    ("MAIN", 0x25708, 0x24060040, 0x24060060),
    # the status screen's header (name, gender, age): 80 -> 96 px, up to the portrait
    *((name, at, 0x24060050, 0x24060060) for name, at in
      (("MAIN", 0x3A16C), ("CMDMOD", 0x6224), ("CMDMOD2", 0x6268), ("KOSIN", 0xDD70), ("YOSHI", 0x62F4))),
    # the status screen's lower panel, 200 -> 210 px (bank.asm's panel_wrap knows it by this width)
    *((name, at, 0x240600C8, 0x240600D2) for name, at in
      (("MAIN", 0x3A19C), ("CMDMOD", 0x6254), ("CMDMOD2", 0x6298), ("KOSIN", 0xDDA0), ("YOSHI", 0x6324))),
    # the camp's bag, '"<item>": Throw it away' (243 px with the longest name), centred: 192 -> 256 px, or the name wraps
    # and scrolls off the top
    ("CMDMOD", 0x3A08, 0x240600C0, 0x24060100),
    ("CMDMOD2", 0x3A4C, 0x240600C0, 0x24060100),
    # headers with the family name, up to "Shichihonmatsu" (82 px):
    ("KOSIN", 0x335C, 0x24060050, 0x24060080),  # family list "<clan> Clan": 80 -> 128 px
    ("YOSHI", 0x20B0, 0x24060050, 0x24060080),  # its copy at the adoption
    ("KOSIN", 0x17D4, 0x24060070, 0x24060080),  # family tree "<clan> House": 112 -> 128 px
    ("INFO", 0x1AD0, 0x24060080, 0x240600B0),  # album "<clan> Clan Records": 128 -> 176 px
    ("INFO", 0x2600, 0x24060080, 0x240600B0),  # album "<clan> Clan Photos"
    ("INFO", 0x26C8, 0x240600A0, 0x240600E0),  # family photo page title, centred: 160 -> 224 px (up to 197 px)
    # family list rows: the age column moved past the longest names, 176 -> 184 px
    ("KOSIN", 0x339C, 0x240600B0, 0x240600B8),
    ("YOSHI", 0x20E4, 0x240600B0, 0x240600B8),
    # the family tree copies each name before drawing its label and stops after 5 bytes (slti v0,v0,5): "Sakura"
    # lost its last letter and coded names their end. The copy's buffer holds 10 bytes.
    ("KOSIN", 0x1EEC, 0x28420005, 0x28420007),
    ("KOSIN", 0x2B74, 0x24060050, 0x24060070),  # family tree "To <name>" box: 80 -> 112 px
    # god list (header and list), 176 -> 184 px: the cost and element columns moved right (PATCHES)
    *(("KOSIN", at, 0x240600B0, 0x240600B8) for at in (0x3AA0, 0x3ADC)),
    *(("YOSHI", at, 0x240600B0, 0x240600B8) for at in (0x3700, 0x3734)),
    # tournament bracket's team names, one sprite window each: left at x 12, 96 -> 100 px up to the lines; right at
    # x 208, 104 px to the paper's edge (narrow font, closer letters when too long: bank.asm's labels)
    ("GOZEN", 0x67848, 0x2404200F, 0x2404200C),
    ("GOZEN", 0x67854, 0x24060060, 0x24060064),
    ("GOZEN", 0x67910, 0x240420D1, 0x240420D0),
    ("GOZEN", 0x6791C, 0x24060060, 0x24060068),
    # the results' two scrolls: "Main Ikeda House Delegates" wrapped and pushed "Runner-Up" out (128 -> 136 px)
    ("GOZEN", 0x68EB8, 0x24060080, 0x24060088),
    ("GOZEN", 0x69044, 0x24060080, 0x24060088),
    # "Male" and "Female" on the new game's silhouettes: 16x16 windows (their height was a copy of the width), still
    # centred at x 104 and 216
    ("TITLE", 0x6F7C, 0x2404005C, 0x24040058),
    ("TITLE", 0x6F84, 0x24060010, 0x24060018),
    ("TITLE", 0x6FC4, 0x00C03821, 0x24070010),
    ("TITLE", 0x6FE4, 0x240400CC, 0x240400C2),
    ("TITLE", 0x6FEC, 0x24060010, 0x24060028),
    ("TITLE", 0x6FF0, 0x00C03821, 0x24070010),
    ("TITLE", 0xA0D0, 0x24060090, 0x240600A8),  # god list: name and "<element> God", 144 -> 168 px
    ("TITLE", 0x55FC, 0x24041FD8, 0x24041FD0),  # music test: "Select Track" is wider, so its centre moves left
    # name entry: "[L1]" icon overlaps "B" of "Back" at x 24; move "Back" to x 30 (ends at 54, clear of prompt at 64)
    ("TITLE", 0xD2A0, 0x24042018, 0x2404201E),
    # Shuten Doji's curse stood in two vertical lines: now two centred rows (style flag 10 off, 176 -> 32 px high)
    ("DMAP1", 0x8A580, 0x2403021B, 0x2403020B),
    ("DMAP1", 0x8A598, 0x240700B0, 0x24070020),
    # giving medicine: "for X-sama, one dose before bed" sets its width in a branch's delay slot (176 -> 240 px), and
    # "while X-sama's asleep" the same way (192 -> 240 px)
    ("MAIN", 0x2CD2C, 0x240600B0, 0x240600F0),
    ("MAIN", 0x2CD44, 0x240600C0, 0x240600F0),
    # square windows whose height was a copy of the width: the town's menu, Sell / Bestow, an event's choice
    ("MAIN", 0x22230, 0x24060030, 0x24060050),
    ("MAIN", 0x22238, 0x00C03821, 0x24070030),
    ("MAIN", 0x3F070, 0x24060020, 0x24060028),
    ("MAIN", 0x3F074, 0x00C03821, 0x24070020),
    ("DEVMOD", 0xD5E0, 0x24060030, 0x24060038),
    ("DEVMOD", 0xD5E8, 0x00C03821, 0x24070030),
    # the developers' battle set-up: 48 -> 56 and 64 -> 72 px (height and width were copies of another register)
    ("BTL", 0x31B8, 0x24060030, 0x24060038),
    ("BTL", 0x31DC, 0x00C03821, 0x24070030),
    ("BTL", 0x3684, 0x00803021, 0x24060048),
    # battle: the plate over the commands with the name of the member giving them, 48 -> 72 px ("Matsubahiko": 65)
    *((name, at, 0x24060030, 0x24060048) for name, at in
      (*((f"DMAP{i}", 0x86D4) for i in range(1, 10)), ("BTLMOD", 0x86D4), ("BTLMOD2", 0x7BDC), ("GOZEN", 0x7BDC),
       ("BTL", 0x24AC4), ("DUEL", 0x7884), ("OPEN", 0x2A0E4))),
]
WINDOWS_BY_HAND = tuple(WINDOWS)
# Every other window whose English is wider than its Japanese, measured from the code by tools/windows.py --fit
FITTED = Path(__file__).with_name("windows.tsv")
WINDOWS += [(name, int(at, 16), int(old, 16), int(new, 16)) for name, at, old, new, *_ in
            (line.split("\t") for line in FITTED.read_text(encoding="utf8").splitlines()[1:])]
# The battle panel prints a column a member (56 px apart): its name row, {y:20}<s><s>{c06}<s>, takes the narrow font
# (code 04, in the string's padding) before the name, so that given names fit.
NAME_ROW = (b"\x08\x20\x14\x14\x06\x14\0\0", b"\x08\x20\x14\x14\x06\x04\x14\0")
# The status screen's four gear rows, "equipment, art": one column, as each has a page to itself (bank.asm's
# gear_print), at x 16 ({x:04}) for the 16 px blank an icon stands in, which is 4 px in the English font. The blank
# stays before it: a line with no glyph has no height, and an empty row would lie on the next.
GEAR_ROW = (b"\x0a\x20" + b"\x0d\x20\x06\x14\x07\x19\x14" * 4 + b"\0",
            (b"\x0a\x20" + b"\x0d\x20\x07\x04\x06\x14" * 4).ljust(31, b"\0"))
# Format strings and column jumps the code holds as data (rows with no text): (module, file offset, old, new).
# {x:NN} is code 07, in 4 px units.
PATCHES = [
    # "Oni Defeated" headings, sprites of x, y (from the screen's middle), u, v, width, height: the narrow ones were cut
    # at 32 px. Reading: x 32 -> 30, 41 px wide; HP, Attack, Defense: x 48 -> 40, 42 px, up to their values at 83
    *(("FIELD", at, x + y + bytes((0, v, 32, 16)), new + y + bytes((0, v, wide, 16))) for at, x, y, v, new, wide in (
        (0x21062, b"\x80\xff", b"\xe1\xff", 0x00, b"\x7e\xff", 41),
        (0x21052, b"\x90\xff", b"\xf1\xff", 0x10, b"\x88\xff", 42),
        (0x21042, b"\x90\xff", b"\x01\x00", 0x20, b"\x88\xff", 42),
        (0x21032, b"\x90\xff", b"\x11\x00", 0x30, b"\x88\xff", 42))),
    # its best arts: "Spirit Sword Sweep" is 104 px and x 192 leaves 96, so the narrow font (code 04) at x 172, the
    # heading as far left (+56 -> +36); the name's reading x 48 -> 52, off its heading. Known oni, then unknown ones
    ("FIELD", 0x20FE2, b"\x38\0\xf1\xff\0\x80", b"\x24\0\xf1\xff\0\x80"),
    *(("FIELD", at, b"\x0a\x07\x0c\x04\x14", b"\x0a\x07\x0d\x04\x14") for at in (0x490, 0x4D0)),
    *(("FIELD", at, b"\x05\x07\x30", b"\x04\x07\x2b") for at in (0x4B0, 0x4BF, 0x4F4, 0x508)),
    # the list's rows start in the wide font again (code 05) after a name in the narrow one
    ("FIELD", 0x518, b"\x0e\x0d\x0d\x06\x14\0\0\0", b"\x0e\x0d\x0d\x05\x06\x14\0\0"),
    # HP, Attack, Defense: x 56 -> 60, "Defense" touched three digits
    *(("FIELD", at, b"\x0d\x07\x0e", b"\x0d\x07\x0f") for at in (0x49A, 0x4A5, 0x4B4, 0x4DA, 0x4E7, 0x4FA)),
    # medicine row: the name in the narrow font (code 04 moved before it), so both columns hold the longest names
    ("MAIN", 0xC264, b"\x14\x14\x06\x14\x14\x04\x13\x06", b"\x14\x14\x06\x04\x14\x14\x13\x06"),
    ("MAIN", 0xC274, b"\x0d\x07\x26\0", b"\x0d\x07\x28\0"),  # second column: x 152 -> 160
    ("MAIN", 0xC278, b"\x07\x16\0", b"\x07\x1f\0"),  # first column's price: x 88 -> 124
    ("MAIN", 0xC27C, b"\x07\x3c\0", b"\x07\x46\0"),  # second column's price: x 240 -> 280
    # price chart: the legend's lines (32 px, 16 px into a name) become 12 px behind the names; Charcoal needs a wider box
    ("MAIN", 0xAA9CC, b"\x06\x0d\x14\x1b\x14\x4c\x84\xbc", b"\x06\x0d\x14\x1d\x29\x61\x99\xdc"),  # widths / 8, x
    ("MAIN", 0x2EB0C, b"\x20\x00\x42\x24", b"\x0c\x00\x42\x24"),
    # sell list row: the name in the narrow font (code 04 moved before it), the price x 112 -> 168
    # an item's icon stands 16 px left of the cursor mark, in a blank (20) that is 4 px in the English font: x 16 instead
    ("MAIN", 0xCD04, b"\x0e\x0d\x20\x06\x14\x07\x1c\x04\x13\x06\0", b"\x0e\x0d\x07\x04\x06\x04\x14\x07\x2a\x13\x06"),
    # Equip Gear's candidates take the same row once they stand in one column (gear_places), and no price belongs there:
    # its number wrapped and pushed each icon a line down. The other modules use the row for nothing else; MAIN's comes
    # from GEAR_LIST and takes the place of a debug message, "im_max %d".
    *((name, at, b"\x0e\x0d\x20\x06\x14\x07\x1c\x04\x13\x06\0", b"\x0e\x0d\x07\x04\x06\x04\x14\0")
      for name, at in (("CMDMOD", 0x424), ("CMDMOD2", 0x424), ("DUEL", 0x624E0))),
    ("MAIN", 0xCD30, b"im_max %", b"\x0e\x0d\x07\x04\x06\x04\x14\0"),
    *((name, at, b"\x0e\x0d\x20\x06\x14\x07\x18\x20\x06\x14\x07\x30\x20\x06\x14",
       b"\x0e\x0d\x20\x07\x04\x06\x14\x07\x1c\x06\x14\x07\x34\x06\x14")
      for name, at in (("MAIN", 0xCD20), ("CMDMOD", 0x440), ("CMDMOD2", 0x440))),
    # equip report: the second item of a pair starts a line ({br}) instead of at x 104, which English names pass
    ("MAIN", 0x17200, b"\x07\x1a\x14\0", b"\x0d\x14\0\0"),
    # family tree portrait labels, {name} and {colour}{name}: the narrow font (code 04), as the label is 48 px of the
    # portrait's own texture
    ("KOSIN", 0x3A4, b"\x14\x14\0\0", b"\x04\x14\x14\0"),
    ("KOSIN", 0x3A8, b"\x14\0\0\0", b"\x04\x14\0\0"),
    # the "！" appended to each name there: a full-width glyph starts on a 4 px word and cuts the letter before it
    ("MAIN", 0x17294, b"\x81\x49\0", b"!\0\0"),
    # a god's gene page: no reading under the name, as it is the same in English (engtext.GENE_PAGES). `move a2, s3`
    # becomes `addiu a2, a0, n`: the 00 at the end of the format's own place, an empty string
    ("KOSIN", 0xCDE0, pack("<I", 0x02603021), pack("<I", 0x24860000 | 35)),
    ("YOSHI", 0x5364, pack("<I", 0x02603021), pack("<I", 0x24860000 | 31)),
    # god list rows: the narrow font (code 04) from the name on, and the cost column x 112 -> 128, past the longest
    # names filled into "Tajikaranushi %s" (124 px)
    ("KOSIN", 0x78C, b"\x20\x14\x06\x14\x07\x1c\x04\x13\x05", b"\x20\x14\x06\x04\x14\x07\x20\x13\x05"),
    ("YOSHI", 0x13F0, b"\x0e\x0d\x06\x14\x07\x1c\x04\x13\x05", b"\x0e\x0d\x06\x04\x14\x07\x20\x13\x05"),
]
# The tournament's prizes: nine items in three columns of 80 px, where names have up to 131. Two columns of 144 px and five
# rows, in a window of 304 x 80 (288 x 48); the icon of prize i stands at (i % 2 * 144 + 4, i / 2 * 16).
PRIZE_ROW = b"\x07\x04\x06\x14\x07\x28\x06\x14\x0d"
PATCHES += [("GOZEN", 0x65C88, b"\x0a\x0e" + b"\x0d\x07\x04\x06\x14\x07\x1c\x06\x14\x07\x34\x06\x14" * 3 + b"\0\0\0",
             b"\x0a\x0e\x0d" + PRIZE_ROW * 4 + PRIZE_ROW[:4] + b"\0"),
            ("GOZEN", 0x693FC, b"\x20\x01\x06\x24\x30\0\x07\x24", b"\x30\x01\x06\x24\x50\0\x07\x24"),
            ("GOZEN", 0x69460, b"\x03\0\x05\x24", b"\x02\0\x05\x24"),  # i % 3
            ("GOZEN", 0x69470, b"\x03\0\x05\x24\x40\x80\x02\0", b"\x02\0\x05\x24\xc0\x80\x02\0"),  # i / 3; v0 * 2 -> v0 * 8
            ("GOZEN", 0x6947C, b"\x40\x81\x10\0", b"\0\x81\x10\0")]  # (+ v0) * 32 -> * 16
# The gear page of the party panel (camp and tournament; left and right turn its pages): weapon and armor, helm and
# accessory, two a row of 208 px, 104 px apart. English names are up to 131, 97, 84 and 92 px in the narrow font (code 04):
# weapon and armor get a row each and the last two share the third, which the Japanese leaves empty, 100 px apart. The first
# format takes the place of a debug message and the second the room of both: each must open with its own font code. The
# icons are four records of one sprite frame: x, y, ...
PATCHES += [patch for name, message, old, call, lui, addiu, debug, first, icons in (
                ("CMDMOD", 0x48, b"cm_menu()\n", 0x2AB4, 0x3C04800B, 0x24847BDC, (0x3C04800B, 0x24847A38), 0x1EC, 0x1EB4C),
                ("CMDMOD2", 0x48, b"cm_menu()\n", 0x2AD8, 0x3C04800B, 0x24847BDC, (0x3C04800B, 0x24847A38), 0x1EC, 0x1EBE8),
                ("MAIN", 0x9848, b"gm_setup(%", 0x35A20, 0x3C04800D, 0x2484E3FC, (0x3C04800C, 0x24841238), 0x16A0C, 0x717EC))
            for patch in (
                (name, message, old, b"\x04\x0a\x07\x04\x14\x0d\x07\x04\x14\0"),
                (name, call, pack("<2I", lui, addiu), pack("<2I", *debug)),
                (name, call + 0x2C, pack("<2I", lui, addiu + 8), pack("<2I", lui, addiu)),
                (name, first, b"\x0a\x07\x04\x14\x07\x1e\x14\0\x0d\x07\x04\x14\x07\x1e\x14\0",
                 b"\x04\x0d\x07\x04\x14\x07\x1d\x14".ljust(16, b"\0")),
                (name, icons, pack("<2h", 104, 16), pack("<2h", 100, 32)),
                (name, icons + 16, pack("<2h", 0, 16), pack("<2h", 0, 32)),
                (name, icons + 32, pack("<2h", 104, 0), pack("<2h", 0, 16)))]
# The member cards (96 px): name, or name and age. The row takes the narrow font (code 04) and the age moves from x 48 to
# x 60, past the widest names (the cards' Vigor and Loyalty rows are text: "{narrow}<s>{x:0F}Vig ...").
PATCHES += [(name, at, old, new) for name, base in
            (("MAIN", 0x17328), ("CMDMOD", 0x4C4), ("CMDMOD2", 0x4C4), ("DUEL", 0x624A8))
            for at, old, new in (
                (base, b"\x0a\x14\0\0", b"\x0a\x04\x14\0"),
                (base + 4, b"\x0a\x14\x07\x0c\x14\0\0\0", b"\x0a\x04\x14\x07\x0f\x14\0\0"))]
# Enemies of a kind are told apart by a letter the code writes behind the copied name: "Benikobe CaptainA". The ten
# instructions become ten that write a space first. The copy has 20 bytes: a name longer than its Japanese is a stub there.
LETTERS = {**{name: (0x80C0, 0x8012, 0xD6F8) for name in ("BTLMOD", *(f"DMAP{i}" for i in range(1, 10)))},
           "BTLMOD2": (0x75C8, 0x8012, 0xBCF8), "GOZEN": (0x75C8, 0x8012, 0xBCF8), "BTL": (0x244B0, 0x8014, 0x9AE8),
           "DUEL": (0x71B4, 0x8011, 0x6B28), "OPEN": (0x29AD0, 0x8014, 0xF108)}
PATCHES += [(name, at,
             pack("<10I", 0x3C040000 | hi, 0x24840000 | lo, 0x00101880, 0x00641821, 0x02222021, 0x90630002,
                  0x00511021, 0x24630041, 0xA0830020, 0xA0400021),
             pack("<10I", 0x3C040000 | hi, 0x00101880, 0x00641821, 0x90630000 | lo + 2, 0x00511021, 0x24630041,
                  0x24040020, 0xA0440020, 0xA0430021, 0xA0400022))
            for name, (at, hi, lo) in LETTERS.items()]
# MAIN's list of items in one column: the shop's (six rows) and, with English names, Equip Gear's (five). The same code
# without its spare words, and with a second format for a list of five rows (0xCD04 + 0x2C, see PATCHES).
GEAR_LIST = (0x2F0D8, (
    0x8EA21B64, 0x00000000, 0x0082102A, 0x1040001A, 0x00041080, 0x8E8323C8, 0x00000000, 0x00431021,
    0x8C510000, 0x00000000, 0x96240000, 0x0C00AFA0, 0x00000000, 0x3C038016, 0x8C6423C4, 0x00000000,
    0x00440018, 0x00002012, 0x0C009995, 0x24050064, 0x02202021, 0x0C039C99, 0x00408021, 0x3C04800C,
    0x248446F4, 0x00402821, 0x0C007906, 0x02003021), (
    0x8EA21B64, 0x00048080, 0x0082102A, 0x1040001A,  # lw v0, count / sll s0, a0, 2 / slt v0, a0, v0 / beqz v0, empty
    0x8E8323C8, 0x00000000, 0x02031021, 0x8C510000, 0x00000000,  # s1 = items[a0]
    0x96240000, 0x0C00AFA0, 0x8E9023C4, 0x00500018, 0x00002012,  # its price * the shop's rate
    0x0C009995, 0x24050064, 0x00408021,  # s0 = that / 100
    0x0C039C99, 0x02202021, 0x8EA31B54, 0x00402821,  # a1 = its name, v1 = the list's rows
    0x2463FFFB, 0x3C04800C, 0x14600002, 0x248446F4, 0x2484002C,  # a0 = the format, or five rows' own
    0x0C007906, 0x02003021))  # print
PATCHES += [("MAIN", GEAR_LIST[0], *(pack("<28I", *words) for words in GEAR_LIST[1:]))]
# The same header's format, a data row: name, column 16, gender. "Male" does not fit after column 16: the row takes the
# narrow font (code 04, one byte of the padding after it) and column 15, past the longest names.
HEADER = (b"\x0a\x14\x07\x10\x14\x0d\x20\x14\0\0", b"\x0a\x04\x14\x07\x0f\x14\x0d\x20\x14\0")
HEADERS = 5
# What a fighter gained, after a battle: a label and four numbers in front of arrows 32 px apart. The Japanese lines are as
# wide as the window and wrap by themselves. The English has columns; engtext.GAINS brings the font and the line breaks.
GAINS = (b"\x0e\x0f\x14\x0e\x01\x04\x13\x03 \x0e\x07\x04\x13\x03 \x0e\x05\x04\x13\x03 \x0e\x03\x04\x13\x03 \0",
         b"\x0e\x0f\x14\x07\x06\x0e\x01\x13\x03\x07\x0e\x0e\x07\x13\x03\x07\x16\x0e\x05\x13\x03\x07\x1e\x0e\x03\x13\x03\0")
GAINS_PANELS = 15
# Equip Gear's line for an aptitude that a ring changes: Heart or Mind, the element, its value, an arrow, the difference,
# in 96 px. "MindWater 24" pushed the difference onto the next line. Now a blank, three digits, the arrow at x 68 and the
# difference at 80; engtext.GAINS brings the font and the line break.
APTITUDE = (b"\x0d\x14\x14\x04\x13\x04\x14\x04\x13\x03\x0e\x0f\0\0\0\0",
            b"\x14 \x14\x13\x03\x07\x11\x14\x07\x14\x13\x03\x0e\x0f\0\0")
# The gear and the travel bag in battle, two names a row. An icon stands on each cursor mark, in two half-width blanks (A0)
# that are 8 px in the English font and not 16, so it hid the first letter. Now each name starts 16 px after its mark, and
# the marks are at x 0 and 144 (gear) or 140 (bag): 131 px, the longest name, fits on both sides. One blank stays, for the
# height of an empty row. The bag's L1 and R1 stood beside the first row; they go up to the window's border (y 10 -> 1 and
# 3, as R1 stands under the end of a long description). page_marks moves its down arrow off the second column's icon.
FIGHT_GEAR = (b"\x07\x08\x06\xa0\xa0\x14\0\0\x07\x28\x06\xa0\xa0\x14\x0d\0", b"\x06\xa0\x07\x04\x14\0\0\0\x07\x24\x06\x07\x28\x14\x0d\0")
FIGHT_BAG = (b"\x07\x08\x06\xa0\xa0\x14\x14\0\x07\x28\x06\xa0\xa0\x14\x14\x0d\0",
             b"\x06\xa0\x07\x04\x14\x14\0\0\x07\x23\x06\x07\x27\x14\x14\x0d\0")
FIGHT_L1 = (b"\x0e\0\x06\x24\x0a\0\x07\x24", b"\x0e\0\x06\x24\x01\0\x07\x24")  # addiu a2, zero, 14 / addiu a3, zero, 10
FIGHT_R1 = (b"\x10\0\xa6\x84\x0a\0\x07\x24", b"\x10\0\xa6\x84\x03\0\x07\x24")  # lh a2, 0x10(a1) / addiu a3, zero, 10
# The line over that gear list, "name(reading)": the reading stood at x 96, on the end of longer names. It follows the name.
FIGHT_TITLE = (b"\xa0\x14\xa0\x07\x18\x04\x28\x14\x29\x0d\0", b"\x14\xa0\x04\x28\x14\x29\x0d\0\0\0\0")
# The status panel in battle: 224 -> 288 px, so its last two rows hold two gear names of 131 px (x 24, 120 -> 8, 144); the
# first row's sex and class go from x 128 and 160 to 168 and 200, behind the family and given name. engtext.STOPS and
# NUMBERS spread the rows of numbers between them.
PANEL_CALL = (b"\x18\0\x05\x24\xe0\0\x06\x24\xc0\0\x07\x24\x28\0\x04\x24", b"\x18\0\x05\x24\x20\x01\x06\x24\xc0\0\x07\x24\x10\0\x04\x24")
PANEL_NAME = (b"\x07\x04\x14\xa0\x14\xa0\x07\x20\x14\xa0\x07\x28\x05\x14\x0d\0", b"\x07\x04\x14\xa0\x14\xa0\x07\x2a\x14\xa0\x07\x32\x05\x14\x0d\0")
PANEL_GEAR = (b"\x07\x06\x14\x07\x1e\x14\x0d\0", b"\x07\x02\x14\x07\x24\x14\x0d\0")
FORMATS = ((HEADER, HEADERS, "status headers"), (GAINS, GAINS_PANELS, "growth panels"), (APTITUDE, 3, "aptitude lines"),
           (FIGHT_TITLE, 15, "gear titles in battle"), (PANEL_CALL, 15, "status panels in battle"),
           (PANEL_NAME, 14, "names in the status panel"), (PANEL_GEAR, 14, "gear rows of the status panel"),
           (FIGHT_GEAR, 15, "gear lists in battle"), (FIGHT_BAG, 15, "bag lists in battle"),
           (FIGHT_L1, 15, "L1 buttons in battle"), (FIGHT_R1, 15, "R1 buttons in battle"))


STRLEN, MEASURE = 0x800418EC, 0x80049F90  # bank.asm's measure
# Calls of strlen that size a window, by module and address: they get the drawn width of the English instead.
MEASURED = [("MAIN", 0x800E98F8), ("TITLE", 0x800C35E0), ("MAIN2", 0x800C75A4),
            *((f"DMAP{i}", 0x80128DFC) for i in range(1, 10))]  # the dungeon location box


def jal(address):
    return 0x0C000000 | (address & 0x0FFFFFFF) >> 2


LABEL, LABEL_SIZED, ITSELF = 0x80128DF0, 0x80128E20, 0x80128E08  # DMAPn: place label(text) / (text, bytes)


def relabel(modules):
    """Some dungeon labels are drawn with the Japanese byte count in the code; let those measure the text too."""
    count = 0
    for path, data in modules.items():
        if not path.stem.startswith("DMAP") or path.suffix != ".BIN":
            continue
        for at in range(0, len(data) - 3, 4):
            if at != ITSELF - textbank.BASE and unpack_from("<I", data, at)[0] == jal(LABEL_SIZED):
                pack_into("<I", data, at, jal(LABEL))
                count += 1
    if not count:
        raise ValueError("no dungeon labels found")


# The new game's fire screen (TITLE) writes the campaign title down a 32x192 canvas, one Shift-JIS glyph at a time. An
# English title is too long for that and its letters are single bytes: the canvas becomes a 288x16 line across the
# screen's middle (window flags without 10, vertical) and bank.asm's title_centre prints the whole title on it.
FIRE_WINDOW = [(0xA35C, 0x24041008, 0x24041000), (0xA364, 0x24060020, 0x24060120), (0xA36C, 0x24030233, 0x24030223),
               (0xA37C, 0x240700C0, 0x24070010)]
FIRE_LOOP = (0xA648, 0x800C20F0)  # after `addiu s0, v0, 0x1a` (the title); where the glyph loop ends


def fire_title(modules, symbols):
    data = next(data for path, data in modules.items() if path.name == "TITLE.BIN")
    for at, old, new in FIRE_WINDOW:
        if unpack_from("<I", data, at)[0] != old:
            raise ValueError(f"fire title {at:#x}: not the expected instruction")
        pack_into("<I", data, at, new)
    at, end = FIRE_LOOP
    if unpack_from("<I", data, at - 4)[0] != 0x2450001A:
        raise ValueError("fire title loop not found")
    # jal title_centre / a0 = s0 / j past the loop / nop
    pack_into("<4I", data, at, jal(symbols["title_centre"]), 0x02002021, jal(end) & 0x03FFFFFF | 0x08000000, 0)


def widen(modules):
    calls = [(name, address - textbank.BASE, jal(STRLEN), jal(MEASURE)) for name, address in MEASURED]
    for name, at, old, new in WINDOWS + calls:
        paths = [p for p in modules if p.stem == name and p.suffix == ".BIN"]
        for path in paths:
            if unpack_from("<I", modules[path], at)[0] != old:
                raise ValueError(f"{name} {at:#x}: not the expected instruction")
            pack_into("<I", modules[path], at, new)
        if not paths:
            raise ValueError(f"no module {name}")


# A table the extractor misses (the sound setting's values, in CMDMOD and its copies): 16x16 font, katakana. The
# English drops the 05 02 prefix, so it draws in the menu's proportional font like ON and OFF beside it.
SOUND = [(b"\x05\x02\xbd\xc3\xda\xb5\0\0", b"Stereo\0\0"), (b"\x05\x02\xd3\xc9\xd7\xd9\0\0", b"Mono\0\0\0\0")]


def sound_values(modules):
    for old, new in SOUND:
        hits = [data for path, data in modules.items() if path.suffix == ".BIN" and old in data]
        if not hits:
            raise ValueError("sound setting values not found")
        for data in hits:
            data[:] = data.replace(old, new)


def patches(modules):
    for name, at, old, new in PATCHES:
        file = name if "." in name else f"{name}.BIN"
        data = next(data for path, data in modules.items() if path.name == file)
        if data[at:at + len(old)] != old:
            raise ValueError(f"{name} {at:#x}: not the expected bytes")
        data[at:at + len(new)] = new


LIST_COLUMNS, LIST_PRINT = 0x8002C940, 0x8001E418  # list_columns(list, columns, rows) / print(format, a, b)
TWO_COLUMNS = b"\x0e\x0d\x20\x06\x14\x07\x18\x20\x06\x14\0"  # the list widget's row of two cells


def item_list_places(data):
    """(offsets of the column counts of the 8-row, 3-column lists, offsets of the two-column row's print)."""
    words = unpack_from(f"<{len(data) // 4}I", data)
    counts, prints = [], []
    for i, word in enumerate(words):
        if word == jal(LIST_COLUMNS):
            near = range(i - 8, i + 2)
            three = [k for k in near if words[k] == 0x24050003]  # addiu a1, zero, 3
            if three and any(words[k] == 0x24060008 for k in near):  # addiu a2, zero, 8
                counts.append(three[-1] * 4)
    at = data.find(TWO_COLUMNS)
    if at >= 0:
        address = textbank.BASE + at
        lo, hi = address & 0xFFFF, (address + 0x8000) >> 16
        for i, word in enumerate(words):
            if word == 0x24840000 | lo and words[i - 1] == 0x3C040000 | hi:  # lui a0 / addiu a0
                call = next(k for k in range(i + 1, i + 4) if words[k] == jal(LIST_PRINT))
                prints.append(call * 4)
    return counts, prints


def item_lists(modules, symbols):
    """The storehouse and travel bag lists: two columns, so item names fit."""
    total = [0, 0]
    for path, data in modules.items():
        if path.suffix != ".BIN":
            continue
        counts, prints = item_list_places(data)
        for at in counts:
            pack_into("<I", data, at, 0x24050002)
        for at in prints:
            pack_into("<I", data, at, jal(symbols["list_print2"]))
        total = [total[0] + len(counts), total[1] + len(prints)]
    if not all(total):
        raise ValueError(f"item lists not found: {total}")
    print(f"item lists: {total[0]} set to two columns, {total[1]} row prints")


def status_header(modules):
    for (old, new), count, what in FORMATS:
        hits = [data for path, data in modules.items() if path.suffix == ".BIN" and old in data]
        if len(old) != len(new) or len(hits) != count or any(data.count(old) != 1 for data in hits):
            raise ValueError(f"{len(hits)} {what} instead of {count}")
        for data in hits:
            at = data.find(old)
            data[at:at + len(new)] = new


# BTL 0x800E0BDC (position, -, last position): shows or hides L1 and the up arrow, R1 and the down arrow, by bit 2 of
# +0x24 of their sprites. 65 words; a shorter one has room to place the down arrow as well: x 276 of the window under the
# bag's two columns, and the middle (148), between two columns, under the four of the spells.
MARKS_START, MARKS_WORDS, MARKS_END = (0x00803821, 0x1CE0000F, 0x2405FFFB), 65, (0x03E00008, 0xAC620024)
LIST_SIZE = 0x00C70018  # mult a2, a3 (columns, rows) where the list is set up; the next word stores the columns
DOWN_ARROW_X = 404  # less 64 a column


def page_mark_places(data):
    """[(offset, new code)] of the routine that shows the bag's page buttons in battle."""
    places, start = [], pack("<3I", *MARKS_START)
    at = data.find(start)
    while at >= 0:
        old = unpack_from(f"<{MARKS_WORDS}I", data, at)
        if old[-2:] != MARKS_END or old[3] >> 16 != 0x3C02 or old[7] & 0xFFFF != old[3] & 0xFFFF:
            raise ValueError(f"page marks: unknown routine at {at:#x}")
        columns = unpack_from("<I", data, data.rfind(pack("<I", LIST_SIZE), 0, at) + 4)[0]
        if columns >> 16 != 0xAC46 or not 0 < (old[9] & 0xFFFF) - (columns & 0xFFFF) < 0x80:  # sw a2, x(v0), a neighbour
            raise ValueError(f"page marks: no column count before {at:#x}")
        code = [old[3], 0x00406021,  # lui v0, the two tables' upper half / move t4, v0
                0x8C480000 | old[4] & 0xFFFF, 0x8C490000 | old[9] & 0xFFFF,  # lw t0 (L1, R1) / t1 (up, down)
                0x0004502A, 0x0086582A, 0x000A5080, 0x000B5880]  # t2 = (0 < a0) << 2 / t3 = (a0 < a2) << 2
        for table, sprite, shown in ((8, 0, 10), (9, 0, 10), (8, 4, 11), (9, 4, 11)):
            code += [0x8C030000 | table << 21 | sprite, 0, 0x8C620024, 0,  # lw v1, sprite(table) / lw v0, 0x24(v1)
                     0x34420004, 0x00401026 | shown << 16, 0xAC620024]  # ori v0, 4 / xor v0, shown / sw v0, 0x24(v1)
        code += [0x8D820000 | columns & 0xFFFF, 0x24080000 | DOWN_ARROW_X, 0x00021180,  # lw v0, columns(t4) / li t0 / v0 *= 64
                 0x01021023, 0x03E00008, 0xA462004C]  # v0 = t0 - v0 / jr ra / sh v0, 0x4C(v1)
        places.append((at, pack(f"<{MARKS_WORDS}I", *code, *[0] * (MARKS_WORDS - len(code)))))
        at = data.find(start, at + 4)
    return places


def page_marks(modules):
    count = 0
    for path, data in modules.items():
        if path.suffix == ".BIN":
            for at, new in page_mark_places(data):
                data[at:at + len(new)] = new
                count += 1
    if count != 15:
        raise ValueError(f"{count} page mark routines instead of 15")


def name_rows(modules):
    for (old, new), what in ((NAME_ROW, "battle name rows set narrow"), (GEAR_ROW, "gear rows set to one column")):
        count = 0
        for path, data in modules.items():
            if path.suffix == ".BIN":
                count += data.count(old)
                data[:] = data.replace(old, new)
        if not count:
            raise ValueError(f"{what}: none found")
        print(f"{what}: {count}")


# Its window, x centred, y 176, 216 x 48 px: 232 wide, so the fourth column holds its name too. Every copy of the
# call: li a0,0x1000 / li a1,0xb0 / li a2,0xd8 / li a3,0x30.
PANEL_WIDTH, PANEL_WIDER, PANEL_NEAR = 0x240600D8, 0x240600E8, (0x240500B0, 0x24070030)


def panel_places(data):
    """Offsets of the width in the battle panel's window call."""
    return [at for at in range(20, len(data) - 23, 4) if unpack_from("<I", data, at)[0] == PANEL_WIDTH
            and all(word in unpack_from("<11I", data, at - 20) for word in PANEL_NEAR)]


def panel_window(modules):
    count = 0
    for path, data in modules.items():
        if path.suffix != ".BIN":
            continue
        for at in panel_places(data):
            pack_into("<I", data, at, PANEL_WIDER)
            count += 1
    if not count:
        raise ValueError("no battle panel window found")
    print(f"battle panel windows widened: {count}")


CAPTIONERS = ("OPEN", "DINTER")  # the movie modules, each with its own caption printer
GETFONT = 0x8001B54C
# sw ra,0x14(sp) and friends of the printer's setter: keep the string, after measuring where to start
SETTER = (0x27BDFFE8, 0xAFB00010, 0xAFBF0014, None, 0x00808021, 0x8FBF0014, None, None, 0x8FB00010, 0x03E00008,
          0x27BD0018)


def caption_places(data):
    """(setter, glyph epilogue, the space branch's delay slot, the printer's x start) as offsets and one address."""
    words = list(unpack_from(f"<{len(data) // 4}I", data))
    setters = [i for i in range(len(words) - len(SETTER))
               if all(w is None or words[i + k] == w for k, w in enumerate(SETTER))
               and words[i + 3] >> 26 == 3 and words[i + 6] >> 16 == 0x3C02 and words[i + 7] >> 16 == 0xAC50]
    calls = [i for i, w in enumerate(words) if w == jal(GETFONT)]
    if len(setters) != 1 or len(calls) != 1:
        raise ValueError(f"caption printer not found: {len(setters)} setters, {len(calls)} glyph calls")
    setter, call = setters[0], calls[0]
    epilogue = words.index(0x03E00008, call) - 8  # lui v1 / lw v0 = x / three lw / addiu v0, 8 / sw / jr
    if (words[epilogue] >> 16 != 0x3C03 or words[epilogue + 1] >> 16 != 0x8C62
            or words[epilogue + 6] != 0x24420008 or words[epilogue + 7] >> 16 != 0xAC62):
        raise ValueError("caption glyph epilogue not as expected")
    skips = [i for i in range(call - 16, call) if words[i] >> 16 == 0x1222 and words[i + 1] >> 16 == 0x3C03]
    if len(skips) != 1 or skips[0] + 1 + (words[skips[0]] & 0xFFFF) != epilogue + 1:
        raise ValueError("caption space branch not as expected")
    return setter * 4, epilogue * 4, (skips[0] + 1) * 4, words[epilogue] & 0xFFFF, words[epilogue + 1] & 0xFFFF


def captions(modules, symbols):
    """Send the movie captions through bank.asm: stubs followed, centred by the English, proportional."""
    done = []
    for path, data in modules.items():
        if path.stem not in CAPTIONERS or path.suffix != ".BIN":
            continue
        setter, epilogue, delay, hi, x = caption_places(data)
        hi_string, string = unpack_from("<I", data, setter + 24)[0] & 0xFFFF, unpack_from("<I", data, setter + 28)[0] & 0xFFFF
        old = list(unpack_from("<10I", data, epilogue))
        measure = (unpack_from("<I", data, setter + 12)[0] & 0x03FFFFFF) << 2 | 0x80000000
        start = measure - textbank.BASE
        while unpack_from("<I", data, start)[0] != 0x24020140:  # addiu v0, zero, 320
            start += 4
        x_start = unpack_from("<I", data, start + 16)[0]  # sw v0, x_start(v1), in the delay slot
        if x_start >> 16 != 0xAC62 or hi != hi_string:
            raise ValueError("caption measure not as expected")
        pack_into("<11I", data, setter,
                  0x27BDFFE8, 0xAFBF0014, jal(symbols["cap_set"]), 0,  # sp, sw ra, jal cap_set
                  0x3C080000 | hi_string, 0x8FBF0014,  # lui t0, lw ra
                  0xAD020000 | string, 0xAD030000 | x_start & 0xFFFF,  # sw v0, sw v1
                  0x03E00008, 0x27BD0018, 0)
        pack_into("<10I", data, epilogue,
                  0x3C050000 | hi, jal(symbols["cap_advance"]), 0x24A50000 | x,  # a1 = &x
                  *old[2:6], 0x03E00008, old[9], 0)  # lw ra, s2, s1, s0; jr ra; addiu sp
        pack_into("<I", data, delay, 0x3C050000 | hi)  # a space branches to the call: lui a1 there too
        done.append(path.stem)
    if sorted(done) != sorted(CAPTIONERS):
        raise ValueError(f"caption printers patched: {done}")


# The dungeon reward reel draws each item name into a 96 px slot through two formats after this one: {colour}{name}{br}
# (rare items) and {name}{br}. Both take the narrow font (code 04). The plain one's 3 bytes have a pad byte after them.
REEL = b"\x07\x08\x0e\x01\x81\x9a\x0d\0"


def reel_places(data):
    """[(offset, new bytes)] of the two name formats in a module that has the reel."""
    out, at = [], data.find(REEL)
    while at >= 0:
        rare = data[at + 8:at + 16]
        if data[at + 16:at + 19] != b"\x14\x0d\0":
            raise ValueError(f"reel formats at {at:#x}: not as expected")
        if rare == b"\x0e\x05\x14\x0d\0\0\0\0":
            out.append((at + 8, b"\x0e\x05\x04\x14\x0d"))
        elif rare == b"\x07\x08\x0e\x05\x14\x0d\0\0":  # DUEL's
            out.append((at + 8, b"\x07\x08\x0e\x05\x04\x14\x0d"))
        else:
            raise ValueError(f"reel formats at {at:#x}: unknown rare-item format")
        out.append((at + 16, b"\x04\x14\x0d\0"))
        at = data.find(REEL, at + 1)
    return out


def reel_names(modules):
    count = 0
    for path, data in modules.items():
        if path.suffix == ".BIN":
            for at, new in reel_places(data):
                data[at:at + len(new)] = new
                count += 1
    if not count:
        raise ValueError("no reward reel found")
    print(f"reward reel formats set narrow: {count}")


# The Equip Gear screen showed the four worn items in a 2 x 2 grid and the candidates in two columns, both of 96 px
# cells; English names need the whole 192 px. The grid becomes four lines in a window twice as tall (the cursor follows
# the {c06} marks in the text), the candidate list one column of 5 rows under it, the small box between them moved too.
GEAR_FIRST, GEAR_SECOND = b"\x0a\x07\x04\x06\x14\x07\x1c\x06\x14\0\0\0", b"\x0d\x07\x04\x06\x14\x07\x1c\x06\x14\0\0\0"
GEAR_STACKED = (b"\x0a\x07\x04\x06\x14\x0d\x07\x04\x06\x14\0\0", b"\x0d\x07\x04\x06\x14\x0d\x07\x04\x06\x14\0\0")
X = 0x24043FFC  # li a0: the right-hand column of windows
GRID = (X, 0x24050030, 0x240600C0, 0x24070020)  # y 48, 192 x 32


def gear_places(data):
    """[(offset, new bytes)] that stack the Equip Gear screen's slots, in a module that has the screen."""
    first = data.find(GEAR_FIRST)
    if first < 0:
        return []
    if data[first + 12:first + 24] != GEAR_SECOND:
        raise ValueError(f"gear formats at {first:#x}: not as expected")
    words = unpack_from(f"<{len(data) // 4}I", data)
    grids = [i for i in range(len(words) - 4) if words[i:i + 4] == GRID]
    if len(grids) != 1:
        raise ValueError(f"{len(grids)} gear windows")
    grid = grids[0]

    def only(*match):
        hits = [i for i in range(grid, grid + 64) if all(w is None or words[i + k] == w for k, w in enumerate(match))]
        if len(hits) != 1:
            raise ValueError(f"gear screen: {len(hits)} places for {[w and hex(w) for w in match]}")
        return hits[0]

    candidates = only(X, None, 0x240600C0, None, 0x24070060)  # y 120 (DUEL 128), 192 x 96
    columns = only(0x24050002, 0x24060006)  # 2 columns, 6 rows
    box = only(X, None, 0x24060040)  # y 96 (DUEL 108), 64 x 16
    changes = [(grid + 1, 0x24050028), (grid + 3, 0x24070040),  # y 40, height 64
               (box + 1, words[box + 1] + 20),  # both move down 20 px
               (box + 2, 0x24060070),  # 64 -> 112 px: "In storehouse: 12"
               (candidates + 1, words[candidates + 1] + 20), (candidates + 4, 0x24070050),  # height 80
               (columns, 0x24050001), (columns + 1, 0x24060005)]
    return [(first, GEAR_STACKED[0]), (first + 12, GEAR_STACKED[1])] + [
        (i * 4, word.to_bytes(4, "little")) for i, word in changes]


# The four slot icons are one sprite frame: a part count, then 16-byte parts that open with x, y. These four modules (and
# DUEL's data file) carry the screen; KOSIN and YOSHI hold the frame too but have no such screen.
# The status screen's gear page splits into two, names then arts (bank.asm's gear_print): an equipment name is wider
# than its column can be. Every copy of the screen: the page count 3 -> 4, pages 1 and 2 take the gear branch with the
# page in s7, and the branch's print goes through gear_print.
GEAR_PAGE_MODULES = ("CMDMOD", "CMDMOD2", "KOSIN", "MAIN", "YOSHI")


def gear_page_places(data, symbols):
    """[(offset, new bytes)] of one module's status screen."""
    words = unpack_from(f"<{len(data) // 4}I", data)
    start = data.rfind(b"\0", 0, data.index(GEAR_ROW[0] if GEAR_ROW[0] in data else GEAR_ROW[1])) + 1
    address = textbank.BASE + start
    ref, = [i for i, w in enumerate(words) if w == 0x24840000 | address & 0xFFFF  # addiu a0, a0, lo
            and words[i - 1] == 0x3C040000 | (address + 0x8000) >> 16]
    call = next(i for i in range(ref, ref + 16) if words[i] == jal(0x8001E418))
    # addiu v0, v0, 1 / sw v0, page(s0) / slti v0, v0, 3
    cycle, = [i for i in range(2, len(words)) if words[i] == 0x28420003 and words[i - 2] == 0x24420001
              and words[i - 1] >> 16 == 0xAE02]
    page = words[cycle - 1] & 0xFFFF
    # lw v1, page / nop / beqz v1, stats / addiu v0, zero, 1 / beq v1, v0, gear / nop / j ability
    branch, = [i for i in range(2, len(words) - 5) if words[i] >> 16 == 0x1060 and words[i + 1] == 0x24020001
               and words[i + 2] >> 16 == 0x1062 and words[i + 4] >> 26 == 2 and words[i - 2] == 0x8C430000 | page]
    zero, = [i for i in range(ref - 60, ref) if words[i] == 0x0000B821]  # move s7, zero
    if any((w >> 21 & 31) == 23 or (w >> 16 & 31) == 23 for w in words[zero + 1:call] if w >> 26 not in (2, 3)
           and w):
        raise ValueError(f"s7 is used between {zero * 4:#x} and the gear print")
    new = [(cycle, 0x28420004), (branch + 1, 0x28620003),  # slti v0, v1, 3
           (branch + 2, 0x14400000 | words[branch + 2] & 0xFFFF),  # bnez v0, gear
           (zero, 0x0060B821), (call, jal(symbols["gear_print"]))]  # move s7, v1
    return [(i * 4, word.to_bytes(4, "little")) for i, word in new]


def gear_pages(modules, symbols):
    count = 0
    for path, data in modules.items():
        if path.suffix == ".BIN" and path.stem in GEAR_PAGE_MODULES:
            for at, new in gear_page_places(data, symbols):
                data[at:at + len(new)] = new
            count += 1
    if count != len(GEAR_PAGE_MODULES):
        raise ValueError(f"gear pages: {count} status screens")
    print(f"status gear pages split: {count}")


# The market broker's list in MAIN. Its row printer took the line's start as its first argument and one format for both
# halves, which can't hold columns of its own; now it takes the half's formats: a row of goods, and at 24 the row of
# goods not dealt in yet. Byte 23 is a NUL, the empty string for a row's first {c14}. The left half's lie where the old
# formats were, the right half's behind the stub of the order's question.
MARKET_ROWS = (
    (0xCA84, b"\x14\x0d\x0e\x0d\x06\x14\x04\x07\x0c\x13\x04\x07\x14\x13\x04\x07\x1c\x13\x04\x0f\0\0\0\0"
             b"\x0d\x0e\x0d\x06?\x04\x07\x0d---\x07\x15---\x07\x1d---\x0f\0\0"),
    (0xCAB9, b"\x14\x0d\x07\x26\x0e\x0d\x06\x14\x04\x07\x32\x13\x04\x07\x3a\x13\x04\x07\x42\x13\x04\x0f\0\0"
             b"\x0d\x07\x26\x0e\x0d\x06?\x04\x07\x33---\x07\x3b---\x07\x43---\x0f\0\0\0"))
MARKET_CODE = (
    (0x2DE10, (0x3C10800C, 0x2610445C), (0x3C10800C, 0x26104474)),  # s0 = the left half's
    (0x2DE64, (0x3C10800C, 0x26104474), (0x3C10800C, 0x261044A9)),  # s0 = the right half's
    (0x2DF28, (0x3C04800C, 0x24844478, 0x02602821), (0x02602021, 0x26650017, 0)),  # move a0, s3 / addiu a1, s3, 23
    (0x2DF60, (0x3C04800C, 0x2484448C), (0x26640018, 0)))  # addiu a0, s3, 24


def market(modules):
    data, = [data for path, data in modules.items() if path.name == "MAIN.BIN"]
    question, (at, rows) = 0xCAB4, MARKET_ROWS[1]
    stub = bytes(data[question:at])  # 1A and two digits or 1B and three, and the NUL
    if stub[0] not in (0x1A, 0x1B) or stub[-1] or any(data[at:at + len(rows)]):
        raise ValueError("market list: the order's question is no stub, or something lies behind it")
    for at, old, new in MARKET_CODE:
        if unpack_from(f"<{len(old)}I", data, at) != old:
            raise ValueError(f"market list: {at:#x} is not the original code")
        data[at:at + 4 * len(new)] = pack(f"<{len(new)}I", *new)
    for at, new in MARKET_ROWS:
        data[at:at + len(new)] = new


# The reward reel's routine: two frame waits around the game's own 60-frame look at the settled slots (bank.asm's
# reel_full and reel_close). DUEL holds the reel's strings but nothing refers to them.
FRAME_WAIT = 0x8001F764
ITEMS_BASE = 0x800E0000


def reel_table(words):
    """The address of the reel's item table: addiu s2, v0|v1, lo before `sll v1, s3, 4` in the routine making a slot."""
    found = set()
    for i, word in enumerate(words):
        if word != 0x00131900:
            continue
        for k in range(i - 12, i):
            if words[k] >> 16 in (0x2452, 0x2472):
                register = words[k] >> 21 & 31
                high = next((words[j] & 0xFFFF for j in range(k - 6, k)
                             if words[j] >> 26 == 15 and words[j] >> 16 & 31 == register), None)
                if high is not None:
                    low = words[k] & 0xFFFF
                    found.add((high << 16) + low - (0x10000 if low & 0x8000 else 0))
    if len(found) != 1:
        raise ValueError(f"reel item tables: {[hex(a) for a in found]}")
    return found.pop()


def reel_window_places(data, symbols):
    """[(offset, new bytes)] in a module that runs the reel; [] elsewhere."""
    words = unpack_from(f"<{len(data) // 4}I", data)
    wait = jal(FRAME_WAIT)
    sites = [i for i in range(len(words) - 9) if words[i] == words[i + 4] == words[i + 8] == wait
             and words[i + 1] == 0x00008021 and words[i + 3] == 0x02A02021 and words[i + 5] == 0
             and words[i + 7] == 0x2404003C and words[i + 9] == 0]
    if not sites:
        return []
    i, = sites
    offset = reel_table(words) - ITEMS_BASE
    if offset % 8 or not 0 <= offset >> 3 <= 0xFFFF:
        raise ValueError(f"reel item table at {offset + ITEMS_BASE:#x} does not fit the argument")
    new = [(i + 4, jal(symbols["reel_full"])), (i + 5, 0x34040000 | offset >> 3),  # ori a0, zero, table
           (i + 8, jal(symbols["reel_close"]))]
    return [(k * 4, word.to_bytes(4, "little")) for k, word in new]


def reel_window(modules, symbols):
    done = []
    for path, data in modules.items():
        if path.suffix == ".BIN":
            places = reel_window_places(data, symbols)
            for at, new in places:
                data[at:at + len(new)] = new
            done += [path.stem] if places else []
    if not {f"DMAP{i}" for i in range(1, 10)} | {"GOZEN"} <= set(done):
        raise ValueError(f"reward reel: only {sorted(done)}")
    print(f"reward reels with a full-name window: {len(done)}")


GEAR_FILES = ("CMDMOD.BIN", "CMDMOD2.BIN", "MAIN.BIN", "DUEL.DAT")
ICON_PARTS = ((96, 16), (0, 16), (96, 0), (0, 0))


def icon_places(data):
    """[(offset, new x and y)] that stack the icon frame's parts, 16 px a line."""
    out, at = [], data.find(b"\x04\0\x60\0\x10\0")
    while at >= 0:
        parts = [at + 2 + 16 * i for i in range(4)]
        if tuple(unpack_from("<2h", data, p) for p in parts) == ICON_PARTS:
            for p, (x, y) in zip(parts, ICON_PARTS):
                line = y // 16 * 2 + x // 96
                out.append((p, b"\0\0" + (16 * line).to_bytes(2, "little")))
        at = data.find(b"\x04\0\x60\0\x10\0", at + 1)
    return out


def gear_screen(modules):
    count = icons = 0
    for path, data in modules.items():
        places = gear_places(data) if path.suffix == ".BIN" else []
        count += bool(places)
        if path.name in GEAR_FILES:
            frames = icon_places(data)
            icons += len(frames) // 4
            places = places + frames
        for at, new in places:
            data[at:at + len(new)] = new
    if not count or icons != len(GEAR_FILES):
        raise ValueError(f"Equip Gear: {count} screens, {icons} icon frames")
    print(f"Equip Gear screens stacked: {count}")


def stage(exe, dat, journal=None):
    """Edit the disc tree in place. `journal` (journal.Journal) records every step's bytes for tools/writes.py."""
    spots = pilot.pictures()
    count = sum(map(len, spots.values()))
    sources_exe = exe.read_bytes()
    image = bytearray(sources_exe)
    paths =sorted(p for p in dat.glob("*/*") if p.is_file())
    sources = {p: p.read_bytes() for p in paths if p.suffix == ".BIN" or f"{p.parent.name}/{p.name}" in spots}
    modules = {p: bytearray(data) for p, data in sources.items()}
    if journal:
        journal.watch(exe.name, image)
        for path, data in modules.items():
            journal.watch(f"{path.parent.name}/{path.name}", data)

    def did(writer):
        if journal:
            journal.step(writer)

    vwf.install(image)
    did("font")
    pilot.place(image, spots.pop(exe.name, []))
    for path, data in modules.items():
        pilot.place(data, spots.pop(f"{path.parent.name}/{path.name}", []))
    if spots:
        raise ValueError(f"no such files: {sorted(spots)}")
    did("pictures")
    sizes = textbank.install(image, modules)
    did("text bank")
    eventtext.install(image, modules, textbank.Script(sources_exe))
    did("event text")
    for writer, step in (("window sizes", widen), ("dungeon labels", relabel), ("sound values", sound_values),
                         ("patches", patches), ("reel names", reel_names)):
        step(modules)
        did(writer)
    reel_window(modules, textbank.SYMBOLS)
    did("reel window")
    gear_pages(modules, textbank.SYMBOLS)
    did("gear pages")
    gear_screen(modules)
    did("gear screen")
    item_lists(modules, textbank.SYMBOLS)
    did("item lists")
    market(modules)
    did("market list")
    status_header(modules)
    did("status header")
    page_marks(modules)
    did("page marks")
    name_rows(modules)
    did("name rows")
    panel_window(modules)
    did("panel window")
    captions(modules, textbank.SYMBOLS)
    did("captions")
    fire_title(modules, textbank.SYMBOLS)
    did("fire title")
    creditroll.place(modules)
    did("credit roll")
    nameentry.patch(modules, textbank.SYMBOLS)
    did("name entry")
    faces = exe.parent / "ORECD" / "FACE.STD"  # the courtesan prints' name plates, outside the archives
    faces.write_bytes(gfx_faces.patched(faces.read_bytes()))
    marsmovie.place(faces.parent / "MARS.STR")  # the boot sting's credit
    exe.write_bytes(image)
    for path, data in modules.items():
        if data != sources[path]:
            path.write_bytes(data)
    print(f"{count} pictures placed; text banks (KB): "
          + ", ".join(f"{k} {v / 1024:.1f}" for k, v in sorted(sizes.items())))

