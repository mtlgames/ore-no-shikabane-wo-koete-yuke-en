"""Build the phase 5 instrumented disc without changing the normal build."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import re
import string
import subprocess
import sys
import tempfile

import build
import halfwidth
import oredat
from gametext import ONE_ARG
from jpcodec import Codec, FORMAT
from marker_windows import exclusion, groups, visible

ROOT = build.ROOT
OUT = ROOT / "build" / "marker"
QA = ROOT / "work" / "qa" / "marker"
CUE = OUT / "oreshika_en.cue"
ALPHABET = string.ascii_uppercase + string.ascii_lowercase + string.digits + "!#$&()*+,-./:;<=>?@^_~"
FILL = " The quick brown fox jumps over the lazy dog. "


def ink(raw, literal):
    """Byte positions available for markers. Never split an instruction or printf field."""
    pos = 0
    while pos < len(raw):
        b = raw[pos]
        fmt = FORMAT.match(raw, pos)
        if fmt:
            pos = fmt.end()
        elif b < 32:
            pos += 1 + (not literal and b in ONE_ARG)
        else:
            size = 1 + (128 <= b < 160 or b >= 224)
            yield from range(pos, pos + size)
            pos += size
    if pos != len(raw):
        raise ValueError("truncated escape")


def tag(index, size):
    """Short fields have their own ID space, including one-byte fields."""
    result = ""
    for _ in range(min(size, 3)):
        index, digit = divmod(index, len(ALPHABET))
        result = ALPHABET[digit] + result
    if index or not result:
        raise ValueError(f"no tag fits {size} bytes")
    return result


def mark(raw, literal, counters):
    slots = list(ink(raw, literal))
    width = min(len(slots), 3)
    code = tag(counters[width], width)
    counters[width] += 1
    start = f"[{code}]" if len(slots) >= 5 else code
    letters = (start + FILL * (1 + len(slots)//len(FILL)))[:len(slots)]
    result = bytearray(raw)
    for at, b in zip(slots, letters.encode("ascii"), strict=True):
        result[at] = b
    return code, bytes(result), letters


def stage(exe, dat):
    original = exe.read_bytes()
    codec = Codec(original)
    counters = Counter()
    ledger = ["tag\tid\tmarker"]
    exported = ["#id\tgroup\tjp\ten"]
    omissions = ["id\tkind"]
    hashes = {}
    excluded = Counter()
    for path in sorted((ROOT / "script").glob("*.json")):
        key = path.stem
        targets = [exe] if key == "SCPS_100" else list(dat.glob(f"*/{key}.BIN"))
        if not targets:
            raise ValueError(f"no disc member for {key}")
        source = targets[0].read_bytes()
        result = bytearray(source)
        last = 0
        for row in json.loads(path.read_text(encoding="utf8")):
            kind = row["kind"]
            if kind in ("ascii", "controls"):
                excluded[kind] += 1
                omissions.append(f"{row['id']}\t{kind}")
                continue
            offset = int(row["id"].rsplit("_", 1)[1], 16)
            literal = kind in ("sjis", "keyboard")
            raw = codec.encode(row["jp"], literal)
            last_byte = offset + len(raw) - 1
            if (offset < last or not raw.endswith(b"\0") or len(raw) > row["max"] + 1
                    or source[offset:last_byte+1] != raw):
                raise ValueError(f"bad source span {row['id']}")
            code, marked, letters = mark(raw[:-1], literal, counters)
            last = last_byte + 1
            # Reserve the tag even for diagrams and diagnostics. This keeps
            # IDs stable when splitting out additional non-display records.
            fields = groups(row)
            if not fields:
                reason = exclusion(row)
                if not reason:
                    raise ValueError(f"no window for {row['id']}")
                excluded[reason] += 1
                omissions.append(f"{row['id']}\t{reason}")
                continue
            result[offset:last_byte] = marked
            ledger.append(f"{code}\t{row['id']}\t{letters}")
            for i, group in enumerate(fields, 1):
                ident = row["id"] if i == 1 else f"{row['id']}#{i}"
                exported.append(f"{ident}\t{group}\t{visible(row['jp'])}\t{code}")
        if targets == [exe]:
            halfwidth.install(result)
        for target in targets:
            if len(result) != len(source) or target.read_bytes() != source:
                raise ValueError(f"layout or copy mismatch: {target}")
            target.write_bytes(result)
            hashes[target.name] = hashlib.sha256(result).digest()
    if len(ledger) - 1 + sum(excluded.values()) != 27188:
        raise ValueError("source inventory changed, reconcile with the extraction ledger")
    QA.mkdir(parents=True, exist_ok=True)
    for name, lines in (("ids", ledger), ("text", exported), ("excluded", omissions)):
        (QA / f"{name}.tsv").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"{len(ledger)-1} tags, {len(exported)-1} placements, excluded {dict(excluded)}")
    return hashes


def verify_image(expected):
    """Re-open the finished image, including every repeated module."""
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
        subprocess.run([build.TOOLS / "dumpsxiso.exe", "-x", "disc", "-s", "layout.xml", CUE],
                       cwd=tmp, check=True, stdout=subprocess.DEVNULL)
        disc = ROOT / tmp / "disc"
        actual = {"SCPS_100.74": hashlib.sha256((disc / "SCPS_100.74").read_bytes()).digest()}
        count = 0
        for arc, name, payload in oredat.members(disc / "ORECD"):
            count += 1
            if name in expected:
                actual[name] = hashlib.sha256(payload).digest()
                if actual[name] != expected[name]:
                    raise ValueError(f"missing edits in {arc}/{name}")
        if actual != expected or count != 284:
            raise ValueError("edited image does not match staging tree")


def skill(name, *args):
    subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", name + ".py", *args],
                   cwd=ROOT, check=True)


def boxes():
    text = QA / "text.tsv"
    table = ROOT / "docs" / "boxes.tsv"
    measured = set()
    for line in table.read_text(encoding="utf8").splitlines():
        if line and not line.startswith("#"):
            group, _, width, shot, note = line.split("\t")
            if group in measured or not note or int(width) <= 0 or not (ROOT / shot).is_file():
                raise ValueError(f"invalid measurement: {line}")
            measured.add(group)
    assigned = {s.split("\t")[1] for s in text.read_text(encoding="utf8").splitlines()[1:]}
    if assigned != measured:
        raise ValueError(f"unmatched windows: {assigned ^ measured}")
    skill("boxes", text, table)


def probes():
    # Input is queued after the normal scene route. Capture the transient
    # panels as well as the final shot, particularly the two item menus.
    ascii_set = bytes(range(32, 127)) + b"  M"
    glyphs = b"\r".join((ascii_set[:32], ascii_set[32:64], ascii_set[64:]))
    ruler = b"1234567890"*3 + b"12345M"
    pages = b"\t".join(b"\r".join((ruler, ruler, end)) for end in
                       (ruler[:33]+b"W", ruler[:32]+b"Q"))
    yield "glyphs", "viewer", 6300, "", "", f"PROBE='{glyphs.hex()}'"
    yield "pages", "viewer", 7060, "6600,6950", "", f"PROBE='{pages.hex()}'"
    yield "captest", "movie_ogre", 11200, "", "", "CAPTION_TEST=true"
    yield "roll", "credits", 7200, "6100,6400,6700", "", "TEXT_ROLL=true"
    yield "input", "new_game", 9100, "6800,7200,8300", "200 -;"+"6 circle;90 -;"*36
    yield ("keys", "new_game", 8500, "", "200 -;"+"6 circle;90 -;"*16 +
           "6 down;90 -;6 down;100 -;6 circle;300 -;6 right;60 -;6 circle;120 -")
    yield "help", "menu_help", 10750, "9200", "200 -;6 circle;200 -;6 circle;300 -"
    yield "fight", "battle_zako", 10300, "", "500 -;"+"6 circle;155 -;"*18
    yield "loot", "battle_zako", 6900, "6400", "500 -;"+"6 circle;155 -;"*18
    yield ("detail", "menu_items", 9650, "9250",
           "100 -;6 cross;100 -;6 triangle;100 -;6 cross;90 -;6 circle;100 -;6 circle;150 -")
    yield ("manual", "menu_items", 10500, "9500",
           "200 -;6 circle;180 -;6 circle;200 -;6 down;180 -;6 right;180 -;6 triangle;180 -;6 square;180 -")
    yield ("equip", "menu_items", 10050, "9180",
           "120 -;6 right;120 -;6 circle;180 -;6 right;120 -;6 down;120 -;6 triangle;120 -;6 down;120 -")
    yield ("params", "menu_family", 10800, "9800",
           "90 -;6 triangle;220 -;6 right;180 -;6 right;180 -;6 right;180 -;6 circle;150 -;6 triangle;180 -")
    yield ("shop", "menu_shop", 11100, "10150",
           "100 -;6 circle;170 -;6 circle;160 -;6 down;120 -;6 circle;160 -;6 down;160 -;6 circle;160 -")
    yield "restore", "menu_restore", 10600, "10100", "140 -;"+"6 circle;200 -;"*6
    yield ("command", "dungeon2", 7650, "6950",
           "1100 -;6 cross;120 -;6 circle;130 -;6 circle;140 -;6 down;120 -;6 triangle;120 -")


def probe(job):
    name, scene, frames, shots, buttons, *variables = job
    dest = QA / name
    args = ["--script", "tools/debug/warp.lua", "--script", "tools/debug/windows.lua",
            "--debugger", "--smoke", "--var", f"SCENE='{scene}'", "--frames", str(frames)]
    if shots:
        args.extend(("--shots", shots))
    if buttons:
        variables.append(f"PRESS='{buttons}'")
    for variable in variables:
        args.extend(("--var", variable))
    skill("emu", CUE, "--out", dest, *args)
    log = (dest / "log.txt").read_text(encoding="utf8", errors="replace")
    required = {
        "captest": ["CAPTION_TEST "],
        "roll": ["TEXT_ROLL", "316x268"],
        "pages": ["12345M", "123W", "12Q", "292x52"],
        "glyphs": ["292x52", "abcdefghijkl", "xyz"],
        "manual": ["292x132"],
        "input": ["164x20", "28x116"],
        "fight": ["260x36", "220x52"],
    }
    for signal in required.get(name, ["BOX "]):
        if signal not in log:
            raise ValueError(f"{name} did not reach {signal!r}")


def check_traces():
    """Verify actual marker fetches in distinct layouts, including copied strings."""
    tags = {}
    for line in (QA / "ids.tsv").read_text(encoding="utf8").splitlines()[1:]:
        code, ident, _ = line.split("\t")
        if code in tags:
            raise ValueError(f"ambiguous tag: {code}")
        tags[code] = ident
    fields = {}
    for line in (QA / "text.tsv").read_text(encoding="utf8").splitlines()[1:]:
        ident, group, _, code = line.split("\t")
        if tags[code] != ident.split("#")[0]:
            raise ValueError(f"wrong marker for {ident}")
        fields.setdefault(code, set()).add(group)
    # Short tags may also be substrings of other markers. Use bracketed
    # ones for positive runtime evidence. Record the raw source RAM address
    # too, since formatted messages often arrive via temporary buffers.
    anchors = {
        ("input", "164x20", "name-prompt"), ("help", "132x116", "help-index"),
        ("help", "292x52", "help-body"), ("help", "116x68", "home-grid"),
        ("manual", "292x132", "inventory"), ("manual", "292x36", "effect"),
        ("manual", "292x36", "reading"), ("fight", "260x36", "battle-text"),
        ("params", "204x84", "equipment"), ("params", "204x84", "skill"),
        ("restore", "292x84", "fund"), ("restore", "164x20", "money"),
        ("roll", "316x268", "credit-name"), ("roll", "316x268", "credit-role"),
        ("loot", "96x128", "loot"), ("command", "84x20", "location"),
    }
    observed = ["probe\tframe\taddress\twindow\tcursor\tid"]
    for job in probes():
        name = job[0]
        log = (QA / name / "log.txt").read_text(encoding="utf8", errors="replace")
        for m in re.finditer(r"BOX (\d+) (\w+) (\d+x\d+) (\+\d+,\d+) flags=\w+ \[([^\[\]]{3})\]", log):
            frame, address, size, cursor, code = m.groups()
            if code in fields:
                observed.append("\t".join((name, frame, address, size, cursor, tags[code])))
                for group in fields[code]:
                    anchors.discard((name, size, group))
    (QA / "observed.tsv").write_text("\n".join(observed) + "\n", encoding="utf8")
    if anchors:
        raise ValueError(f"missing marker draws: {sorted(anchors)}")
    print(f"{len(observed)-1} traced draws, all window samples present")


def tour():
    skill("emu", CUE, "--out", QA / "smoke", "--route", "tools/routes/boot.txt", "--smoke")
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(probe, probes()))
    check_traces()
    skill("scene_states", "regen", "tools/debug/scenes.tsv", "--rom", CUE,
          "--warp", "tools/debug/warp.lua", "--out", QA / "tour", "--jobs", "6")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "check", "boxes"])
    args = parser.parse_args()
    if args.action == "boxes":
        return boxes()
    expected = {}
    build.build(OUT, lambda exe, dat: expected.update(stage(exe, dat)))
    verify_image(expected)
    if args.action == "check":
        tour()
        boxes()


if __name__ == "__main__":
    main()
