# Pilot disc of phase 6

`python -X utf8 tools/pilot.py build`, then `shots`: a sample of the real English and all redrawn pictures but the
credits, seen from cold boots at 320x240. Text goes into the space of lines these scenes don't show, so it is a test
disc, not the start of the real build. Last run 2026-12-29; frames and one sheet per scene in `work/qa/pilot/` (not in git).

| Seen | Result |
|---|---|
| Genta and Orin's voiced talk before the movie (`OPEN`, scene `prologue`) | Proportional font, wrapping and portraits right; the text comes in steps at the sync points. Not compared with the sound |
| Itsuka's greeting (`MAIN`, scene `home_first`) | Right. The member's name is still kanji: the name entry is phase 7 |
| Prologue narration (pictures `title/story1-5`) | Right |
| World map and its name plates (`maps/map1`) | Right |
| Dungeon cards of Soyokuin, Kujuro and Torii Senmangu (`dungeons/*`) | Colours right, the two halves of the subtitle join without a seam |

Not seen: other cards (the first-month family can't reach them), menus in English, anything that needs more room.

## What it found

- **Picture header.** The u32 after width and height is a flag that must be the original's. `gfx.pack` wrote 0 for all:
  the map came out pink and the narration stretched to twice its width. It now copies the flag, and `gfx.py check`
  compares it.
- **Picture tables.** `FIELD.BIN` has a table of picture and palette offsets at `0xD370` (relative to it), so a shorter
  picture can stay in place and its palette must not move.
- **Speaker.** `OPEN_000BAC` ("All right!!") is Orin's by her portrait, not Genta's.
- **Japanese beside the font patch.** Kana whose byte is now a letter show as small letters ("これrいいnすネ"), as
  `english.md` says: no line may stay in the compact alphabet.
- Circle skips the whole prologue, so shots of it must press nothing.
