"""Build dist/Jidai-Japanese.apkg and REVIEW.md from data/cards.yaml.

Validation runs first; the build aborts if anything fails.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import html
import sys
from collections import Counter
from pathlib import Path

import genanki

from common import (CATEGORIES, ERAS, ROOT, also_read_html, esc, furigana, jmdict, load_cards,
                    meaning_html, meaning_plain, wiki_record)
from validate import validate

VERSION = "1.1.2"
DECK_NAME = "Jidai Japanese: Historical & Samurai Vocabulary"
DECK_ID = 1912874230          # never change: keeps the deck identity for updates
MODEL_ID = 1912874231         # never change: keeps the note type identity
GUID_NAMESPACE = "jidai-japanese"
TEMPLATES = ROOT / "templates"
DIST = ROOT / "dist"

FIELDS = ["Word", "Reading", "Meaning", "Category", "Era", "HistoryNote", "AnimeNote",
          "ExampleJP", "ExampleEN", "ExampleSource", "SourceURL"]


def guid(card: dict) -> str:
    """Stable note GUID derived from the headword (or an explicit guid_key)."""
    return genanki.guid_for(GUID_NAMESPACE, card.get("guid_key") or card["word"])


def model() -> genanki.Model:
    return genanki.Model(
        MODEL_ID,
        "Jidai Japanese",
        fields=[{"name": f} for f in FIELDS],
        templates=[{
            "name": "Recognition",
            "qfmt": (TEMPLATES / "front.html").read_text(encoding="utf-8"),
            "afmt": (TEMPLATES / "back.html").read_text(encoding="utf-8"),
        }],
        css=(TEMPLATES / "style.css").read_text(encoding="utf-8"),
        sort_field_index=0,
    )


def example_source_html(ex: dict) -> str:
    if "tatoeba" in ex:
        j, e = ex["tatoeba"]
        return (f'Tatoeba <a href="https://tatoeba.org/en/sentences/show/{j}">#{j}</a> / '
                f'<a href="https://tatoeba.org/en/sentences/show/{e}">#{e}</a> (CC BY 2.0 FR)')
    return "Original sentence written for this deck"


def history_html(card: dict, jd: dict) -> str:
    if not card.get("note"):
        return ""
    out = esc(card["note"])
    if card["category"] == "eras":
        out = f"<b>{esc(card['dates'])}.</b> " + out
        terms = []
        for kt in card["key_terms"]:
            terms.append(f"<b>{esc(kt['word'])}</b> ({esc(kt['reading'])}) {esc(kt['gloss'])}")
        out += '<div class="keyterms">Key terms: ' + " · ".join(terms) + "</div>"
    return out


def source_html(card: dict) -> str:
    items = []
    if card.get("source"):
        rec = wiki_record(card["source"])
        title = rec["title"] if rec else card["source"]
        items.append(f'Source: <a href="{html.escape(card["source"])}">Wikipedia: {esc(title)}</a>')
        items.append("CC BY-SA 4.0")
    items.append("Dictionary: JMdict/EDRDG")
    return " · ".join(f'<span class="src-item">{i}</span>' for i in items)


def fields_for(card: dict, jd: dict) -> list[str]:
    entry = jd["entries"][card["jmdict"]]
    ex = card["example"]
    return [
        esc(card["word"]),
        esc(furigana(card["word"], card["reading"])),
        meaning_html(entry, card["senses"], strip_dates=card["category"] == "eras",
                     hide_info=card.get("hide_info", False)) + also_read_html(card),
        CATEGORIES[card["category"]][0],
        esc(", ".join(ERAS[e][0] for e in card.get("eras", []) or [])),
        history_html(card, jd),
        esc(card.get("anime") or ""),
        esc(ex["jp"]),
        esc(ex["en"]),
        example_source_html(ex),
        source_html(card),
    ]


def tags_for(card: dict) -> list[str]:
    tags = [CATEGORIES[card["category"]][1]]
    for e in card.get("eras", []) or []:
        tags.append("Jidai::Era::" + ERAS[e][1])
    if card.get("anime"):
        tags.append("Jidai::Has_anime_note")
    if not card.get("note"):
        tags.append("Jidai::Vocab_only")
    if "tatoeba" not in card["example"]:
        tags.append("Jidai::Original_example")
    return tags


def sorted_cards(cards):
    order = list(CATEGORIES)
    return sorted(cards, key=lambda c: order.index(c["category"]))  # stable within category


def build_apkg(cards, jd) -> Path:
    m = model()
    deck = genanki.Deck(DECK_ID, DECK_NAME, description=(
        "Historical & samurai vocabulary for anime watchers, with a short sourced history note on every card. "
        f"v{VERSION}. Readings/meanings: JMdict (EDRDG, CC BY-SA 4.0). Notes: English Wikipedia (CC BY-SA 4.0). "
        "Examples: Tatoeba (CC BY 2.0 FR) or marked original. Deck license: CC BY-SA 4.0. "
        'Report mistakes: <a href="https://github.com/sumirelabs/jidai-japanese/issues">GitHub issues</a>.'))
    for c in sorted_cards(cards):
        deck.add_note(genanki.Note(model=m, fields=fields_for(c, jd), tags=tags_for(c), guid=guid(c)))
    DIST.mkdir(exist_ok=True)
    out = DIST / "Jidai-Japanese.apkg"
    genanki.Package(deck).write_to_file(out)
    return out


def md(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def build_review(cards, jd) -> Path:
    counts = Counter(c["category"] for c in cards)
    lines = [
        "# REVIEW: every card in Jidai Japanese v" + VERSION, "",
        "Generated by `scripts/build.py` from `data/cards.yaml`. Do not edit by hand.", "",
        f"* JMdict version: {jd['created']} (meanings below are copied verbatim from the listed JMdict senses)",
        "* **Evidence** = verbatim quote(s) from the Wikipedia article (at the cached revision) that support the note. "
        "`scripts/validate.py` checks each one against the article text.",
        "* Example source `original` = written for this deck (no suitable Tatoeba sentence).",
        "* Vocabulary cards have no history note; they are tagged `Jidai::Vocab_only`.", "",
        "| Category | Cards |", "|---|---|",
    ]
    for k, (name, _) in CATEGORIES.items():
        lines.append(f"| {name} | {counts[k]} |")
    lines.append(f"| **Total** | **{len(cards)}** |")
    n = 0
    for k, (name, _) in CATEGORIES.items():
        lines += ["", f"## {name}", ""]
        for c in [c for c in cards if c["category"] == k]:
            n += 1
            entry = jd["entries"][c["jmdict"]]
            rec = wiki_record(c["source"]) if c.get("source") else None
            ex = c["example"]
            exsrc = (f"Tatoeba #{ex['tatoeba'][0]} / #{ex['tatoeba'][1]}" if "tatoeba" in ex else "original")
            lines += [
                f"### {n}. {c['word']} ({c['reading']})", "",
                f"* **Meaning (JMdict {c['jmdict']}, sense {', '.join(map(str, c['senses']))}):** {md(meaning_plain(entry, c['senses'], c['category'] == 'eras', c.get('hide_info', False)))}",
            ]
            for a in c.get("also_read") or []:
                lines.append(f"* **Also read:** {a['reading']} ({a['romaji']}) {a['label']} (JMdict {a['jmdict']})")
            if c.get("hide_info"):
                lines.append("* JMdict sense notes hidden on this card (`hide_info`)")
            if c.get("eras"):
                lines.append(f"* **Era:** {', '.join(ERAS[e][0] for e in c['eras'])}")
            if k == "eras":
                lines.append(f"* **Dates:** {c['dates']}")
                lines.append("* **Key terms:** " + "; ".join(
                    f"{t['word']} ({t['reading']}, JMdict {t['jmdict']}) {t['gloss']}" for t in c["key_terms"]))
            if c.get("note"):
                lines.append(f"* **History note:** {md(c['note'])}")
                for q in c["evidence"]:
                    lines.append(f"  * Evidence: \"{md(q)}\"")
                lines.append(f"* **Source:** [{rec['title']}]({c['source']}) (revision {rec['revid']})")
            else:
                lines.append("* **History note:** none (vocabulary card)")
            if c.get("anime"):
                lines.append(f"* **In anime (usage):** {md(c['anime'])}")
                if c.get("anime_source"):
                    for q in c.get("anime_evidence", []):
                        lines.append(f"  * Evidence ({c['anime_source']}): \"{md(q)}\"")
            lines.append(f"* **Example:** {ex['jp']} / {md(ex['en'])} ({exsrc})")
            lines.append("")
    out = ROOT / "REVIEW.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    cards = load_cards()
    if validate(cards):
        sys.exit("Build aborted: validation failed.")
    jd = jmdict.load()
    apkg = build_apkg(cards, jd)
    review = build_review(cards, jd)
    print(f"Wrote {apkg.relative_to(ROOT)} ({len(cards)} notes) and {review.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
