# Ore no Shikabane wo Koete Yuke English translation

Unofficial English fan translation of **Ore no Shikabane wo Koete Yuke** (PlayStation, Sony Computer Entertainment,
1999): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Translated; fitting and testing in progress |
| Menus, items, skills, system messages | Translated; fitting and testing in progress |
| Title screen, logos, graphics with text | Mostly redrawn; testing in progress |
| Name entry | Latin letters, done |
| Songs, voiced lines, credits roll | Not started |

There is no patch to download yet; `docs/status.md` has the current progress.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/ore-no-shikabane-wo-koete-yuke-en
cd ore-no-shikabane-wo-koete-yuke-en
# copy your dump to: rom/Ore no Shikabane wo Koete Yuke (Japan).bin (and its .cue)
#   (.bin: 639,696,960 bytes, SHA-1 03a0990ca91d0734c9ed2511590d4a9f612ef9d8; the build refuses any other dump)
python -X utf8 tools/build.py                          # -> build/oreshika_en.bin + .cue (not written yet)
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Sony Computer Entertainment's and is
included only so the translation can be checked against it. Ore no Shikabane wo Koete Yuke is (c) 1999 Sony Computer
Entertainment Inc.; this project is not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
