"""Warp to scenes, press further buttons and shoot after every wait, to look at screens no warp's last shot shows.

    python -X utf8 tools/debug/explore.py JOBS.tsv [OUTDIR]        env DISC: another disc (the original, to compare)
                                                              env LONG=1: warps with the widest family names the game
                                                              gives, LONG=custom: the widest a player can type
                                                              env WHO=1: log who makes each window and print
                                                              (whomakes.lua; read by tools/windowseen.py)

A job line: name<TAB>scene<TAB>keys. Keys are space-separated button names, one press each (cross circle triangle
square up down left right l1 r1 start select), "-" just waits, circle*8 is eight presses. Every press is followed by a wait and a shot.
Scene "save" loads a memory card (env SAV, default work/saves/en_newgame.mcd) from the title and starts at the home
menu (tools/routes/save_home.txt): real stock and a real family, which the warps' first month lacks. `dungeon3@AEF8`
plays that dungeon event (tools/debug/events.tsv; `@D75C:0x20` with its argument) once a key dismisses the floor's name.
`dungeon3#17:27` goes on to that map and entrance, `dungeon3#kujuro` to its painted area card (tools/debug/maps.py).
Writes OUTDIR/<name>/ and OUTDIR/<name>.png (a sheet of the shots, the scene's own last screen first).
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

from longnames import poke
from maps import CARDS

ROOT = Path(__file__).resolve().parents[2]
WAIT = 120


def scene_frames():
    lines = (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf8").splitlines()
    return {f[0]: int(f[2]) for f in (line.split("\t") for line in lines) if len(f) > 2 and not f[0].startswith("#")}


def save_route():
    lines = (ROOT / "tools/routes/save_home.txt").read_text(encoding="utf8").splitlines()
    return [line for line in lines if line and not line.startswith("#")]


def repeat(keys):
    """`circle*8` written out."""
    return re.sub(r"(\S+)\*(\d+)", lambda m: " ".join([m[1]] * int(m[2])), keys)


def run(job, out, frames):
    name, scene, keys = job
    keys = repeat(keys)
    scene, _, flags = scene.partition("+")  # world_map+1676,1677: these story flags set (flags.lua)
    scene, _, event = scene.partition("@")
    scene, _, place = scene.partition("#")  # dungeon3#17:27, a map (and its entrance); dungeon3#kujuro, its painted card
    lead = save_route() if scene == "save" else []
    start = sum(int(step.split()[0]) for step in lead) if lead else frames[scene]
    at, shots, press = start, [start - 1], []
    for key in keys.split():
        if key != "-":
            press.append(f"6 {key}")
            at += 6
        press.append(f"{WAIT} -")
        at += WAIT
        shots.append(at)
    folder = out / name
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("f*.png"):
        old.unlink()
    how = ["--sav", os.environ.get("SAV", "work/saves/en_newgame.mcd"), "--route-str", ";".join(lead + press)] if lead \
        else ["--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", "--var", f"PRESS_AT={start}", "--var",
              f"PRESS='{';'.join(press)}'"]
    if event:
        at_, _, arg = event.partition(":")
        how += ["--var", f"EVENT=0x{at_}", *(["--var", f"EVENT_ARG={arg}"] if arg else [])]
    if place in CARDS:
        how += ["--var", f"MAP={CARDS[place][1]}", "--var", f"CARD='{CARDS[place][2]}'", "--var", "CARD_AFTER=1150"]
    elif place:
        number, _, entry = place.partition(":")
        how += ["--var", f"MAP={number}", "--var", f"ENTRY={entry or 20}"]
    if flags:
        how += ["--script", "tools/debug/flags.lua", "--var", f"FLAGS='{flags}'"]
    if os.environ.get("LONG") and not lead:  # the widest names the game can give, LONG=custom: that a player can type
        how += ["--var", f"POKE='{poke(os.environ['LONG'] == 'custom')}'"]
    if os.environ.get("WHO"):
        how += ["--debugger", "--script", "tools/debug/whomakes.lua"]
    with (folder / "run.txt").open("w", encoding="utf8") as log:
        code = subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "emu.py",
                               os.environ.get("DISC", "build/oreshika_en.cue"), "--out", str(folder), *how, "--frames",
                               str(at + 10), "--shots", ",".join(map(str, shots))],
                              cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    images = [folder / f"f{n:06d}.png" for n in shots]
    images = [p for p in images if p.exists()]
    sheet = Image.new("RGB", (3 * 320, (len(images) + 2) // 3 * 254 or 254), "#400040")
    draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(images):
        shot = Image.open(path).convert("RGB")
        if shot.size != (320, 240):
            shot = shot.resize((320, 240), Image.NEAREST)
        x, y = i % 3 * 320, i // 3 * 254
        sheet.paste(shot, (x, y + 14))
        draw.text((x + 2, y + 2), f"{i} {keys.split()[i - 1] if i else ''}", fill="#ffff00")
    sheet.save(out / f"{name}.png")
    return code, images


def main(jobs_file, out="work/qa/explore"):
    out = (ROOT / out).resolve()
    jobs = [line.split("\t") for line in Path(jobs_file).read_text(encoding="utf8").splitlines() if line.strip()]
    frames = scene_frames()
    with ThreadPoolExecutor(4) as pool:
        for job, (code, images) in zip(jobs, pool.map(lambda job: run(job, out, frames), jobs)):
            print(job[0], "exit", code, len(images), "shots")


if __name__ == "__main__":
    main(*sys.argv[1:])
