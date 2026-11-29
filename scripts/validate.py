"""Validate data/cards.yaml. Exits non-zero (and lists every problem) on failure.

Checks
  * required fields present and non-empty; known category / era keys
  * headword + reading exist as a valid pairing in the cited JMdict entry,
    and every selected sense applies to that headword/reading
  * era key terms also exist in JMdict
  * history notes are optional (plain vocabulary cards have none), but any
    note that IS present needs a source + evidence, and the source URL must be a
    canonical English Wikipedia article (no redirect), cached locally, with every
    evidence quote appearing verbatim in its text; era cards always need a note
  * notes are short (<= 2 sentences, <= 320 chars)
  * Tatoeba examples: IDs exist, text matches exactly, EN is linked to JP
  * original examples are explicitly marked; example contains the word
  * no duplicate headwords / GUIDs / Tatoeba sentences
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import re
import sys
from collections import Counter

from common import CATEGORIES, ERAS, jmdict, load_cards, norm, tatoeba, wiki_record

REQUIRED = ["word", "reading", "jmdict", "senses", "category", "example"]


def sentence_count(s: str) -> int:
    s = re.sub(r"\b(c|ca|e\.g|i\.e|etc|vs|St|Mt|approx|lit)\.", "X", s)
    s = re.sub(r"\b[A-Z]\.", "X", s)  # initials
    return len(re.findall(r"[.!?](?:\s|$)", s))


def check_evidence(errs, where, url, quotes, label="evidence"):
    rec = wiki_record(url)
    if rec is None:
        errs.append(f"{where}: source not cached ({url}); run scripts/fetch_sources.py")
        return
    if rec["redirected"]:
        errs.append(f"{where}: {url} is a redirect to '{rec['title']}' - use the canonical article URL")
    text = norm(rec["text"])
    if not quotes:
        errs.append(f"{where}: no {label} quotes")
    for q in quotes or []:
        if norm(q) not in text:
            errs.append(f"{where}: {label} quote not found in '{rec['title']}' (rev {rec['revid']}): {q!r}")


def validate(cards=None, verbose=True) -> list[str]:
    cards = cards if cards is not None else load_cards()
    jd = jmdict.load()
    pairs = tatoeba.load()
    errs: list[str] = []

    for i, c in enumerate(cards, 1):
        w = c.get("word", f"#{i}")
        where = f"card {i} ({w})"
        for f in REQUIRED:
            if c.get(f) in (None, "", []):
                errs.append(f"{where}: missing required field '{f}'")
        if c.get("category") not in CATEGORIES:
            errs.append(f"{where}: unknown category {c.get('category')!r}")
        for e in c.get("eras", []) or []:
            if e not in ERAS:
                errs.append(f"{where}: unknown era {e!r}")

        # --- JMdict ---------------------------------------------------------
        entry = jd["entries"].get(c.get("jmdict"))
        if entry is None:
            errs.append(f"{where}: JMdict entry {c.get('jmdict')} not found")
        else:
            if not jmdict.reading_valid(entry, c.get("word"), c.get("reading")):
                errs.append(f"{where}: '{c.get('word')}' / '{c.get('reading')}' is not a valid pairing in JMdict {c['jmdict']}")
            for n in c.get("senses") or []:
                if not isinstance(n, int) or not 1 <= n <= len(entry["senses"]):
                    errs.append(f"{where}: sense {n} out of range")
                    continue
                s = entry["senses"][n - 1]
                if s["stagk"] and c["word"] not in s["stagk"] and c["word"] != c["reading"]:
                    errs.append(f"{where}: sense {n} is restricted to {s['stagk']}")
                if s["stagr"] and c["reading"] not in s["stagr"]:
                    errs.append(f"{where}: sense {n} is restricted to readings {s['stagr']}")

        for a in c.get("also_read") or []:
            ae = jd["entries"].get(a.get("jmdict"))
            if ae is None or not jmdict.reading_valid(ae, c.get("word"), a.get("reading")):
                errs.append(f"{where}: also_read {a.get('reading')} is not a valid reading of {c.get('word')} in JMdict {a.get('jmdict')}")
            if not a.get("romaji") or not a.get("label"):
                errs.append(f"{where}: also_read needs romaji and label")

        # --- era cards ------------------------------------------------------
        if c.get("category") == "eras":
            if not c.get("dates"):
                errs.append(f"{where}: era card needs 'dates'")
            if not c.get("eras"):
                errs.append(f"{where}: era card needs an 'eras' key")
            kts = c.get("key_terms") or []
            if not 1 <= len(kts) <= 2:
                errs.append(f"{where}: era card needs 1-2 key_terms")
            for kt in kts:
                ke = jd["entries"].get(kt.get("jmdict"))
                if ke is None or not jmdict.reading_valid(ke, kt.get("word"), kt.get("reading")):
                    errs.append(f"{where}: key term {kt.get('word')}/{kt.get('reading')} not valid in JMdict {kt.get('jmdict')}")
                if not kt.get("gloss"):
                    errs.append(f"{where}: key term {kt.get('word')} needs a gloss")

        # --- notes & sources -----------------------------------------------
        note = c.get("note") or ""
        src = c.get("source") or ""
        if c.get("category") == "eras" and not note:
            errs.append(f"{where}: era cards need a history note")
        if note:
            if sentence_count(note) > 2 or len(note) > 320:
                errs.append(f"{where}: history note must be 1-2 sentences and <= 320 chars ({len(note)} chars)")
            if not src.startswith("https://en.wikipedia.org/wiki/"):
                errs.append(f"{where}: a history note needs a source (English Wikipedia article URL)")
            else:
                check_evidence(errs, where, src, c.get("evidence"))
        elif src or c.get("evidence"):
            errs.append(f"{where}: source/evidence given but no history note")
        if c.get("anime"):
            a = c["anime"]
            if a.lower().startswith("in anime"):
                errs.append(f"{where}: anime note should not start with 'In anime' (template adds it)")
            if sentence_count(a) > 1 or len(a) > 200:
                errs.append(f"{where}: anime note must be one short sentence")
            if c.get("anime_source"):
                check_evidence(errs, where, c["anime_source"], c.get("anime_evidence"), "anime_evidence")

        # --- example --------------------------------------------------------
        ex = c.get("example") or {}
        if not ex.get("jp") or not ex.get("en"):
            errs.append(f"{where}: example needs jp and en")
        if "tatoeba" in ex:
            jid, eid = ex["tatoeba"]
            p = pairs.get(jid)
            if p is None:
                errs.append(f"{where}: Tatoeba sentence {jid} not found (or has no English link)")
            else:
                if p["jp"] != ex.get("jp"):
                    errs.append(f"{where}: Tatoeba {jid} text mismatch: {p['jp']!r}")
                if eid not in p["en"]:
                    errs.append(f"{where}: Tatoeba EN {eid} is not linked to {jid}")
                elif p["en"][eid] != ex.get("en"):
                    errs.append(f"{where}: Tatoeba {eid} text mismatch: {p['en'][eid]!r}")
        elif ex.get("original") is not True:
            errs.append(f"{where}: example must have tatoeba: [jp_id, en_id] or original: true")
        form = ex.get("form") or c.get("word")
        if ex.get("jp") and form not in ex["jp"] and c.get("reading") not in ex["jp"]:
            errs.append(f"{where}: example does not contain the word (set example.form for inflected forms)")
        if ex.get("form") and ex["form"] not in ex.get("jp", ""):
            errs.append(f"{where}: example.form {ex['form']!r} not in sentence")

    # --- duplicates ---------------------------------------------------------
    for key, label in ((lambda c: c.get("guid_key") or c.get("word"), "GUID key / headword"),
                       (lambda c: c.get("word"), "headword")):
        for k, n in Counter(key(c) for c in cards).items():
            if n > 1:
                errs.append(f"duplicate {label}: {k} ({n}x)")
    tids = Counter(c["example"]["tatoeba"][0] for c in cards if "tatoeba" in (c.get("example") or {}))
    for k, n in tids.items():
        if n > 1:
            errs.append(f"duplicate Tatoeba sentence {k} used {n}x")

    if verbose:
        if errs:
            print(f"VALIDATION FAILED: {len(errs)} problem(s)", file=sys.stderr)
            for e in errs:
                print("  - " + e, file=sys.stderr)
        else:
            counts = Counter(c["category"] for c in cards)
            print(f"Validation OK: {len(cards)} cards, JMdict {jd['created']}  " +
                  ", ".join(f"{k}={counts[k]}" for k in CATEGORIES))
    return errs


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(1 if validate() else 0)
