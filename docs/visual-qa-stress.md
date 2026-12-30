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
  that reads the developers' test family from somewhere else (桝田, 省治, 花子, 次郎, 三郎, 源太), and ○○○ in names of arts;
- names in small or very small letters, or in two rows of tiny letters: that is how a long name is fitted;
- a sentence still appearing letter by letter; a black or half-faded shot; a screen that stays the same after a press;
- line breaks at odd places in dialogue, one-word last lines: the wrap follows the longest names here;
- "Vig" and "Loy" on the member cards (docs/decisions.md D23); the blue rectangle on the "Restoration Fund" banner, the
  gauges that start under Fire, Water, Air and Earth, and anything else the original does with short names too;
- the one-line header over an item's description ("name(reading)") cut to its end: the test name stands beside another
  item's reading there; the widest real pair is 264 px in a row of 288;
- "Matsubahiko" touching the name after it in the battle panel: it alone of 955 names is that wide;
- a window that covers part of another: the game stacks its windows.
- the gear page of the party's panel (four portraits, icons of a sword, armor, helm and ring), where the names push each
  other a row up: helm and ring share a row there, and the longest real pair fits it exactly.

Say for an issue: which screen (its number in the yellow line above it), which text, what is wrong.
