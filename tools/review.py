"""Send translation reviews to the review agent (docs/decisions.md D8), several at a time.

    python -X utf8 tools/review.py batches FILE.txt ..   pairs files (tools/batches.py pairs) -> FILE.md beside each
    python -X utf8 tools/review.py story CHAPTER.txt ..  chapter files -> work/qa/story/reports/CHAPTER.md
        [--jobs 5] [--spec codex] [--again]
    python -X utf8 tools/review.py fixes REPORT.md .. --out FIX.tsv [--minor]   suggestions that differ from the script
    python -X utf8 tools/review.py check                 every serious batch finding is fixed or ruled on

`fixes` leaves out the ids in docs/review-rulings.tsv (id, reason); read its list, correct the wording there and apply
it with `batches.py fix FIX.tsv --since none`. `check` compares with the English the reviewer saw (*.txt.hashes).

The prompt holds the brief, the glossary, the voice table, the plot and the text, since the agent reads no files.
A report that already exists is kept unless --again; a run that fails is tried once more. Exit 1 if one is missing.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
RULINGS = ROOT / "docs/review-rulings.tsv"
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
            done = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), spec, "--out", str(out)],
                                  input=prompt(kind, text), text=True, encoding="utf8", capture_output=True, timeout=1800)
            if done.returncode == 0 and "### Assessment" in out.read_text(encoding="utf8"):
                break
        else:
            print(f"{text.stem}: FAILED {done.stderr.strip()[-300:]}", flush=True)
            return False
    body = out.read_text(encoding="utf8")
    print(f"{text.stem}: {body.split('### Assessment', 1)[1].strip().splitlines()[0][:160]}", flush=True)
    return True


def findings(report):
    """[(severity, id, note, suggested English or None)] of one report."""
    out, severity = [], None
    for line in report.read_text(encoding="utf8").split("### Assessment")[0].splitlines():
        if line.startswith("#### "):
            severity = line[5:].split()[0]
        elif m := re.match(r"- \**`?([A-Z][A-Z0-9_]*_[0-9A-F]{6})`?\**\s*-\s*(.*)", line):
            note, _, new = m[2].partition("suggested EN:")
            new = new.strip()
            if len(new) > 1 and new[0] == new[-1] == "`":
                new = new[1:-1]
            out.append((severity, m[1], note.strip(" -"), new or None))
    return out


def rulings():
    lines = RULINGS.read_text(encoding="utf8").splitlines()[1:] if RULINGS.exists() else []
    return dict(line.split("\t", 1) for line in lines if line.strip())


def fixes(reports, out, minor):
    entries, ruled, rows = batches.index(), rulings(), {}
    for report in reports:
        for severity, eid, note, new in findings(report):
            if eid not in entries:
                print(f"?? {report.stem} {eid} is not an entry id: {note}")
                continue
            old = entries[eid].get("en") or ""
            if eid in ruled or new == old or severity == "Minor" and not minor:
                continue
            if new and old[:1] == " " and new[:1] != " ":
                new = " " + new  # the report's own spacing hides a leading blank
            rows[eid] = new or old
            print(f"{severity[:1]} {eid} {note}\n    JP {entries[eid]['jp']}\n    - {old}\n    + {new}")
    out.write_text("".join(f"{k}\t{v}\n" for k, v in rows.items()), encoding="utf8", newline="\n")
    print(f"{len(rows)} suggestions to {out}")
    return 0


def check():
    entries, ruled, bad = batches.index(), rulings(), []
    texts = sorted((ROOT / "work/review").glob("r[0-9][0-9].txt"))
    covered = set()
    for text in texts:
        seen = dict(line.split("\t")[:2] for line in Path(f"{text}.hashes").read_text(encoding="utf8").splitlines())
        covered |= set(seen)
        report = text.with_suffix(".md")
        if not report.exists() or "### Assessment" not in report.read_text(encoding="utf8"):
            bad.append(f"{text.stem}: no report")
            continue
        for severity, eid, note, _ in findings(report):
            if severity != "Minor" and eid in seen and eid not in ruled \
                    and batches.digest(entries[eid].get("en") or "") == seen[eid]:
                bad.append(f"{text.stem}: {severity} {eid} still open: {note}")
    missing = [k for k, e in entries.items() if batches.needs_english(e) and k not in covered]
    if missing:
        bad.append(f"{len(missing)} entries were never sent to a reviewer: {missing[:8]}")
    print("\n".join([*bad, f"{len(texts)} batch reviews, {len(ruled)} rulings, {len(bad)} problems"]))
    return 1 if bad or not texts else 0


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("kind", choices=[*DOCS, "fixes", "check"])
    args.add_argument("files", nargs="*", type=Path)
    args.add_argument("--out", type=Path)
    args.add_argument("--minor", action="store_true")
    args.add_argument("--jobs", type=int, default=5)
    args.add_argument("--spec", default="codex")
    args.add_argument("--again", action="store_true")
    a = args.parse_args()
    if a.kind == "check":
        return check()
    if not a.files or a.kind == "fixes" and not a.out:
        args.error("name the files (and --out for fixes)")
    if a.kind == "fixes":
        return fixes(a.files, a.out, a.minor)
    with ThreadPoolExecutor(a.jobs) as pool:
        good = list(pool.map(lambda f: run(a.kind, f, a.spec, a.again), a.files))
    print(f"{sum(good)} of {len(good)} reports")
    return 0 if all(good) else 1


if __name__ == "__main__":
    sys.exit(main())
