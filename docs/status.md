# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit and check, not started. Phases 0 through 6 passed on 2026-12-29.
- **Build:** none in English yet. `tools/build.py` still makes the Japanese disc; the translation is only in `script/` and
  `gfx/out/`, and nothing of it has been seen in the emulator. `build/marker/oreshika_en.cue` is the marker disc
  (BIN SHA-1 `8312810ab493599a5499e9453872422ca4ea34be`).
- **Done in phase 6:** 9,487 distinct entries translated (`tools/batches.py lint`: 0 problems). Codex reviewed all 27
  batches and all 31 story chapters; findings were applied or ruled in `docs/review-rulings.tsv`. 404 pictures and
  24 print plates redrawn, except the kept ones (`gfx/keep.tsv`); `docs/re/graphics.md` lists the pictures for each survey row.
  `tools/phase6_check.py` proves all of it.
- **Recon and tools:** index `docs/re/README.md`. Warps and string viewer: `docs/re/debug.md` (56 scenes). Extraction:
  29 banks, 27,188 rows (`docs/re/extraction.md`). Marker disc: 56 measured windows (`docs/boxes.tsv`, `docs/re/marker.md`).
- **Next:** phase 7. Work through "To do in phase 7" in `docs/re/english.md`: install the proportional font, make room
  for the longer text, family and member name buffers, a Latin name entry, stat panels, credits, pictures. Then set the
  phase's check in `docs/status.json`.
- **Don't run `clean.py` yet:** the review reports, verdicts and chapter files that phase 6's check and the release gate
  read are in `work/review/` and `work/qa/story/`, which git ignores. After any text change run `tools/batches.py chapters`,
  `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, and give each changed chapter a new
  verdict in `work/qa/story/verdicts/`.
- **Open for later phases:** the title logo's source is not located. Most module bases are inferred
  (DUEL uses 0x800B5908 in the extractor, MAIN's base is confirmed by the string
  viewer's pointers); sprite palettes in the sweep are often wrong. The warp patches use fixed addresses
  and words in `TITLE.BIN` and `MAIN.BIN`, so a build that moves them needs `warp.lua` updated. Phase 8 still needs a
  save editor for stress saves, and the warps run on a first-month family (later-game scenes and lists are empty).
- **Open bugs:** none.
- **Not checked:** Keyboard input in the PCSX-Redux window (`tools/pcsx/pcsx-redux.exe`). Its window ignores posted keys
  while unfocused, and an unattended run must not take the desktop's focus. Headless input works.
- **Waiting on the user:** nothing blocking.
