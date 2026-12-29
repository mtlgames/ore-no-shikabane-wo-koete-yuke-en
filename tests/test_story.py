"""Chapter files, staff names and the lists that keep findings open. No disc needed."""
import re
from collections import Counter
from pathlib import Path

import pytest

import batches
import engtext
import gfx
import review
import scenes
import story

ROOT = Path(__file__).resolve().parents[1]
ENTRIES = batches.index()


@pytest.fixture(scope="module")
def chapters():
    return story.chapters(ROOT / "docs/synopsis.md")


def scene_with(chapters, eid):
    return next(lines for _, parts in chapters for _, scene, lines in parts if scene[0] == "f" and eid in [x[0] for x in lines])


def test_every_entry_is_in_a_chapter(chapters):
    shown = {line[0] for _, parts in chapters for _, _, lines in parts for line in lines}
    assert shown == set(ENTRIES)


def test_voiced_lines_stand_in_recording_order(chapters):
    for _, parts in chapters:
        for bank, scene, lines in parts:
            order = [line[4][:2] for line in lines if line[4]]
            assert order == sorted(order), f"{bank} {scene}"


def test_recorded_scenes_stand_in_recording_order(chapters):
    """Between scenes too: only the specs of docs/synopsis.md may move one, and those are listed in the next test."""
    specs = story.chapter_specs(ROOT / "docs/synopsis.md")
    for (heading, parts), (_, ranges) in zip(chapters, specs):
        last = {}
        for bank, scene, lines in parts:
            voices = [line[4][:2] for line in lines if line[4]]
            at = int(lines[0][3].rsplit("_", 1)[1], 16)
            whole = (0, 1 << 24)
            hits = [k for k, (name, a, b, ch) in enumerate(ranges) if name == bank and a <= at < b and ch is None]
            if voices and hits:
                spec = min(hits, key=lambda k: (ranges[k][1:3] == whole, k))
                assert last.get(spec, (0, 0)) <= voices[0], f"{heading}: {bank} {scene}"
                last[spec] = voices[0]


STORY_ORDER = [  # what the player hears first to last (docs/re/scenes.md), across scenes, chapters and modules
    "OPEN_000BAC", "OPEN_000B5C", "OPEN_000B14", "OPEN_0008B4", "OPEN_000894", "OPEN_000864", "OPEN_00077C", "OPEN_000748",
    "DEVMOD_004248", "DEVMOD_004200", "DEVMOD_0040E8",           # Kitsuto gives his name, then the first lesson
    "DEVMOD_006F60",                                             # Ogo
    "DEVMOD_00543C", "DEVMOD_0052E0",                            # the two Goros
    "DEVMOD_004B74", "DEVMOD_004A7C",                            # Okon
    "DEVMOD_005AFC", "DEVMOD_005A5C",                            # Sutemaru
    "DEVMOD_0075FC", "DEVMOD_0075A0", "DEVMOD_006FD8",           # the guardian of Mt. Oe, the ogre, his death
    "DINTER_000028", "DINTER_0003E8",                            # Kitsuto walks free
    "DEVMOD_002D9C", "DEVMOD_006D18", "DEVMOD_005098", "DEVMOD_002154", "DEVMOD_0057E8", "DEVMOD_005998",
    "DEVMOD_006A10", "DEVMOD_0067F8",                            # Manahime
    "DEVMOD_0046B0", "DEVMOD_0045CC",                            # Onatsu
    "DEVMOD_0047A4", "DEVMOD_004718",                            # Agara Shinno
    "DEVMOD_00132C", "DEVMOD_000600",                            # "letting me out of that oni", the invitation
    "DEVMOD_007908", "DEVMOD_001594", "DEVMOD_0076B0",           # the river, hell, the way up
    "DEVMOD_008658", "DEVMOD_008638", "DEVMOD_008624",           # Orin sees them, Kitsuto laughs, "long time no see"
    "DEVMOD_007CD4", "DEVMOD_007CC4", "DEVMOD_007C78",           # his laugh breaks into the reunion
    "DINTER_0003FC", "DINTER_000970", "END_000768", "END_0004C8"]


def test_scenes_follow_the_story(chapters):
    place = {}
    for n, line in enumerate(line for _, parts in chapters for _, _, lines in parts for line in lines):
        place.setdefault(line[0], n)
    order = [place[i] for i in STORY_ORDER]
    assert not [(a, b) for a, b, x, y in zip(STORY_ORDER, STORY_ORDER[1:], order, order[1:]) if x >= y]


def test_a_scene_stored_last_line_first_reads_forwards(chapters):
    ids = [line[0] for line in scene_with(chapters, "DEVMOD_004200")]
    assert ids == ["DEVMOD_004248", "DEVMOD_004200", "DEVMOD_0041B0", "DEVMOD_004160", "DEVMOD_004138"]


def test_a_name_stands_beside_its_reading(chapters):
    ids = [line[0] for _, parts in chapters for bank, scene, lines in parts for line in lines if (bank, scene) == ("BTL", "t08163C")]
    assert ids == ["BTL_01FAFC", "BTL_01FAF4", "BTL_01FAEC", "BTL_01FAE8"]
    assert [ENTRIES[i]["en"] for i in ids] == ["Genta", "Genta", "Orin", "Orin"]


def test_full_names_are_in_western_order():
    assert not [i for i, e in ENTRIES.items() if re.search(r"<clan>[\s|]*<name:", e.get("en") or "")]


def test_a_life_offered_for_my_child_is_not_a_name():
    # the game puts the word child or grandchild there (docs/re/scenes.md)
    for i in ("MAIN2_00034C", "MAIN2_0003C8", "MAIN2_000440"):
        assert re.search(r"\b(?:my|a) <s>", ENTRIES[i]["en"]), i


def test_alternatives_and_speakers_are_marked(chapters):
    ogre = {line[0]: line for line in scene_with(chapters, "DEVMOD_00729C")}
    assert ogre["DEVMOD_0071E8"][1] == "[or DEVMOD_00724C] " and ogre["DEVMOD_007224"][1] == "[pick] "
    assert {line[2] for line in ogre.values()} == {"Shuten Doji (ogre)"}
    # MAIN_00884C is loaded in the delay slot of the jump behind MAIN_00882C, so both play
    child = {line[0]: line for line in scene_with(chapters, "MAIN_00884C")}
    assert child["MAIN_00884C"][1] == "" and child["MAIN_00882C"][1] == "[or MAIN_0087E8] "


def test_a_repeated_line_shows_in_each_of_its_scenes(chapters):
    seen = Counter(line[0] for _, parts in chapters for _, scene, lines in parts for line in lines if scene[0] == "f")
    assert sum(n > 1 for n in seen.values()) > 50


def test_spoken_lines_have_a_speaker(chapters):
    unknown = [line[0] for _, parts in chapters for _, _, lines in parts for line in lines if line[2] == "unknown?"]
    assert not unknown


def test_scene_table_lists_every_row():
    placed = {r[0] for rows in scenes.load().values() for r in rows}
    assert not {row["id"] for e in ENTRIES.values() for row in e["rows"]} - placed


def test_staff_have_one_reading_in_the_script_and_the_strips():
    strips = {r["name"]: r["text"] for r in gfx.read_table(gfx.GFX / "credits.tsv", gfx.STEP)}
    script = {row["id"]: re.sub(r"\{[^}]*\}", "", row["en"] or "").strip() for e in ENTRIES.values() for row in e["rows"]}
    table = [line.split("\t") for line in (gfx.GFX / "staff.tsv").read_text(encoding="utf8").splitlines()[1:]]
    # a company may follow a name in parentheses, and the script puts some headings in parentheses
    wrong = [(one, english, source.get(one)) for names, ids, _, english, _ in table
             for source, keys in ((strips, names), (script, ids)) for one in keys.split() if one != "-"
             if source[one] not in (english, f"({english})") and not source[one].startswith(f"{english} (")]
    assert not wrong
    listed = {n for names, *_ in table for n in names.split()}
    assert {n for n in strips if n >= "c211"} - listed == {"c340", "c371"}  # an orchestra and a joke name


def test_wider_cells_are_needed_and_wide_enough():
    for line in engtext.WIDER.read_text(encoding="utf8").splitlines()[1:]:
        rid, box, px, plan = line.split("\t")
        entry = ENTRIES[rid]
        limit = engtext.BOXES[box][0]
        assert box in entry["boxes"] and plan
        assert int(px) > limit, f"{rid} fits its {limit} px {box}: drop the row"
        assert engtext.pixels(entry["en"], True) > limit, f"{rid} no longer needs more than {box}'s {limit} px"
        assert not batches.width_problems(entry, entry["en"])


def test_width_closes_no_finding():
    for line in review.RULINGS.read_text(encoding="utf8").splitlines()[1:]:
        rid, kind, reason = line.split("\t")
        assert rid in ENTRIES and kind in review.KINDS and not re.search(r"\bfit|\bpx\b|\bwid", reason), line


def test_pictures_use_no_avoided_spelling():
    assert not gfx.spelling()


def test_kun_is_kept():
    entry = ENTRIES["DEVMOD_003B74"]
    assert batches.problems(entry, entry["en"].replace("-kun", ""), batches.glossary())
