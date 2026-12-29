"""Send translation reviews to the review agent (docs/decisions.md D8), several at a time.

    python -X utf8 tools/review.py batches FILE.txt ..   pairs files (tools/batches.py pairs) -> FILE.md beside each
    python -X utf8 tools/review.py story [CHAPTER.txt ..]  chapter files (default: all) -> work/qa/story/reports/CHAPTER.md
        [--jobs 5] [--spec codex] [--again]
    python -X utf8 tools/review.py fixes REPORT.md .. --out FIX.tsv [--minor]   suggestions that differ from the script
    python -X utf8 tools/review.py verdicts              story reports -> work/qa/story/verdicts/, Minors -> docs/polish.md
    python -X utf8 tools/review.py check                 every serious batch finding is fixed or ruled on
    python -X utf8 tools/review.py story-check           every chapter has a report on its present text, and passes it

`fixes` leaves out the ids in docs/review-rulings.tsv; read its list, correct the wording there and apply it with
`batches.py fix FIX.tsv --since none`. `check` compares with the English the reviewer saw (*.txt.hashes).

docs/review-rulings.tsv (id, kind, reason) closes a finding without a change. Kind `wrong`: the reviewer is mistaken;
`declined`: the present line is better, for a reason that is not width; `owner`: approved in docs/decisions.md. Anything
else, such as `open`, keeps the finding open. A full wording that is too wide goes into the script all the same, with
its pixels in docs/wider-cells.tsv.

A story report counts for one text only: CHAPTER.sha1 beside it holds the hash of the chapter that was sent. After an
edit, `batches.py chapters` changes the chapter, and `story` sends it again with the last round's findings.

The prompt holds the brief, the glossary, the voice table, the plot and the text, since the agent reads no files.
A current report is kept unless --again; a run that fails is tried once more. Exit 1 if one is missing.
"""
import argparse
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
RULINGS = ROOT / "docs/review-rulings.tsv"
STORY = ROOT / "work/qa/story"
DOCS = {"batches": "reviewer-brief.md", "story": "story-reviewer-brief.md"}
KINDS = {"wrong", "declined", "owner"}


def chapter_files():
    return sorted((STORY / "chapters").glob("*.txt"))


def report_of(text):
    return STORY / "reports" / f"{text.stem}.md"


def sha(text):
    return hashlib.sha1(text.read_bytes()).hexdigest()


def current(text):
    """The chapter's report exists and was written about the chapter as it is now."""
    stamp = report_of(text).with_suffix(".sha1")
    return report_of(text).exists() and stamp.exists() and stamp.read_text(encoding="utf8").strip() == sha(text)


def last_round(text):
    """What the previous report on this chapter asked for, and what became of it."""
    if not report_of(text).exists():
        return ""
    entries, ruled, out = batches.index(), rulings(), []
    for severity, eid, note, _ in findings(report_of(text)):
        if severity != "Minor" and eid in entries:
            out.append(f"- {eid} - {note}\n  now: {entries[eid].get('en')}" + (f"\n  kept: {ruled[eid]}" if eid in ruled else ""))
    if not out:
        return ""
    return ("\n\n===== LAST ROUND =====\nAn earlier review of this chapter raised these. Check that the present lines "
            "settle them, and that the changes did no harm around them. Don't raise a kept line again.\n" + "\n".join(out))


def prompt(kind, text):
    parts = [(ROOT / "docs" / DOCS[kind]).read_text(encoding="utf8")]
    for name in ("glossary.md", "docs/style-reference.md", "docs/synopsis.md"):
        body = (ROOT / name).read_text(encoding="utf8")
        if name.endswith("synopsis.md"):
            body = body.split("# Chapters for the story pass")[0]
        parts.append(f"\n\n===== {name} =====\n{body}")
    parts.append(f"\n\n===== TO REVIEW: {text.stem} =====\n{text.read_text(encoding='utf8')}")
    if kind == "story":
        if text.stem.endswith("_staff"):
            parts.append("\n\n===== gfx/staff.tsv: the readings chosen, with their sources =====\n"
                         + (ROOT / "gfx/staff.tsv").read_text(encoding="utf8"))
        parts.append(last_round(text))
    parts.append("\n\nNow write the report in the format above. Do not run commands.\n")
    return "".join(parts)


def run(kind, text, spec, again):
    out = report_of(text) if kind == "story" else text.with_suffix(".md")
    out.parent.mkdir(parents=True, exist_ok=True)
    have = current(text) if kind == "story" else out.exists()
    if again or not (have and "### Assessment" in out.read_text(encoding="utf8")):
        sent, stamp = prompt(kind, text), sha(text)
        out.with_suffix(".sha1").unlink(missing_ok=True)
        for _ in range(2):
            done = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), spec, "--out", str(out)],
                                  input=sent, text=True, encoding="utf8", capture_output=True, timeout=1800)
            if done.returncode == 0 and "### Assessment" in out.read_text(encoding="utf8"):
                if kind == "story":
                    out.with_suffix(".sha1").write_text(stamp + "\n", encoding="utf8", newline="\n")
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
    """{id: reason} of the rulings that close a finding."""
    lines = RULINGS.read_text(encoding="utf8").splitlines()[1:] if RULINGS.exists() else []
    return {rid: reason for rid, kind, reason in (line.split("\t") for line in lines if line.strip()) if kind in KINDS}


def serious(text):
    """The Critical and Important findings of a chapter's report that no ruling closes. A finding whose line carries no
    known id counts too: it can't be ruled on."""
    ruled = rulings()
    section, out = None, []
    for line in report_of(text).read_text(encoding="utf8").split("### Assessment")[0].splitlines():
        if line.startswith("#"):
            section = line.strip("# ").split()[0] if line.strip("# ") else None
        elif section in ("Critical", "Important") and line.strip() and not re.match(r"(?i)[-*\s]*none\b", line):
            ids = re.findall(r"\b[A-Z][A-Z0-9_]*_[0-9A-F]{6}\b", line)
            if not ids or ids[0] not in ruled:
                out.append(f"{section} {line.strip(' -')}")
    return out


def verdicts():
    """The verdict files come from the reports alone, and only from reports on the present text."""
    bad = 0
    for text in chapter_files():
        out = STORY / "verdicts" / f"{text.stem}.tsv"
        if not current(text):
            out.unlink(missing_ok=True)
            print(f"{text.stem}: no report on the present text, no verdict")
            bad += 1
            continue
        left = serious(text)
        polish = [] if left else ["--polish", str(ROOT / "docs/polish.md")]  # an open chapter is reviewed once more
        done = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "verdict",
                               str(report_of(text)), str(out), *polish], text=True, encoding="utf8", capture_output=True)
        if done.returncode:
            sys.exit(done.stdout + done.stderr)
        _, verdict, note = out.read_text(encoding="utf8").strip().split("\t")
        closed = [i for severity, i, _, _ in findings(report_of(text)) if severity != "Minor" and i in rulings()]
        if verdict != "ok" and not closed:
            left = left or ["the assessment is not ok"]
        if not left:
            if closed:  # the gate knows no rulings
                note = f"ruled in docs/review-rulings.tsv: {' '.join(closed)}"
            out.write_text(f"{text.stem}\tok\tchapter {sha(text)[:12]}: {note}\n", encoding="utf8", newline="\n")
        bad += bool(left)
        print(f"{text.stem}: {'ok' if not left else f'{len(left)} open'}")
    return 1 if bad else 0


def story_check():
    bad, files = [], chapter_files()
    for text in files:
        if not current(text):
            bad.append(f"{text.stem}: no report on the present text")
            continue
        bad += [f"{text.stem}: {line[:200]}" for line in serious(text)]
        verdict = STORY / "verdicts" / f"{text.stem}.tsv"
        if not verdict.exists() or f"\tok\tchapter {sha(text)[:12]}:" not in verdict.read_text(encoding="utf8"):
            bad.append(f"{text.stem}: the verdict is not from this report (tools/review.py verdicts)")
    print("\n".join([f"{len(files)} chapters, {len(bad)} problems", *bad]))
    return 1 if bad or not files else 0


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
    args.add_argument("kind", choices=[*DOCS, "fixes", "verdicts", "check", "story-check"])
    args.add_argument("files", nargs="*", type=Path)
    args.add_argument("--out", type=Path)
    args.add_argument("--minor", action="store_true")
    args.add_argument("--jobs", type=int, default=5)
    args.add_argument("--spec", default="codex")
    args.add_argument("--again", action="store_true")
    a = args.parse_args()
    if a.kind in ("check", "verdicts", "story-check"):
        return {"check": check, "verdicts": verdicts, "story-check": story_check}[a.kind]()
    if a.kind == "story" and not a.files:
        a.files = chapter_files()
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
