# Jidai Japanese: Historical & Samurai Vocabulary for Anime Watchers

A free, open-source Anki deck of **186 words** you keep hearing in anime set in historical or fantasy Japan (samurai shows, jidaigeki, *Demon Slayer*, *Rurouni Kenshin* and the like): 拙者, 〜でござる, 殿, 浪人, 幕府, 切腹, 鬼, 陰陽師 and more. Most beginner decks skip these words.

150 of the cards also teach a short, sourced piece of the history or culture behind the word, so you pick up Japanese history while you learn vocabulary. The other 36 are plain vocabulary cards (御意, 左様, 覚悟, 峰打ち, …) with a JMdict meaning and an example sentence; they carry no history note because no source clearly supports one.

| Front | Back | Back (dark mode) |
|---|---|---|
| ![Card front](docs/images/front-light.png) | ![Card back](docs/images/back-light.png) | ![Card back, dark mode](docs/images/back-dark.png) |

| Era card (dark mode) | Vocabulary-only card |
|---|---|
| ![Era card, dark mode](docs/images/era-dark.png) | ![Vocabulary card](docs/images/vocab-light.png) |

## Who it's for

Learners who already know kana and some basic Japanese, watch historical or fantasy anime, and want to understand words like 貴様, 下克上 or 天下統一 when they come up. It doesn't replace a core deck; it's an add-on to one.

## What's on a card

* **Front:** the word only (no furigana).
* **Back:** the word with per-kanji furigana (from JmdictFurigana), meaning, a 1–2 sentence **History** note (on history/culture cards), an optional **In anime** line, an example sentence, and a link to the source article.

The **In anime** line is about *usage*, not history. It flags places where anime convention differs from the historical record, for example ninja shown as assassins, or 〜でござる as a "samurai voice".

## Accuracy: where everything comes from

This deck is built to be checked.

* **Readings and meanings** come from [JMdict](https://www.edrdg.org/wiki/index.php/JMdict-EDRDG_Dictionary_Project) (EDRDG), downloaded from the official file. The build generates the Meaning field from the selected JMdict senses, so no meaning is typed by hand. The build **fails** if a headword/reading pair doesn't exist in JMdict.
* **History notes** (where present) are short paraphrases of the English Wikipedia article linked on each card. Every note has one or more **verbatim evidence quotes** in `data/cards.yaml`, and the build **fails** unless each quote is actually in the article text (at a recorded revision). Anything uncertain or disputed was left out, or the card says it is disputed. Words with no clear source get a vocabulary-only card instead of an unsupported note. Examples: the 士農工商 "four classes" hierarchy, and the start dates of the Kamakura and Sengoku periods.
* **Example sentences** come from [Tatoeba](https://tatoeba.org) (with sentence IDs) when a good one exists. Otherwise there is a short original sentence, clearly marked *"Original sentence written for this deck"*. No lines are quoted from real anime.
* **[REVIEW.md](REVIEW.md)** lists every card with its meaning, note, evidence quotes, source revision and example, so you can audit the whole deck in one read.

## Categories

Each category is a tag, so you can study one topic at a time (Browse → filter by tag, or create a Filtered Deck with `tag:Jidai::5_Supernatural`).

| Tag | Category | Cards | Examples |
|---|---|---|---|
| `Jidai::1_Speech` | Archaic speech & pronouns | 32 | 拙者, 某, 貴様, そなた, 儂, でござる, じゃ, 御意, 左様, 忝い, 頼もう |
| `Jidai::2_People` | Titles, ranks & people | 42 | 将軍, 大名, 家老, 侍, 浪人, 忍者, くノ一, 殿, 姫, 新選組, 家臣, 剣豪 |
| `Jidai::3_Society` | Government & society | 30 | 幕府, 藩, 朝廷, 天下, 参勤交代, 鎖国, 切腹, 武士道, 下克上, 廃刀令 |
| `Jidai::4_Combat` | Weapons, armor & combat | 32 | 刀, 太刀, 脇差, 鞘, 鎧, 槍, 薙刀, 居合, 斬る, 覚悟, 峰打ち, 仇討ち |
| `Jidai::5_Supernatural` | Religion & the supernatural | 32 | 鬼, 妖怪, 神社, 巫女, 陰陽師, 式神, 結界, 祟り, 呪術, 成仏 |
| `Jidai::6_Eras` | Historical eras (時代) | 18 | 縄文 → 令和: dates, summary and key terms for each era |

There are also era tags (`Jidai::Era::11_Edo`, `Jidai::Era::13_Taisho`, …), plus `Jidai::Has_anime_note`, `Jidai::Original_example` and `Jidai::Vocab_only` (cards without a history note).

## How to import

1. Install [Anki](https://apps.ankiweb.net/) (desktop), [AnkiDroid](https://play.google.com/store/apps/details?id=com.ichi2.anki) or AnkiMobile.
2. Download **[`dist/Jidai-Japanese.apkg`](dist/Jidai-Japanese.apkg)**.
3. Desktop: *File → Import* and choose the file. AnkiDroid: *⋮ → Import*. AnkiMobile: open the file from Files/Safari.

Cards work in light and dark mode on desktop Anki, AnkiDroid and AnkiMobile. Text is marked `lang="ja"` with a Japanese font fallback list, so Android shows Japanese glyphs (not Chinese variants).

**Updating:** each note's ID comes from its headword, so importing a newer version updates your existing cards instead of duplicating them, and your review history is kept.

## Found a mistake?

Please [open an issue](https://github.com/sumirelabs/jidai-japanese/issues/new) with the word, what's wrong, and a source if you have one. Corrections to readings, meanings, notes or examples are very welcome. This deck lives or dies by its accuracy.

## Building it yourself

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip
python scripts/fetch_sources.py     # downloads JMdict, JmdictFurigana, Tatoeba exports and the cited Wikipedia articles into cache/
python scripts/build.py             # validates, then writes dist/Jidai-Japanese.apkg and REVIEW.md
python scripts/validate.py          # validation only
python scripts/render_previews.py   # optional: docs/images/*.png (needs Chrome or Edge)
```

`data/cards.yaml` is the single source of truth; its header documents every field. To fix or add a card, edit the YAML, add evidence quotes from the source article, and run the build. The validator lists every problem it finds and exits non-zero:
headword/reading not in JMdict, sense out of range, missing example, a history note without a source, evidence quote not in the article, redirecting source URL, Tatoeba text/ID mismatch, notes longer than two sentences, missing fields, duplicate headwords.

## Changes

See [CHANGELOG.md](CHANGELOG.md).

## Credits

* **JMdict**: Electronic Dictionary Research and Development Group (EDRDG), CC BY-SA 4.0. Used in conformity with the [EDRDG licence](https://www.edrdg.org/edrdg/licence.html).
* **JmdictFurigana**: [Doublevil/JmdictFurigana](https://github.com/Doublevil/JmdictFurigana), per-kanji furigana, distributed under the same licence as JMdict (CC BY-SA). Release 2.3.1+2026-11-25.
* **Wikipedia**: English Wikipedia contributors, CC BY-SA 4.0. Every source article and revision is listed in REVIEW.md.
* **Tatoeba**: Tatoeba contributors, CC BY 2.0 FR. Sentence IDs are on each card.
* Built with [genanki](https://github.com/kerrickstaley/genanki).

## License

[CC BY-SA 4.0](LICENSE). You may share and adapt the deck, including commercially, as long as you give credit and share your changes under the same license. See [LICENSE](LICENSE) for the full text and third-party attributions.

---

Made by the developer of [Ukimoji](https://play.google.com/store/apps/details?id=com.sumirelabs.ukimoji).
