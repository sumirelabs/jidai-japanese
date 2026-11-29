"""JMdict loader.

Parses the official EDRDG file (cache/jmdict/JMdict_e.gz) into a compact JSON
index (cache/jmdict/index.json) keyed by entry sequence number. Entity
references such as &n; or &arch; are kept as their short codes ("n", "arch").
"""
from __future__ import annotations

import gzip
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JMDICT_GZ = ROOT / "cache" / "jmdict" / "JMdict_e.gz"
INDEX = ROOT / "cache" / "jmdict" / "index.json"
JMDICT_URL = "http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz"


def _parse() -> dict:
    raw = gzip.open(JMDICT_GZ, "rt", encoding="utf-8").read()
    created = re.search(r"<!-- JMdict created: ([0-9-]+) -->", raw)
    body = raw[raw.index("<JMdict>"):]
    body = re.sub(r"&([\w-]+);", r"\1", body)  # keep entity codes as text
    root = ET.fromstring(body)
    entries = {}
    for e in root.iter("entry"):
        seq = int(e.findtext("ent_seq"))
        kebs = [k.findtext("keb") for k in e.findall("k_ele")]
        rebs = []
        for r in e.findall("r_ele"):
            rebs.append({
                "reb": r.findtext("reb"),
                "nokanji": r.find("re_nokanji") is not None,
                "restr": [x.text for x in r.findall("re_restr")],
            })
        senses = []
        for s in e.findall("sense"):
            senses.append({
                "stagk": [x.text for x in s.findall("stagk")],
                "stagr": [x.text for x in s.findall("stagr")],
                "pos": [x.text for x in s.findall("pos")],
                "misc": [x.text for x in s.findall("misc")],
                "field": [x.text for x in s.findall("field")],
                "info": [x.text for x in s.findall("s_inf")],
                "gloss": [g.text for g in s.findall("gloss")],
            })
        entries[seq] = {"kebs": kebs, "rebs": rebs, "senses": senses}
    return {"created": created.group(1) if created else "unknown", "entries": entries}


def load() -> dict:
    if not JMDICT_GZ.exists():
        raise SystemExit(f"JMdict not found at {JMDICT_GZ}. Run: python scripts/fetch_sources.py")
    if INDEX.exists() and INDEX.stat().st_mtime >= JMDICT_GZ.stat().st_mtime:
        data = json.loads(INDEX.read_text(encoding="utf-8"))
        data["entries"] = {int(k): v for k, v in data["entries"].items()}
        return data
    data = _parse()
    INDEX.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def reading_valid(entry: dict, word: str, reading: str) -> bool:
    """True if (word, reading) is a valid pairing inside this entry."""
    kebs = entry["kebs"]
    for r in entry["rebs"]:
        if r["reb"] != reading:
            continue
        if word == reading:  # kana headword
            return True
        if word in kebs and not r["nokanji"] and (not r["restr"] or word in r["restr"]):
            return True
    return False


def find(data: dict, word: str, reading: str | None = None) -> list[tuple[int, dict]]:
    out = []
    for seq, e in data["entries"].items():
        if word in e["kebs"] or any(r["reb"] == word for r in e["rebs"]):
            if reading is None or reading_valid(e, word, reading):
                out.append((seq, e))
    return out


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    d = load()
    print("JMdict", d["created"], len(d["entries"]), "entries")
    for w in sys.argv[1:]:
        for seq, e in find(d, w):
            print(f"\n== {w}  seq={seq}  kebs={e['kebs']}  rebs={[r['reb'] for r in e['rebs']]}")
            for i, s in enumerate(e["senses"], 1):
                tags = ",".join(s["pos"] + s["misc"] + s["field"])
                extra = f" stagk={s['stagk']}" if s["stagk"] else ""
                extra += f" stagr={s['stagr']}" if s["stagr"] else ""
                print(f"  {i}. [{tags}]{extra} {'; '.join(s['gloss'])}" + (f"  ({'; '.join(s['info'])})" if s['info'] else ""))
