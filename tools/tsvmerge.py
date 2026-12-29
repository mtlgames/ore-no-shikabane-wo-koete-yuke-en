"""Merge fix files for `batches.py fix`: rows of a later file replace those of an earlier one, ruled ids are dropped.

    python -X utf8 tools/tsvmerge.py OUT.tsv A.tsv B.tsv ..
"""
import sys
from pathlib import Path

import review

out, *sources = map(Path, sys.argv[1:])
rows, ruled = {}, review.rulings()
for source in sources:
    for line in source.read_text(encoding="utf8").splitlines():
        if line.strip():
            eid, _, en = line.partition("\t")
            rows[eid] = en
kept = {k: v for k, v in rows.items() if k not in ruled}
out.write_text("".join(f"{k}\t{v}\n" for k, v in kept.items()), encoding="utf8", newline="\n")
print(f"{len(kept)} rows, {len(rows) - len(kept)} ruled out")
