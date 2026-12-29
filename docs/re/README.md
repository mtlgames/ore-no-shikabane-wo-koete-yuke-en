# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | unpacking, archives, modules, load addresses, free space, developer symbols | phase 1; module bases partly guessed |
| [text.md](text.md) | encoding, control codes, fonts, pointers | encoding verified on screen |
| [extraction.md](extraction.md) | source script, exact ranges, fixed fields, references, repeats | phase 4 roundtrip |
| [marker.md](marker.md) | 8×16 English, marker IDs, layout evidence and width limits | phase 5 |
| [english.md](english.md) | English font, translator form, window limits, what phase 7 still has to do | tested offline and on the pilot disc, not in the build |
| [scenes.md](scenes.md) | playback order of the talks, speakers, movie captions | order verified; a few speakers open |
| [pilot.md](pilot.md) | phase 6 pilot disc: real English and redrawn pictures in the game | done |
| [graphics.md](graphics.md) | image and LZ formats, survey of Japanese drawn as graphics, movies | images read and written, seen on the pilot disc; title logo not located |
| [debug.md](debug.md) | module dispatcher, warps, string viewer, developer screens | phase 2 done |
| [prior-work.md](prior-work.md) | earlier patches and tools | none found |
