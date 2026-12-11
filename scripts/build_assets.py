"""Bundle and minify the site's JavaScript and CSS for publishing.

    python scripts/build_assets.py            # rewrites frontend/public/index.html
    python scripts/build_assets.py --check    # only says whether it can run

THE SOURCE STAYS AS IT IS. frontend/public/js/ is plain ES modules and
index.html loads js/main.js, so a local checkout needs no build step. This
runs in deploy.yml only, on the throwaway checkout, after the snapshot and
the text pages (which copy parts of index.html) and before build_site.py.

What it does, each for speed:

  * the ~50 modules become ONE minified file, js/app.<hash>.js, so a first
    visit makes one request instead of a waterfall of imports;
  * tokens.css and app.css become one minified stylesheet INLINED in
    index.html, so nothing blocks the first paint (index.html is fetched on
    every visit anyway; GitHub Pages gzips it);
  * the bundle's name carries a hash of its contents, so sw.js may keep it
    forever: a new deploy is a new name.

tokens.css and app.css stay in the site as files too: the Certamen arena and
the text pages (p/*.html) link them.

esbuild comes from certamen-bot/node_modules (Vite ships it), which deploy.yml
installs before this runs. Without it the build FAILS rather than publishing
an unbundled site by accident.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "frontend" / "public"
INDEX = PUBLIC / "index.html"


def esbuild() -> str | None:
    names = ["esbuild.cmd", "esbuild"] if os.name == "nt" else ["esbuild"]
    for name in names:
        candidate = ROOT / "certamen-bot" / "node_modules" / ".bin" / name
        if candidate.exists():
            return str(candidate)
    return shutil.which("esbuild")


def run(tool: str, args: list[str], stdin: str | None = None) -> str:
    done = subprocess.run([tool, *args], input=stdin, capture_output=True,
                          text=True, encoding="utf-8")
    if done.returncode != 0:
        sys.exit(f"esbuild failed:\n{done.stderr}")
    return done.stdout


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:10]


def build(public: pathlib.Path = PUBLIC) -> None:
    global PUBLIC, INDEX
    PUBLIC, INDEX = public, public / "index.html"
    tool = esbuild()
    if not tool:
        sys.exit("esbuild not found: run `npm ci` in certamen-bot/ first.")

    # One JavaScript file. es2018: the oldest school Chromebooks in use.
    js = run(tool, [str(PUBLIC / "js" / "main.js"), "--bundle", "--format=esm",
                    "--minify", "--target=es2018", "--legal-comments=none"])
    for old in (PUBLIC / "js").glob("app.*.js"):
        old.unlink()
    bundle = f"js/app.{digest(js)}.js"
    (PUBLIC / bundle).write_text(js, encoding="utf-8")

    # One stylesheet, minified, to inline.
    css_source = ((PUBLIC / "tokens.css").read_text(encoding="utf-8") + "\n"
                  + (PUBLIC / "app.css").read_text(encoding="utf-8"))
    css = run(tool, ["--loader=css", "--minify", "--legal-comments=none"],
              stdin=css_source).strip()
    if "</style" in css.lower():
        sys.exit("the stylesheet contains </style; refusing to inline it")

    html = INDEX.read_text(encoding="utf-8")
    links = re.compile(r'<link rel="stylesheet" href="tokens\.css">\s*'
                       r'<link rel="stylesheet" href="app\.css">')
    if not links.search(html):
        sys.exit("index.html no longer links tokens.css and app.css as expected")
    html = links.sub(lambda _m: f"<style>{css}</style>", html, count=1)

    script = '<script type="module" src="js/main.js"></script>'
    if script not in html:
        sys.exit("index.html no longer loads js/main.js as expected")
    html = html.replace(script, f'<script type="module" src="{bundle}"></script>')
    # Start fetching the bundle while the head is still being read.
    html = html.replace("</head>", f'<link rel="modulepreload" href="{bundle}">\n</head>', 1)
    INDEX.write_text(html, encoding="utf-8")
    print(f"bundled {bundle} ({len(js) // 1024} KB), inlined {len(css) // 1024} KB of CSS")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--public", type=pathlib.Path, default=PUBLIC,
                        help="the folder to rewrite (default frontend/public)")
    args = parser.parse_args()
    if args.check:
        print("esbuild:", esbuild() or "NOT FOUND")
        return
    build(args.public)


if __name__ == "__main__":
    main()
