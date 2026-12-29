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


def test_a_scene_stored_last_line_first_reads_forwards(chapters):
    ids = [line[0] for line in scene_with(chapters, "DEVMOD_004200")]
    assert ids == ["DEVMOD_004200", "DEVMOD_0041B0", "DEVMOD_004160", "DEVMOD_004138"]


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
        rid, px, plan = line.split("\t")
        entry = ENTRIES[rid]
        limit = min(engtext.BOXES[b][0] for b in entry["boxes"])
        assert int(px) > limit and plan, f"{rid} fits its {limit} px cell: drop the row"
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
