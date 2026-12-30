# Visual-QA brief for the stress sheets - Ore no Shikabane wo Koete Yuke (PS1)

These sheets come from a test disc, not the released one (`tools/tour.py --stress`): every weapon, armor, item and
manual is called "Octagonal Side-Sickle Spear" or "Mountain God Water Jar", the longest names there are, the family has the nine widest names the game
can give (surname "Shichihonmatsu" or as wide), and money and Devotion are 9999999. The question is only whether the
layout holds them.

## Judge
An `issue` is:
- a name, number or word cut off, running out of its window or off the screen, or drawn over other text so that either
  can't be read;
- a list row that takes two lines and pushes the rows below it out of place;
- garbage tiles, stray pixels across letters, Japanese text.

These are `ok`:
- the same item name in every row, also where the sentence around it makes no sense with it; kanji family names on a screen
  that reads the developers' test family from somewhere else (桝田, 省治, 花子, 次郎, 三郎, 四郎, 五郎, よしこ, 源太, also on the clan records), and ○○○ in names of arts;
- names in small or very small letters, or in two rows of tiny letters: that is how a long name is fitted;
- a sentence still appearing letter by letter; a black or half-faded shot; a screen that stays the same after a press;
- line breaks at odd places in dialogue, one-word last lines: the wrap follows the longest names here;
- "Vig" and "Loy" on the member cards (docs/decisions.md D23); the blue rectangle on the "Restoration Fund" banner, the
  gauges that start under Fire, Water, Air and Earth, and anything else the original does with short names too;
- the one-line header over an item's description ("name(reading)") cut to its end: the test name stands beside another
  item's reading there; the widest real pair is 264 px in a row of 288;
- "Matsubahiko" touching the name after it in the battle panel: it alone of 955 names is that wide;
- a reward reel whose slots show the start of a long name: once it settles, a window over it lists the names in full (D24);
- the developers' battle set-up menu (`battle_setup`, the first shots of `battle_spells`), which no player can open;
- 氏神 with a number, the clan gods of the test start; the game's own logo (俺の屍を越えてゆけ), the Sanskrit seal on the map;
- on the result screen after a match, Devotion and Money as counters of seven digits (0001499 after 9999999): the original's;
- the original does these too: the navigation arrow over a card's last digit, a map's brush name over a signpost, "FUJIY"
  on a photo frame, the pretend handwriting beside the mountain in the weapon shop's print and on the courtesan prints,
  a gap in "I'll settle for ... just for today" (the sum is only known in a real game);
- a window that covers part of another: the game stacks its windows; the background sale banner (`BIG SALE` / `ALL ITEMS` / `20% OFF`) behind the semi-transparent widened shop list is intentional (as in `docs/visual-qa-brief.md`).
- the gear page of the party's panel (four portraits, icons of a sword, armor, helm and ring), where the names push each
  other a row up: helm and ring share a row there, and the longest real pair fits it exactly.

Say for an issue: which screen (its number in the yellow line above it), which text, what is wrong.
