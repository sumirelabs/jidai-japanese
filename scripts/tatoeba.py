"""Tatoeba (CC BY 2.0 FR) Japanese-English sentence pairs.

Builds cache/tatoeba/pairs.json from the official per-language exports:
  {jpn_id: {"jp": text, "en": {eng_id: text, ...}}}
"""
from __future__ import annotations

import bz2
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TDIR = ROOT / "cache" / "tatoeba"
PAIRS = TDIR / "pairs.json"


def _rows(name: str):
    with bz2.open(TDIR / name, "rt", encoding="utf-8", newline="") as f:
        for row in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            yield row


def load() -> dict[int, dict]:
    if PAIRS.exists():
        raw = json.loads(PAIRS.read_text(encoding="utf-8"))
        return {int(k): {"jp": v["jp"], "en": {int(a): b for a, b in v["en"].items()}} for k, v in raw.items()}
    for n in ("jpn_sentences.tsv.bz2", "eng_sentences.tsv.bz2", "jpn-eng_links.tsv.bz2"):
        if not (TDIR / n).exists():
            raise SystemExit(f"Missing {TDIR / n}. Run: python scripts/fetch_sources.py")
    jpn = {int(r[0]): r[2] for r in _rows("jpn_sentences.tsv.bz2")}
    links: dict[int, list[int]] = {}
    for r in _rows("jpn-eng_links.tsv.bz2"):
        a, b = int(r[0]), int(r[1])
        if a in jpn:
            links.setdefault(a, []).append(b)
    need = {b for v in links.values() for b in v}
    eng = {int(r[0]): r[2] for r in _rows("eng_sentences.tsv.bz2") if int(r[0]) in need}
    pairs = {}
    for j, es in links.items():
        en = {e: eng[e] for e in es if e in eng}
        if en:
            pairs[j] = {"jp": jpn[j], "en": en}
    PAIRS.write_text(json.dumps(pairs, ensure_ascii=False), encoding="utf-8")
    return pairs


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    pairs = load()
    maxlen = 40
    args = sys.argv[1:]
    if args and args[0].startswith("--max="):
        maxlen = int(args.pop(0)[6:])
    for w in args:
        hits = sorted(((j, p) for j, p in pairs.items() if w in p["jp"] and len(p["jp"]) <= maxlen),
                      key=lambda x: len(x[1]["jp"]))
        print(f"\n== {w}: {len(hits)} hits (<= {maxlen} chars)")
        for j, p in hits[:8]:
            e_id, e_txt = min(p["en"].items(), key=lambda x: len(x[1]))
            print(f"  {j} | {p['jp']} || {e_id} | {e_txt}")
