# Graphics: formats and the Japanese-art survey

## Formats

| Format | Layout | State |
|---|---|---|
| Archive member container (`*.DAT` inside `ORE*.DAT`) | `u8 count, u8 0, u8 0, u8 ?`, `count x u32 offset`, members | verified (offsets parse; images and palettes land on members) |
| Image | `u16 width (16-bit VRAM words), u16 height, u32 0 or 1, lzx stream(s)` of up to `0xFF00` output bytes each, total `width*2*height` | verified: 1,752 distinct images render |
| Palette | `u16 count, u16 0, count x BGR555`, follows its image | verified by rendering; see the palette caveat |
| `lzx` | flag bits LSB first; literal / short match / long match; `tools/lzx.py` | verified (decompressor only; the recompressor is phase 3/4 work) |
| TIM | `FACE.STD` portraits only (248) | verified (`tools/timscan.py`) |

Rebuild the sheets: `python -X utf8 tools/imgscan.py work/sweep/img` (every image in every module and archive) and
`python -X utf8 tools/timscan.py work/sweep`. Cell numbers change when the scanner changes: cite file and offset.

**Palette caveat:** many sprite cells render grey or black because the palette that follows is not the one the game
uses, and 4bpp images render as 8bpp. No lettering was found in them, but the sheets can't rule it out; the phase-5
marker tour and the phase-8 shots must.

## Japanese (or baked-in words) drawn as graphics

In scope by ruling D5 unless the row says otherwise. Paths are under `work/dat/` (`tools/oredat.py unpack work/dat`).
"copies" = the same image stored again in other modules: replace every copy.

| Group | What | Where (first copy: file, offset) | Copies |
|---|---|---|---|
| Status glyphs | Element, health and ability symbols in the stat charts. Check the rendered icons for Japanese lettering when redrawing the panels. | Resident custom glyphs at `0x80049B4C`, selected by ①–⑦. See `work/qa/marker/excluded.tsv` diagram rows, including MAIN 0x17CD4 | shared |
| Command atlas | 当主 実戦 師事 自習 訓練 予定 奥義 武 飾 鎧 兜 武具 道具 状態一覧 切り替え 装備奥義 状態 隊長 討伐 一族系図 武具装備 道具装備 | `ORE1/CMDMOD.BIN` 0x1c164 | 6 |
| Command buttons | 訓練 指導 隊長 出撃 自習 | `ORE1/CMDMOD.BIN` 0x1f0d4 | 6 |
| Card | 心技体 | `ORE1/CMDMOD.BIN` 0xed5c | 7 |
| Growth badge | 成長 | `ORE1/DMAP1.BIN` 0x5f610 | 13 |
| Tournament banners | 優勝決定戦 三位決定戦 はじめ それまで 待った | `ORE1/DMAP1.BIN` 0x61a28 | 15 |
| Area title cards | 朱点閣 天女の小宮 九重楼 お稲荷御殿 永久氷室 白骨城 赤年の間 金色館 賽の河原 氷雪針地獄 血の池地獄 修羅の塔, each with furigana and a romaji subtitle | `ORE1/DMAP1D.DAT` 0x24204 and one per dungeon in `DMAP2E`, `DMAP3E`, `DMAP4B`, `DMAP5B`, `DMAP6.BIN`, `DMAP7.BIN`, `DMAP8E`, `DMAP9*` | 2 |
| Battle banners | small red vertical banners (unread) | `ORE1/BTBG_D32.DAT` 0x4cff0 | 1 |
| Record titles | 鬼録 撃破鬼録 宝物目録 | `ORE2/FIELD.BIN` 0xd558..0x21074 | 1 |
| World map | vertical place names, 京 emblem (4 maps) | `ORE2/FIELD.BIN` 0x2ea80..0x6ca78 | 1 |
| Map patches | 紅蓮の祠 忘我流水道 親王鎮魂墓 (12) | `ORE2/FIELD.BIN` 0x81948..0x9b19c | 1 |
| Dungeon cards | 9 vertical cards with furigana and romaji | `ORE2/FIELD.BIN` 0xa4298..0xb1448 | 1 |
| Photo frames | めり～くりすます; にっぽん sign; grave tablets | `ORE2/FRAME.DAT` 0x6528, 0x366e0 | 2 |
| Season cards | 春 -SPRING-, 夏 -SUMMER- (look for 秋 冬) | `ORE2/GOZEN.BIN` 0x80ab8..0x841fc | 2 |
| Tournament title | 朱点童子討伐隊選考御前試合 | `ORE2/GOZEN.BIN` 0x84960 | 2 |
| Status card | 行方不明 | `ORE2/KOSIN.BIN` 0x475d0 | 2 |
| UI badges | 特 新 装 with button glyphs | `ORE2/MAIN.BIN` 0x5f258 | 1 |
| Help mascot art | オレシカ, いろは, すてれお, 現在書き込み中 | `ORE2/MAIN.BIN` 0x823e0..0x938ec | 1 |
| Shop curtains and banners | weapons, armor (甲冑 兜 帷子 篭手), accessory, clinic (医は仁術), 相場, 復興基金, 新製品 | `ORE2/MAIN.BIN` 0xb4448..0xd0724, `ORE2/MAIN2.BIN` 0x467c0 | 2 |
| Town-map signs | 武 防 雑 (3 palettes per town) | `ORE2/TOWN0.DAT` 0x1c5f8.., `TOWN1.DAT` 0x1e388.., `TOWN2.DAT` 0x1d5a4.. | 1 |
| Company credit | (有)マーズ | `ORE3/END.BIN` 0x8ebc0 | 1 |
| End-credit title | 俺の屍を越えてゆけ スタッフロール | `ORE3/END.BIN` 0x49f8c | 1 |
| End credits | about 316 strips of headings and names (English per D3) | `ORE3/END.BIN` 0x4c7e8..0x9235c | 6 |
| Title-menu scroll labels | small kanji atlas (開始 序章 歴史 養子 分社 ...) | `ORE3/INFO.BIN` 0x38eb4 (check `TITLE.BIN` for a second copy) | 1 |
| Boot cards | SCE, Contrail, MARS (ゲームデザイン・シナリオ 桝田省治), Alfa System | `ORE3/LOGO.DAT` 0x24..0x490c | 2 |
| Opening narration | 5 text cards and the date/place card | `ORE3/OPEN.BIN` 0xa2900..0xa45e0 | 2 |
| Now loading | 現在読み込み中 | `ORE3/TITLE.BIN` 0x5fae0 | 1 |
| Game over | 遊戯終了 | `ORE3/TITLE.BIN` 0x603dc | 1 |
| Portrait cards | 24 ukiyo-e style cards with lettering | `ORECD/FACE.STD` (`timscan.py`) | 1 |
| Title logo | 俺の屍を越えてゆけ (title screen) | **source not located** | ? |

Already English: `PUSH START BUTTON`, `GAME OVER`, the SCE and Contrail cards.

The title logo has no official English version for this game, so under D5 it stays Japanese (an English subtitle may be
added under it; decide in phase 6).

## Movies and voice

- `ORECD/ORE1.STR`..`ORE5.STR`: voiced anime (1.7-3.4 min each), no burned-in text in one frame per 3 s (ORE1, ORE3,
  ORE5 checked). They need English subtitles.
- `ORE.XA`, `HANA.XA`: voice and music streams (guess: the lines timed by the `0C`/`1C` control codes).
- `HI/KAZE/MIZU/TUCHI/HONOO.STR`: silent effect clips. `ALOGO.STR`, `MARS.STR`: logo stings.
- `tools/rawcut.py OUTDIR NAME.STR` copies raw sectors so `ffmpeg` can read them (the dumped files have no headers).
