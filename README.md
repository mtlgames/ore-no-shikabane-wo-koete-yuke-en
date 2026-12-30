# Ore no Shikabane wo Koete Yuke — English Translation

Unofficial English fan translation of **Ore no Shikabane wo Koete Yuke** (*Oreshika*, PlayStation, Sony Computer
Entertainment, 1999): the source text, graphics, patches, and tools that build the release patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow the README inside the zip. This
repository holds no game data; you need your own dump of the Japanese disc.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory
card save (`.mcd`) or savestate helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Translated (all 27,190 script rows; 31 chapters story-reviewed) |
| Menus, items, skills, system messages | Translated (proportional 12 px / 10 px Latin font, widened windows, run-time word wrap) |
| Title screen, logos, graphics with text | Redrawn in English (241 pictures: area cards, town signs, banners, spell lettering, courtesan prints; title logo, Sanskrit seed letters and Alfa System watermark kept as in the original) |
| Name entry | Full Latin entry (`123`, `ABC`, `abc`, `Auto`, `Delete`, `Clear`, `Done`) with coded syllable storage up to 25 letters |
| Voiced FMVs and credits roll | Story movies subtitled in English; full staff credit roll redrawn in English (322 strips); Japanese voice acting kept |

## Supported disc (base ROM)

- **Game:** Ore no Shikabane wo Koete Yuke (Japan) (`SCPS-10074`, [Redump](http://redump.org/disc/10885/))
- **Track:** 1 track, MODE2/2352 (`Ore no Shikabane wo Koete Yuke (Japan).bin` + `.cue`)
- **Size:** 639,696,960 bytes
- **CRC32:** `63DC06C6`
- **MD5:** `2a68c9af8c6b9d58e7a9a0cb00298b56`
- **SHA-1:** `03a0990ca91d0734c9ed2511590d4a9f612ef9d8`

## Testing and usage notes

- **Tested in:** PCSX-Redux (`qa-3` with SCPH-5500 Japanese BIOS).
- **Cold boot required:** Always cold-boot the patched disc. Do not load savestates taken on the unpatched Japanese disc
  or an earlier patch version (savestates keep old code and VRAM).
- **Memory card saves:** Standard `.mcd` saves work normally. For load-screen and Japanese-save compatibility, the
  PlayStation memory card manager's game title stays `俺の屍を越えてゆけ`, while your campaign/family title is saved in
  English (`docs/decisions.md` D20).

## Known issues and design notes

- The title logo stays in Japanese, and Sanskrit seed letters (battle banners, seals, game over) and the Alfa System
  watermark stay as in the original (`docs/decisions.md` D5, D13).
- Narrow 96 px member cards use `Vig` and `Loy`, and the shop compare strip uses `Atk`, `Def`, `Spd` (D22, D23); full
  stat names appear on the Status screen.
- The Status screen splits Gear names and Arts across two pages (`Triangle`) so long names are never abbreviated (D24).
- When a dungeon reward reel lands on a name wider than its 96 px slot, an overlay window above the reel displays all
  three rewards in full until the reel closes (D24).
- Custom typed names wider than a narrow name cell render in two compact rows of 3×7 letters so no valid name is cut
  off or refused (D25).
- The Adoption (`YOSHI`) gene page requires two populated memory cards; its code and text parity with the Clan gene
  page (`KOSIN`) is verified by automated tests.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Source definitions and redrawn English graphics. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, visual QA, release. |
| `tests/` | pytest suite (disc-dependent tests skip when the base image is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Build your own patched disc

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/ore-no-shikabane-wo-koete-yuke-en
cd ore-no-shikabane-wo-koete-yuke-en
# copy your dump to: rom/Ore no Shikabane wo Koete Yuke (Japan).bin (and its .cue)
#   (.bin: 639,696,960 bytes, SHA-1 03a0990ca91d0734c9ed2511590d4a9f612ef9d8; the build refuses any other dump)
python -X utf8 tools/build.py                          # -> build/oreshika_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Credits and fonts

- **Ark Pixel Font** (12 px & 10 px Latin, TakWolf) — SIL OFL 1.1 (`fonts/ark-pixel-OFL.txt`)
- **Archivo Narrow** (Bold, Omnibus-Type) — SIL OFL 1.1 (`fonts/ArchivoNarrow-OFL.txt`)
- **Kaushan Script** (Impallari Type) — SIL OFL 1.1 (`fonts/KaushanScript-OFL.txt`)
- Custom 3×7 compact name font (`tools/tinyfont.py`)

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Sony Computer Entertainment's and is
included only so the translation can be checked against it. Ore no Shikabane wo Koete Yuke is (c) 1999 Sony Computer
Entertainment Inc.; this project is an unofficial fan translation and is not affiliated with them. Do not share
pre-patched ROMs or disc images.

The translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, Gemini by Google).
Corrections are very welcome.
