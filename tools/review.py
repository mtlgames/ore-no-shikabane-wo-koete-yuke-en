"""Send translation reviews to the review agent (docs/decisions.md D8), several at a time.

    python -X utf8 tools/review.py batches FILE.txt ..   pairs files (tools/batches.py pairs) -> FILE.md beside each
    python -X utf8 tools/review.py story CHAPTER.txt ..  chapter files -> work/qa/story/reports/CHAPTER.md
        [--jobs 5] [--spec codex] [--again]

The prompt holds the brief, the glossary, the voice table, the plot and the text, since the agent reads no files.
A report that already exists is kept unless --again; a run that fails is tried once more. Exit 1 if one is missing.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
DOCS = {"batches": "reviewer-brief.md", "story": "story-reviewer-brief.md"}


def prompt(kind, text):
    parts = [(ROOT / "docs" / DOCS[kind]).read_text(encoding="utf8")]
    for name in ("glossary.md", "docs/style-reference.md", "docs/synopsis.md"):
        body = (ROOT / name).read_text(encoding="utf8")
        if name.endswith("synopsis.md"):
            body = body.split("# Chapters for the story pass")[0]
        parts.append(f"\n\n===== {name} =====\n{body}")
    parts.append(f"\n\n===== TO REVIEW: {text.stem} =====\n{text.read_text(encoding='utf8')}")
    parts.append("\n\nNow write the report in the format above. Do not run commands.\n")
    return "".join(parts)


def run(kind, text, spec, again):
    out = ROOT / "work/qa/story/reports" / f"{text.stem}.md" if kind == "story" else text.with_suffix(".md")
    out.parent.mkdir(parents=True, exist_ok=True)
    if again or not (out.exists() and "### Assessment" in out.read_text(encoding="utf8")):
        for _ in range(2):
            done = subprocess.run([sys.executable, "-X", "utf8", str(SKILL / "scripts/review_agent.py"), spec, "--out", str(out)],
                                  input=prompt(kind, text), text=True, encoding="utf8", capture_output=True, timeout=1800)
            if done.returncode == 0 and "### Assessment" in out.read_text(encoding="utf8"):
                break
        else:
            print(f"{text.stem}: FAILED {done.stderr.strip()[-300:]}", flush=True)
            return False
    body = out.read_text(encoding="utf8")
    print(f"{text.stem}: {body.split('### Assessment', 1)[1].strip().splitlines()[0][:160]}", flush=True)
    return True


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("kind", choices=DOCS)
    args.add_argument("files", nargs="+", type=Path)
    args.add_argument("--jobs", type=int, default=5)
    args.add_argument("--spec", default="codex")
    args.add_argument("--again", action="store_true")
    a = args.parse_args()
    with ThreadPoolExecutor(a.jobs) as pool:
        good = list(pool.map(lambda f: run(a.kind, f, a.spec, a.again), a.files))
    print(f"{sum(good)} of {len(good)} reports")
    return 0 if all(good) else 1


if __name__ == "__main__":
    sys.exit(main())
