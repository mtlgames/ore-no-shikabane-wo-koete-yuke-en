# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D3 and D5-D8 come from the owner's standing answers for harness runs, given before the project started.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-29 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-29 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-29 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-29 | Abbreviations | engine work first (default), abbreviate | The skill's default, not asked: full names and terms, engine work before shortening. |
| D5 | 2026-12-29 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-29 | Specs and plans | need approval, pre-approved | Pre-approved: carry on through every checkpoint. Never create a GitHub release or change the repo's visibility; the run ends at a built and verified release zip. |
| D7 | 2026-12-29 | Existing saves or savestates | - | None provided: build the debug tool. |
| D8 | 2026-12-29 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` / `vqa.py`. |
| D9 | 2026-12-29 | Font | full-width ASCII, 8×16 half-width, proportional | Agent's default under D4: proportional Ark Pixel 12 px, with the 10 px cut for table cells, so full names and terms fit. |
| D10 | 2026-12-29 | Spell names | romaji, meaning, mixed | Agent's default: a spell named after a god keeps the god's name, the others are translated by meaning (glossary). |
| D11 | 2026-12-29 | Surnames to choose from | shorten to the old cell, full reading | Agent's default under D4: the full reading of each Kyoto place name (up to `Shichihonmatsu`); phase 7 widens the cells. |
| D12 | 2026-12-29 | Lettering in pictures | brush kanji beside English, English only | English only (D5), in Kaushan Script for brushwork and Archivo Narrow for print. Tiny signs with no room for a word (town shops, equipment slots) are pictograms. |
| D13 | 2026-12-29 | Pictures that stay as they are | - | Not Japanese words: Sanskrit seed letters (battle banners, game over, seals) and the Alfa System watermark. Unreadable even in the original: pretend handwriting on four shop name plates and the weapon shop's print. The title logo stays (D5). |
| D14 | 2026-12-29 | Name plates on the 24 courtesan prints | keep the cursive kana, redraw | Redrawn with the name; "Dayu" has no room on the plate and stands in the text beside the print. |
| D15 | 2026-12-29 | Small kanji in the stat panels (心技体, 火水風土, 攻防敏 ...) | keep as icons, letters, words | Agent's default under D4: whole words (Heart, Mind, Body, Fire, Water, Air, Earth, Attack ...); phase 7 lays the panels out again. |
| D16 | 2026-12-29 | Staff names in the credits | Hepburn guess, search | Agent's default under D2: one reading per person in `gfx/staff.tsv` with its source: official English credits of Alfa System's and Sony's other games, then the English patch of *Linda Cubed Again*, then Hepburn. |
| D17 | 2026-12-29 | Syllabic n | apostrophe always, never, before y only | Agent's default: before y only (Ken'yukai, but Kenichi), see the glossary. |
| D18 | 2026-12-29 | Birth announcement that remarks on a baby girl's body (`MAIN_01353C`) | translate literally, reword | Reworded to a remark about a fine, healthy girl: no comments on a child's body in the English. |
| D19 | 2026-12-29 | English names in the save's 6-byte name fields | cut to 6 letters, resident name table, coded syllables | Agent's default under D4: coded romaji syllables (`tools/namecode.py`): every pool name in full, saves independent of the build. A typed name must fit: 6 letters, or 5 syllables. |
| D20 | 2026-12-29 | Memory card title | keep Japanese game name, or all full-width English | Agent's default: the game name stays Japanese (the load screen and a Japanese save rely on it), the campaign title is the family name in full-width letters, 11 at most. |
| D21 | 2026-12-30 | The nine-character charm on stones (臨兵闘者皆陣列在前) | English sentence, romaji | Agent's default: the usual romaji reading (Rin Pyo To Sha Kai Jin Retsu Zai Zen), one syllable a stone: it is a ritual chant known by its sound. |
| D22 | 2026-12-30 | The shop's compare strip: one kanji (攻, 防, 敏) between the L1 arrow and the numbers | Attack etc. (covered by the arrow and the value), Atk / Def / Spd | Agent's default: Atk, Def, Spd in the narrow font. About 16 px is free and the strip cannot move; the line under it spells the stat out. |
| D24 | 2026-12-30 | Names wider than their cell: the reward reel's 96 px slot and the status screen's "equipment + art" row | clip, abbreviate, show elsewhere | Agent's default under D4: nothing is shortened. The status screen's gear page is two pages (names, then arts), each with the whole row; when a settled reward is longer than its slot (the slot clips it), a window over the reel lists the three rewards in full until the reel closes. |
| D25 | 2026-12-30 | A typed name (up to 25 letters) wider than the cell that shows it | refuse it at entry, clip, scroll, smaller letters | Agent's default under D4: nothing is refused or cut. Past the widest pool name a cell holds, the name is drawn in two rows of 3x7 letters inside 45 px, on every screen; the entry accepts every name the save can hold. |
| D23 | 2026-12-30 | The 96 px member cards: a name, then Vigor or Loyalty | full words (pass the card's edge beside a long name), abbreviations, wider card (three span the screen) | Agent's default, as D22: `Vig` and `Loy` in the narrow font; the status screen spells them out. |
| D26 | 2026-12-31 | Publish v1.0 | make the repo public, keep it private | User: publish, and make the repository public (replaces the "never publish" part of D6 for v1.0). |
| D27 | 2026-12-31 | Known limits of v1.0: Vig/Loy and Atk/Def/Spd (D22, D23), two-row tiny letters for very long typed names (D25), Japanese game name in the memory card manager (D20), adoption gene page never seen on screen | ship with these, hold the release | User: ship with these; both READMEs list them. |
| D28 | 2026-12-31 | Title menu labels on the hanging scrolls | - | User, human QA report 001: hard to read. Redrawn as solid dark ink (`tools/gfx_title.py`); they still read downwards, accepted by the user. |
