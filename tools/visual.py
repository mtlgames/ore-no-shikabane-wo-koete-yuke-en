"""Send the tour's sheets that lack a verdict to codex, several reviewers side by side (the skill's qa_gate.py and vqa.py).

    python -X utf8 tools/visual.py wall|scene [--jobs 5]     sheets of work/qa/tour/ -> work/qa/verdicts/
    python -X utf8 tools/visual.py stress [--jobs 5]         sheets of work/qa/tour_stress/ -> work/qa/stress/verdicts/

vqa.py pairs the sheets of all its chunks one after the other before it asks anything, so every chunk gets its own
process. Prints the sheets with an issue; exit 1 when a sheet got no verdict.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = [sys.executable, "-X", "utf8", "tools/skill.py"]
SIZE = 16


def run(*args):
    return subprocess.run([*SKILL, *map(str, args)], cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kind", choices=["wall", "scene", "stress"])
    parser.add_argument("--jobs", type=int, default=5)
    parser.add_argument("--issues", action="store_true",
                        help="also the sheets whose verdict is an issue: after the brief learnt what the original does too")
    args = parser.parse_args()
    stress = args.kind == "stress"
    home = ROOT / "work/qa" / ("stress" if stress else "")
    sheets, manifest, verdicts = ROOT / f"work/qa/tour{'_stress' * stress}", home / "manifest.tsv", home / "verdicts"
    verdicts.mkdir(parents=True, exist_ok=True)
    build = "build/stress/oreshika_en.bin" if stress else "build/oreshika_en.bin"
    print(run("qa_gate.py", "init", manifest, sheets, "--glob", "*_sheet.png", "--build", build).stdout.strip())
    todo = home / f"todo_{args.kind}"
    todo.mkdir(exist_ok=True)
    for old in todo.iterdir():
        old.unlink()
    run("qa_gate.py", "todo", manifest, verdicts, "--size", 1000, "--out-dir", todo)
    wanted = "scene_" if stress else args.kind + "_"
    lines = [line for path in sorted(todo.glob("*.txt")) for line in path.read_text(encoding="utf8").splitlines()
             if line.startswith(wanted)]
    if args.issues:
        paths = {line.split("\t")[0]: line.split("\t")[1] for line in manifest.read_text(encoding="utf8").splitlines()}
        found = [line.split()[1] for line in run("qa_gate.py", "check", manifest, verdicts).stdout.splitlines()
                 if line.startswith("ISSUE")]
        lines += [f"{name}\t{paths[name]}" for name in found if name.startswith(wanted)]
    stamp = subprocess.run(["git", "hash-object", "--stdin"], input="\n".join(lines), capture_output=True, text=True).stdout[:8]
    chunks = []
    for at in range(0, len(lines), SIZE):
        chunks.append(todo / f"{args.kind}_{stamp}_{at // SIZE:02d}.txt")
        chunks[-1].write_text("\n".join(lines[at:at + SIZE]) + "\n", encoding="utf8")
    brief = "docs/visual-qa-stress.md" if stress else "docs/visual-qa-brief.md"
    pairs = ["--jp", "work/qa/tour_jp"] if args.kind == "scene" else []

    def review(chunk):
        done = run("vqa.py", "codex", chunk, "--verdicts", verdicts, "--brief", brief, "--glossary", "glossary.md", *pairs,
                   "--jobs", 1)
        chunk.with_suffix(".log").write_text(done.stdout + done.stderr, encoding="utf8")
        found = verdicts / f"{chunk.stem}.tsv"
        found = found.read_text(encoding="utf8").splitlines() if found.exists() else []
        return done.returncode, [line for line in found if "\tissue" in line]

    print(f"{len(lines)} sheets in {len(chunks)} chunks", flush=True)
    failed = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for chunk, (code, issues) in zip(chunks, pool.map(review, chunks)):
            failed += code != 0
            print(chunk.stem, "exit", code, *issues, sep="\n  " if issues else " ", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
