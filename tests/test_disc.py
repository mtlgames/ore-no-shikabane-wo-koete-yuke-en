"""A freshly built disc, unpacked: every file of the original's and no other, the untouched ones byte for byte, every
string reached through its stub and the installed bank table, every picture and name in place, no step writing outside
its own places, no Japanese without its own reviewed line (tools/writes.py). Skips without the original disc."""
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import writes  # noqa: E402

ROM = ROOT / "rom/Ore no Shikabane wo Koete Yuke (Japan).bin"


def run(*args):
    done = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf8", errors="replace", stdin=subprocess.DEVNULL)
    assert done.returncode == 0, done.stdout[-4000:] + done.stderr[-4000:]


@pytest.mark.skipif(not ROM.exists(), reason="needs the original disc (rom/) and work/")
def test_a_fresh_build_holds_what_the_build_meant():
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="check-") as folder:
        run("tools/build.py", "--out", folder)
        run("tools/writes.py", "--disc", str(Path(folder) / "oreshika_en.cue"))


def tree(folder, files):
    for name, data in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(data)
    return writes.files_under(folder)


def test_an_extra_missing_or_altered_file_fails(tmp_path):
    want = {"SYSTEM.CNF": b"BOOT", "ORECD/ORE0.DAT": b"data"}
    assert writes.compare(tree(tmp_path / "same", want), want, "file") == []
    extra = writes.compare(tree(tmp_path / "extra", {**want, "ORE3/NEW.BIN": b""}), want, "file")
    assert extra == ["file ORE3/NEW.BIN: the original disc has no such file"]
    altered = writes.compare(tree(tmp_path / "altered", {**want, "SYSTEM.CNF": b"BOOt"}), want, "file")
    assert altered == ["file SYSTEM.CNF: the built disc does not hold what it should (rebuild?)"]
    assert writes.compare(tree(tmp_path / "missing", {"SYSTEM.CNF": b"BOOT"}), want, "file") == [
        "file ORECD/ORE0.DAT: not on the built disc"]


def test_a_second_occurrence_of_an_exempt_phrase_fails():
    reviewed = {("ORE2/MAIN.BIN", 0x193DC, "18B", "俺の屍を越えてゆけ"): "the memory card title"}
    first = ("ORE2/MAIN.BIN", 0x193DC, "18B", "俺の屍を越えてゆけ")
    assert writes.unreviewed([first], reviewed) == []
    for second in (("ORE2/MAIN.BIN", 0x20000, "18B", first[3]), ("ORE3/END.BIN", 0x193DC, "18B", first[3])):
        assert len(writes.unreviewed([first, second], reviewed)) == 1
    assert writes.unreviewed([], reviewed) == ["docs/jp-left.tsv: nothing matches ORE2/MAIN.BIN 0x193dc "
                                               "'俺の屍を越えてゆけ'"]


def test_the_short_pass_reports_only_what_text_looks_like():
    assert writes.common_japanese("桝田".encode("cp932")) and writes.common_japanese("よしこ".encode("cp932"))
    assert not writes.common_japanese("瑳晢".encode("cp932"))  # second-level kanji: data
