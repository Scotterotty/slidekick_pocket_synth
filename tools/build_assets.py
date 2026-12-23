#!/usr/bin/env python3
"""Turns the web page in web/ into the three files the Android app ships:
index.html (a full document), fonts.css (the typefaces, embedded) and sounds.js (every kit and tone, embedded).
Everything is embedded because the app opens the page from its own files, where the page can't fetch them."""
import base64
import json
import pathlib
import re

root = pathlib.Path(__file__).resolve().parent.parent
web = root / "web"
out = root / "app" / "src" / "main" / "assets"
out.mkdir(parents=True, exist_ok=True)


def b64(path):
    return base64.b64encode(path.read_bytes()).decode("ascii")


# index.html: the page minus its web-font link, wrapped as a full document
page = (web / "index.html").read_text(encoding="utf-8")
page, removed = re.subn(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>\n?', "", page)
if removed != 1:
    raise SystemExit("web/index.html: expected exactly one Google Fonts link to replace")
if page.count("<main") != 1:
    raise SystemExit("web/index.html: expected exactly one <main> element")
head, body = page.split("<main", 1)
doc = (
    "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
    "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover\">\n"
    "<style>body{margin:0}[hidden]{display:none!important}</style>\n"
    "<link rel=\"stylesheet\" href=\"fonts.css\">\n<script src=\"sounds.js\"></script>\n"
    + head + "</head>\n<body>\n<main" + body + "</body>\n</html>\n"
)
(out / "index.html").write_text(doc, encoding="utf-8")

# fonts.css: Unbounded, Instrument Sans and DM Mono (SIL Open Font License), latin subset
fonts = [
    ("Unbounded", "200 900", "unbounded-latin-wght-normal.woff2"),
    ("Instrument Sans", "400 700", "instrument-sans-latin-wght-normal.woff2"),
    ("DM Mono", "400", "dm-mono-latin-400-normal.woff2"),
    ("DM Mono", "500", "dm-mono-latin-500-normal.woff2"),
]
css = ["/* Unbounded, Instrument Sans and DM Mono (SIL Open Font License), latin subset, embedded so the app works offline */"]
for family, weight, name in fonts:
    css.append(
        '@font-face{font-family:"%s";font-weight:%s;font-style:normal;font-display:block;'
        "src:url(data:font/woff2;base64,%s) format(\"woff2\")}" % (family, weight, b64(web / "fonts" / name))
    )
(out / "fonts.css").write_text("\n".join(css) + "\n", encoding="utf-8")

# sounds.js: every drum kit and sampled tone, keyed by the path the page asks for
sounds = {}
for folder in ("kits", "tones"):
    for wav in sorted((web / folder).glob("*.wav")):
        sounds[folder + "/" + wav.name] = b64(wav)
if not sounds:
    raise SystemExit("web/kits and web/tones hold no .wav files")
(out / "sounds.js").write_text(
    "window.SLIDEKICK_APP = true;\nwindow.SLIDEKICK_SOUNDS = " + json.dumps(sounds, separators=(",", ":")) + ";\n",
    encoding="utf-8",
)
print("assets written: index.html, fonts.css, sounds.js (%d sounds)" % len(sounds))
