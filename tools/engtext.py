"""The form translators read and write, its box limits, and the way back to the game's codes. See docs/re/english.md.

script/*.json keeps the source codes in `jp`. `view(row)` turns that into the translator form, `en` is stored in the
same form, and `compose(row, en)` gives jpcodec source notation for the build.

  |          a voice or timing sync point: the game waits here for the speech to catch up
  /          (JP view only) a line break inside running text; English is wrapped by the tools
  \\n         a line break in a fixed layout (menus, tables): same number of lines in English
  {page}     button press and new page
  <s> <n:3>  text / a number of that many digits filled in by the game, in this fixed order
  <clan>     the family name; <name:XX> a family member's name
"""
import json
import os
import re
from functools import cache
from pathlib import Path

import vwf
from marker_windows import exclusion, groups

ROOT = Path(__file__).resolve().parents[1]
WIDER = ROOT / "docs/wider-cells.tsv"

FONT_CODES = re.compile(r"\{(?:kata|hira|narrow|wide|sj|font8)\}")
SYNC = re.compile(r"(?:\{(?:c1C|c10|pause):[0-9A-F]{2}\})+")
STRUCT_CODES = re.compile(r"\{(?:x|y|c06|c15|tab)[:}]")
STRUCT = re.compile(STRUCT_CODES.pattern + r"|^　|\{br\}[　 ]")
TOKEN = re.compile(r"<(?:s|clan|n:\d+|name:[0-9A-F]{2})>|\{[^}\n]*\}|\||%[-+ #0]*\d*l?[dDiuxXscp]|\[[0-9A-F]{2}\]")
SYMBOL = re.compile("[→←↑↓★☆○●◎△▲▽▼□■◇◆∞♪]")
# The game draws these Shift-JIS symbols with its own glyphs (list 0x80048804, bitmaps 0x80049B4C, 32 bytes each, rows
# little-endian): small kanji for the stat panels. They are words to translate, not icons.
KANJI = dict(zip("①②③④⑤⑥⑦─│┌┐┘└├┬┤┴┼━┃┏┓┛┗┣┳┫┻┠┯┨┷┿┝┰", "心技体火水風土力攻撃防御敏速健康忠戦勝現在修得前後全単発散弾会回復呪福", strict=True))
NUMBER = {"0": 3}  # {c13:00} prints as many digits as it needs
DEVELOPER = {"CMDMOD_000BC4", "CMDMOD_000CD8", "DMAP1_066A90", "SCPS_100_0BE5CC", "SCPS_100_0BE7E4"}
# A fighter's status in battle: Heart, Mind, Body and four numbers each, under the elements' names
ABILITIES = ("DMAP1_001B04", "DMAP1_001B24", "DMAP1_001B44", "GOZEN_001888", "GOZEN_0018A8", "GOZEN_0018C8")
# What a fighter gained, after a battle: the labels the code hands to insert.GAINS, which has no room for the small font
# (the first label sets it) nor for the line breaks (the other two bring theirs)
GAINS = {"DMAP1_003070": "", "DMAP1_003074": "{br}", "DMAP1_003078": "{br}",
         "GOZEN_002DF4": "", "GOZEN_002DF8": "{br}", "GOZEN_002DFC": "{br}",
         "DUEL_002DD8": "", "DUEL_002DDC": "{br}", "DUEL_002DE0": "{br}",
         # the same for the aptitudes a ring changes, under the three numbers of Equip Gear (insert.APTITUDE)
         **dict.fromkeys(("MAIN_017530", "MAIN_017534", "CMDMOD_0006CC", "CMDMOD_0006D0", "CMDMOD2_0006CC",
                          "CMDMOD2_0006D0"), "{br}")}
# Fixed layouts whose columns are too close for the regular font, which no width check sees (seen on screen):
NARROW = {*ABILITIES, *GAINS,
          "MAIN_0198EC",  # sortie party: class and Vigor under four portraits, "Halberdier" ran into "Dancer"
          "MAIN_009704", "KOSIN_000330",  # the union's popup: "List of Gods" wrapped after "God"
          "MAIN_0098C4", "MAIN_0098C8", "MAIN_0098CC",  # the shop's compare strip: 16 px past the L1 arrow (D22)
          # the 96 px member cards: a name, then Vigor or Loyalty (D23; insert.PATCHES does the name and age rows)
          "MAIN_017334", "MAIN_017340", "CMDMOD_0004D0", "CMDMOD_0004DC", "CMDMOD2_0004D0", "CMDMOD2_0004DC",
          "DUEL_0624B4", "DUEL_0624C0",
          "CMDMOD_0014D8", "DMAP1_06721C",  # party panel in a dungeon: "Vigor" lost its last letter to the first column
          "MAIN_017560", "CMDMOD_0006FC", "CMDMOD2_0006FC",  # Equip Gear, 96 px: "Mind Water    +25"
          "SCPS_100_0522EC",  # "Charcoal" in the market prices' 56 px cells
          "INFO_0003CC",  # family photo page title: 230 px for the longest names, 197 narrow, in a 224 px window
          # a place's treasures (world map): "Body Armor" before "Total Obtained", the longest gear before its Attack,
          # and four scroll names a row, 68 px apart; the font holds from one print to the next, so all of a page has it
          "FIELD_000774", "FIELD_00078C", "FIELD_000798", "FIELD_0007A4", "FIELD_0007AC", "FIELD_0007D8", "FIELD_0007F0",
          "FIELD_0007FC", "FIELD_000808", "FIELD_000810", "FIELD_000818", "FIELD_000820", "FIELD_00083C",
          "FIELD_0001F0", "FIELD_00022C", "FIELD_0003AC",  # the longest oni in the 112 px list of beaten ones
          "FIELD_00089C", "FIELD_0008A4"}  # its masterpieces: some names bring the small font, the rest looked larger

# box group -> (pixels per line, lines, narrow font allowed). From docs/boxes.tsv (8 px cells), see docs/re/english.md.
DIALOGUE = (272, 3, False)
WINDOW = 288  # the dialogue window inside: a letter past it goes to the next line
BOXES = {
    "panel": (36, 9, True),  # stat labels: a lone kanji's 16 px become a word, so phase 7 moves the value after it
    "portrait": DIALOGUE, "message": DIALOGUE, "question": DIALOGUE, "help-body": DIALOGUE,
    "help-index": (128, 1, True), "caption": (300, 2, False), "credit-role": (84, 1, True),
    "credit-name": (216, 1, True), "credit-studio": (240, 1, True), "memorial": (176, 1, True),
    "chapter": (200, 1, True),  # 160 on screen; both names are counted at 72 px instead of their 52
 "month": (52, 1, True), "home-grid": (160, 9, True), "choice": (240, 9, True),
    "settings": (144, 9, True), "shop-choice": (208, 9, True), "shop-header": (288, 2, True),
    "shop-type": (80, 9, True), "shop-tab": (96, 9, True), "fund": (80, 1, True), "money": (160, 9, True),
    "key-command": (40, 9, True),  # 24 px of text; the cursor's 16 sit left of the rail
 "key-grid": (256, 9, True), "key-label": (24, 1, True),
    "name-prompt": (112, 1, True), "surname": (70, 1, True), "member": (54, 1, True), "tree": (70, 1, True),
    "roster": (72, 1, True), "roster-info": (96, 9, True), "god": (128, 1, True), "status": (68, 9, True),
    "field-status": (240, 9, True), "inventory": (136, 1, True), "equipment": (176, 1, True), "skill": (204, 1, True),
    "bag": (64, 9, True), "bag-tab": (208, 9, True), "sort": (48, 9, True), "transfer": (64, 9, True),
    "detail-name": (136, 1, True), "reading": (192, 1, True), "effect": (288, 1, True), "album-title": (128, 2, True),
    "album-list": (100, 1, True), "album-slot": (64, 1, True), "location": (132, 1, True), "list": (128, 1, True),
    "encounter": (240, 9, True), "battle-name": (54, 1, True), "target": (120, 1, True), "loot": (184, 1, True),
    "battle-text": (240, 2, True), "battle-command": (72, 9, True), "enemy": (114, 1, True), "spell": (66, 1, True),
}
# A name in one of these boxes keeps the regular font only while it fits the Japanese cell, so that lists stay even.
NAME_CELL = {"detail-name": 84, "inventory": 84, "equipment": 84, "loot": 84, "skill": 96,
             "spell": 60}  # the battle's spell list, four columns 64 px apart
# Item and technique names: docs/boxes.tsv has their Japanese cells (80 and 96 px); the limits above are what the
# patched screens give them, each the narrowest of its kind: "inventory" and "detail-name" the storehouse's two
# columns (136), "equipment" Equip Gear's stacked rows (176; the sell list has 152), "skill" the status screen's art page
# (204), "loot" the window over the reward reel (184; the 96 px slot itself clips, bank.asm's reel_clip).


@cache
def wider():
    """{(Japanese string, box): px} from docs/wider-cells.tsv: lines whose full wording needs one display wider than it
    was measured; the string's other boxes keep their limits. Not a place for wordings that could fit."""
    out = {}
    for line in WIDER.read_text(encoding="utf-8").splitlines()[1:]:
        rid, box, px, _ = line.split("\t")
        rows = json.loads((ROOT / f"script/{rid.rsplit('_', 1)[0]}.json").read_text(encoding="utf-8"))
        out[next(r["jp"] for r in rows if r["id"] == rid), box] = int(px)
    return out


def shown(row):
    """The row reaches the player: not file keys, control-only strings or developer console output."""
    why = exclusion(row)  # its "diagram" class was made before the kanji behind the symbols were known
    return row["status"] != "data" and (not why or why == "diagram" and any(c in KANJI for c in row["jp"]))


def structured(jp):
    """A fixed layout: its codes and line breaks are positions, so English keeps them."""
    body = re.sub(r"^(?:\{(?:clear|pause:\w\w|c1C:\w\w|c10:\w\w|kata|hira|narrow|wide|sj|font8|br)\})+", "", jp)
    codes = STRUCT_CODES if "{wait}" in jp else STRUCT  # in spoken text a blank after a break only indents a quote
    return bool(codes.search(FONT_CODES.sub("", body)))


def split(jp):
    """(prefix codes, body, suffix codes): what the build puts back by itself."""
    m = re.match(r"((?:\{(?:clear|pause:\w\w|c1C:\w\w|c10:\w\w|kata|hira|narrow|wide|sj|font8|br|lf)\})*)(.*?)"
                 r"((?:\{(?:wait|end|br|lf|c1C:\w\w|c10:\w\w|pause:\w\w|kata|hira|narrow|wide|clear)\})*)$", jp, re.S)
    prefix = FONT_CODES.sub("", m[1])
    suffix = re.sub(r"\{(?:kata|hira|narrow|wide|pause:\w\w)\}", "", m[3])
    return prefix, m[2], suffix


@cache
def syncs(body):
    return tuple(m[0] for m in SYNC.finditer(FONT_CODES.sub("", body)) if "{c1" in m[0])


@cache
def view_text(jp):
    fixed = structured(jp)
    body = FONT_CODES.sub("", split(jp)[1])
    body = SYNC.sub(lambda m: "|" if "{c1" in m[0] else "", body)
    body = re.sub(r"\{c13:([0-9A-F]{2})\}", lambda m: f"<n:{int(m[1], 16) & 15}>", body)
    body = body.replace("{c14}", "<s>").replace("{name:80}", "<clan>")
    body = re.sub(r"\{name:([0-9A-F]{2})\}", r"<name:\1>", body)
    body = body.replace("{wait}{clear}", "{page}").replace("{wait}", "{page}")
    body = re.sub(r"\{(?:br|lf)\}" if fixed else r"\{(?:br|lf)\}[　 ]*", r"\\n" if fixed else " / ", body)
    return body.replace("∥", "！！").replace("〆", "！？").translate(str.maketrans(KANJI))


def view(row):
    return view_text(row["jp"])


def allowance(token):
    """Pixels to reserve for something the game fills in."""
    if token == "<s>" or token.startswith("%") and token.endswith("s"):
        return 72
    if token == "<clan>":
        return 70  # Shichihonmatsu, the longest surname on offer
    if token.startswith("<name"):
        return 54
    if token.startswith("<n:"):
        return 6 * int(NUMBER.get(token[3:-1], token[3:-1]))
    if token.startswith("%") and token[-1] in "dDiuxX":
        return 6 * int(re.sub(r"\D", "", token) or 3)
    if token == "{c06}":
        return 16  # the cursor's place
    return 0


def pixels(text, narrow=False):
    total, at = 0, 0
    for m in re.finditer(TOKEN.pattern + "|" + SYMBOL.pattern, text):
        total += vwf.width(text[at:m.start()], narrow)
        total += 16 if SYMBOL.fullmatch(m[0]) else allowance(m[0])
        at = m.end()
    return total + vwf.width(text[at:], narrow)


def wrap(text, limit, narrow=False):
    """Lines of running text; a break never falls inside a token, and a last line of one word gets a second one."""
    lines = []
    for paragraph in text.split("\\n"):
        line, first = "", len(lines)
        for word in paragraph.split(" "):
            trial = f"{line} {word}" if line else word
            if line and pixels(trial, narrow) > limit:
                lines.append(line)
                line = word
            else:
                line = trial
        if len(lines) > first and " " not in line and lines[-1].count(" ") > 1:
            rest, _, word = lines[-1].rpartition(" ")
            if pixels(f"{word} {line}", narrow) <= limit:
                lines[-1], line = rest, f"{word} {line}"
        lines.append(line)
    return lines


def jp_pixels(jp):
    """The widest line of the Japanese as the game draws it: 16 px a character, 8 px a half-width one."""
    widest = 0
    for line in re.split(r" / |\\n|\n|\{page\}", view_text(jp)):
        if "{x:" in line:
            continue  # placed by coordinates
        filled = sum(allowance(m[0]) for m in TOKEN.finditer(line))
        width = filled + sum(8 if c.isascii() else 16 for c in TOKEN.sub("", line).rstrip(" 　"))
        widest = max(widest, width if filled else min(width, 304))  # over the screen: the values are shorter
    return widest


def developer(row):
    """Debug menus no player can open: translated, but not held to a width."""
    bank, _, at = row["id"].rpartition("_")
    return row["id"] in DEVELOPER or bank == "SCPS_100" and 0xA86F0 <= int(at, 16) <= 0xA94D4


def layout(row, boxes, en):
    """(narrow, pages of lines, problems) for the English in its tightest box."""
    limits = [BOXES[b] for b in boxes]
    limit = min(max(BOXES[b][0], wider().get((row["jp"], b), 0)) for b in boxes)
    rows = min(l[1] for l in limits)
    limit = max(limit, jp_pixels(row["jp"]))  # a box holds at least its own Japanese
    may_narrow = all(l[2] for l in limits)
    fixed = structured(row["jp"])
    # A stat panel is a fixed layout: its lines are the source's (a " / " of the view is one), never re-wrapped.
    panel = "panel" in boxes
    if panel and not fixed:
        en = en.replace(" / ", "\\n")
    if row["id"] in WHOLE:
        return False, [[en]], []
    best = None
    cell = max(jp_pixels(row["jp"]), min(NAME_CELL.get(b, limit) for b in boxes))
    tries = [(narrow, limit if narrow else min(limit, cell)) for narrow in ((False, True) if may_narrow else (False,))]
    if all(BOXES[b] == DIALOGUE for b in boxes) and not fixed:
        # A long Japanese line breaks at the window's edge, after any character. An English one must end before it:
        # clear of the wait cursor where the lines allow it, else at the edge.
        tries = [(False, DIALOGUE[0]), (False, WINDOW)]
    for narrow, room in tries:
        pages, bad = [], []
        for page in en.split("{page}"):
            if fixed or panel:
                lines = page.split("\\n")
            elif rows == 1 and "{br}" not in row["jp"]:
                lines = [page]
            else:
                lines = wrap(page.strip(" "), room, narrow)
            pages.append(lines)
            jp_rows = max(len(re.split(r"\{(?:br|lf)\}", p)) for p in row["jp"].split("{wait}"))
            most = max(rows, jp_rows)
            if len(lines) > most:
                bad.append(f"{len(lines)} lines, box has {most}")
            for line in lines:
                w = pixels(line.replace("{tab}", ""), narrow)
                columns = re.split(r"\{[xy]:\w\w\}", line) if fixed else [line]
                if fixed and len(columns) > 1:
                    continue  # absolute columns: checked on screen
                if w > max(room, 0):
                    bad.append(f"{w} px, line has {room}: {line!r}")
        if not bad or developer(row):
            return narrow, pages, []
        best = narrow, pages, bad
    # panel widths depend on the columns around them: checked on screen
    return (best[0], best[1], []) if panel else best


def jp_cells(text):
    return max(1, len(re.sub(r"\{[^}]*\}|[ 　]", "", text)))


def faster(code, factor):
    """A speed code (`{pause:NN}`) typing `factor` times as fast. The byte is a rate, not a delay: (NN & 0x1F) <<
    (NN >> 5) is added each frame and a character prints per 0x80 (print loop, 0x8001E504). NN >= 0xE0 is the
    player's own message speed."""
    if code >= 0xE0:
        return code
    rate, shift = max(1.0, ((code & 0x1F) << (code >> 5)) * factor), 0
    while round(rate) > 0x1F and shift < 6:
        rate, shift = rate / 2, shift + 1
    return shift << 5 | min(0x1F, round(rate))


def aptitudes():
    """The status screen's table of Heart, Mind and Body by element, in columns ({x:NN}: 4 px units). The Japanese
    lines up on equal-width kanji; the English words differ in width, so every cell is placed."""
    lines = ["{x:0A}Heart{x:18}Mind{x:28}Body"]  # right of the box's own "Ability" title
    for code, word in (("01", "Fire"), ("07", "Water"), ("05", "Air"), ("03", "Earth")):
        lines.append("".join("{x:%s}{color:%s}%s{pop}{x:%s}<n:4>" % (at, code, word, value)
                             for at, value in (("04", "0B"), ("14", "1B"), ("24", "2B"))))
    return "\\n".join(lines)


# layouts the composer places itself, by the Japanese they start with
PLACED = {"{clear}　　　　① 　　② 　　③{br}": aptitudes}


CODE = re.compile(r"\{[^}]*\}|<[^>]*>|\[[0-9A-F]{2}\]")
LINE = re.compile(r"\{(?:br|lf)\}|\0")


def cursor_marks(source, narrow=None):
    """[[x of each {c06} mark] per line] of a composed or (narrow None) Japanese string."""
    def width(text):
        return sum(8 if c.isascii() else 16 for c in text) if narrow is None else pixels(text, narrow)

    lines = []
    for line in LINE.split(source):
        x, at, found = 0, 0, []
        for m in CODE.finditer(line):
            x += width(line[at:m.start()])
            at = m.end()
            if m[0] == "{c06}":
                found.append(x)
                x += 16
            elif m[0].startswith("{x:"):
                x = 4 * int(m[0][3:-1], 16)
            elif m[0].startswith(("<", "{c13", "{c14", "{name")):
                x += allowance(m[0]) or 72
        lines.append(found)
    return lines


def columns(text, jp, narrow):
    """Cursor marks that are a column in the Japanese are made one again with {x:NN}: up and down move between marks
    at the same x, which proportional words before a mark don't give."""
    source, lines = cursor_marks(jp), LINE.split(text)
    if len(source) != len(lines):
        return text
    for n in range(1, max(map(len, source))):
        rows = [i for i, found in enumerate(source) if len(found) > n]
        now = cursor_marks(text, narrow)
        if (len({source[i][n] for i in rows}) != 1 or any(len(now[i]) <= n for i in rows)
                or len({now[i][n] for i in rows}) == 1):
            continue
        place = "{x:%02X}{c06}" % -(-max(now[i][n] for i in rows) // 4)
        for i in rows:
            at = [m.start() for m in re.finditer(r"\{c06\}", lines[i])][n]
            lines[i] = lines[i][:at].rstrip(" ") + place + lines[i][at + len("{c06}"):]
        text = "\0".join(lines)
    return text


def mark_room(text, jp, narrow):
    """A full-width blank before a later cursor mark on a line is room for the pointer, which otherwise covers the
    entry before it ("Yes No"). The English gets the same 16 px a blank, unless the line would pass the Japanese's."""
    source, lines = LINE.split(jp), LINE.split(text)
    # A menu of several such rows is set in columns (below), and its window has no room to spare.
    if len(source) != len(lines) or sum(line.count("{c06}") > 1 for line in source) != 1:
        return text
    for i, (old, line) in enumerate(zip(source, lines)):
        gaps = [len(blanks) for blanks in re.findall(r"(　*)\{c06\}", old)]
        if len(gaps) < 2 or len(gaps) != line.count("{c06}"):
            continue
        width = sum(8 if c.isascii() else 16 for c in CODE.sub("", old)) + 16 * len(gaps)
        for n in range(1, len(gaps)):
            marks = list(re.finditer(r" *\{c06\}", line))
            padded = " " * -(-16 * gaps[n] // vwf.width(" ", narrow)) + "{c06}"
            new = line[:marks[n].start()] + padded + line[marks[n].end():]
            used = pixels(CODE.sub("", new), narrow) + 16 * len(gaps)
            if gaps[n] and len(padded) > len(marks[n][0]) and used <= width:
                line = new
        lines[i] = line
    return "\0".join(lines)


# Menus whose cursor marks get their column here, in {x:NN} units of 4 px: the pointer is drawn in the 16 px left of a
# mark, and up and down move between marks at the same x, also across the rows of one window printed one by one.
MARKS = {
    "MAIN_009908": (4,), "MAIN_009928": (4,), "MAIN_009974": (4,),  # shops, armor
    "MAIN_009934": (4, 19), "MAIN_009944": (4, 19), "MAIN_009954": (4, 19), "MAIN_009964": (4, 19),  # weapons
    "MAIN_00999C": (8, 27),  # Travel Bag, Storehouse
    "FIELD_000054": (1, 10, 24, 37),  # a place on the world map: Charge, Oni Records, Treasures, Back
    "FIELD_0006CC": (1, 13, 22, 33, 51),  # its treasures: Weapons, Armor, Scrolls, Masterpieces, Other
    "FIELD_000700": (0, 15, 30, 43),  # Swords, Halberds, Bows, Spears / Claws, Hammers, Guns, Fans
    "FIELD_0007B4": (0, 14),  # Body Armor, Head Armor
    "TITLE_000004": (4, 25, 43),  # the three pickles
    # battle commands: Attack, Spell / Item, Defend / Retreat, Other (and the 12 modules that repeat them)
    "DMAP1_0009AC": (0, 10), "GOZEN_000730": (0, 10), "DUEL_0007E4": (0, 10),
}


# Status tables, "label number label number": each blank between two words is a stop at the next of these columns.
STOPS = {
    "CMDMOD_00050C": (11, 25, 36), "MAIN_017370": (11, 25, 36), "KOSIN_000C34": (11, 25, 36), "YOSHI_0014AC": (11, 25, 36),
    # the status panel in battle, 288 px (insert.PANEL_CALL)
    "DMAP1_001A84": (16, 36, 52), "DMAP1_001AA0": (16, 36, 52), "DMAP1_001AB4": (16, 36, 52), "DMAP1_001AC8": (16, 36, 52),
    "CMDMOD_0000A8": (5, 17, 29, 35, 47), "CMDMOD_0000C4": (5, 17, 29, 35, 47),
    "MAIN_016928": (5, 17, 29, 35, 47), "MAIN_016944": (5, 17, 29, 35, 47),
    "GOZEN_001808": (16, 36, 52), "GOZEN_001824": (16, 36, 52), "GOZEN_001838": (16, 36, 52), "GOZEN_00184C": (16, 36, 52),
    **dict.fromkeys(("CMDMOD_001030", "CMDMOD_001044", "CMDMOD2_001054", "CMDMOD2_001068", "MAIN_0177EC", "MAIN_017800"),
                    (5, 18, 30)),  # the formation, a member a row
    # "Heart Fire 41 Water 46 ...": what follows the first word is as wide in each row
    "CMDMOD_000168": (8,), "CMDMOD_000194": (8,), "CMDMOD_0001C0": (8,),
    "MAIN_016988": (8,), "MAIN_0169B4": (8,), "MAIN_0169E0": (8,),
    "MAIN_00914C": (9,),
    "MAIN_00CA58": (0x13, 0x1C), "MAIN_00CA70": (0x39, 0x42),  # the market's prices (insert.MARKET_ROWS)
    "DMAP1_001AE0": (14, 24, 39, 48), "GOZEN_001864": (14, 24, 39, 48),  # "Fire Water Air Earth" end over ABILITIES' numbers
}
# One line whatever the allowance for its insert says: "Heart", "Mind" or "Body" and four growths, 258 px in all
WHOLE = {"MAIN_00914C",
         "FIELD_0007A4", "FIELD_0007AC", "FIELD_000808", "FIELD_000810", "FIELD_000818", "FIELD_000820"}  # " 2nd " and on
NUMBERS = {  # the same, for the blanks before a number only
    "CMDMOD_00010C": (38,), "CMDMOD_000128": (9, 38), "CMDMOD_000148": (9, 38),  # now and next month: 208 px
    "CMDMOD_001058": (30,), "CMDMOD2_00107C": (30,), "MAIN_017814": (30,),  # the formation's Speed
    "CMDMOD_000104": (47,), "MAIN_016980": (47,),  # Speed, under Attack and Defense
    "CMDMOD_000254": ((20,), (26,), (20,)),  # a tuple a line: 8 digits, 4 and 8 that end at the same place
    "CMDMOD_000610": (9,), "MAIN_017474": (9,),
    "MAIN_00C0D4": (16, 52),  # the town's overview: people and shares of each trade
    "MAIN_00CCB4": tuple(range(10, 70, 6)),  # the months under the market's price chart, 24 px apart
    **dict.fromkeys(ABILITIES, (14, 26, 38, 50)),
}


def stops_of(row, table):
    return table.get(row["id"]) or table.get(row.get("same"))


def place_stops(text, stops, numbers=False):
    """Each line's blanks become the next stops (the same for every line, or a tuple a line); past the last one they stay."""
    blank = r"(?<=[^ ]) +(?=(?:<s>|\{color:\w\w\})*<n:)" if numbers else r"(?<=[^ ]) +(?=[^ ])"

    def line(source, places):
        column = iter(places)
        return re.sub(blank, lambda m: next(("{x:%02X}" % x for x in column), m[0]), source)
    lines = text.split("\0")
    return "\0".join(map(line, lines, stops if isinstance(stops[0], tuple) else [stops] * len(lines)))


def marks_of(row):
    return MARKS.get(row["id"]) or MARKS.get(row.get("same"))


def place_marks(text, places):
    """Each line's cursor marks at the given columns, in place of the blanks before them."""
    def line(source):
        column = iter(places)
        return re.sub(r" *\{c06\}", lambda m: "{x:%02X}{c06}" % next(column), source)
    return "\0".join(map(line, text.split("\0")))


# Two centred lines: a boss's title card in the dungeons (place, then name in red) and the curse after Shuten Doji, which
# stood in two vertical lines of a window that is horizontal now (insert.WINDOWS).
TITLE_CARD = re.compile(r"(?:\{x:\w\w\})?[ 　]*[^{}]*(?:\{(?:kata|hira)\}[^{}]*)*\{br\}\{color:01\}[ 　][^{}]*(?:\{(?:kata|hira)\}[^{}]*)*\{end\}")
CURSE = "DMAP1_087FF4"
DISCLAIMER = "TITLE_004E60"  # the notice after the logos, alone on a black screen: centred on the screen


def centred(row):
    return row["id"] in (CURSE, DISCLAIMER) or row["id"].startswith("DMAP") and TITLE_CARD.fullmatch(row["jp"])


def centre(text, narrow, width=0):
    """The lines of a composed text centred on the widest (or in `width` pixels, each keeping its own height on the
    screen), by {x:NN} (4 px units) instead of leading blanks."""
    found = [re.match(r"((?:\{(?!x:|y:)[^}]*\}|\|)*)((?:\{[xy]:\w\w\}|[ 　])*)(.*)$", line, re.S).groups()
             for line in text.split("\0")]
    wide = [pixels(CODE.sub("", body), narrow) for _, _, body in found]
    lines = []
    for (codes, place, body), px in zip(found, wide):
        x = round(((width or max(wide)) - px) / 8)
        down = "".join(re.findall(r"\{y:\w\w\}", place)) if width else ""
        lines.append(codes + down + ("{x:%02X}" % x if x and body else "") + body)
    return "\0".join(lines)


# The tournament results' scrolls: indented by the Japanese 32 px, a long team name wrapped and pushed the title out.
FLUSH = {"GOZEN_065864", "GOZEN_065AB4", "MAIN_0095AC",
         *(f"DMAP{i}_0672BC" for i in range(1, 10)),  # the month is over: its answers were centred with blanks
         "CMDMOD_00010C", "CMDMOD2_00010C",  # "Now→Continued" has the first 108 px of its row
         "DEVMOD_000000",  # Life, Treasure, No Way: the Japanese centres the first with a blank
         "FIELD_0008B0"}  # a place's totals: a wide blank before some labels, a narrow one before the others
# A god's genes: the name, then its reading, which in English is the same words. insert.PATCHES sends an empty reading and
# the name gets both rows: "Naeba no Shirayukihime" needs them.
GENE_PAGES = {"KOSIN_000B98", "YOSHI_001414"}
STRESS = "Octagonal Side-Sickle Spear"  # the widest item name, in the narrow font
STRESS_WIDE = "Mountain God Water Jar"  # the widest of the Shift-JIS rows, which keep the wide font


def compose(row, boxes, en):
    """English in translator form -> jpcodec source notation, ready to encode."""
    jp = row["jp"]
    en = next((make() for start, make in PLACED.items() if jp.startswith(start)), en)
    # Width test: STRESS_ITEM=1 builds every item name as the longest one, to see each list with it. Never ship it.
    if (os.environ.get("STRESS_ITEM") and "SCPS_100_003" <= row["id"] < "SCPS_100_006" and len(en) <= len(STRESS)
            and not set(en) & set("<{.!?")):
        en = STRESS_WIDE if row["kind"] == "sjis" else STRESS
    prefix, body, suffix = split(jp)
    narrow, pages, _ = layout(row, boxes, en)
    narrow = narrow or row["id"] in NARROW or row.get("same") in NARROW
    if stops_of(row, {"DMAP1_001AB4": 1, "GOZEN_001838": 1}):
        narrow = False  # "Defense ... Loyalty ...": fits with its stops, and its neighbours are in the wide font
    br = "{lf}" if row["kind"] == "sjis" else "{br}"
    turns = re.findall(r"\{wait\}(?:\{clear\})?", FONT_CODES.sub("", body))
    text = "\0".join(pages[0])
    for i, lines in enumerate(pages[1:]):
        text += (turns[i] if i < len(turns) else "{wait}{clear}") + "\0".join(lines)
    if "%" not in jp:
        text = text.replace("%", "[25]")  # a printed percent sign, not the start of a printf format
    # English has more characters for the same speech, so speed codes go up by the same factor.
    clean = FONT_CODES.sub("", body)
    # Full-width blanks at the start of a label are room for a button icon or the cursor. The proportional font draws a
    # blank only a few pixels wide, so the English gets as many as fill the same 16 px each.
    # Every line of a menu gets the same: up and down move between cursor marks that are at the same x, so a first line
    # padded alone leaves the rest out of reach.
    jp_lines, lines = re.split(r"\{(?:br|lf)\}", clean), text.split("\0")
    if "{wait}" not in jp and len(jp_lines) == len(lines) and not jp.startswith(tuple(PLACED)):
        for i, (source, line) in enumerate(zip(jp_lines, lines)):
            room = re.match(r"((?:\{[^}]*\})*)(　+)", source)
            if room and row["id"] not in FLUSH:
                blanks = " " * -(-16 * len(room[2]) // vwf.width(" ", narrow))
                codes = r"\{[^}]*\}" if "{c06}" in room[1] else r"\{(?!c06)[^}]*\}"  # room before the mark stays there
                lines[i] = re.sub(rf"^((?:{codes})*)[ 　]*", lambda m: m[1] + blanks, line)
        text = "\0".join(lines)
    if centred(row):
        if row["id"] == CURSE:
            text = text.replace("|\0", "|", 1)  # the first line held only the colour: two rows are enough
        text = centre(text, narrow, 312 if row["id"] == DISCLAIMER else 0)
    elif marks_of(row):
        text = place_marks(text, marks_of(row))
    elif stops_of(row, STOPS):
        text = place_stops(text, stops_of(row, STOPS))
    elif stops_of(row, NUMBERS):
        text = place_stops(text, stops_of(row, NUMBERS), numbers=True)
    elif "{c06}" in text and "{wait}" not in jp:
        text = columns(mark_room(text, clean, narrow), clean, narrow)
    if row["id"] in GENE_PAGES:
        text = text.replace("<s>\0<s>", "<s><s>", 1)
    marks = list(syncs(body))
    pieces_jp = re.split("|".join(map(re.escape, sorted(set(marks), key=len, reverse=True))), clean) if marks else [clean]
    pieces_en = text.split("|")

    def speed(codes, i):
        if i >= len(pieces_jp) or i >= len(pieces_en):
            return codes
        factor = jp_cells(pieces_en[i]) / jp_cells(pieces_jp[i])
        return re.sub(r"\{pause:(\w\w)\}", lambda m: "{pause:%02X}" % faster(int(m[1], 16), factor), codes)

    out = speed(prefix, 0)
    for i, piece in enumerate(pieces_en):
        if i:
            out += speed(marks[i - 1], i) if i <= len(marks) else ""
        out += piece
    out = (GAINS.get(row["id"]) or GAINS.get(row.get("same")) or "") + out.replace("\0", br)
    out = re.sub(r"<n:(\d+)>", lambda m: "{c13:%02X}" % int(m[1]), out)
    out = out.replace("<s>", "{c14}").replace("<clan>", "{name:80}")
    out = re.sub(r"<name:(\w\w)>", r"{name:\1}", out)
    # {c13} arguments keep the source's flag nibble (sign, zero fill), which the view leaves out
    flags = iter(re.findall(r"\{c13:(\w\w)\}", jp))
    out = re.sub(r"\{c13:\w\w\}", lambda m: "{c13:%s}" % next(flags, m[0][5:7]), out)
    small = narrow and (row["kind"] not in ("sjis", "keyboard") or row["id"] in NARROW)
    return ("{narrow}" if small else "") + out + suffix


def row_boxes(row):
    return groups(row) or ("panel",)
