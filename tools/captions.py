"""The movies' captions against their pictures and sound. Needs work/str (tools/rawcut.py), work/dat and ffmpeg.

    python -X utf8 tools/captions.py list               id, movie, seconds, JP, English
    python -X utf8 tools/captions.py pace               captions shown too briefly to be read; exit 1 if one is far too fast
    python -X utf8 tools/captions.py frames           work/captions/ORE*.png: the frame each caption appears on
    PY tools/captions.py hear [MODEL]                   work/captions/ORE*.tsv: what Whisper hears (PY needs faster-whisper)

A caption is a wait for a movie frame (15 a second), then a call with the string's address, so the frame is the constant
loaded before the string. Frame numbers start again with each movie. Speakers go to script/speakers.tsv.
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/captions"
FPS = 15
PACE, PACE_MAX = 15, 17.5  # characters a second: the aim, and the most that is let through
MOVIES = {"OPEN": ["ORE1", "ORE2"], "DINTER": ["ORE3", "ORE4", "ORE5"]}
WAIT = {"OPEN": 0x800B9614, "DINTER": 0x800B8CD8}  # wait until the movie reaches frame a0


def captions():
    """[(id, movie, frame, jp, en)] in playback order."""
    from scenes import Code
    out = []
    for bank, movies in MOVIES.items():
        rows = {r["id"]: r for r in json.loads((ROOT / f"script/{bank}.json").read_text(encoding="utf-8"))}
        code, last, movie = Code(bank), -1, 0
        spots = sorted((int(p[1:].split("+")[0], 16) // 4, r["id"]) for r in rows.values() for p in r["ptr"]
                       if p.startswith("h") and r["status"] != "data" and int(r["id"][-6:], 16) < 0x980)
        start = None
        for i, rid in spots:
            if bank == "OPEN" and not 0x24 <= int(rid[-6:], 16) < 0x6C8:
                continue
            function = code.function(i)
            frame = next(code.words[k + 1] & 0xFFFF for k in range(i, 0, -1)
                         if code.words[k] >> 26 == 3 and code.target(k) == WAIT[bank])
            if start is not None and function != start and frame < last:
                movie += 1
            out.append((rid, movies[movie], frame, rows[rid]["jp"].replace("{end}", "").replace("{lf}", " "), rows[rid]["en"]))
            start, last = function, frame
    return out


def pace():
    """Captions that are gone sooner than they can be read: 1 if one needs more than PACE_MAX characters a second."""
    rows, bad = captions(), 0
    for one, following in zip(rows, rows[1:]):
        if one[1] != following[1] or following[2] <= one[2]:
            continue  # the last caption of a movie stays until its end
        speed = len(one[4]) * FPS / (following[2] - one[2])
        if speed > PACE:
            bad += speed > PACE_MAX
            print(f"{'TOO FAST' if speed > PACE_MAX else 'fast    '} {one[0]} {speed:.1f}/s, {len(one[4])} characters: {one[4]}")
    print(f"{len(rows)} captions, {bad} over {PACE_MAX} characters a second")
    return int(bool(bad))


def frames():
    from PIL import Image, ImageDraw
    OUT.mkdir(parents=True, exist_ok=True)

    def movie(name):
        rows = [c for c in captions() if c[1] == name]
        # half a second after the caption appears: the cut that starts the line is over
        wanted = [c[2] + 8 for c in rows]
        pick = "+".join(f"eq(n\\,{f})" for f in dict.fromkeys(wanted))
        raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "psxstr", "-i", str(ROOT / f"work/str/{name}.STR"), "-an", "-vf",
                              f"select='{pick}',scale=240:-2", "-fps_mode", "passthrough", "-f", "image2pipe", "-c:v", "ppm", "-"],
                             capture_output=True, check=True).stdout
        images, at = [], 0
        while at < len(raw):
            head = raw[at:at + 40].split(b"\n", 3)
            w, h = map(int, head[1].split())
            start = at + sum(len(x) + 1 for x in head[:3])
            images.append(Image.frombytes("RGB", (w, h), raw[start:start + w * h * 3]))
            at = start + w * h * 3
        w, h = images[0].size
        columns = 6
        sheet = Image.new("RGB", (columns * (w + 4), -(-len(images) // columns) * (h + 14)))
        draw = ImageDraw.Draw(sheet)
        for i, image in enumerate(images):
            x, y = i % columns * (w + 4), i // columns * (h + 14)
            sheet.paste(image, (x, y + 12))
            draw.text((x + 2, y), f"{rows[i][0]}  {rows[i][2] / FPS:.1f}s", fill="yellow")
        sheet.save(OUT / f"{name}.png")
        return f"{name}: {len(images)} frames for {len(rows)} captions"

    with ThreadPoolExecutor(5) as pool:
        print("\n".join(pool.map(movie, [m for ms in MOVIES.values() for m in ms])))


def hear(model="large-v3"):
    import numpy
    from faster_whisper import WhisperModel
    OUT.mkdir(parents=True, exist_ok=True)
    whisper = WhisperModel(model, device="cuda", compute_type="int8_float16")
    for name in [m for ms in MOVIES.values() for m in ms]:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "psxstr", "-i", str(ROOT / f"work/str/{name}.STR"), "-vn", "-ac", "1",
                              "-ar", "16000", "-f", "f32le", "-"], check=True, capture_output=True).stdout
        parts, _ = whisper.transcribe(numpy.frombuffer(raw, numpy.float32), language="ja", beam_size=5, condition_on_previous_text=False, vad_filter=True)
        text = "".join(f"{p.start:.1f}\t{p.end:.1f}\t{p.text.strip()}\n" for p in parts)
        (OUT / f"{name}.tsv").write_text(text, encoding="utf-8", newline="\n")
        print(f"{name}: {text.count(chr(10))} lines heard", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    command, *rest = sys.argv[1:] or [""]
    if command == "list":
        for rid, name, frame, jp, en in captions():
            print(f"{rid}\t{name}\t{frame / FPS:.1f}\t{jp}\t{en}")
    elif command == "pace":
        sys.exit(pace())
    elif command == "frames":
        frames()
    elif command == "hear":
        hear(*rest)
    else:
        sys.exit(__doc__)
