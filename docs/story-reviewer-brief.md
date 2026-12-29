# Story reviewer brief - Ore no Shikabane wo Koete Yuke (PS1)

You read one chapter of a Japanese-to-English fan translation straight through, judging what a review of single lines
can't see. Read-only: no edits, no git, no subagents, no commands needed. Everything is in this prompt: rulings and
glossary, voice table, plot with its late reveals, and the chapter. Your final message is the report.

## The chapter file
- `### MODULE scene (N)` opens a scene: one talk, screen or list of the game. Its lines stand in the order the game plays
  them, taken from the recordings and the code. The scenes follow the story as far as the game's own flags and recordings
  settle it. What one boss says on different visits stands together, so judge those scenes one by one, and the voices
  across all of them.
- A heading that says "separate lines" holds recorded lines whose call was not found: they stand where they were
  recorded, so read them as part of what surrounds them. "A list" and "in file order" hold lines that don't follow from
  each other, but in a list a name stands directly before its reading: check the two against each other.
- `>> id | speaker | JP`, then the English, to `## END - N entries`. A tag can stand before the speaker: `[or ID]` means
  the game shows this line or line ID, never both; `[pick]` means it picks the line at that point from several.
- A speaker with `?` is not certain: check it against the Japanese, and report a line whose words or voice belong to
  somebody else as a wrong speaker. `window: ...` is a label or list cell, not speech.
- `[stays as it is: ...]` in place of the English: the game's own bytes stay, with every value and symbol. Not a gap.
- A line used in several scenes shows in each under the same id: its English has to work in all of them.
- ` / ` is a Japanese line break; `|` a voice sync point (same number in English); `\n` a break in a fixed menu;
  `<s> <n:3> <clan> <name:81>` are filled in by the game, `<s>` and `<n:..>` in that order;
  `<clan>` (surname) and `<name:81>` (given name) may stand anywhere, and a full name is `<name:81> <clan>`.

## Judge, across the whole chapter
- Continuity: lines of one talk follow from each other; setups, callbacks and references are kept; nothing gives a later
  reveal away more clearly than the Japanese does.
- Voice: each character sounds like the same person all chapter and matches the voice table. Name the line where a
  voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy are as strong as in Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above, or says something else than the Japanese. For lists of names,
  items and labels: a wrong object, reading or meaning, and one term rendered two ways. A short name that keeps the
  object and the idea is fine: a full list of its attributes is not wanted. Staff names: the reading needs a source
  that ranks above the one in `gfx/staff.tsv` (official English credits, then an English patch, then other sites).
Width is not an excuse and not your concern: a wording that loses meaning to fit is a finding.

## Report format, exactly
### Issues
#### Critical
(continuity break, reveal given away, wrong speaker, meaning reversed)
#### Important
(voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead, wrong meaning)
#### Minor
(style)
One line each: `- id - JP gist - problem - suggested EN: full replacement line`, keeping every `|`, `<s>`, `{..}`, `\n`
and `%d` in number and order. Write `- none` in an empty section. At most 10 Minors. A line you would merely phrase
another way is Minor or nothing, not Important.
### Assessment
`ok` (no Critical or Important) | `issue` - one sentence why. N = the number of entries read.
