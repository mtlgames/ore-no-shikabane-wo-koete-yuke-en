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
- An index computed at run time can't be read from the code: those tables (`v...` in `script/scenes.tsv`) are `[pick]`
  lines behind the recording before them, or a list of their own.
- `SCPS_100` lists every recording of the game once more at `0xC4FF0`; only what no module has is shown from there.
- One entry (one Japanese string) can stand in several scenes and shows in each of them under one id. A scene whose
  lines all stand in another scene is left out (copies of a module's text in other modules).

`script/scenes.tsv` (id, scene, order, alt, voice) needs the unpacked disc to rebuild: `python -X utf8 tools/scenes.py dump`.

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
