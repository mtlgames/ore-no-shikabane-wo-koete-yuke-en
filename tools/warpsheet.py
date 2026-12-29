"""Contact sheets of the warp proof shots in work/states/, at full size, to look through.

    python -X utf8 tools/warpsheet.py OUTDIR [scene ..]     9 scenes a sheet, in scenes.tsv order
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def main(out, names):
    listed = [line.split("\t")[0] for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf8").splitlines()
              if line and not line.startswith("#")]
    names = names or listed
    out.mkdir(parents=True, exist_ok=True)
    for n in range(0, len(names), 9):
        sheet = Image.new("RGB", (960, 3 * 254), "#400040")
        draw = ImageDraw.Draw(sheet)
        for i, name in enumerate(names[n:n + 9]):
            shot = Image.open(ROOT / f"work/states/{name}.png").convert("RGB")
            if shot.size != (320, 240):
                shot = shot.resize((320, 240), Image.NEAREST)
            x, y = i % 3 * 320, i // 3 * 254
            sheet.paste(shot, (x, y + 14))
            draw.text((x + 2, y + 2), name, fill="#ffff00")
        sheet.save(out / f"warps{n // 9 + 1}.png")
    print(out, (len(names) + 8) // 9, "sheets")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2:])
