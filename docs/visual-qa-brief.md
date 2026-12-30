# Visual-QA reviewer brief - Ore no Shikabane wo Koete Yuke (PS1)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.

Two kinds of sheet, told apart by the id:

**`scene_*`**: screens of the running game, nine a sheet, left to right. The small yellow line above a screen is its
number and the button pressed before it. The Japanese twin walked the same buttons, so its screens can be a few steps
earlier or later than the English ones: compare layout, not order. Here these are `ok`:
- 桝田, 省治, 五郎, すみれ and other names of the family in kanji or kana, with "-sama" after them: the test start uses the
  developers' own family, whose names are not text of the game. Its founder is 源太 (also inside technique names, "Void
  源太 Cut"), its other technique makers are ○○○, its clan gods 氏神 with a number: a real game has "Genta" and the names
  the player gave (checked in a real save). Any other Japanese is an issue;
- lettering in the pictures that is English but turned on its side, in brush letters or partly covered: "Nothing I
  Cannot Cut" in the weapon shop, "Itsuka" on her banner, "Human Body" and "Medicine is the Art of Compassion" at the
  apothecary, the sale banner behind the prices. Zoom in and turn it before you call it Japanese;
- a place on the world map: the brush name down the side is the whole name with the Japanese reading under the picture
  ("Oblivion Waterway", Bogaryusuido), or its first part with the rest there ("Soyokuin", Temple), ("Crimson Lotus", Shrine);
- menus, choices and Yes/No that start at the left of their window, and the photo studio's frame name at the left of its
  strip; the green highlight running on under the next word or ending inside a long one; the helper's head that points at
  a row touching the line above it, and the gold frame round a portrait touching the name under it;
- "detail view not toured" when the walk's other sheet or another walk opens it: item texts (`save_items`, `camp_items`,
  `menu_items_01`), a member's page (`save_status`, `camp_status`, `family_list_01`); the photo album has no photo to open;
- "Ayanokoji Goki's Bloodline" when saving over the old test save: a save keeps the title it was made with, and that one is
  older than the rule "given name first";
- "Top Heart: Fire" and the like left of the middle of their plate on the clan records;
- a line of the talk before staying in the lower window while a menu is open;
- the Sanskrit seed letters on battle banners, seals and the game-over screen; the "Alfa System" watermark; the game's own logo;
- a sentence still appearing letter by letter when the shot was taken; a black or half-faded shot; a screen that stays
  the same after a press;
- headings and plates that start at the left of their window (April, Settings, place names, House and Clan plates): the
  Japanese ones do too. A label the Japanese centres is an issue when ours is not;
- "Vig" and "Loy" on the member cards, "Atk", "Def" and "Spd" in narrow tables (docs/decisions.md D22, D23);
- the name plate of the bag or storehouse empty while an item is being moved; a window or a name plate that covers part
  of another ("Retreat", the first letters of the battle panel): the Japanese does the same;
- the element labels close to the left edge of the Aptitude panel, the bars that start under them;
- the status screen's third page: the arts stand over the whole row, each beside the icon of the gear it belongs to, under
  the headings "Gear" and "Arts" of both pages (a long art does not fit beside its gear);
- the battlefield breaking up into tiles, coloured or black, as a fight or a match begins: the game's own transition;
- arrows and shoulder-button marks touching a card or a list's last column (L1, R1, R2, the blue arrow): the original does too;
- the developers' battle set-up menu (`battle_setup`): no player can open it;
- a full-name window over the reward reel, whose own slots show the start of a long name; the "(Back)" row in a list;
- a one-word last line in a sentence with a name or number the game fills in: the break depends on it.

**`wall_*`**: every string of the game printed alone by a test program, each under its yellow id, in a plain window made
to fit it (the game's own windows are on the `scene_*` sheets and in a separate width check). No Japanese twin. Judge the
letters inside the window: cut or missing letters, garbage, a word broken in two, letters on top of each other, Japanese,
a misspelt word. Here these are `ok`:
- "Yoshimitsu" and "12" wherever the game would put a name, a word or a number, also twice in a row, in odd places, or
  joined to the next word;
- a literal %s, %d or %x: the game replaces it before it prints the string;
- how lines are broken, one-word last lines included: the wrap follows the placeholder's length here;
- 桝田 and 省治 as above; ☆ ★ ♪ ○ × and arrows;
- pieces of sentences and lone words: the game puts them together;
- grey or coloured text; dark letters that are hard to see on the brown window (they go on paper or pictures);
- blank space before, between or after words, and empty lines: cursors, icons and values go there;
- a window's frame, colour and height, and parts of the neighbouring windows at the edge of a crop;
- 源太 in "Void 源太 Cut" and "源太 Cleaver": the test family's name again;
- a word printed over a "Yoshimitsu" or "12" in a row with columns (ids FIELD_000774, FIELD_0008B0, CMDMOD2_00010C,
  CMDMOD2_000128, CMDMOD2_000148, KOSIN_00075C, YOSHI_0013C0, MAIN_017D94, BTL_00023C, GOZEN_000730, CMDMOD2_0000A8,
  MAIN_00914C): the game's values are shorter;
- the disclaimer TITLE_004E60 cut at the top: the game centres it on the whole screen, seen whole after the logos;
- anything about MAIN_017D94, labels that touch included: the developers' panel (DNA0, GRAW, LIMIT), no player can open it;
- a second, empty window under GOZEN_002C94; the developers' "Revive gods in dmap" (GOZEN_0034A4);
- Hayatori in a list of people's names (SCPS_100_046A38): only the spell 速鳥 is "Swift Bird"; and every romaji word on
  the `wall_reading` sheets (ids SCPS_100_05....): the game shows these readings in brackets after the English name;
- an empty window for GOZEN_000BDC, TITLE_00500C, DMAP7_087E64, DMAP9_087E84 and DMAP2_0888A0: they end by clearing it;
- ids starting with CMDMOD or BTL that list "Gunner Fire", "Boss Defeat", "Maiden 2" and the like: the developers' menus.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
