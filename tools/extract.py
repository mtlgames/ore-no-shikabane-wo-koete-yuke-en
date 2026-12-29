"""Dump or verify the source script against a fresh extraction of the original disc."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

import build
import check_rom
import oredat
from jpcodec import Codec, sjis_literal
from textlayout import fields, holes, pools
from textrefs import EXE, POOLS, base, references

ROOT = check_rom.ROOT
SCRIPT = ROOT / "script"
LEDGER = ROOT / "tbl" / "coverage.tsv"


def originals():
    check_rom.check()
    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work, prefix="extract-") as tmp:
        subprocess.run([build.TOOLS / "dumpsxiso.exe", "-x", "disc", "-s", "disc.xml",
                        build.SOURCE.with_suffix(".cue")], cwd=tmp, check=True, stdout=subprocess.DEVNULL)
        disc = Path(tmp) / "disc"
        files = {EXE: (disc / "SCPS_100.74").read_bytes()}
        copies = Counter({EXE: 1})
        count = 0
        for arc, name, data in oredat.members(disc / "ORECD"):
            count += 1
            if name.endswith(".BIN"):
                key = Path(name).stem
                if files.setdefault(key, data) != data:
                    raise ValueError(f"conflicting module {arc}/{name}")
                copies[key] += 1
        if count != 284 or files.keys() != POOLS.keys():
            raise ValueError(f"unexpected archive inventory: {count}, {files.keys() ^ POOLS.keys()}")
        return files, copies


def locations(files):
    """Keep word and instruction sites. Resident EXE targets may have callers in any overlay."""
    result = {k: defaultdict(list) for k in files}
    for key, data in files.items():
        for address, sites in references(data).items():
            target = EXE if address < base("DUEL") else key
            offset = address - base(target)
            if 0 <= offset < len(files[target]):
                for site in sites:
                    # An unaligned p is a candidate only. MIPS instructions and image
                    # streams also contain apparent RAM addresses spanning two words.
                    if site.startswith("p") and int(site[1:], 16) % 4:
                        site = "?" + site
                    prefix = "" if key == target else key + "/"
                    result[target][offset].append(prefix + site)
    return result


def identity(key, pos):
    return f"{key}_{pos:06X}"


def counterpart(key, p):
    """Only link identified copies of an overlay, never arbitrary equal phrases."""
    if key.startswith("DMAP") and key != "DMAP1" and p < 0x87D60:
        return "DMAP1", p
    if key == "BTLMOD":
        return "DMAP1", p
    if key == "BTLMOD2":
        return "GOZEN", p
    if key == "OPEN" and p >= 0x21A10:
        return "DMAP1", p - 0x21A10
    if key == "BTL" and p >= 0x1C3F0:
        return "DMAP1", p - 0x1C3F0
    if key == "CMDMOD2":
        return "CMDMOD", p - (0x24 if p >= 0x1328 else 0)
    if key == "MAIN" and p == 0xB1A1C:
        return "TITLE", 0x87140
    return None


def classify(raw, source):
    # Literal file keys, card signatures and diagnostic printf templates have
    # ASCII lowercase, which the dialogue interpreter would turn into voiced kana.
    if re.fullmatch(rb"[\x09\x0a\x0d\x20-\x7e]+", raw):
        if (re.search(rb"[a-z]|\\|\.BIN|\.DAT|\.XA|\.STR|BISCPS|\.EXE|\.CPE|\.STD", raw)
                or raw in (b"0123456789ABCDEF", b"CD001", b".", b"..")
                or raw.startswith(b"\n") and b"%" in raw):
            return "ascii"
    if sjis_literal(raw):
        return "sjis"
    if re.fullmatch(r"(?:\{\w+(?::\w+)?\}|\s)+", source):
        return "controls"
    return "text"


def extract(key, data, codec, refs, lang):
    rows = []
    skipped = holes(key)
    ledger = []

    def string(p, limit, kind=None):
        source, end = codec.decode(data, p, limit)
        raw = data[p:end]
        kind = kind or classify(raw[:-1], source)
        literal = kind in ("ascii", "sjis", "keyboard")
        if literal:
            source, end = codec.decode(data, p, end, literal=True)
        if codec.encode(source, literal) != raw:
            raise ValueError(f"{identity(key, p)} failed roundtrip: {source!r}")
        if end > limit or not raw.endswith(b"\0"):
            raise ValueError(f"{identity(key, p)} crosses a text boundary")
        fixed = kind in ("spell", "deity", "keyboard", "adoption")
        row = dict(id=identity(key, p), ptr=refs.get(p, []), jp=source, max=(limit if fixed else end)-p-1,
                   kind=kind, **{lang: ""}, status="data" if kind in ("ascii", "controls") else "todo",
                   notes="")
        rows.append(row)
        return end

    def record(a, b, first, text_bytes, tables, pointers, pad):
        if text_bytes + tables + pointers + pad != b-a:
            raise ValueError(f"{key} {a:X}-{b:X}: coverage mismatch")
        layout = "\n".join(f"{r['id']} {r['max']} {r['kind']}" for r in rows[first:])
        digest = hashlib.sha256(layout.encode()).hexdigest()
        ledger.append((key, f"{a:X}", f"{b:X}", len(rows)-first, text_bytes, tables, pointers, pad, digest))

    for start, stop in pools(key):
        p, first = start, len(rows)
        text_bytes = tables = pointers = pad = 0
        while p < stop:
            if p in skipped:
                end = skipped.pop(p)
                if not p < end <= stop:
                    raise ValueError(f"{key} invalid table at {p:X}")
                tables += end-p
                p = end
            elif data[p+3] == 0x80 and data[p+2] < 32 and not data[p] % 4:
                pointers += 4
                p += 4
            elif not data[p]:
                # Empty C string or alignment word. Padding after a NUL can be nonzero.
                pad += 4
                p += 4
            else:
                end = string(p, stop)
                text_bytes += end-p
                p = (end+3) & ~3
                pad += p-end
        record(start, stop, first, text_bytes, tables, pointers, pad)
    if skipped:
        raise ValueError(f"{key} unvisited exclusions: {skipped}")
    for p, capacity, kind in fields(key):
        end = string(p, p+capacity, kind)
        if data[end:p+capacity].strip(b"\0"):
            raise ValueError(f"{key} {p:X}: nonzero field tail")
        record(p, p+capacity, len(rows)-1, end-p, 0, 0, p+capacity-end)
    rows.sort(key=lambda r: r["id"])
    last_end = 0
    for row in rows:
        p = int(row["id"].rsplit("_", 1)[1], 16)
        if p < last_end:
            raise ValueError(f"{row['id']} overlaps another slot")
        last_end = p + row["max"] + 1
    return rows, ledger


def generate(files, copies, lang):
    codec = Codec(files[EXE])
    refs = locations(files)
    banks = {}
    coverage = ["module\tstart\tend\trows\ttext\tdata\tpointers\tpadding\tlayout_sha256\tcopies"]
    for key in sorted(files):
        rows, spans = extract(key, files[key], codec, refs[key], lang)
        banks[key] = rows
        for span in sorted(spans, key=lambda s: int(s[1], 16)):
            coverage.append("\t".join(map(str, (*span, copies[key]))))
    by_id = {r["id"]: r for rows in banks.values() for r in rows}
    for key, rows in banks.items():
        for row in rows:
            other = counterpart(key, int(row["id"].rsplit("_", 1)[1], 16))
            if other and row["status"] == "todo":
                original = by_id.get(identity(*other))
                if original and original["jp"] == row["jp"]:
                    row.update(same=original["id"], status="copy")
    return banks, "\n".join(coverage) + "\n"


def verify_rows(key, expected, actual, lang):
    if len(actual) != len(expected):
        raise ValueError(f"{key}: expected {len(expected)} strings, found {len(actual)}")
    for want, got in zip(expected, actual):
        for field in ("id", "ptr", "jp", "max", "kind", "same"):
            if got.get(field) != want.get(field):
                raise ValueError(f"{want['id']}: {field} differs from disc extraction")
        if not all(isinstance(got.get(field), str) for field in (lang, "notes", "status")):
            raise ValueError(f"{want['id']}: missing translation or editorial field")
        if want["status"] == "data" and got["status"] != "data":
            raise ValueError(f"{want['id']}: protected data")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("dump", "check"))
    parser.add_argument("--lang", default="en")
    parser.add_argument("--force", action="store_true", help="overwrite existing script including translations")
    args = parser.parse_args()
    if not re.fullmatch("[a-z]{2}", args.lang) or args.lang in ("jp", "id"):
        parser.error("expected a two-letter target language")
    dump = args.command == "dump"
    if dump and not args.force and (LEDGER.exists() or any(SCRIPT.glob("*.json"))):
        parser.error("refusing to overwrite script or coverage ledger without --force")
    files, copies = originals()
    banks, ledger = generate(files, copies, args.lang)
    if dump:
        SCRIPT.mkdir(exist_ok=True)
        LEDGER.parent.mkdir(exist_ok=True)
        LEDGER.write_text(ledger, encoding="utf8", newline="\n")
        for key, rows in banks.items():
            (SCRIPT / f"{key}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n",
                                               encoding="utf8", newline="\n")
    if LEDGER.read_text(encoding="utf8") != ledger:
        raise ValueError("source coverage differs from tbl/coverage.tsv")
    if {p.stem for p in SCRIPT.glob("*.json")} != banks.keys():
        raise ValueError("unexpected or missing script banks")
    physical = 0
    counts = Counter()
    for key, rows in banks.items():
        actual = json.loads((SCRIPT / f"{key}.json").read_text(encoding="utf-8-sig"))
        verify_rows(key, rows, actual, args.lang)
        counts.update(r["status"] for r in rows)
        physical += len(rows)*copies[key]
    print(f"{len(banks)} banks, {sum(counts.values())} rows {dict(counts)}, "
          f"{physical} physical strings including repeated members. Roundtrip and coverage OK.")


if __name__ == "__main__":
    main()
