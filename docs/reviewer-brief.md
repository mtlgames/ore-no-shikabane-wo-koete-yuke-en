# Translation reviewer brief - Ore no Shikabane wo Koete Yuke (PS1)

You review part of a Japanese-to-English fan translation. Read-only: no edits, no git, no subagents, no commands needed.
Everything you need is in this prompt: the rulings and glossary, the voice table, the plot, and the pairs. The check tool
already enforced ids, control codes, encoding, pixel widths and glossary spellings: judge translation quality.
Your final message is the report.

## The pairs
Every translated entry is `>> id | JP` then `EN`, with context lines around it. Read ALL of them to the line
`## END - N entries` and state N. Forms: ` / ` = the Japanese line break (English is wrapped by a tool: never a problem);
`|` = a voice sync point that must stay in the same number and roughly at the same moment of speech; `\n` = a line break
in a fixed menu; `<s> <n:3> %d` = filled in by the game IN THIS ORDER, so English can't swap two of them.
`<clan>` (the surname) and `<name:81>` (a given name) are looked up by code and may stand anywhere: a full name is
`<name:81> <clan>`, given name first.
Many menu and list cells are narrow: a short wording there is deliberate; report it only when it misleads.
The order is the file's: most modules store a scene last line first (the story pass reads them in playback order).

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning, wrong game rule or number.
- Consistency with the glossary; the same term rendered two ways within your pairs.
- Jokes and wordplay that lost their punch; stock phrases that read awkwardly in English.
- Voice against the speaker's row: quirks, register and emotional intensity must come through.
- Grammar once the variables are filled ("1 months", "a oni", "<s>-sama are").
- Naturalness: calques, stiff or padded lines.
Item, spell and personal names: only clear errors (wrong reading, wrong object), not taste.

## Report format, exactly
### Issues
#### Critical
(meaning reversed, broken placeholder grammar, wrong speaker)
#### Important
(clear mistranslation, inconsistency, a voice or emotional beat lost, a dead joke)
#### Minor
(style)
One line each: `- id - JP gist - problem - suggested EN: full replacement line`. The suggestion must be the whole English
entry, with every `|`, `<s>`, `{..}`, `\n` and `%d` of the original kept in number and order. Write `- none` in an empty
section. At most the 25 most useful Minors.
### Assessment
Approved | Needs fixes - one sentence why. N = the number of entries read.
