# Graphics: formats and the Japanese-art survey

## Formats

| Format | Layout | State |
|---|---|---|
| Archive member container (`*.DAT` inside `ORE*.DAT`) | `u8 count, u8 0, u8 0, u8 ?`, `count x u32 offset`, members | verified (offsets parse; images and palettes land on members) |
| Image | `u16 width (16-bit VRAM words), u16 height, u32 flag (0 or 1: keep the original's, see pilot.md), lzx stream(s)` of up to `0xFF00` output bytes each, total `width*2*height` | verified: 1,752 distinct images render |
| Palette | `u16 count, u16 0, count x BGR555`, follows its image | verified by rendering; see the palette caveat |
| `lzx` | flag bits LSB first; literal / short match / long match; `tools/lzx.py` | verified, both ways (`lzx.compress`) |
| TIM | `FACE.STD` portraits only: 248 records of 0x4800 bytes, nine sectors each with a 32-byte header; records 188-211 are the prints with lettering | verified (`tools/timscan.py`, `tools/gfx_faces.py`) |

Rebuild the sheets: `python -X utf8 tools/imgscan.py work/sweep/img` (every image in every module and archive) and
`python -X utf8 tools/timscan.py work/sweep`. Cell numbers change when the scanner changes: cite file and offset.

**Palette caveat:** many sprite cells render grey or black because the palette that follows is not the one the game
uses, and 4bpp images render as 8bpp. No lettering was found in them, but the sheets can't rule it out; the phase-5
marker tour and the phase-8 shots must.

## Japanese (or baked-in words) drawn as graphics

In scope by ruling D5 unless the row says otherwise. Paths are under `work/dat/` (`tools/oredat.py unpack work/dat`).
"copies" = the same image stored again in other modules: replace every copy.
The last column says how the row was done: pictures of `gfx/manifest.tsv` (`gfx/out/GROUP/NAME.png`), text, or kept
and why. `tools/phase6_check.py` fails when a row has none or a picture belongs to no row.

| Group | What | Where (first copy: file, offset) | Copies | English |
|---|---|---|---|---|
| Status glyphs | 心技体 火水風土 力攻撃防御敏速健康忠戦勝現在修得前後全単発散弾会回復呪福, drawn with the game's own small glyphs | Resident glyphs at `0x80049B4C` (32 bytes each, rows little-endian), listed at `0x80048804`, selected by ①–⑦ and the box-drawing symbols | shared | text: small kanji, not icons; translated as words in `script/` (`engtext.KANJI`) |
| Command atlas | 当主 実戦 師事 自習 訓練 予定 奥義 武 飾 鎧 兜 武具 道具 状態一覧 切り替え 装備奥義 状態 隊長 討伐 一族系図 武具装備 道具装備 | `ORE1/CMDMOD.BIN` 0x1c164 | 6 | `command/atlas` |
| Command buttons | 訓練 指導 隊長 出撃 自習 | `ORE1/CMDMOD.BIN` 0x1f0d4 | 6 | `command/buttons` |
| Card | 心技体 | `ORE1/CMDMOD.BIN` 0xed5c | 7 | `command/card` |
| Growth badge | 成長 | `ORE1/DMAP1.BIN` 0x5f610 | 13 | `command/growth` |
| Tournament banners | 優勝決定戦 三位決定戦 はじめ それまで 待った | `ORE1/DMAP1.BIN` 0x61a28 | 15 | `banners/calls` |
| Area title cards | 朱点閣 天女の小宮 九重楼 お稲荷御殿 永久氷室 白骨城 赤年の間 金色館 賽の河原 氷雪針地獄 血の池地獄 修羅の塔, each with furigana and a romaji subtitle | `ORE1/DMAP1D.DAT` 0x24204 and one per dungeon in `DMAP2E`, `DMAP3E`, `DMAP4B`, `DMAP5B`, `DMAP6.BIN`, `DMAP7.BIN`, `DMAP8E`, `DMAP9*` | 2 | `areas/*` |
| Battle banners | small red vertical banners: Sanskrit seed letters | `ORE1/BTBG_D32.DAT` 0x4cff0 | 1 | kept: Sanskrit seed letters, not Japanese (`banners/field`) |
| Record titles | 鬼録 撃破鬼録 宝物目録 | `ORE2/FIELD.BIN` 0xd558..0x21074 | 1 | `records/*` |
| World map | vertical place names, 京 emblem (4 maps) | `ORE2/FIELD.BIN` 0x2ea80..0x6ca78 | 1 | `maps/map1` `maps/map2` `maps/map3` `maps/map4` |
| Map patches | 紅蓮の祠 忘我流水道 親王鎮魂墓 (12) | `ORE2/FIELD.BIN` 0x81948..0x9b19c | 1 | `maps/crimson*` `maps/oblivion*` `maps/prince*` |
| Dungeon cards | 9 vertical cards with furigana and romaji | `ORE2/FIELD.BIN` 0xa4298..0xb1448 | 1 | `dungeons/*` |
| Photo frames | めり～くりすます; にっぽん sign; grave tablets | `ORE2/FRAME.DAT` 0x6528, 0x366e0 | 2 | `frames/*` |
| Season cards | 春 -SPRING-, 夏 -SUMMER- (no autumn or winter card exists) | `ORE2/GOZEN.BIN` 0x80ab8..0x841fc | 2 | `banners/spring` `banners/summer` |
| Tournament title | 朱点童子討伐隊選考御前試合 | `ORE2/GOZEN.BIN` 0x84960 | 2 | `banners/tournament` |
| Status card | 行方不明 | `ORE2/KOSIN.BIN` 0x475d0 | 2 | `command/missing` |
| UI badges | 特 新 装 with button glyphs | `ORE2/MAIN.BIN` 0x5f258 | 1 | `command/badges` |
| Help mascot art | オレシカ, いろは, すてれお, 現在書き込み中 | `ORE2/MAIN.BIN` 0x823e0..0x938ec | 1 | `screens/card` `screens/lesson` `screens/banner` `screens/stereo` `screens/saving` |
| Shop curtains and banners | weapons, armor (甲冑 兜 帷子 篭手), accessory, clinic (医は仁術), 相場, 復興基金, 新製品 | `ORE2/MAIN.BIN` 0xb4448..0xd0724, `ORE2/MAIN2.BIN` 0x467c0 | 2 | `shops/*`; kept: illegible brush marks on four name plates (`shops/beauties`) |
| Town-map signs | 武 防 雑 (3 palettes per town) | `ORE2/TOWN0.DAT` 0x1c5f8.., `TOWN1.DAT` 0x1e388.., `TOWN2.DAT` 0x1d5a4.. | 1 | `town/*` |
| Company credit | (有)マーズ | `ORE3/END.BIN` 0x8ebc0 | 1 | `credits/*` |
| End-credit title | 俺の屍を越えてゆけ スタッフロール | `ORE3/END.BIN` 0x49f8c | 1 | `credits/c083` |
| End credits | about 316 strips of headings and names (English per D3) | `ORE3/END.BIN` 0x4c7e8..0x9235c | 6 | `credits/*` |
| Title-menu scroll labels | small kanji atlas (開始 序章 歴史 養子 分社 ...) | `ORE3/INFO.BIN` 0x38eb4 (8bpp); the title menu loads its own 4bpp atlas with two more columns (主題歌 やったネ), `ORE3/TITLE.BIN` 0x1e598 | 1 | `title/scroll` `title/scroll2` |
| Boot cards | SCE, Contrail, MARS (ゲームデザイン・シナリオ 桝田省治), Alfa System | `ORE3/LOGO.DAT` 0x24..0x490c | 2 | `title/mars`; kept: the company logo is in English already (`title/alfa`) |
| Opening narration | 5 text cards and the date/place card | `ORE3/OPEN.BIN` 0xa2900..0xa45e0 | 2 | `title/story*` `title/date` |
| Now loading | 現在読み込み中 | `ORE3/TITLE.BIN` 0x5fae0 | 1 | `screens/loading` |
| Game over | 遊戯終了 | `ORE3/TITLE.BIN` 0x603dc | 1 | `screens/gameover` |
| Portrait cards | 24 ukiyo-e style cards with lettering | `ORECD/FACE.STD` (`timscan.py`) | 1 | `faces/*` |
| Status headings, new badge | 状態 能力 素質; 新 | `ORE1/CMDMOD.BIN` 0x1ee88, 0x1f6ec (4bpp) | 5-6 | `labels/headings` `labels/new` |
| Dungeon doors | 咒 封 | `ORE1/DMAP3E.DAT` 0x143e4 (4bpp) | 2 | `labels/doors` |
| Record headings | 読み 体力 攻撃 防御 技力 敏速 戦勝 撃破数 得意技 | `ORE2/FIELD.BIN` 0x209c4 (4bpp) | 1 | `labels/records` |
| Tournament title, winner | 朱点童子討伐選考; 優 勝 and their glows | `ORE2/GOZEN.BIN` 0xac0b0..0xb0148 (4bpp) | 2 | `labels/contest` `labels/win1` `labels/win2` `labels/glow1` `labels/glow2` |
| Family tree banner | 一族系図 | `ORE2/KOSIN.BIN` 0x4730c (4bpp) | 1 | `labels/familytree` |
| Art and teacher labels | 奥義; 指導者 訓練者 | `ORE2/MAIN.BIN` 0x9df6c, 0x9e254 (4bpp) | 1 | `labels/arts` `labels/teachers` |
| Sale banner | 大売り出し 全品割引き 一二三四 | `ORE2/MAIN.BIN` 0xd54f0 (4bpp) | 2 | `labels/sale` |
| Spell effect lettering | 地獄極楽炎 | `ORE1/EFF02.DAT` 0x7ac4 (4bpp) | 1 | `labels/flame` |
| Element effect kanji | 風 土 水 火, gold and blue | `ORE1/EFF08.DAT` 0x2b7c..0x4e54 (4bpp) | 1 | `labels/wind1` `labels/earth1` `labels/water1` `labels/fire1` `labels/fire2` `labels/wind2` `labels/water2` `labels/earth2` |
| Month dial | 一二三四五六七八九十月 | `ORE1/DMAP1.BIN` 0x83b18 (4bpp) | 9 | Roman numerals, which stack as the kanji do (X over II is 12): `labels/month` |
| Title logo | 俺の屍を越えてゆけ (title screen) | `ORE3/TITLE.BIN` 0x1b7e4 (4bpp) | 1 | kept: ruling D5, no official English logo exists |
| Battle status words | 封 眠 毒 混 回避 狙 逃封 | `ORE1/BTBG_D*.DAT` 0x3d400 | 28 | `effects/status` |
| Dungeon warnings | 注意 警戒 危険 | `ORE1/DMAP*.BIN` 0x8661c | 9 | `effects/warnings` |
| Status effect frames | 封 混 眠 | `ORE1/EFF09.DAT` 0x5428 | 1 | `effects/frames` |
| Nine-character charm | 臨兵闘者皆陣列在前 | `ORE1/EFF05.DAT` 0x340 | 1 | romaji (D21): `effects/stones` |
| Stat spell kanji | 攻守速避 and 29 more in three sizes | `ORE1/EFF08.DAT` 0xa8 | 1 | `effects/words` |
| Rock carving | 復讐を遂げる日まで安らかに眠るなかれ | `ORE1/DMAP1B.DAT` 0x62e0 | 1 | `effects/rock` |
| Signpost | 血の池地獄 / 針山地獄 | `ORE1/DMAP9.BIN` 0x9ddac | 1 | `effects/sign` |

The first sweep rendered every image as 8bpp, so 4bpp lettering looked like noise. `tools/sweep4.py` renders the
16-colour ones, and with `--grey` the 1,018 images with no palette of their own (40 sheets, all looked through on
2026-12-30). That found 4bpp greys still in Japanese, redrawn as group `effects` (`tools/gfx_effects.py`); their rows
are in the survey table above.

Kept as they are (seen in the same sweep): seed letters and the three-character mark under one (`DMAP3B`/`3C`,
unreadable), a plaque of three brush strokes (`DMAP4` 0xd4828) and the writing on a grave post (`DMAP6` 0x98688),
both too small to read in the original, and ornamental script on tiles (`DMAP8`).

Already English: `PUSH START BUTTON`, `GAME OVER`, the SCE and Contrail cards.

The title logo has no official English version for this game, so under D5 it stays Japanese.

## Redraw borders

`tools/borders.py` runs `rectcover.py` over every redraw with a text rect (2026-12-30: 108 images, 41 with findings, the
groups looked through by eye in `gfx.py compare`). The findings are exceptions, not faults:

- `town/*`, `maps/*`, `dungeons/*`, `command/growth`, `frames/*`, `labels/sale`, `screens/*`, `shops/*`: the Japanese
  strokes run into the artwork around them (rects stop at the plate), or a group's own `draw` rebuilds art behind the
  letters, so a few pixels outside the rects change.
- `banners/tournament`: its rows are virtual 288 and 160 px strips cut into sprite cells (`gfx_banners.title_card`), so
  `borders.py` sees ink outside its rects.
- `frames/japan`: two half-hidden kana of the patterned paper at the lower left stay; they are background art.

## What the console does with a redraw (seen in play)

- A palette word `0000` is see-through, `8000` is opaque black. A redraw that picked `0000` for black showed the erased
  Japanese behind the area cards; `gfx.quantize` leaves such entries out where the original does, and `gfx.py check`
  refuses see-through pixels.
- Lettering is cut into sprite cells by the code: spell rings, labels, the tournament title. A word wider than its cell
  loses letters on screen though the picture looks whole. `tools/debug/spells.py` shows the cut.

## Movies and voice

- `ORECD/ORE1.STR`..`ORE5.STR`: voiced anime (1.7-3.4 min each), no burned-in text in one frame per 3 s (ORE1, ORE3,
  ORE5 checked). The game draws its own captions over them, translated with the script (`english.md`, Movies).
- `ORE.XA`, `HANA.XA`: voice and music streams (guess: the lines timed by the `0C`/`1C` control codes).
- `HI/KAZE/MIZU/TUCHI/HONOO.STR`: silent effect clips. `ALOGO.STR`, `MARS.STR`: logo stings (`ALOGO` holds only the kept Alfa System watermark; the build redraws `MARS`'s
  credit, `tools/marsmovie.py`). The original `MARS.STR` draws the Japanese design credit of the `title/mars` card in its
  video (seen on a cold boot of the English build); the build's movie has the English card.
- The rock carving (`effects/rock`) lies upright in its texture, so its redraw is upright too: rotated rows came out sideways.
- `tools/rawcut.py OUTDIR NAME.STR` copies raw sectors so `ffmpeg` can read them (the dumped files have no headers).
