"""Render card preview PNGs (docs/images/) with headless Chrome.

Uses the real note fields from the build and the real templates/CSS, with a
minimal re-implementation of Anki's {{furigana:}} / {{kana:}} / {{#Field}} rules.

Usage: python scripts/render_previews.py [--chrome PATH]
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from build import FIELDS, fields_for, TEMPLATES
from common import ROOT, jmdict, load_cards

OUT = ROOT / "docs" / "images"
CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome", "chromium", "chromium-browser",
]

# (file name, headword, side, dark mode)
SHOTS = [
    ("front-light.png", "拙者", "front", False),
    ("back-light.png", "拙者", "back", False),
    ("back-dark.png", "鬼", "back", True),
    ("era-dark.png", "大正時代", "back", True),
    ("vocab-light.png", "峰打ち", "back", False),
]


def furigana_html(s: str) -> str:
    return re.sub(r" ?([^ >\[]+?)\[(.+?)\]", r"<ruby><rb>\1</rb><rt>\2</rt></ruby>", s)


def kana(s: str) -> str:
    return re.sub(r" ?([^ >\[]+?)\[(.+?)\]", r"\2", s)


def render(template: str, fields: dict[str, str]) -> str:
    def section(m):
        name, body = m.group(1), m.group(2)
        return body if fields.get(name, "").strip() else ""
    t = re.sub(r"\{\{#(\w+)\}\}(.*?)\{\{/\1\}\}", section, template, flags=re.S)
    t = re.sub(r"\{\{furigana:(\w+)\}\}", lambda m: furigana_html(fields[m.group(1)]), t)
    t = re.sub(r"\{\{kana:(\w+)\}\}", lambda m: kana(fields[m.group(1)]), t)
    return re.sub(r"\{\{(\w+)\}\}", lambda m: fields.get(m.group(1), ""), t)


def page(body: str, css: str, dark: bool) -> str:
    cls = "card nightMode night_mode" if dark else "card"
    return f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{css}
html, body {{ margin:0; }} body {{ min-height:100vh; }}</style></head>
<body class="{cls}">{body}</body></html>"""


def crop(path: Path, min_h: int = 0, pad: int = 48) -> None:
    """Trim the empty background below the card content."""
    from PIL import Image, ImageChops
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, im.getpixel((2, im.height - 2)))
    box = ImageChops.difference(im, bg).getbbox()
    if box:
        bottom = min(im.height, max(box[3] + pad, min_h))
        im.crop((0, 0, im.width, bottom)).save(path, optimize=True)


def main() -> None:
    _sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--chrome")
    args = ap.parse_args()
    chrome = args.chrome or next((c for c in CHROME_CANDIDATES if Path(c).exists() or shutil.which(c)), None)
    if not chrome:
        raise SystemExit("Chrome/Edge not found; pass --chrome PATH")

    jd = jmdict.load()
    cards = {c["word"]: c for c in load_cards()}
    css = (TEMPLATES / "style.css").read_text(encoding="utf-8")
    front_t = (TEMPLATES / "front.html").read_text(encoding="utf-8")
    back_t = (TEMPLATES / "back.html").read_text(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        for name, word, side, dark in SHOTS:
            fields = dict(zip(FIELDS, fields_for(cards[word], jd)))
            body = render(front_t if side == "front" else back_t, fields)
            html_path = Path(tmp) / (name + ".html")
            html_path.write_text(page(body, css, dark), encoding="utf-8")
            height = 700 if side == "front" else 1600
            out = OUT / name
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=2", f"--window-size=600,{height}",
                            f"--screenshot={out}", html_path.as_uri()],
                           check=True, capture_output=True, timeout=120)
            crop(out, min_h=480 if side == "front" else 0)
            print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
