# Ore no Shikabane wo Koete Yuke (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`); `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work; never paste a `plugins/cache/<hash>` path. One-time after cloning: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
`python -X utf8 tools/skill.py NAME.py ...` runs any skill script from any shell.
- Setup:    `python -X utf8 tools/doctor_check.py` (phase-0 check: doctor, guard, smoke of the original disc)
- Build:    `python -X utf8 tools/build.py` -> `build/oreshika_en.bin` + `.cue` (calls `tools/check_rom.py` first). Add `--identity` for an unedited rebuild and byte comparison in `build/identity/`.
- Check:    `python -X utf8 tools/check.py`  (tests + lint + a fresh temporary build verified on disc, ~5 min; the pre-commit hook runs this)
- Script:   `python -X utf8 tools/extract.py check` (original disc, roundtrip + coverage, see `docs/re/extraction.md`)
- Marker:   `python -X utf8 tools/marker.py check` (separate disc, tour, probes and width gate). See `docs/re/marker.md` and `docs/boxes.tsv`.
- Text:     `python -X utf8 tools/batches.py fix FILE.tsv --since none` (id, English; checks, then writes `script/`), `tools/review.py` (Codex reviews), `tools/gfx.py draw|compare|check GROUP`. See `docs/re/english.md`.
- Phase 6:  `python -X utf8 tools/phase6_check.py` (text, reviews, story pass, pictures; needs the reports in `work/`)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/oreshika_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (ends on the title menu; original disc: `"rom/Ore no Shikabane wo Koete Yuke (Japan).cue"`)
- Warp:     `python -X utf8 tools/skill.py emu.py build/oreshika_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='NAME'" --frames 6600 --sheet` (scenes and frames: `tools/debug/scenes.tsv`; never ask the user to play to a scene; `docs/re/debug.md`)
- Scenes:   `python -X utf8 tools/debug/check_debug.py [build/oreshika_en.cue]` (every scene from a cold boot plus a save load; ~5 min)
- Look:     `python -X utf8 tools/debug/explore.py JOBS.tsv OUT` (scene + keys, a shot a press), `tools/debug/maps.py`, `tools/debug/spells.py`; what a scene name can carry: `docs/re/debug.md` §Scene tour
- Tour:     `python -X utf8 tools/tour.py --jobs 4` (`--jp`, `--stress`), `tools/textwall.py run|sheets|cover`, then `tools/visual.py wall|scene|stress` (codex verdicts), `tools/gfxseen.py` and `tools/gfxcut.py` (redrawn words cut by their sprite)
- Phase 8:  `python -X utf8 tools/phase8_check.py` (smoke, windows, text wall, verdicts, pictures; needs the reports in `work/qa/`)
- Release:  `python -X utf8 tools/release.py --version X.Y` (written in phase 9; patch + verify; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/Ore no Shikabane wo Koete Yuke (Japan).bin` + `.cue` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). One MODE2/2352 track.
- Emulator: this repo's own PCSX-Redux in `tools/pcsx/` (release `qa-3`, https://github.com/mtlgames/pcsx-redux/releases/download/qa-3/pcsx-redux-qa-f22bab49-win64.zip; gitignored; default settings), BIOS `tools/bios/scph5500.bin`. Also `tools/mkpsxiso/` (v2.30), `tools/xdelta3/` (v3.1.0), `tools/armips/` (v0.11.0). Refetch with `tools/skill.py fetch_emu.py pcsx|psx-bios|mkpsxiso|xdelta3|armips`; versions in `tools/*/SOURCE.txt`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Disc trees (gitignored): `work/disc/` (dumpsxiso), `work/dat/` (`tools/oredat.py unpack work/dat`); commands in `docs/re/disc.md`.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- The game confirms with circle (`--mash-key circle`).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
