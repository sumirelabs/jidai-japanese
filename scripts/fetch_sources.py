"""Download / refresh all external sources into cache/ (git-ignored).

  * JMdict_e.gz            (EDRDG, CC BY-SA 4.0)
  * JmdictFurigana.json    (per-kanji furigana, same licence as JMdict)
  * Tatoeba jpn/eng exports (CC BY 2.0 FR)
  * English Wikipedia plaintext for every SourceURL in data/cards.yaml
    (stored with its revision id so evidence quotes can be re-checked)

Usage:
  python scripts/fetch_sources.py            # fetch anything missing
  python scripts/fetch_sources.py --refresh  # re-download Wikipedia articles
  python scripts/fetch_sources.py --titles "Rōnin" "Oni"   # ad-hoc fetch
"""
from __future__ import annotations

import argparse
import json
import re
from html.parser import HTMLParser
import time
import urllib.parse
import urllib.error
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
WIKI = CACHE / "wikipedia"
UA = "JidaiJapaneseDeckBuilder/1.0 (open-source Anki deck build script)"

DOWNLOADS = {
    CACHE / "jmdict" / "JMdict_e.gz": "http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz",
    CACHE / "tatoeba" / "jpn_sentences.tsv.bz2": "https://downloads.tatoeba.org/exports/per_language/jpn/jpn_sentences.tsv.bz2",
    CACHE / "tatoeba" / "eng_sentences.tsv.bz2": "https://downloads.tatoeba.org/exports/per_language/eng/eng_sentences.tsv.bz2",
    CACHE / "tatoeba" / "jpn-eng_links.tsv.bz2": "https://downloads.tatoeba.org/exports/per_language/jpn/jpn-eng_links.tsv.bz2",
    # JmdictFurigana (Doublevil), pinned release; same licence as JMdict (CC BY-SA)
    CACHE / "jmdictfurigana" / "JmdictFurigana.json": "https://github.com/Doublevil/JmdictFurigana/releases/download/2.3.1%2B2026-11-25/JmdictFurigana.json",
}


def _get(url: str, tries: int = 6) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == tries - 1:
                raise
            wait = int(e.headers.get("Retry-After") or 0) or 10 * (attempt + 1)
            print(f"  rate limited, waiting {wait}s")
            time.sleep(wait)
    raise RuntimeError("unreachable")


def title_from_url(url: str) -> str:
    assert url.startswith("https://en.wikipedia.org/wiki/"), url
    t = url.split("/wiki/", 1)[1].split("#", 1)[0]
    return urllib.parse.unquote(t).replace("_", " ")


def wiki_path(title: str) -> Path:
    safe = urllib.parse.quote(title.replace(" ", "_"), safe="")
    return WIKI / f"{safe}.json"


class _HTMLText(HTMLParser):
    """Rendered article HTML -> plain text (keeps tables, drops refs/edit links/styles)."""
    SKIP_CLASSES = ("reference", "mw-editsection", "noprint", "mw-references-wrap",
                    "reflist", "navbox", "metadata", "mw-empty-elt", "printfooter")
    BLOCK = {"p", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "dd", "dt", "table", "br", "caption"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip_depth = 0
        self.stack: list[bool] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "img", "hr", "meta", "link", "wbr", "input"):
            if tag == "br" and not self.skip_depth:
                self.out.append("\n")
            return
        cls = dict(attrs).get("class") or ""
        skip = tag in ("style", "script") or any(c in cls.split() for c in self.SKIP_CLASSES)
        self.stack.append(skip)
        if skip:
            self.skip_depth += 1
        elif not self.skip_depth:
            if tag in self.BLOCK:
                self.out.append("\n")
            elif tag in ("td", "th"):
                self.out.append(" | ")

    def handle_endtag(self, tag):
        if tag in ("br", "img", "hr", "meta", "link", "wbr", "input") or not self.stack:
            return
        if self.stack.pop():
            self.skip_depth -= 1
        elif not self.skip_depth and tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip_depth:
            self.out.append(data)

    def text(self) -> str:
        t = "".join(self.out)
        t = re.sub(r"[ \t\u00a0]+", " ", t)
        t = re.sub(r" *\n[ \n]*", "\n", t)
        return t.strip()


def fetch_wiki(title: str) -> dict | None:
    q = urllib.parse.urlencode({
        "action": "parse", "format": "json", "formatversion": 2, "page": title,
        "prop": "text|revid|displaytitle", "redirects": 1, "disableeditsection": 1,
        "disabletoc": 1,
    })
    try:
        data = json.loads(_get(f"https://en.wikipedia.org/w/api.php?{q}"))
    except urllib.error.HTTPError:
        raise
    if "error" in data:
        if data["error"].get("code") == "missingtitle":
            return None
        raise SystemExit(f"Wikipedia API error for {title!r}: {data['error']}")
    parse = data["parse"]
    conv = _HTMLText()
    conv.feed(parse["text"])
    rec = {
        "requested": title,
        "title": parse["title"],
        "redirected": parse["title"] != title,
        "revid": parse["revid"],
        "text": conv.text(),
    }
    WIKI.mkdir(parents=True, exist_ok=True)
    wiki_path(title).write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    return rec


def main() -> None:
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--titles", nargs="*")
    args = ap.parse_args()

    for path, url in DOWNLOADS.items():
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            print("downloading", url)
            path.write_bytes(_get(url))

    if args.titles:
        titles = args.titles
    else:
        cards = yaml.safe_load((ROOT / "data" / "cards.yaml").read_text(encoding="utf-8"))
        urls = {c[k] for c in cards for k in ("source", "anime_source") if c.get(k)}
        titles = sorted({title_from_url(u) for u in urls})
    missing = []
    for t in titles:
        if wiki_path(t).exists() and not args.refresh:
            continue
        rec = fetch_wiki(t)
        if rec is None:
            missing.append(t)
            print(f"wiki: {t}  NOT FOUND")
            continue
        flag = f"  (redirect -> {rec['title']})" if rec["redirected"] else ""
        print(f"wiki: {t}  rev {rec['revid']}  {len(rec['text'])} chars{flag}")
        time.sleep(1.5)
    if missing:
        raise SystemExit(f"Missing Wikipedia articles: {missing}")


if __name__ == "__main__":
    main()
