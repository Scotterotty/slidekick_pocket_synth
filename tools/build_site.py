#!/usr/bin/env python3
"""Builds the web version into _site/: the same page as the app, as a site that can be added to a phone's
home screen. Run tools/build_assets.py first: the embedded typefaces it writes are reused here."""
import json
import pathlib
import re
import shutil

root = pathlib.Path(__file__).resolve().parent.parent
web = root / "web"
out = root / "_site"
if out.exists():
    shutil.rmtree(out)
out.mkdir()

page = (web / "index.html").read_text(encoding="utf-8")
page, removed = re.subn(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>\n?', "", page)
if removed != 1 or page.count("<main") != 1:
    raise SystemExit("web/index.html: expected one Google Fonts link and one <main> element")
head, body = page.split("<main", 1)
doc = (
    "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
    "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover\">\n"
    "<meta name=\"theme-color\" content=\"#15111d\">\n"
    "<meta name=\"apple-mobile-web-app-capable\" content=\"yes\">\n<meta name=\"mobile-web-app-capable\" content=\"yes\">\n"
    "<meta name=\"apple-mobile-web-app-status-bar-style\" content=\"black-translucent\">\n"
    "<meta name=\"apple-mobile-web-app-title\" content=\"Slidekick\">\n"
    "<link rel=\"manifest\" href=\"manifest.webmanifest\">\n<link rel=\"apple-touch-icon\" href=\"icons/apple-touch-icon.png\">\n"
    "<link rel=\"icon\" href=\"icons/icon-192.png\">\n"
    "<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}[hidden]{display:none!important}</style>\n"
    "<link rel=\"stylesheet\" href=\"fonts.css\">\n"
    + head + "</head>\n<body>\n<main" + body + "</body>\n</html>\n"
)
(out / "index.html").write_text(doc, encoding="utf-8")
shutil.copy(root / "app" / "src" / "main" / "assets" / "fonts.css", out / "fonts.css")
for folder in ("kits", "tones", "icons"):
    shutil.copytree(web / folder, out / folder)
(out / "manifest.webmanifest").write_text(json.dumps({
    "name": "Slidekick", "short_name": "Slidekick", "description": "A pocket synth: drum machine, sampler and note slider.",
    "start_url": ".", "scope": ".", "display": "standalone", "orientation": "portrait",
    "background_color": "#15111d", "theme_color": "#15111d",
    "icons": [{"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
              {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png"}],
}, indent=2), encoding="utf-8")
(out / ".nojekyll").write_text("", encoding="utf-8")
print("site written to _site/")
