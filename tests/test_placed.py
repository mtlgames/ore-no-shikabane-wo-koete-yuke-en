"""Layouts the composer places itself keep their own columns: no blanks padded in (they pushed the table's labels under
its numbers)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import engtext  # noqa: E402


def test_placed_rows_are_not_padded():
    seen = 0
    for path in sorted((ROOT / "script").glob("*.json")):
        for row in json.loads(path.read_text(encoding="utf8")):
            if row.get("en") and row["jp"].startswith(tuple(engtext.PLACED)):
                seen += 1
                assert "  " not in engtext.compose(row, engtext.row_boxes(row), row["en"]), row["id"]
    assert seen
