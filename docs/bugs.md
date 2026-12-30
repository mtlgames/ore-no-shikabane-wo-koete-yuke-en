# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2026-12-30 playtest - oreshika_en.cue sha1 363f769832f2
Evidence: `work/playtest/pt_newgame-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 7117b751746e: moved Back window x 24->30 in insert.WINDOWS; verified in verify_entry/f008700.png) step 0013-0016 - text - Name entry - L1 button icon overlaps the "B" in "Back" at the top-left of the surname entry screen - "[L1]Back"
- [x] (fixed in 7117b751746e: aligned nameentry.py grid columns to 16 px with {x:4*i}; verified cols 4 and 10 up/down -> ERXK in verify_entry2/final.png) step 0018-0024 - wording - Name entry - Pressing up or down on columns 4 or 10 (e.g., R, k, x) does not move between the two rows of the ABC/abc grid, whereas columns 0 and 1 (a/n, b/o) do - "ABC / abc grid"
- [x] (fixed in 7117b751746e: fixed prompt box width to 192 px at x 64..256 in entry.asm and shortened prompts to "Surname: " / "Given name: "; verified in verify_entry2/final.png) step 0033 - text - Name entry (given name) - "[L1]Back" overlaps the "Y" in "Your given name:" at the top-left - "BackYour given name:"

## 2026-12-30 playtest - oreshika_en.cue sha1 363f769832f2
Evidence: `work/playtest/pt_prologue-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 7117b751746e: split OPEN and BTL resident strings from swappable battle overlays in textbank.py OVERLAY_CUTS so OPEN_00077C is never packed into battle RAM; verified cold-boot Prologue past Shuten Palace through FMV in verify_prologue/sheet_2.png) step 0035 - blocker - Shuten Palace (prologue cutscene) - game crashes with exception (emulator paused at frame 13 after step 0035, pc 800E2EA4) right as Yuko stands behind Genta after his line - "After him!! Shuten Doji went..."
- [x] (fixed in 7117b751746e: reworded BTL_01DBC0 and all copies to "Joining <s>'s '<s>' in unison! Caster No. <n:0>!!" so the first <s> is the spell originator) step 0019 - text - battle (prologue) - wrong caster name when Genta joins Orin's unison casting (Orin started the unison in step 0018 and Genta gets the casting aura) - "Orin joins the unison casting of 'Fire Frenzy' as caster No. 2!!"
- [x] (waived: false alarm at sheet scale; zoomed crop_unison3.png confirms closing single quote is drawn in "Orin casts 'Fire Frenzy'!!") step 0019 - text - battle (prologue) - missing closing single quote after spell name - "Orin casts 'Fire Frenzy!! Casters in unison: 2, effect x3!!"

## 2026-12-30 playtest - oreshika_en.cue sha1 363f769832f2
Evidence: `work/playtest/pt_home_town-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: intentional per docs/decisions.md D15 and docs/visual-qa-brief.md; bars start behind element words as behind the original kanji) step 0014 - text - Status / Aptitude panel - element icons overlap the first letter of Fire, Water, Air, and Earth - "Fire / Water / Air / Earth"
- [x] (waived: intentional per docs/decisions.md D15 and docs/visual-qa-brief.md; same gene-bar layout as Aptitude panel) step 0029 - text - Rite of Union / God Genes screen - gene bars and element icons overlap the Fire, Water, Air, Earth labels in Maternal Genes and Paternal Genes - "Fire / Water / Air / Earth"
- [x] (fixed in 7117b751746e: changed KOSIN_000330 "Proceed" to "Go Ahead" to match MAIN_009908 and Itsuka's guide) step 0031 - wording - Rite of Union submenu - first option is labeled "Proceed" here, whereas Itsuka's explanation (step 0021) and the prior Union submenu (step 0024) call it "Go Ahead" - "Proceed"
- [x] (waived: original format string %s(%s) has no space before the reading bracket so long item names and readings fit on one line) step 0043 - wording - Items / Travel Bag description - missing space before parenthetical name - "Ebb Tide Amulet(Hikinami no Omamori)"
- [x] (waived: false alarm; gfx/out/screens/stereo.png confirms all four hanging signs are redrawn in English ("Stereo", "Jit", "M", "Ah") and partly occluded by Itsuka's hair/ribbons and the Settings window as in the original) step 0049-0050 - text - Home / Settings icon sprite - hanging signs held by Itsuka are partly untranslated or garbled: rightmost reads "Stereo", middle reads "Jit"/"Jik", and leftmost shows Japanese/unreadable characters - "● Stereo / ● Jit"

## 2026-12-30 playtest - oreshika_en.cue sha1 363f769832f2
Evidence: `work/playtest/pt_dungeon-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: original game behaviour; JP "{c14}に ダメージ!!" prints before the hit animation while numeric damage pops up over the target sprite) step 0028 - wording - battle log - battle attack announcement reads literally as "Damage to <target>!!" before the attack animation plays (`0028`, `0030`, `0039`, `0041`) - "Shirikodama Captain A attacks!! Damage to 三郎!!" / "次郎 attacks!! Damage to Enemy Front Row!!"
- [x] (fixed in 7117b751746e: added trailing period to BTL_01D024 and all copies -> "<s> hasn't learned any spells.") step 0034 - text - battle spell message - missing trailing period on empty spell list message - "次郎 hasn't learned any spells"

## 2026-12-30 playtest - oreshika_en.cue sha1 363f769832f2
Evidence: `work/playtest/pt_tournament-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: original game behaviour; JP "{c14}に ダメージ!!" has no number in the text box—damage numbers float over the target sprite) step 0016 - text - tournament battle - Damage number is missing from enemy attack message (HP dropped from 83 to 0 with no number shown) - "Ponto B attacks!! Damage to 省治!!"

## 2026-12-30 playtest - oreshika_en.cue sha1 363f769832f2
Evidence: `work/playtest/pt_ending-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: original game format; Genta/Orin use static strings while dynamic clan member memorial cards format a numeric %d month) step 0006-0007 - wording - Memorial cards - birth dates use numbered months ("Year 1017, Month 5 ~") instead of named months like Genta's card ("??? ~ December 1017") - "Year 1017, Month 5 ~"
