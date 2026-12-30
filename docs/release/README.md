# Ore no Shikabane wo Koete Yuke — English Translation v{VERSION}

Unofficial English fan translation of **Ore no Shikabane wo Koete Yuke** (*Oreshika*, PlayStation, Sony Computer
Entertainment, 1999).

This archive contains only an xdelta3 patch and this README — no copyrighted game data or pre-patched disc images are
included.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Translated |
| Menus, items, skills, system messages | Translated (proportional font, widened windows, word wrap) |
| Title screen, logos, graphics with text | Redrawn in English (title logo, Sanskrit seed letters and Alfa System watermark kept as in the original) |
| Name entry | Full Latin entry (`123`, `ABC`, `abc`, `Auto`, `Delete`, `Clear`, `Done`) |
| Voiced FMVs and credits roll | Story movies subtitled in English; full staff credit roll redrawn in English; Japanese voices kept |

## Supported disc and hashes

- **Original disc (Redump `SCPS-10074`, MODE2/2352 `.bin`):**
  {BASE}
  MD5 `2a68c9af8c6b9d58e7a9a0cb00298b56`
- **Patched disc (`oreshika_en.bin`):**
  {PATCHED}

## How to patch

1. Obtain a clean Redump dump of `Ore no Shikabane wo Koete Yuke (Japan).bin` matching the original hash above.
2. Apply `Oreshika_EN_v{VERSION}.xdelta` to the `.bin` file using [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher)
   or the `xdelta3` command-line tool:
   ```sh
   xdelta3 -d -s "Ore no Shikabane wo Koete Yuke (Japan).bin" Oreshika_EN_v{VERSION}.xdelta oreshika_en.bin
   ```
3. Create an `oreshika_en.cue` file in the same folder with:
   ```
   FILE "oreshika_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
4. Boot `oreshika_en.cue` in your PlayStation emulator or console.

## Emulator and cold-boot notes

- **Tested in:** PCSX-Redux (`qa-3` with SCPH-5500 BIOS).
- **Cold boot required:** Always start from a cold boot. Never load savestates created on the unpatched Japanese disc
  or an older patch version, as savestates hold old code and VRAM.
- **Memory card saves:** Standard `.mcd` saves work normally. For load-screen compatibility, the memory card manager's
  game name stays `俺の屍を越えてゆけ`, while the campaign/family title is English.

## Known issues and design notes

- The Japanese title logo, Sanskrit seed letters on battle banners/seals/game over, and the Alfa System watermark stay
  as in the original.
- Narrow 96 px member cards use `Vig`/`Loy`, and the shop compare strip uses `Atk`/`Def`/`Spd`; full stat names appear
  on the Status screen.
- The Status screen splits Gear names and Arts across two pages (`Triangle`) so long names are never abbreviated.
- When a dungeon reward reel lands on a long name, an overlay window above the reel displays all three rewards in full
  until the reel closes.
- Very long custom typed names (>88 px, up to 25 letters) render in two compact rows of 3×7 letters inside narrow cells.
- The Adoption (`YOSHI`) gene page was verified by code/text parity with the Clan gene page (`KOSIN`) rather than a
  two-card transfer.

## Credits and licence

- Fonts: Ark Pixel Font (SIL OFL 1.1), Archivo Narrow (SIL OFL 1.1), Kaushan Script (SIL OFL 1.1), plus custom 3×7
  compact name glyphs.
- Translation and tools: MIT Licence. Source and bug reports:
  https://github.com/mtlgames/ore-no-shikabane-wo-koete-yuke-en
- Made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, Gemini by Google).
- Ore no Shikabane wo Koete Yuke is (c) 1999 Sony Computer Entertainment Inc. Unofficial fan translation; do not share
  pre-patched ROMs or disc images.
