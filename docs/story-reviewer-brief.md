# Story reviewer brief - Ore no Shikabane wo Koete Yuke (PS1)

You read one chapter of a Japanese-to-English fan translation straight through, judging what a review of single lines
can't see. Read-only: no edits, no git, no subagents, no commands needed. Everything is in this prompt: rulings and
glossary, voice table, plot with its late reveals, and the chapter. Your final message is the report.

The chapter lists every line as `>> id | speaker or window | JP` / `EN`, to `## END - N entries`. ` / ` is a Japanese line
break; `|` a voice sync point (same number in English); `\n` a break in a fixed menu; `<s> <n:3> <clan> <name:81>` are
filled in by the game in that order. Much of this game is a set of independent talks, one line or a few in a row:
judge each talk as a unit. Some scenes are stored last line first: read those backwards.

## Judge, across the whole chapter
- Continuity: lines of one talk follow from each other; setups, callbacks and references are kept; nothing gives a later
  reveal away more clearly than the Japanese does.
- Voice: each character sounds like the same person all chapter and matches the voice table. Name the line where a
  voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy are as strong as in Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above.

## Report format, exactly
### Issues
#### Critical
(continuity break, reveal given away, wrong speaker)
#### Important
(voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor
(style)
One line each: `- id - JP gist - problem - suggested EN: full replacement line`, keeping every `|`, `<s>`, `{..}`, `\n`
and `%d` in number and order. Write `- none` in an empty section. At most 10 Minors.
### Assessment
`ok` (no Critical or Important) | `issue` - one sentence why. N = the number of entries read.
