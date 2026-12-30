# Scene order and speakers

Why: many modules store a talk last line first, and neither the file nor the script says who speaks. The story pass
needs both. `tools/scenes.py` works out the order from the code, `script/speakers.tsv` holds the speakers, and
`tools/story.py` writes the chapters (`tools/batches.py chapters`).

## Order (verified: every voiced scene of a chapter comes out in recording order, `tests/test_story.py`)

- A voiced line is a 12-byte record: XA channel and position, length, text pointer. The recordings of a talk lie one
  after another on one channel, so channel and position give the order.
- A talk is one function. It calls small print functions with a constant index into a table of such records. Unvoiced
  text is loaded by address in the function that shows it, so its place in the code gives its order.
- Two lines on the two arms of a branch are alternatives: `[or ID]` in a chapter.
- Record 0 of a table, which opens many talks, is called with `move a0, zero`, not with `addiu a0, zero, 0`.
- An index computed at run time can't be read from the code: those tables (`v...` in `script/scenes.tsv`) are `[pick]`
  lines behind the recording before them, or stand between two scenes at their place in the recording.
- A list shows a line again when it stands beside a new one, so a name and its reading are always seen together.
- `SCPS_100` lists every recording of the game once more at `0xC4FF0`; only what no module has is shown from there.
- One entry (one Japanese string) can stand in several scenes and shows in each of them under one id. A scene whose
  lines all stand in another scene is left out (copies of a module's text in other modules).

`script/scenes.tsv` (id, scene, order, alt, voice) needs the unpacked disc to rebuild: `python -X utf8 tools/scenes.py dump`.

## Order between scenes (read from the code; written down as the specs of chapters 13 to 17 and 25 in `docs/synopsis.md`)

Flag `0x675` = the ogre is dead and Kitsuto is free. `0x8002B158` tests that a flag is set, `0x8002B184` that it is clear,
`0x8002B0BC` sets it. Offsets are file offsets of functions.

- **Kitsuto's talks** are started by `FIELD` (`BA10` picks by area, `BBFC` to `C06C`). Before the release: the lessons (flags
  `6D0`-`6D8`), the four on Mt. Oe (`6E6`-`6E9`), the first two in each old labyrinth. After it: `6D9`, `6DA`, then `DEVMOD D7EC`
  plays the rest in recording order (`6DB`-`6E5`).
- The **third talk of an old labyrinth** needs `675`: Soyokuin `6EB` then `7EE` (`DMAP2 8FDE8`), Torii Senmangu `6F3` (`DMAP4
  896C0`), Hakkotsu Castle `6F6` (`DMAP6 8A998`). Oblivion Waterway, Crimson Lotus Shrine, Agara's tomb and the Hell Tour
  never start a talk from before the release.
- **Bosses who speak differently after the release:** Ogo (`DEVMOD A710`, `A7DC`), the two Goros (`ABA8`: two tables of four
  talks), Sutemaru (`C020`; it plays `C200` before `C1A0`, the reverse of the recording). The others only count visits.
- **Ending** (`END 1880`): the memorials, the staff roll with Itsuka's last words, then the developers' present.
- **World map:** flags 1653 (= `675`), 1676 and 1677 open the later places (all nine with the three set; seen). The month
  count at the save's `0x16` picks the season's picture: 0 winter, 3 spring, 6 summer, 9 autumn.
- Not called by any code found: `OPEN` records 16, 17 and 27 (the challenge and "It's not me"). They stand where they were
  recorded, between Orin's "Damn right we are" and the chase, and after "Behind you".

## What fills `<s>` in the offers of a life (`MAIN2 C77C`)

The code passes the saved member's name, the speaker's name, or the word 子 / 孫 (`MAIN2_000024`, `000028`: child, grandchild).
`MAIN2_00034C`, `0003C8` and `000440` get that word, so they need "my <s>" or "a <s>", never a bare `<s>`.

## Speakers

`script/speakers.tsv`: bank, first and last offset, speaker, evidence; later rows override earlier ones. A `?` means the
evidence is thin, and the story reviewer is told to check it. What counts as evidence, best first:

1. **The portrait beside the line in the game** (pilot disc, `pilot.md`).
2. The face and voice in the movies.
3. Words that name the speaker, or that only one person uses (俺 / ボク / あたし, イツ花 for herself).

Unsettled: whether the Emperor or an official speaks at the tournament (`GOZEN`, `DUEL`), the four laughs at
`DEVMOD_004BA8`, two groans in Kitsuto's last talk. Phase 8 sees all of them on screen: correct the table there.

## Movie captions (verified by eye and ear)

`python -X utf8 tools/captions.py list|frames|hear` puts the 110 captions of `OPEN.BIN` and `DINTER.BIN` on the frames
they show over, and cuts the sound that goes with them. Every caption was compared with both: each stands on its own
spoken line, in order. The speakers in `script/speakers.tsv` come from that.
