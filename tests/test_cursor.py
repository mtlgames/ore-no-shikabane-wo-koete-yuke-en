"""Cursor menus: up and down move between {c06} marks at the same x, so marks that line up in the Japanese (the n-th
of two lines) must line up in the composed English. Seen in the game: a first line padded alone made every entry below it
unreachable."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import engtext  # noqa: E402

# developers' warp menus no player can open
DEVELOPER = engtext.DEVELOPER | {"CMDMOD2_000BE8", "CMDMOD2_000CFC", "DMAP5_087D74", "DMAP8_087D74"}


def test_columns_stay_columns():
    apart = []
    for path in sorted((ROOT / "script").glob("*.json")):
        for row in json.loads(path.read_text(encoding="utf8")):
            if ("{c06}" not in row["jp"] or "{wait}" in row["jp"] or not row.get("en") or not engtext.shown(row)
                    or row["id"] in DEVELOPER or engtext.developer(row)):
                continue
            out = engtext.compose(row, engtext.row_boxes(row), row["en"])
            jp = engtext.cursor_marks(row["jp"])
            en = engtext.cursor_marks(out, out.startswith("{narrow}"))
            assert [len(a) for a in jp] == [len(b) for b in en], row["id"]
            for n in range(max(map(len, jp), default=0)):
                pairs = [(a[n], b[n]) for a, b in zip(jp, en) if len(a) > n]
                if len({a for a, _ in pairs}) == 1 and len({b for _, b in pairs}) > 1:
                    apart.append((row["id"], n, [b for _, b in pairs]))
    assert not apart
