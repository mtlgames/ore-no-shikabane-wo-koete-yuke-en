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
    # Output to a file, not a pipe: a process left over by a step kept a pipe open and the test waiting for 40 minutes.
    # -u: a step that dies without a traceback (tools/blas.py) still shows how far it came.
    with tempfile.TemporaryFile() as out:
        code = subprocess.run([sys.executable, "-u", "-X", "utf8", *args], cwd=ROOT, stdout=out, stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL, timeout=1200).returncode
        out.seek(0)
        assert code == 0, out.read().decode("utf8", "replace")[-4000:]


def test_a_writer_over_anothers_bytes_is_reported(monkeypatch):
    class Log:
        files = {"X.BIN": bytes([0, 1, 2, 3, 4, 5, 0, 0])}
        writes = [("font", "X.BIN", 1, 4, None, bytes([1, 2, 3])), ("text bank", "X.BIN", 3, 6, None, bytes([3, 4, 5])),
                  ("patches", "X.BIN", 5, 7, None, bytes([5, 9]))]
    monkeypatch.setattr(writes.pilot, "pictures", dict)
    monkeypatch.setattr(writes, "places", lambda *_: {w: [(0, 8)] for w in ("font", "text bank", "patches")})
    assert writes.check_journal(Log, {"X.BIN": bytes(8)}, None, {}) == ["X.BIN: patches overwrote text bank at 0x5"]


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


BASE = 0x800B79F0
MAIN = ROOT / "work/dat/ORE2/MAIN.BIN"


def scan(tmp_path, data, name="ORE2/X.BIN"):
    """What the verifier's own scan reports for one program file, as {offset: text}."""
    path = tmp_path / Path(name).name
    path.write_bytes(data)
    return {at: text for _, at, _, text in writes.japanese_runs({name: path})}


def module(*strings, pointers=()):
    """A program file: strings at offsets, and pointer words from 0x800 on."""
    data = bytearray(0x1000)
    for at, raw in strings:
        data[at:at + len(raw)] = raw
    for i, target in enumerate(pointers):
        data[0x800 + 4 * i:0x804 + 4 * i] = (BASE + target).to_bytes(4, "little")
    return data


def test_the_scan_reads_the_file_it_is_given(tmp_path):
    name, title = "桝田".encode("cp932") + b"\0", "俺の屍を越えてゆけ".encode("cp932") + b"\0"
    assert scan(tmp_path, module((0x100, title))) == {0x100: "俺の屍を越えてゆけ"}  # prose needs no pointer
    assert scan(tmp_path, module((0x100, name))) == {}
    assert scan(tmp_path, module((0x100, name), pointers=[0x100])) == {0x100: "桝田"}
    # a lui / addiu pair is a pointer too: lui a0,0x800B; addiu a0,a0,0x7AF0
    code = (0x3C04800B).to_bytes(4, "little") + (0x24847AF0).to_bytes(4, "little")
    assert scan(tmp_path, module((0x100, name), (0x400, code))) == {0x100: "桝田"}
    table = "一乙七丁九了二人入八刀力十又下三" * 60  # kanji only, longer than any line
    raw = table.encode("cp932") + b"\0"
    long = bytearray(raw.rjust(0x1000 + len(raw), b"\0")) + bytes(4 - len(raw) % 4) + (BASE + 0x1000).to_bytes(4, "little")
    assert scan(tmp_path, long)[0x1000].startswith("一乙七丁")
    # second-level kanji are data that happens to decode
    assert scan(tmp_path, module((0x100, "瑳晢".encode("cp932") + b"\0"), pointers=[0x100])) == {}


def test_the_scan_sees_text_mixed_with_codes(tmp_path):
    mixed = b"%d" + "発見".encode("cp932") + b"\n(" + "行動".encode("cp932") + b" %d)\0"
    assert scan(tmp_path, module((0x100, mixed), pointers=[0x100])) == {0x102: "発見", 0x108: "行動"}
    # the game's own encoding: one byte a kana, codes in between
    line = b"\x0a\x0c\x0a" + "忘レタヨ".translate(str.maketrans("レタヨ", "ﾚﾀﾖ")).encode("cp932") + b"\x04" \
        + "ﾓｳﾋﾄﾘ".encode("cp932") + b"\x09\0"
    found = scan(tmp_path, module((0x100, line), pointers=[0x100]))
    assert list(found) == [0x103] and "ﾓｳﾋﾄﾘ" in found[0x103]


def test_the_scan_passes_over_english_and_its_codes(tmp_path):
    english = b"\x0a\x0c\x1bSomebody,\xa0\x1c\x09\x0c\x15please!\x09\0"
    name = b"\x1d\x93\xfa\x96\x7b\0"  # a coded name whose units would decode as kanji
    stub = b"\x1a\x93\xfa\0"
    assert scan(tmp_path, module((0x100, english), (0x140, name), (0x180, stub), pointers=[0x100, 0x140, 0x180])) == {}


@pytest.mark.skipif(not MAIN.exists(), reason="needs the extracted disc (work/)")
def test_text_only_the_build_adds_is_found(tmp_path):
    """In a real module: a second copy of a reviewed phrase, a name, and a pointer to kanji that were there already."""
    data = MAIN.read_bytes()
    before = scan(tmp_path, data, "ORE2/MAIN.BIN")
    title = data[0x193DC:0x193DC + 18]
    assert title.decode("cp932") == "俺の屍を越えてゆけ" and 0x446FD not in before
    for added, text in ((title, "俺の屍を越えてゆけ"), ("桝田".encode("cp932"), "桝田")):
        at = len(data) + 3 & ~3
        built = data.ljust(at, b"\0") + (added + b"\0").ljust(20, b"\0") + (BASE + at).to_bytes(4, "little")
        after = scan(tmp_path, built, "ORE2/MAIN.BIN")
        assert after.pop(at) == text and after == before
    raw = data.ljust(len(data) + 3 & ~3, b"\0") + (BASE + 0x446FD).to_bytes(4, "little")
    assert set(scan(tmp_path, raw, "ORE2/MAIN.BIN")) - set(before) == {0x446FD}
