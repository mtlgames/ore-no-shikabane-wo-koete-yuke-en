# Debug tool: module dispatcher, warps, developer screens

## Module dispatcher (verified: 56 scenes warp from a cold boot)

- The word at `0x80061C90` (`gp+0x1258`) is `module index << 4 | entry`. The loop at EXE `0x80017B04` loads the
  module named in the table at `0x80047F3C`, then calls its first word. A module picks the next one by writing this
  word and returning.
- Indexes: 0 TITLE, 1 FIELD, 2 GOZEN, 3 MAIN, 4 BTL, 5 TOWN, 6 INFO, 7 OPEN, 8 KOSIN, 9-17 DMAP1-9, 18 DMAP0,
  19 YOSHI, 20 DINTER, 21 MAIN2, 22 END, 23 DUEL.
- The scene names and their values are the `SCENES` table in `tools/debug/warp.lua`.
- Black on a fresh game, so not listed: `0x120`/`0x121` (DMAP0), `0x150`, `0x154`, `0x170`/`0x171` (DUEL; `0x170`
  made the emulator exit 2 once).

## How a warp starts (verified)

`TITLE.BIN` entry 0 of the title-menu jump table (`0x800B7CBC`) is the new game: it initialises the family, then
`addiu v1, zero, 0x30` / `sw v1, 0x1c90` at `0x800BD980`. `warp.lua` patches in RAM, after `TITLE.BIN` loads:

- `0x800BD854` (the title-menu call) becomes `j 0x800BD8F0`, so Start goes straight to the new game;
- the `0x30` immediate becomes the wanted value;
- `0x800BD914` (name and gender questions; default names are used) and `0x800BD944` (the opening dream) become `nop`.

No debugger is needed. A warp is ready about 5,235 frames after boot (~20 s of wall time).

## String viewer (verified: scene `viewer`)

`--var "SCENE='viewer'" --var "VIEW='FILE:OFFSET,...'"` redirects the home intro's message pointers (12-byte records
from `0x8016A3A8` in `MAIN.BIN`, over 80 of them) to copies of the strings at `0x801BA000`, one page per record.
A `{wait}` (`09`) ends a message, so strings are split there. One circle press shows the next page; add presses with
`--var "PRESS='6 circle;250 -;...'"`. `0x801E0000` and up is the game's heap.

## Text wall (`tools/textwall.py`; verified: 20,026 strings, about 2 minutes)

`run` prints every translated string of the built disc from its own address, in the game's windows. The dispatcher loads
a module as usual, with its text bank; `0x80023CD0` (system setup, called by every module's entry) then returns into
`tools/debug/textwall.asm` at `0x801BA000`, which starts `main_loop` with one task that opens a window, prints and
closes. `textwall.lua` queues the screens and takes the pictures. Useful addresses: `0x8001F904` make a task,
`0x800261CC` `main_loop`, `0x8001F764` yield, `0x80021CA4` window rectangle, `0x80020D60` open, `0x80020ECC` close,
`0x8001E44C` print (string, arguments: codes 13 and 14 read them from the second word on), `0x80019B38` fade in.
`sheets` crops the pictures to `work/qa/tour/wall_*`, `cover` runs `textcover.py`; `docs/text_unshown.tsv` has the
strings that cannot be printed. `DUEL` cannot run at all: it is linked for another EXE and nothing starts it.

## Scene tour (`tools/tour.py`)

Walks every scene, menu and dungeon event of `tools/debug/tour.tsv` and `events.tsv` with a shot after each press, and
makes the sheets the visual reviewers read (`work/qa/tour/scene_*`; `--jp` makes the original's twins). A walk is kept
until the disc or its keys change. The `save` walks load `work/saves/en_newgame.mcd`, which only the English disc opens.
`--stress` walks a disc whose items all have the longest name, with the widest family names and seven-digit money.
`tools/visual.py wall|scene|stress` has codex review the sheets no verdict covers yet (`docs/visual-qa-brief.md`,
`docs/visual-qa-stress.md`) and prints the issues; `tools/gfxseen.py` finds which redrawn pictures the walks showed
(`docs/gfx-seen.tsv`: those seen by eye). `tools/phase8_check.py` reads all of it.

A walk's scene can carry more than the warp:

- `world_map+1653,1676`: story flags kept set (`tools/debug/flags.lua`, numbers in `scenes.md`); `56A1-56AB=5` keeps save
  bytes at a value (offsets from the save struct, whose address is at `0x80061C18`). All seen on screen: `0x16` the
  month count (0 winter, 3 spring, 6 summer, 9 autumn; 7 is the summer tournament); `0x56A1`-`0x56AB` the investment
  levels of the town (`0x56AB` the photo studio's; 5 opens the jeweler, 7 all photo frames); `0x5680` + shop a sale (1 to 4
  = 10 to 40% off); `0x56AC`-`0x56B8` the market broker's goods; `0xA004`-`0xA044` = 255 the restored town;
  `0xF8` + `0x258` a member, 24 bytes of abilities (35 in each wins the tournament);
- `world_map+oni` (the game's debug bit 0x1000 at `0x80061C94`), `world_map+treasures` (the records of all nine places
  filled: `0xA048`, 0x21C bytes a place): the oni list and the treasure pages with entries, not question marks and blanks;
- `dungeon4+month_end`: the month's clock (`0x80061BAA`, frames, over at `0x3840`) runs out right after the warp: "Month 4 is
  over", its health page and both ways on;
- `save+...`: the real save, with the same flags. A menu entry's first use brings its talk (about 27 circles for Trade);
- `dungeon3@AEF8`: a dungeon event (below);
- `dungeon3#17:27`: on to map 17 by entrance 27; `dungeon2#maiden`: that map and its painted area card.

## Maps, area cards and spells (verified)

- `0x80128C28(map, entrance)` goes to a map, at the same address in all nine `DMAP` files. `warp.lua` calls it with
  `MAP=` and `ENTRY=`; `CARD=` queues an area card (`0x80128EF0(picture, cleanup)`), shown by the next map change.
  `tools/debug/maps.py` shoots any maps or all twelve cards. A floor's name card holds the field until a circle press.
- `tools/debug/spells.py "Fire Rite" ...` casts spells in the developers' test battle and shoots the effect. The battle
  set-up's `up right circle` is Learn All, `up right right circle` is Grow 50.

## Dungeon events (verified in dungeons 1-5)

`--var "EVENT=0x9E24"` with a `dungeonN` scene plays one story event of `DEVMOD.BIN` 700 frames after the floor loads
(its functions and the dungeons that start them: `tools/debug/events.tsv`; `EVENT_ARG` is the function's `a1`). The
event waits until a button dismisses the floor's name card, so start `PRESS` with `6 circle`. An event played outside
its own dungeon can miss its actors: use a dungeon from the table.

## The ending (verified)

Scene `memorial` runs the whole ending: memorial cards, the epilogue words, the staff roll, the closing portrait, then
the title (about 37,500 frames with `PRESS` of `6 circle;240 -` repeated; shots every 900). The developers' message
after the roll is gated on story flag 689: add `--debugger --script tools/debug/present.lua` to see it (shots every 200
from 37400 to 48000).

## Developer screens left in the game

| What | Where | State |
|---|---|---|
| Battle setup | dispatcher `0x40` (`BTL.BIN` entry 0): edit the party, level it, then cross opens the encounter list: enemy groups per dungeon, named bosses, tournament, demo battle | verified: scenes `battle_*` |
| New game with no menu | title jump-table entry 0 | verified (the warp uses it) |
| `DEBUG MENU` (print, VRAM view, battle debug, sound check, flag check) | function `0x800E7A58` in `MAIN.BIN`, reached through `0x800E8C90` when bit 0 of `0x80061C94` is set and a pad button is held on the screen at `0x800E7514` | read from the disassembly only |
