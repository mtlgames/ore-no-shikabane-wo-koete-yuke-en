# Synopsis (full spoilers, for translators and reviewers)

Row ids in the script are the evidence; background from the Japanese and English Wikipedia pages is marked [W].

## Traps to keep in mind
- **Don't leak.** Early lines hint at Kitsuto's guilt, Itsuka's link to Hiruko, Orin's godhood and Ogo as the mother of
  "those siblings". Keep a hint as vague as the Japanese, never clearer and never wrong.
- **File order isn't playback order.** Most modules store a scene's lines last-first. The chapter files are in the order
  the game plays them (`docs/re/scenes.md`); a list of ids or an old batch file is not.
- `あの子` in boss lines is usually Kitsuto (he) or Hiruko (she). "Mother" said by Kitsuto in the last dungeon is Orin (his
  aunt); in the DINTER movie story it is Ogo.
- いつか + きっと = Itsuka + Kitsuto: "someday, surely" (DEVMOD_003538, DEVMOD_006B24).
- 朱点童子 in the wide sense is a child of god and human who can surpass the gods. There are three: Kitsuto, Hiruko and the
  clan's founder.
- Orin talks rough and is the hero's mother. Kujakuin Akemi is male.
- The player's clan leader never speaks. Clan members speak only on their deathbeds (MAIN2).

## Story
1. **Prologue.** Oni ruin the capital. Genta and Orin storm the Shuten Palace on Mt. Oe. Genta pities a captive young
   woman; Shuten Doji is hiding inside her and kills him. Orin gives herself up so that their stolen baby lives. The ogre
   keeps his word but lays two curses on the baby: a life of about two years, and no children with humans.
2. **The clan.** Hiruko, ruler of heaven, offers the child a way: children with the gods. Itsuka, a cheerful girl sent from
   heaven, runs the house. The clan raids the labyrinths around the capital, generation after generation. A bodiless boy,
   Kitsuto, turns up in the labyrinths, teaches fighting, tells each place's sad story and says the same ogre cursed him.
3. **Mt. Oe** (open in November and December). The clan kills the ogre. He was a living seal: the gods had locked the real
   Shuten Doji, Kitsuto, inside him. Kitsuto walks free, and thanks them.
4. **After.** Three more labyrinths open. Kitsuto, now the enemy, hides his seven hairs (Hitsugami to Nanatsugami) in the
   labyrinths; beating all seven opens his "garden", the Hell Tour.
5. **Hell Tour.** At its top Kitsuto shows "our mother": Orin, captive since the prologue. She meets her descendants. He
   dares them to kill their own ancestor to reach him.
6. **Ending.** He merges with Orin as Ashura. She tells them to strike. They win; Orin, a goddess again, carries Kitsuto,
   reborn as a baby, back to his mother. The curses are gone.

**Behind it:** the winged maiden Ogo loved a human and had two children on Mt. Oe, Hiruko and her little brother Kitsuto. The
Emperor wanted the maiden; Oe no Sutemaru's men, dressed as women with drugged sake, burned the town. Ogo gave herself up,
was shown in a freak show and killed. Baby Kitsuto was found by childless Okon (he brought her lottery luck; her husband ran off
with the money; she tried to strangle the baby and hanged herself), then by the ice god Kori no Oji, who fed him his own
blood, then nursed by the mermaid Manahime. He turned on mankind; the gods sealed him in the ogre. Hiruko was
raised in heaven by Taishoten Yuko, became its ruler and planned the clan as a weapon against her brother.

## Who is who
| Name | Sex | Role |
|---|---|---|
| Itsuka イツ花 | F | the clan's housekeeper and guide; secretly Hiruko's mortal body with a scrap of her soul |
| Kitsuto 黄川人 | M, says ボク, looks androgynous | ghost guide, then the real Shuten Doji |
| Shuten Doji 朱点童子 (ogre) | M | three-horned oni chief; a vessel that wants to be killed |
| Hiruko 太照天 昼子 | F | ruler of heaven, Kitsuto's elder sister |
| Yuko 太照天 夕子 | F | former ruler, Hiruko's foster mother |
| Genta 源太 / Orin お輪 | M / F | the founder's parents; Orin is a goddess, Ogo's elder twin [W] |
| Ogo 片羽ノお業 | F | vengeful winged maiden of Soyokuin, mother of Hiruko and Kitsuto |
| Okon 九尾吊りお紺 | F | fox boss of Torii Senmangu, once human, Kitsuto's first foster mother |
| Kori no Oji 氷ノ皇子 | M | ice god, Kitsuto's foster father |
| Manahime 敦賀ノ真名姫 | F | mermaid of the Oblivion Waterway |
| Onatsu 赤猫お夏 | F | cat boss, an exiled arsonist god |
| Oe no Sutemaru 大江ノ捨丸 | M | undead soldier of Hakkotsu Castle |
| Agara Shinno 崇良親王 | M | prince buried alive by his brother the Emperor |
| Tachikaze Goro, Raiden Goro | M | gods of the Kujuro Tower, jailed for giving humans wind and fire |

# Chapters for the story pass

The specs of a chapter follow the story; the evidence for chapters 13 to 17 and 25 is in `docs/re/scenes.md`.

## 01 Prologue on Mt. Oe
scripts: OPEN:748-C00
## 02 The movie: Shuten Doji and Orin
scripts: OPEN:0-748
## 03 The new game and Hiruko's oracle
scripts: SCPS_100:A9500-BD400 TITLE:0-350 TITLE:51C-F58 TITLE:3CF0-5100
## 04 Itsuka's guide, first part
scripts: MAIN:0-2800
## 05 Itsuka's guide, second part
scripts: MAIN:2800-4E00
## 06 Itsuka's guide, third part
scripts: MAIN:4E00-7CA8
## 07 Months at the house
scripts: MAIN:7CA8-9C00
## 08 Shops, festivals and the Restoration
scripts: MAIN:9C00-D404
## 09 Itsuka's talks and the lessons
scripts: MAIN:10114-12000
## 10 Births and training
scripts: MAIN:12000-14800
## 11 Advice and everyday life
scripts: MAIN:14800-17600
## 12 News of the capital
scripts: MAIN:17600-1A800 MAIN:B3000-B3100
## 13 Kitsuto appears, his lessons, Ogo and the two Goros
scripts: DEVMOD:34F4-4250 DEVMOD:2DEC-3000 DEVMOD:6FC8-6FD0 DEVMOD:6D70-6F70 DEVMOD:2B90-2CD0 DEVMOD:4BA8-4BB0 DEVMOD:29B0-2B90 DEVMOD:5100-5450 DEVMOD:4BCC-4C28
## 14 Okon, Sutemaru, the ogre on Mt. Oe and Kitsuto's release
scripts: DEVMOD:2190-2590 DEVMOD:47E0-4B80 DEVMOD:1CEC-2000 DEVMOD:59CC-5B10 DEVMOD:5498-54B0 DEVMOD:3024-34F4 DEVMOD:75E8-7610 DEVMOD:6FD8-75B0 DINTER:0-3FC
## 15 After the release: Ogo, the Goros and Sutemaru again, then Manahime and Kori no Oji
scripts: DEVMOD:2D08-2DEC DEVMOD:6A44-6D70 DEVMOD:4DA0-5100 DEVMOD:4C30-4DA0 DEVMOD:204C-2190 DEVMOD:1B48-1CEC DEVMOD:570C-5830 DEVMOD:5830-59CC DEVMOD:5588-570C DEVMOD:54B8-5588 DEVMOD:2778-29B0 DEVMOD:62C8-6A44 DEVMOD:25C0-2778 DEVMOD:5B40-62C8
## 16 Onatsu, Agara Shinno and what Kitsuto tells the clan
scripts: DEVMOD:18F0-1B48 DEVMOD:4294-46D0 DEVMOD:15E0-18F0 DEVMOD:46E8-47E0 DEVMOD:14-13F8
## 17 The Sanzu River, the Hell Tour and the last battle
scripts: DEVMOD:7724-7910 DEVMOD:13F8-15E0 DEVMOD:7620-7724 DEVMOD:794C-8660 DEVMOD
## 18 Deathbeds, first part
scripts: MAIN2:0-7E00
## 19 Deathbeds, second part
scripts: MAIN2:7E00-9400
## 20 Deathbeds, third part and the clan history
scripts: MAIN2:9400-C000
## 21 Union, records and albums
scripts: KOSIN INFO
## 22 Adoption and branch shrines
scripts: YOSHI
## 23 The Emperor's tournament
scripts: GOZEN:65000-67000 DUEL:61F00-64000
## 24 Raids, commands and signs
scripts: CMDMOD CMDMOD2 FIELD:0-700 TOWN DMAP1:87D00-89000 DMAP2 DMAP3 DMAP4 DMAP5 DMAP6 DMAP7 DMAP8 DMAP9
## 25 The last battle and the ending
scripts: DINTER:3FC-1000 END:0-4C8 END:768-7E4 END:4C8-768

## 26. Battle messages, enemies and duels
scripts: BTL DUEL:0-61F00 DMAP1:0-87D00 FIELD:700-10000 OPEN:C00-100000 GOZEN

## 27. Names to pick from and the name entry
scripts: TITLE:350-51C MAIN:D404-10114 MAIN:B1000-B2000

## 28. Items and gear
scripts: SCPS_100:0-6000

## 29. Gods, status words and place names
scripts: SCPS_100:6000-45000

## 30. Spells, gear effects and system words
scripts: SCPS_100:45000-A9500 SCPS_100:BD400-100000

## 31. Staff
scripts: END:7E4-10000
