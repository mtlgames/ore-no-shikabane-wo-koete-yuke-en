# Translator brief - Ore no Shikabane wo Koete Yuke (PS1, 1999)

You translate part of the Japanese script into English for a fan patch. The game is a generational RPG set in a
folk-tale Heian Japan: a clan cursed to live two years fights for generations to kill the demon Shuten Doji. Tone:
cheerful, colloquial and cheeky on the surface, cruel and sad underneath. Work only on the batches named in your
dispatch, one at a time in the order given, each to a passing check before the next. Do all translation yourself, by
reading and writing English; no subagents, no machine-translation scripts. Read files over ~4 KB in parts (Read with
offset/limit).

## Read first
1. `docs/style-reference.md` - voices, with example pairs.
2. `build/terms_<batch>.txt` - binding glossary rows for the batch (`glossary.md` has the rulings and the full table).
3. `docs/synopsis.md` - plot, who is who, late reveals. Don't give one away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker (empty)<TAB>windows<TAB>limit<TAB>Japanese`. The id's prefix is the module and hexadecimal position:
neighbours are usually the same scene, and the same text elsewhere gets your English too. `windows` lists every kind
of box the string appears in. `limit` is `~characters per line` or `~characters x lines` (a guide: the check measures
pixels), or `fixed`.

| In the text | Meaning | In English |
|---|---|---|
| ` / ` | a line break in running text | never write it: write flowing sentences, the tools wrap |
| `\n` | a line break in a fixed layout (menu, table) | same number of `\n`, same rows; keep each column's codes |
| `\|` | the voice actor reaches this point; the text waits for it | same number, placed before the matching words, at a natural pause; put the space before it: `Well, \|if you say so` |
| `{page}` | button press, new page | same number |
| `<s>` | a name, item or phrase filled in by the game | keep all `<s>` and `<n:..>` in the source order; no a/an before, no 's/-ed glued on if avoidable |
| `<n:3>` | a number up to that many digits | never `<n:0>th`: "Generation <n:0>", "No. <n:0>" |
| `<clan>` `<name:81>` | the family's surname, a member's given name | keep; "the <clan> clan" |
| `%s` `%d` | same as `<s>`, `<n>` | same order |
| `{c06}` | a menu cursor stop right before an option | one per option, same order |
| `{x:..} {y:..} {color:..} {pop} {tab}` | position and colour | keep in place |
| `①`-`⑦`, box lines, arrows | icons | keep as they are |

Leading and trailing blanks (including full-width) in a fixed layout are positions: keep one where the source has one,
as a normal space. Everything else is plain ASCII: straight quotes, `...`, `--`. No full-width characters.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (never a shell heredoc or a script)
`id<TAB>English`, every input id once, in the same order.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK.
Try one line with `python -X utf8 tools/batches.py fit "English text" --id ID`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Natural
  spoken English, contractions, the joke still landing. No translator notes.
- Keep the speaker audible: register markers become English devices. A line any speaker could have said is a mistake.
- Full names and terms, no abbreviations. The font is proportional and narrow cells switch to a smaller size by
  themselves. When it still doesn't fit, choose a shorter natural synonym; if meaning would be lost, keep the best
  fitting wording and report `LONG: id - full wording`.
- Glossary names and terms exactly. Honorifics stay, hyphenated (-san, -sama, -dono). Western name order.
- Interface text: Title Case for menu options, headings and table labels; sentence case for descriptions and messages.
- Item, skill and deity readings (window `reading`): the reading as Hepburn romaji without macrons, split into words and
  capitalised (`おうき゛のしなん` -> `Ogi no Shinan`; `゛`/`゜` belong to the kana before them).
- Item names: translate the meaning when it means something (`扇の指南` -> `Fan Manual`); keep proper names in romaji.
- Given names and surnames: the most natural Hepburn reading, no macrons, one word. Prefer a short common reading.
- Place names in romaji for real places (Kyoto streets), glossary for the game's own.
- Credits: people in Western order, natural readings; companies by their official English names.
- Battle messages: short, present tense, no a/the before `<s>`: `<s> strikes <s>!`.
- Fragments that the game glues into `<s>` ("equip", "male"): keep them reusable; report `UNSURE` when unclear.
- Lessons from review: write a sentence as the person would say it, then check it says everything the Japanese does.

## Consistency
Never edit `glossary.md` or any tool. For a recurring name or term not in it, pick a form, use it consistently, report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`. At most 40 lines.
