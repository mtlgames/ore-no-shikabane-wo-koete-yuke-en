# Glossary - Ore no Shikabane wo Koete Yuke

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
Table rows are enforced by `tools/batches.py check`; `/` separates accepted forms.

## Rulings (options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (-san, -sama, -dono, -chan). Name order: Western for people (given name first). Gods keep
  the order of the official English release (Inari no Kojiro, Raio Shishimaru): the first part is a title or place.
- Romanisation: official English names (*Oreshika: Tainted Bloodlines*) where they exist, else Hepburn without macrons;
  the particle ノ is a lower-case "no". Syllabic n takes an apostrophe before y only (Ken'yukai, Gan'yaku), never before a
  vowel (Kenichi, Aizenin). A person's own official spelling wins (Kenyu Horiuchi).
- Credits: English, Western name order.
- Abbreviations: full names and terms everywhere; the engine gives way first. HP and MP are the game's own words.
- Spelling: American. Classes, stats and shops are capitalised; oni, gods, heaven, spell, raid are not.

## Style rules
- Punctuation: 「」 -> "...", 『』 -> '...' for titles, item and spell names in messages, `…` -> `...`, ！？ -> `!?`, ！！ -> `!!` or `!`,
  ～ -> `~` only for a sung or teasing drawl, ・ -> a space or `/`, （） -> `( )`.
- Voices: `docs/style-reference.md`.
- Itsuka's catchphrase バーンとォ！ is always "with a BANG!" (or "BANG!" alone); it is her signature, never drop it.
- The game's title: *Ore no Shikabane wo Koete Yuke* in interface text and credits, "Oreshika" for 俺屍 / オレシカ. As a
  sentence somebody says: "Go forth, over my dead body."
- いつか + きっと together is a pun on Itsuka and Kitsuto: "someday, surely".

## Terms not enforced (too short or too common to check)
鬼 oni (singular and plural) | 神様 god, the gods | 天界 heaven, the heavens | 下界 the world below | 術 spell | 技 Mind (gene group), move | 心 Heart |
体 Body | 火 Fire | 水 Water | 風 Air (element), wind | 土 Earth | 一族 clan | 家 the <clan> house | 両 ryo (after the number) | 討伐 raid |
出撃 / 出陣 set out, Sortie (command) | 出撃隊 raiding party | 隊 party | 迷宮 labyrinth | 京 / 都 the capital | 帝 the Emperor | 併せ unison casting,
Unison (command) | 進言 proposal, advice | 蔵 storehouse | 術者 caster | 先祖 ancestor | 子孫 descendants | 遺伝子 genes | 素質 Aptitude |
名品 masterpiece | 祭り festival | 功 / 手柄 credit, deed | 退却 retreat | 棄権 withdraw | 才 years old, `1 yr` in tables | ヶ月 months, `3 mo` in tables |
代目 "Generation <n>" / "the <n> generation leader" never "<n>th" | 男 Male, man | 女 Female, woman | 前列 Front Row | 後列 Back Row

## Interface terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 体力 | HP / strength / health | | the stat is HP | |
| 技力 | MP | | | |
| 敏速 | Speed | | | |
| 健康度 | Vigor / health | | the stat is Vigor | Vigour |
| 忠誠心 / 忠誠度 / 忠心 | Loyalty | | | |
| 奉納点 | Devotion | | points paid to the gods | |
| 戦勝点 | Glory | | points won in battle | |
| 交神の儀 | Rite of Divine Union / Rite of Union | | | |
| 交神 | Union / Divine Union | | command | |
| 奥義 | Secret Art | | | |
| 当主 | Clan Leader / leader | | | |
| 討伐隊 | raiding party | | | |
| 短命の呪い | Curse of Ephemerality | | | |
| 種絶の呪い | Curse of Broken Lineage | | | |
| 携帯袋 | travel bag | | | |
| 復興 | Restoration / restor / rebuil | | | |
| 復興基金 | Restoration Fund | | | |
| 漢方薬屋 | herbalist | | | |
| 漢方薬 | herbal medicine / medicine / herbalist | | | |
| 武器屋 | weaponsmith | | | |
| 防具屋 | armorer | | | |
| 雑貨屋 | general store | | | |
| 装飾品屋 | jeweler | | | |
| 装飾品 | accessor / jewel | | | |
| 相場屋 | market broker / broker | | | |
| 幻灯屋 | photo studio / photographer | | | |
| 姿絵 | portrait | | | |
| 御前試合 | Imperial Tournament / tournament | | | |
| 選考試合 | Selection Tournament / tournament / selection | | | |
| 初陣 | first battle / First Raid | | "First Raid" in the names of the nine starting items | |
| 元服 | coming of age / come of age / comes of age / came of age | | | |
| 氏神 | clan god | | an ancestor raised to heaven | |
| 分社 | branch shrine | | | |
| 養子 | adopt / the house you want for the match | | adoption, adopted child; the phrase is for DUEL_06216C only, an adoption line the game reuses by mistake in a duel | |
| 指南書 | manual | | | |
| 反魂の儀 | Rite of Soul Return | | | |
| 当主ノ指輪 | Clan Leader's Ring | | | |
| 朱ノ首輪 | Vermilion Collar | | | |
| 氏神様 | clan god | | no -sama after a common noun | |
| 隊長 | captain | | leader of a raiding party; 当主 is the Clan Leader | |
| 実戦部隊 | fighting force / fighters | | | |
| 討伐強化月間 | Raid Campaign Month | | | |
| 公共部門 | Public Works | | | |
| 個人情報 | Profile | | command | |
| 最強装備 | Equip Best / strongest gear | | command | |
| 鬼録 | Oni Records | | | |
| 会心の一撃 | critical hit | | | |
| 姿絵屋 | portrait shop | | | |
| 恨み足 | Vengeful Leg | | | |
| 封印像 | Sealed Agara Statue / Sealed Statue | | | |
| 土偶器 | Clay Doll | | | |
| 胎の間 | Womb Chamber | | | |
| 三途の川 | Sanzu River | | | |
| 選抜試合 / 選考会 | Selection Tournament / tournament / selection / trials | | | |
| 千枚漬 | Senmaizuke | | pickle | |
| ヲロチ / オロチ | Orochi | | | |
| ダメージ | damage | | | |
| スロット | Slot | | memory card slot | |
| 剣士 | Fencer | | | |
| 薙刀士 | Halberdier | | | |
| 弓使い | Archer | | | |
| 槍使い | Lancer | | | |
| 拳法家 | Martial Artist | | | |
| 壊し屋 | Wrecker | | | |
| 大筒士 | Gunner | | | |
| 踊り屋 | Dancer | | | |

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| イツ花 | Itsuka | | F, housekeeper | |
| 黄川人 | Kitsuto | | M, ghost guide | Kitsuhito, Kikawabito |
| 朱点童子 | Shuten Doji | | | Shutendoji, Shuten-doji |
| 朱点 | Shuten | | | |
| 太照天昼子 | Taishoten Hiruko | | F, ruler of heaven | |
| 昼子 | Hiruko | | F | |
| 夕子 | Yuko | | F | |
| お輪 | Orin | | F, founder's mother | |
| 源太 | Genta | | M, founder's father; the reading field of his battle record says げんぞう, an error of the game: Genta there too (源蔵 Genzo is another name) | |
| お業 | Ogo | | F, winged maiden | |
| お紺 | Okon | | F, fox | |
| お夏 | Onatsu | | F, cat | |
| 真名姫 / 真名 | Manahime / Mana | | F, mermaid | |
| 捨丸 | Sutemaru | | M | |
| 阿朱羅 | Ashura | | final form | |
| 一ツ髪 | Hitsugami | | hair boss | |
| 二ツ髪 | Futsugami | | | |
| 三ツ髪 | Mitsugami | | | |
| 四ツ髪 | Yotsugami | | | |
| 五ツ髪 | Itsugami | | | |
| 六ツ髪 | Mutsugami | | | |
| 七ツ髪 | Nanatsugami | | | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 大江山 | Mt. Oe | | | Oeyama, Ooeyama |
| 朱点閣 | Shuten Palace | | the ogre's keep on Mt. Oe | |
| 九重楼 | Kujuro Tower / Kujuro | | nine-tiered tower | |
| 白骨城 | Hakkotsu Castle / Hakkotsu | | castle of bones, June to August | |
| 相翼院 | Soyokuin Temple / Soyokuin | | | |
| 天女の小宮 | Maiden's Shrine | | | |
| 鳥居千万宮 | Torii Senmangu Shrine / Torii Senmangu | | | |
| お稲荷御殿 | Inari Palace | | | |
| 紅蓮の祠 | Crimson Lotus Shrine / Crimson Lotus Feast | | the second form only on its numbered floors, Crimson Lotus Feast 1-14 | |
| 赤年の間 | Hall of Red Years | | | |
| 忘我流水道 | Oblivion Waterway | | | |
| 永久氷室 | Eternal Ice Cavern | | | |
| 親王鎮魂墓 | Tomb of the Prince / Prince's Tomb | | | |
| 金色館 | Golden Hall | | | |
| 地獄巡り | Hell Tour / tour of hell | | | |
| 賽の河原 | Sai Riverbank | | | |
| 氷雪針地獄 / 針地獄 | Hell of Needles / Frozen Hell of Needles | | | |
| 血の池地獄 | Hell of Blood | | | |
| 修羅の塔 | Tower of Shura | | | |

## Gods
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 黒鉄 右京 | Kurogane Ukyo | | official | |
| 黄黒天 吠丸 | Kokokuten Hoemaru | | hepburn | |
| 月喰い夜刀介 | Tsukikui Yatosuke | | hepburn | |
| 餅乃花 大吉 | Mochinohana Daikichi | | hepburn | |
| 阿狛・吽狛 | Akoma & Unkoma | | hepburn | |
| 木霊ノ寝太郎 | Kodama no Netaro | | hepburn | |
| 赤羽根天神 | Akabane Tenjin | | hepburn | |
| 万屋 玄亀 | Yorozuya Genki | | hepburn | |
| 不動 泰山 | Fudo Taizan | | hepburn | |
| 石猿 田衛門 | Ishizaru Denemon | | hepburn | |
| 焼津ノ若銛 | Yaidzu Wakamori | | official | |
| 稲荷ノ狐次郎 | Inari no Kojiro | | official | |
| 淀ノ蛇麻呂 | Yodo no Hebimaro | | hepburn | |
| 白浪 河太郎 | Shiranami Gataro | | hepburn | |
| 十六夜 伏丸 | Izayoi Fusemaru | | hepburn | |
| やたノ黒蝿 | Yata no Kurohae | | hepburn | |
| 金翔天 竜馬 | Kinshoten Tatsuma | | official | |
| 風馬 慎兵 | Fuma Shinpei | | hepburn | |
| 鳳 あすか | Otori Asuka | | hepburn | |
| 鎮守ノ福郎太 | Chinju no Fukurota | | hepburn | |
| 虚空坊 岩鼻 | Kokubo Iwahana | | hepburn | |
| 月光天 ヨミ | Gekkoten Yomi | | hepburn | |
| 鹿島 中竜 | Kashima Chutatsu | | official | |
| 天目 炎耳 | Amanome Enji | | hepburn | |
| 仙酔エビス | Sensui Ebisu | | hepburn | |
| 宇佐ノ茶々丸 | Usa no Chachamaru | | official | |
| 陰陽児 中 | Onmyoji Ataru | | hepburn | |
| 火車丸 | Kashamaru | | hepburn | |
| おぼろ 幻八 | Oboro Genpachi | | official | |
| 三ツ星 凶太 | Mitsuboshi Kyota | | hepburn | |
| 土々呂 震玄 | Dodoro Shingen | | official | |
| 日光天 トキ | Nikkoten Toki | | hepburn | |
| 熊祖権現 | Kumasogongen | | official | |
| 鳴神 小太郎 | Narugami Kotaro | | hepburn | |
| 七天斎 八起 | Shichitensai Hakki | | hepburn | |
| 氷ノ皇子 | Kori no Oji | | hepburn | |
| 雷王 獅子丸 | Raio Shishimaru | | official | |
| 太刀風 五郎 | Tachikaze Goro | | official | |
| 雷電 五郎 | Raiden Goro | | official | |
| 孔雀院 明美 | Kujakuin Akemi | | hepburn | |
| 嘗祭り 露彦 | Namematsuri Tsuyuhiko | | hepburn | |
| 崇良親王 | Agara Shinno | | hepburn | |
| 大隅 爆円 | Osumi Bakuen | | official | |
| タタラ 陣内 | Tatara Jinnai | | hepburn | |
| 根来ノ双角 | Negoro no Sokaku | | hepburn | |
| 光無ノ刑人 | Hinashi no Keito | | hepburn | |
| 火降り童子 | Hofuri Doji | | hepburn | |
| 梵ピン将軍 | Bonpin Shogun | | official | |
| 大江ノ捨丸 | Oe no Sutemaru | | hepburn | |
| 七枝 タケル | Nanaeda Takeru | | hepburn | |
| 愛染院 明丸 | Aizenin Akiramaru | | hepburn | |
| 八坂 牛頭丸 | Yasaka Gozumaru | | official | |
| 黒曜斎 影彦 | Kokuyosai Kagehiko | | hepburn | |
| 敦賀ノ真名姫 | Tsuruga no Manahime | | hepburn | |
| 美津乳姫 | Midzuchihime | | official | |
| 羽黒ノお小夜 | Haguro no Osayo | | hepburn | |
| 鳴かず弁天 | Nakazu Benten | | hepburn | |
| みどろ御前 | Midoro Gozen | | official | |
| 飛天ノ舞子 | Hiten no Maiko | | official | |
| お地母ノ木実 | Ochibo no Kimi | | hepburn | |
| 万珠院 紅子 | Manjuin Beniko | | hepburn | |
| 卜玉ノ壱与 | Uratama no Iyo | | hepburn | |
| ささらノお焔 | Sasara no Oen | | hepburn | |
| 春野 鈴女 | Haruno Suzume | | official | |
| 木曽ノ春菜 | Kiso no Haruna | | hepburn | |
| 福招き 美也 | Fukumaneki Miya | | official | |
| 二つ扇ノ前 | Futatsuogi no Mae | | hepburn | |
| 速瀬ノ流々 | Hayase no Ruru | | hepburn | |
| 六ツ花御前 | Mutsuhana Gozen | | hepburn | |
| 稲葉ノ美々卯 | Inaba no Mimyu | | hepburn | |
| 魂寄せ お蛍 | Tamayose Okei | | hepburn | |
| 東風吹姫 | Kochifukuhime | | hepburn | |
| 若草山 萌子 | Wakakusayama Moeko | | hepburn | |
| 陽炎ノ由良 | Kagero no Yura | | official | |
| 五月川 山女 | Satsukigawa Yamame | | hepburn | |
| 鳴門屋 渦女 | Narutoya Uzume | | hepburn | |
| 鏡国天 有寿 | Kyokokuten Arisu | | hepburn | |
| 風車ノお七 | Kazaguruma no Oshichi | | hepburn | |
| 白虫 お真由 | Shiramushi Omayu | | guess | |
| 月寒 お涼 | Tsukisamu Oryo | | hepburn | |
| 那由多ノお雫 | Nayuta no Oshizu | | hepburn | |
| 太照天 夕子 | Taishoten Yuko | | hepburn | |
| 伊吹の宮 静 | Ibuki no Miya Shizuka | | hepburn | |
| 土公ノ八雲 | Doku no Yakumo | | hepburn | |
| 九尾吊りお紺 | Kubitsuri Okon | | hepburn | |
| 泉源氏 お紋 | Sengenji Omon | | hepburn | |
| 茅宮 卑弥子 | Kayamiya Himiko | | hepburn | |
| 上諏訪 竜穂 | Kamisuwa Tatsuho | | hepburn | |
| 下諏訪 竜実 | Shimosuwa Tatsumi | | hepburn | |
| 野分の前 | Nowaki no Mae | | hepburn | |
| 百合唐 蝶子 | Yurikara Choko | | hepburn | |
| 百足 お銀 | Hyakuashi Ogin | | hepburn | |
| おぼろ 夢子 | Oboro Yumeko | | hepburn | |
| 芭蕉天 嵐子 | Bashoten Ranko | | hepburn | |
| 地蔵堂 円子 | Jizodo Maruko | | official | |
| 吉焼天 摩利 | Kisshoten Mari | | hepburn | |
| 水母ノくらら | Minamo no Kurara | | hepburn | |
| 八手ノお墨 | Yatsude no Osumi | | hepburn | |
| 印虎 ひかる | Indora no Hikaru | | hepburn | |
| 八葉院 蓮美 | Hachiyoin Hasumi | | hepburn | |
| 松葉ノお甲 | Matsuba no Oko | | official | |
| 片羽ノお業 | Kataha no Ogo | | hepburn | |
| 赤猫お夏 | Akaneko Onatsu | | official | |
| 常夜見 お風 | Tokoyomi Ofu | | hepburn | |
| 苗場ノ白雪姫 | Naeba no Shirayukihime | | hepburn | |
| 葦切 四夜子 | Ashikiri Shiyako | | hepburn | |
| 太照天 昼子 | Taishoten Hiruko | | official | |

## Spells
Named after a god: the god's name. Others: the meaning. Everyday words are listed below, not enforced.
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 花連火 | Fire Bloom | | | |
| 花乱火 | Fire Frenzy | | | |
| 七天爆 | Skyburst | | | |
| 業ノ火 | Karma Fire | | | |
| 火竜 | Fire Drake | | | |
| 鳳招来 | Call Phoenix | | | |
| 凰招来 | Call Firebird | | | |
| 二つ扇 | Twin Fans / Futatsuogi | | | |
| 輪ノ火 | Fire Ring | | | |
| 双火竜 | Twin Drakes | | | |
| 紅涙弾 | Red Tears | | | |
| 血火弾 | Bloodfire | | | |
| 赤地獄 | Red Hell | | | |
| お焔 | Oen | | | |
| 夏狂乱 | Mad Summer | | | |
| 不動明 | Fudomyo | | | |
| 太刀風 | Swordwind / Tachikaze | | | |
| 芭蕉嵐 | Palm Storm | | | |
| 怒槌丸 | Ikazuchimaru | | | |
| 印虎姫 | Indorahime | | | |
| 雷獅子 | Thunder Lion | | | |
| 暴れ石 | Wild Stones | | | |
| 牛頭丸 | Gozumaru | | | |
| 蛇麻呂 | Hebimaro | | | |
| 美津乳 | Midzuchi | | | |
| 華厳 | Kegon Falls | | | |
| 土々呂 | Dodoro | | | |
| 魔王陣 | Demon Ring | | | |
| 泉源氏 | Sengenji | | | |
| お雫 | Oshizu | | | |
| 円子 | Maruko | | | |
| 壱与姫 | Iyohime | | | |
| お地母 | Ochibo | | | |
| 卑弥子 | Himiko | | | |
| 魂託し | Soul Pledge | | | |
| 魂寄せ | Soul Call / Tamayose | | | |
| 魂捧げ | Soul Gift | | | |
| 萌子 | Moeko | | | |
| 梵ピン | Bonpin | | | |
| 矛錆び | Rust Spear | | | |
| 矛折り | Snap Spear | | | |
| 矛盗み | Steal Spear | | | |
| お甲 | Oko | | | |
| 盾削り | Shave Shield | | | |
| 盾穿ち | Pierce Shield | | | |
| 盾割り | Split Shield | | | |
| 火祭り | Fire Rite | | | |
| 水祭り | Water Rite | | | |
| 風祭り | Air Rite | | | |
| 土祭り | Earth Rite | | | |
| 白鏡 | White Mirror | | | |
| 黒鏡 | Dark Mirror | | | |
| 幻八 | Genpachi | | | |
| 仙酔酒 | Sage's Sake | | | |
| 速瀬 | Hayase | | | |
| 速鳥 | Swift Bird / Hayatori | | the spell is Swift Bird, the given name Hayatori | |
| 光無し | Lightless | | | |
| 寝太郎 | Netaro | | | |
| 常夜見 | Tokoyomi | | | |
| 汎用ダ | Generic Hit | | | |
| 汎用回 | Generic Heal | | | |
| 影縫い | Shadow Stitch | | | |
| 汎用技 | Generic Art | | | |

Spell names not enforced: 赤玉 Red Orb | 火車 Fire Wheel | 風車 Pinwheel | 雷電 Raiden | ツブテ Pebbles | 白浪 Shiranami | 真名姫 Manahime | 地鳴り Rumble | 春菜 Haruna | 武人 Warrior | 防人 Guardian | 石猿 Ishizaru | 太照天 Taishoten | 火葬 Cremation | 水葬 Water Burial | 風葬 Sky Burial | 土葬 Earth Burial | 夢子 Yumeko | 陽炎 Heat Haze | みどろ Midoro | 野分 Nowaki | くらら Kurara | 清水 Clear Water | 復活 Revive

## Words drawn in the pictures

Use these when text names a menu or a sign; the lettering itself is in `gfx/*.tsv`.

Command menu: 当主 Leader | 実戦 Combat | 師事 Lessons | 自習 Self-Study | 訓練 Training | 指導 Teaching | 予定 Schedule | 奥義 Arts | 武具 Gear |
道具 Items | 状態 Status | 切り替え Switch | 隊長 Captain | 討伐 Raid | 出撃 Sortie | 一族系図 Family Tree | 装備奥義 Gear & Arts
Records: 鬼録 Oni Records | 撃破鬼録 Oni Defeated | 宝物目録 Treasures | 成長 Growth | 行方不明 Missing
Shops: 甲冑 Mail | 兜 Helms | 帷子 Armor | 篭手 Gauntlets | 相場 Market | 復興基金 Restoration Fund
Title menu: 開始 Start | 序章 Prologue | 歴史 History | 養子 Adoption | 分社 Shrine (Branch Shrine in text)
Stat panels: 心 Heart | 技 Mind | 体 Body | 火 Fire | 水 Water | 風 Air | 土 Earth | 体力 HP | 技力 MP | 攻撃 Attack | 防御 Defense | 敏速 Speed |
健康 Vigor | 忠心 Loyalty | 戦勝 Glory | 修得 Goal | 現在 Now | 会心 Critical | 回復 Healing | 散弾 Scatter | 単発 Single Shot | 呪 Curse | 福 Luck

## Decisions from earlier batches
