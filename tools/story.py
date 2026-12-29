"""Chapter files for the story pass: scenes in playback order, with speakers (tools/batches.py chapters calls this).

Input: script/*.json, script/scenes.tsv (tools/scenes.py), script/speakers.tsv and the chapter list in docs/synopsis.md.

A chapter is a heading and `scripts:` specs. BANK takes what no other spec of that bank takes, BANK:A-B the scenes whose
first line has a string offset in A..B (hexadecimal, B exclusive), BANK@C-D the voiced scenes recorded on channels C..D.

The specs of a chapter are explicit placements: their scenes follow each other in the order the specs are written. Within
one spec everything voiced stands in recording order, then the unvoiced functions, then the lists.

In a chapter, one scene is one print function of the game: its lines in the order they are recorded, or in code order
without voice. Lines are named by their entry id (one per Japanese string), so a line used in five scenes shows in all
five under one id. A list shows a line again when it stands beside one not shown before (a name and its reading).
Tags before the speaker:
  [or ID]  the game shows this line or line ID, never both
  [pick]   the game picks the line by a number worked out at run time, at this point of the talk
A scene is left out when all of its lines stand in another scene, as with the copies the game keeps in several modules.
"""
import re
from collections import defaultdict
from functools import cache
from pathlib import Path

import batches
import scenes

ROOT = Path(__file__).resolve().parents[1]
SPEAKERS = ROOT / "script/speakers.tsv"
SHORT_RUN = 12  # more picked lines than this in a row are a list of their own (last words, births), not part of a talk
SENTENCE = re.compile(r"[。！？…]|(?:です|ます|ました|ません|ですネ|ですよ|で～す|ませ|さい[ナネ]?)(?:$|[\s　])|〆|∥")


@cache
def speakers():
    rows = [line.split("\t") for line in SPEAKERS.read_text(encoding="utf-8").splitlines()[1:]]
    return [(bank, int(a, 16), int(b, 16), name) for bank, a, b, name, _ in rows]


def speaker(rid, entry, voiced):
    """Who says it, `Name?` when the evidence is thin; a label or list cell has its window instead of a speaker."""
    if voiced or entry["box"] == "caption" or SENTENCE.search(entry["jp"]):
        for one in (rid, *(row["id"] for row in entry["rows"])):  # a module's copy of a line is said by the same person
            bank, at = one.rsplit("_", 1)
            names = [name for b, first, last, name in speakers() if b == bank and first <= int(at, 16) <= last]
            if names:
                return names[-1]  # later rows of the table override earlier ones
    return "unknown?" if voiced else f"window: {entry['box']}"


def build(bank, places, entry_of, called=frozenset()):
    """[(scene name, [(entry id, tag, speaker, row id, voice, place in its list)])] of one module, each in playback order.
    `called`: the (entry id, voice) of every recording some talk plays. A module that only lists one, because its copy of
    the talk was cut, says nothing about its place."""
    grouped, tables = defaultdict(list), defaultdict(list)
    for rid, scene, order, alt, voice in places:
        if rid in entry_of and not (scene[0] == "v" and (entry_of[rid]["id"], voice) in called):
            (grouped if scene[0] == "f" else tables)[scene].append((rid, order, alt, voice))
    lines = defaultdict(list)  # function -> [(sort key, row id, tag, voice)]
    for scene, spots in grouped.items():
        key, before = (-1, 0, 0), None
        for n, (rid, _, alt, voice) in enumerate(spots):
            key = (*voice[:2], n) if voice else (*key[:2], n)  # an unvoiced line stays behind the voiced one before it
            lines[scene].append((key, rid, f"[or {entry_of[before]['id']}] " if alt and before else "", voice))
            before = rid
    # lines picked by number: they follow the recording before them, when it is the same speaker's talk
    voiced = sorted({(v, rid, scene) for scene in lines for _, rid, _, v in lines[scene] if v}
                    | {(v, rid, scene) for scene in tables for rid, _, _, v in tables[scene] if v})
    who = lambda rid: speaker(rid, entry_of[rid], True)
    alone, run, last = defaultdict(list), [], None

    def close(following=None):
        if not run:
            return
        joins = last and len(run) <= SHORT_RUN and last[0][0] == run[0][0][0]
        inside = last and len(run) <= SHORT_RUN and last[2] == following  # recorded in the middle of one talk
        for voice, rid, scene in run:
            if inside or joins and who(rid) == who(last[1]):
                lines[last[2]].append(((*voice[:2], 0), rid, "[pick] ", voice))
            else:
                alone[f"{scene} from {run[0][1].rsplit('_', 1)[1]}"].append((voice, rid))
        run.clear()

    for voice, rid, scene in voiced:
        if scene[0] == "f":
            close(scene)
            last = (voice, rid, scene)
        else:
            run.append((voice, rid, scene))
    close()
    out = [(scene, [(rid, tag, voice, 0) for _, rid, tag, voice in sorted(spots, key=lambda s: s[0])])
           for scene, spots in lines.items()]
    out += [(scene, [(rid, "", voice, 0) for voice, rid in spots]) for scene, spots in alone.items()]
    out += [(scene, [(rid, "", None, at) for rid, at, _, voice in spots if not voice]) for scene, spots in tables.items()]
    result = []
    for scene, spots in out:
        kept, seen = [], set()
        for rid, tag, voice, at in spots:
            eid = entry_of[rid]["id"]
            if eid not in seen or scene[0] == "t":  # a list keeps its repeats until chapters() has looked at the pairs
                seen.add(eid)
                kept.append((eid, tag, speaker(rid, entry_of[rid], voice), rid, voice, at))
        if kept:
            result.append((scene, kept))
    return result


def unshown(lines, done):
    """The lines no earlier scene showed. In a list, the fields beside such a line come along, shown before or not: a name
    and its reading are neighbours, and the reader can only judge one against the other."""
    first, seen = [], set(done)
    for line in lines:
        first.append(line[0] not in seen)
        seen.add(line[0])
    beside = lambda n, k: 0 <= k < len(lines) and first[k] and 0 < abs(lines[k][5] - lines[n][5]) <= 4
    return [line for n, line in enumerate(lines) if first[n] or beside(n, n - 1) or beside(n, n + 1)]


def chapter_specs(synopsis):
    """[(heading, [(bank, first, end, channels or None)])]"""
    out, heading = [], None
    for line in synopsis.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
        elif heading and line.lower().startswith("scripts:"):
            specs = []
            for spec in line.split(":", 1)[1].split():
                name, _, channels = spec.partition("@")
                bank, _, span = name.partition(":")
                a, b = (int(x, 16) for x in span.split("-")) if span else (0, 1 << 24)
                low, _, high = channels.partition("-")
                specs.append((bank, a, b, (int(low, 16), int(high or low, 16)) if channels else None))
            out.append((heading, specs))
    return out


def chapters(synopsis):
    """[(heading, [(bank, scene, lines)])]; every line the player sees is in one of them, or this raises."""
    entry_of = {row["id"]: e for e in batches.index().values() for row in e["rows"]}
    table = scenes.load()
    placed = {r[0] for rows in table.values() for r in rows}
    if lost := [rid for rid in entry_of if rid not in placed]:
        raise SystemExit(f"{len(lost)} rows are not in script/scenes.tsv, run tools/scenes.py dump: {lost[:8]}")
    specs = chapter_specs(synopsis)

    def chapter(rid, voice):
        """(chapter, spec number) of a line: channel specs first, then ranges, then the whole module."""
        bank, at = rid.rsplit("_", 1)
        hits = [(0 if ch else 1 if (a, b) != (0, 1 << 24) else 2, n, k) for n, (_, group) in enumerate(specs)
                for k, (name, a, b, ch) in enumerate(group) if name == bank and a <= int(at, 16) < b
                and (ch is None or voice and ch[0] <= voice[0] <= ch[1])]
        return min(hits)[1:] if hits else (len(specs), 0)  # sorts last: fine for copies of scenes that have a chapter

    talks, loose = [], []
    called = {(entry_of[rid]["id"], voice) for rows in table.values() for rid, scene, _, _, voice in rows
              if scene[0] == "f" and voice and rid in entry_of}
    for bank in scenes.banks():
        for scene, lines in build(bank, table.get(bank, []), entry_of, called):
            if scene[0] == "f":
                talks.append((chapter(lines[0][3], lines[0][4]), bank, scene, lines))
            else:
                parts = defaultdict(list)  # separate lines: each goes to its own chapter
                for line in lines:
                    parts[chapter(line[3], line[4])].append(line)
                loose += [(where, bank, scene, part) for where, part in parts.items()]
    def copied(part):
        """How many of its lines belong to another module: of equal copies, the one with the ids' own module is shown."""
        return sum(line[0].rsplit("_", 1)[0] != part[1] for line in part[3])

    shown, inside = [], defaultdict(list)  # entry id -> the shown scenes that hold it
    for talk in sorted(talks, key=lambda t: (-len(t[3]), copied(t), *t[:3])):  # longest first: copies and parts follow
        ids = {line[0] for line in talk[3]}
        if not any(ids <= other for other in inside[talk[3][0][0]]):
            shown.append(talk)
            for i in ids:
                inside[i].append(ids)
    done = set(inside)
    # SCPS_100 lists every recording of the game once more: what is left there after the modules is its own
    for where, bank, scene, lines in sorted(loose, key=lambda t: (t[1] == "SCPS_100" and t[2][0] == "v", copied(t) > 0, *t[:3])):
        if rest := unshown(lines, done):
            done |= {line[0] for line in rest}
            shown.append((where, bank, scene, rest))
    if nowhere := [(b, s, lines[0][3]) for where, b, s, lines in shown if where[0] == len(specs)]:
        raise SystemExit(f"{len(nowhere)} scenes in no chapter of {synopsis}: {nowhere}")
    if lost := [i for i in batches.index() if i not in done]:
        raise SystemExit(f"{len(lost)} entries in no scene: {lost[:8]}")

    def when(talk):
        where, _, scene, lines = talk
        voice = next((line[4] for line in lines if line[4]), None)
        # everything recorded stands at its place on the channel, whether a talk or a line without a known call
        return *where, 0 if voice else 1 if scene[0] == "f" else 2, voice or (0, 0, 0), scene

    out = [(heading, []) for heading, _ in specs]
    for talk in sorted(shown, key=when):
        out[talk[0][0]][1].append(talk[1:])
    return out


def title(bank, scene, lines):
    what = {"f": "", "v": " - separate lines, at their place in the recording", "t": " - a list in the game's data",
            "n": " - where they are shown is not known, in file order"}[scene[0]]
    return f"### {bank} {scene}{what} ({len(lines)})"


def shown(entry):
    """The English, or why there is none."""
    if (entry.get("en") or "").strip():
        return entry["en"]
    return f"[stays as it is: {'removed with the Japanese name entry' if entry['id'] in batches.kept() else 'values and symbols only'}]"


def text(parts, entries):
    out = []
    for bank, scene, lines in parts:
        out.append(title(bank, scene, lines))
        for eid, tag, who, *_ in lines:
            out += [f">> {eid} | {tag}{who} | {entries[eid]['jp']}", f"   {shown(entries[eid])}"]
    return "\n".join([*out, f"## END - {sum(len(lines) for _, _, lines in parts)} entries"]) + "\n"


def write(synopsis, out):
    entries = batches.index()
    out.mkdir(parents=True, exist_ok=True)
    written = set()
    for n, (name, parts) in enumerate(chapters(synopsis), 1):
        slug = re.sub(r"[^a-z0-9]+", "_", re.sub(r"^\d+\.?\s*", "", name).lower()).strip("_") or "chapter"
        path = out / f"{n:02d}_{slug}.txt"
        path.write_text(text(parts, entries), encoding="utf-8", newline="\n")
        written.add(path.name)
    stray = sorted(p.name for p in out.glob("*.txt") if p.name not in written)
    print(f"{len(written)} chapters in {out}")
    if stray:
        print(f"old chapter files not written this run, delete them: {stray}")
    return 1 if stray or not written else 0
