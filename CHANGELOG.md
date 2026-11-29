# Changelog

## 1.1.2 (2026-11-29)

* でござる: note now says ござる is the **polite (keigo)** counterpart of ある (was "honorific"). Added the article's keigo definition as evidence; the article's verb table lists ござる with the irregular keigo verbs.
* 忍び: new example where 忍び means a ninja (忍びの者が城に入った。, original); the old one used the different verb 忍び込む.
* おふだ: example now writes おふだ in kana, since お札 is usually read おさつ (banknote).
* 弓: removed JMdict's "(ゆ is usu. a prefix)" from the displayed meaning. It refers to a reading the card doesn't show. New per-card `hide_info` option.
* 何奴: added "Also read どいつ (doitsu) in modern speech." New per-card `also_read` option; the validator checks the reading is a valid reading of the same headword in the cited JMdict entry (どいつ: JMdict 1189210).
* Romanization made consistent. Style: modified Hepburn (n before b/p/m, macrons on long vowels), except words established in English (shogun, daimyo, Kyoto, Tokyo). Changes: Kammu → Kanmu (Heian card), Kampaku → Kanpaku (関白, 摂政, 太閤 cards), shōgun → shogun (Kamakura card), ronin → rōnin and yokai → yōkai in example translations. Evidence quotes are verbatim from Wikipedia and keep its spelling. Tatoeba translations are left as published.

## 1.1.1 (2026-11-29)

* **Per-kanji furigana** from [JmdictFurigana](https://github.com/Doublevil/JmdictFurigana) (release 2.3.1+2026-11-25, same licence as JMdict, CC BY-SA; attribution added to README and LICENSE), e.g. 昭[しょう]和[わ]時[じ]代[だい]. 170 of 186 cards use the dataset. Jukujikun words such as 花魁, 太刀 and 巫女 correctly keep one ruby over the whole word. Five words not in the dataset with this reading fall back to whole-word ruby: 陰陽師, 陰陽道, 奈良時代, 安土桃山時代, 曲者. All ruby is now centred (`ruby-align: center`, no letter-spacing) instead of stretched across the word.
* Back of card: removed the grey reading line under the word, because the ruby already shows the reading.
* Meanings: glosses that differ only by macrons are merged, keeping the macron spelling ("Shōwa period; Showa period" → "Shōwa period"). On era cards, JMdict's dates are now stripped before this comparison.
* Footer: each attribution item stays on one line ("JMdict/EDRDG" no longer breaks mid-word); lines wrap only between items.
* Checked そなた's "(also written as 汝)": JMdict entry 2869001 lists 汝 as a spelling of そなた, so the note stays.
* Preview images re-rendered.

## 1.1.0 (2026-11-29)

* **History notes are now optional.** The "every card needs a Wikipedia-sourced note" rule applies to history/culture notes, not plain vocabulary. Any note that *is* present must still have a source and verbatim evidence quotes that the build checks against the article. Era cards always have a note.
* **36 new vocabulary cards** (JMdict meaning + example, no history note), tagged `Jidai::Vocab_only`:
  * Speech: 御意, 左様, 承知, 候, 忝い, 天晴れ, 何奴, 曲者, 頼もう, 無礼者, 貴殿
  * People: 若様, 弟子, 家臣, 家来, 主君, 剣豪, 用心棒, 隠密, 帝
  * Society: 天下, 年貢, 領地
  * Combat: 討つ, 斬る, 成敗, 覚悟, 果たし合い, 抜刀, 峰打ち, 合戦
  * Supernatural: 霊, 魂, 成仏, 鬼門, 呪術
* Card back template: the History section is hidden when a card has no note. Anki may ask to confirm the note-type change when you import over 1.0.0; existing cards and review history are kept.
* Total: 186 cards (speech 32, people 42, society 30, combat 32, supernatural 32, eras 18).

## 1.0.0 (2026-11-29)

* First release: 150 cards, each with a Wikipedia-sourced history note, JMdict meanings, and Tatoeba or original example sentences.
