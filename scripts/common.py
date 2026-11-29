"""Shared helpers for validate.py / build.py."""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "cards.yaml"
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fetch_sources  # noqa: E402
import jmdict  # noqa: E402
import tatoeba  # noqa: E402

# Order matters: it is the order cards appear in the deck and in REVIEW.md.
CATEGORIES = {
    "speech": ("Archaic speech & pronouns", "Jidai::1_Speech"),
    "people": ("Titles, ranks & people", "Jidai::2_People"),
    "society": ("Government & society", "Jidai::3_Society"),
    "combat": ("Weapons, armor & combat", "Jidai::4_Combat"),
    "supernatural": ("Religion & the supernatural", "Jidai::5_Supernatural"),
    "eras": ("Historical eras", "Jidai::6_Eras"),
}

# Era keys -> (display name, tag). Used for the Era field and era tags.
ERAS = {
    "jomon": ("Jōmon", "01_Jomon"),
    "yayoi": ("Yayoi", "02_Yayoi"),
    "kofun": ("Kofun", "03_Kofun"),
    "asuka": ("Asuka", "04_Asuka"),
    "nara": ("Nara", "05_Nara"),
    "heian": ("Heian", "06_Heian"),
    "kamakura": ("Kamakura", "07_Kamakura"),
    "muromachi": ("Muromachi", "08_Muromachi"),
    "nanbokucho": ("Nanboku-chō", "08b_Nanbokucho"),
    "sengoku": ("Sengoku", "09_Sengoku"),
    "azuchi_momoyama": ("Azuchi–Momoyama", "10_Azuchi-Momoyama"),
    "edo": ("Edo", "11_Edo"),
    "bakumatsu": ("Bakumatsu (late Edo)", "11b_Bakumatsu"),
    "meiji": ("Meiji", "12_Meiji"),
    "taisho": ("Taishō", "13_Taisho"),
    "showa": ("Shōwa", "14_Showa"),
    "heisei": ("Heisei", "15_Heisei"),
    "reiwa": ("Reiwa", "16_Reiwa"),
}

# JMdict tag codes shown on the card (others are omitted to keep cards clean).
TAG_LABELS = {
    "arch": "archaic", "dated": "dated", "hist": "historical", "obs": "obsolete",
    "hum": "humble", "hon": "honorific", "pol": "polite", "form": "formal",
    "male": "male speech", "fem": "female speech", "derog": "derogatory",
    "sens": "sensitive", "vulg": "vulgar", "col": "colloquial", "poet": "poetic",
    "uk": "usually written in kana", "abbr": "abbreviation", "id": "idiomatic",
    "yoji": "yojijukugo", "sl": "slang", "fam": "familiar",
}

KANA = re.compile(r"[぀-ヿー]")


def load_cards() -> list[dict]:
    return yaml.safe_load(DATA.read_text(encoding="utf-8"))


def norm(s: str) -> str:
    """Normalisation used when matching evidence quotes against source text."""
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    s = s.replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip().lower()


def wiki_record(url: str) -> dict | None:
    p = fetch_sources.wiki_path(fetch_sources.title_from_url(url))
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def meaning_html(entry: dict, senses: list[int], strip_dates: bool = False, hide_info: bool = False) -> str:
    """Meaning text built *only* from JMdict glosses of the chosen senses."""
    parts = []
    for n in senses:
        s = entry["senses"][n - 1]
        glosses = s["gloss"]
        if strip_dates:
            glosses = [re.sub(r"\s*\([^)]*\d[^)]*\)", "", g) for g in glosses]
        gloss = "; ".join(dedupe_glosses(glosses))
        labels = [TAG_LABELS[t] for t in s["misc"] if t in TAG_LABELS]
        info = "" if hide_info else "; ".join(s["info"])
        html = _esc(gloss)
        if labels:
            html += f' <span class="tags">{_esc(", ".join(labels))}</span>'
        if info:
            html += f' <span class="info">({_esc(info)})</span>'
        parts.append(html)
    if len(parts) == 1:
        return parts[0]
    return "<ol>" + "".join(f"<li>{p}</li>" for p in parts) + "</ol>"


def _strip_marks(s: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")


def dedupe_glosses(glosses: list[str]) -> list[str]:
    """Drop glosses that differ only by diacritics ("Showa period" vs
    "Shōwa period"), keeping the spelling with macrons."""
    out: list[str] = []
    for g in glosses:
        key = _strip_marks(g).lower()
        for i, kept in enumerate(out):
            if _strip_marks(kept).lower() == key:
                if g != _strip_marks(g) and kept == _strip_marks(kept):
                    out[i] = g  # prefer the macron spelling
                break
        else:
            out.append(g)
    return out


def meaning_plain(entry: dict, senses: list[int], strip_dates: bool = False, hide_info: bool = False) -> str:
    return re.sub(r"<[^>]+>", " ", meaning_html(entry, senses, strip_dates, hide_info)).replace("  ", " ").strip()


def also_read_html(card: dict) -> str:
    """Optional alternative readings (each validated against its JMdict entry)."""
    out = []
    for a in card.get("also_read") or []:
        out.append(f'<div class="alsoread">Also read <span lang="ja">{_esc(a["reading"])}</span>'
                   f' ({_esc(a["romaji"])}) {_esc(a["label"])}.</div>')
    return "".join(out)


FURIGANA_JSON = ROOT / "cache" / "jmdictfurigana" / "JmdictFurigana.json"
_FURI: dict | None = None


def _furi_index() -> dict:
    global _FURI
    if _FURI is None:
        if not FURIGANA_JSON.exists():
            raise SystemExit(f"JmdictFurigana not found at {FURIGANA_JSON}. Run: python scripts/fetch_sources.py")
        data = json.loads(FURIGANA_JSON.read_text(encoding="utf-8-sig"))
        _FURI = {(d["text"], d["reading"]): d["furigana"] for d in data}
    return _FURI


def furigana_source(word: str, reading: str) -> str:
    """'jmdictfurigana', 'kana' (no kanji) or 'fallback' (whole-run ruby)."""
    if word == reading or not re.search(r"[一-鿿々]", word):
        return "kana"
    return "jmdictfurigana" if (word, reading) in _furi_index() else "fallback"


def furigana(word: str, reading: str) -> str:
    """Anki furigana syntax. Per-kanji readings from JmdictFurigana when the
    (word, reading) pair is in the dataset, otherwise furigana_fallback()."""
    segs = _furi_index().get((word, reading))
    if segs is None or furigana_source(word, reading) == "kana":
        return furigana_fallback(word, reading)
    out = []
    for seg in segs:
        if seg.get("rt"):
            out.append(f" {seg['ruby']}[{seg['rt']}]")  # leading space = Anki ruby separator
        else:
            out.append(seg["ruby"])
    result = "".join(out).strip()
    if kana_of(result) != reading:  # sanity check: never emit a wrong reading
        return furigana_fallback(word, reading)
    return result


def kana_of(anki_furigana: str) -> str:
    return re.sub(r" ?([^ \[]+?)\[(.+?)\]", r"\2", anki_furigana).replace(" ", "")


def furigana_fallback(word: str, reading: str) -> str:
    """Anki furigana syntax, aligned so okurigana stays outside the ruby.

    果たし合い + はたしあい -> 果[は]たし 合[あ]い
    Falls back to whole-word ruby if alignment is ambiguous.
    """
    if word == reading or not re.search(r"[一-鿿々]", word):
        return word
    tokens = re.findall(r"[一-鿿々ヶノ]+|[^一-鿿々ヶノ]+", word)
    # ノ inside くノ一 / ヶ count as part of the kanji run
    pattern = "".join("(.+?)" if re.match(r"[一-鿿々ヶノ]", t) else re.escape(t) for t in tokens)
    m = re.fullmatch(pattern, reading)
    if not m:
        return f"{word}[{reading}]"
    out, gi = [], 1
    for t in tokens:
        if re.match(r"[一-鿿々ヶノ]", t):
            out.append(f" {t}[{m.group(gi)}]")
            gi += 1
        else:
            out.append(t)
    return "".join(out).strip()


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


esc = _esc
