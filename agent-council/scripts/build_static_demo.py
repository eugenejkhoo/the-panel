"""Build a server-free copy of the demo office in dist/office-demo/.

The page plays the scripted coffee-cart story in the browser (standalone-player.js), so it can be
opened from any static host, or published as a private Artifact, with no Python app behind it.

    python scripts/build_static_demo.py
    python -m http.server --bind 127.0.0.1 --directory dist/office-demo 8800   # preview

Outputs:
    index.html      a full page, for previewing locally
    artifact.html   the same page as content only (no doctype/head/body), for publishing as an Artifact
    demo-events.json, office.css, layout.js, standalone-player.js, office.js, vendor/*.js
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from council.demo import build_demo_events  # noqa: E402

STATIC = ROOT / "council" / "web" / "static"
OUT = ROOT / "dist" / "office-demo"
TITLE = "Agent Council Office"
SCRIPTS = ["vendor/marked.min.js", "vendor/purify.min.js", "layout.js", "standalone-player.js", "office.js"]
ASSETS = ["office.css", "layout.js", "standalone-player.js", "office.js",
          "vendor/marked.min.js", "vendor/purify.min.js", "vendor/marked.LICENSE.md", "vendor/dompurify.LICENSE"]


def body_markup() -> str:
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    match = re.search(r"<body[^>]*>(.*)</body>", html, re.S)
    if not match:
        raise SystemExit("council/web/static/index.html has no <body>")
    body = match.group(1).strip("\n")
    if "<script" in body:
        raise SystemExit("index.html's body has a script tag; update build_static_demo.py to handle it")
    return body


def build(out: Path = OUT) -> Path:
    if out.exists():
        shutil.rmtree(out)
    (out / "vendor").mkdir(parents=True)
    for name in ASSETS:
        shutil.copy2(STATIC / name, out / name)
    (out / "demo-events.json").write_text(json.dumps(build_demo_events(), ensure_ascii=False), encoding="utf-8")

    body = body_markup()
    scripts = "\n".join(f'<script src="{s}"></script>' for s in SCRIPTS)

    (out / "index.html").write_text(f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{TITLE}</title>
  <link rel="stylesheet" href="office.css">
</head>
<body>
{body}
{scripts}
</body>
</html>
""", encoding="utf-8")

    # Artifact pages are content only: the host adds the doctype, <head> and <body> around this.
    (out / "artifact.html").write_text(f"""<title>{TITLE}</title>
<link rel="stylesheet" href="office.css">
{body}
{scripts}
""", encoding="utf-8")
    return out


if __name__ == "__main__":
    print(f"Built {build().relative_to(ROOT)}/")
