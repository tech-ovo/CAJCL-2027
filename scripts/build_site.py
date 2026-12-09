"""Assemble what GitHub Pages publishes, according to the site's mode.

    python scripts/build_site.py --out _site                # mode from the database
    python scripts/build_site.py --out _site --db dev.db
    python scripts/build_site.py --out _site --mode open    # no database needed

THE MODES (setting `site.mode`, switched on Settings -> Site; see lib/site.py)
    coming_soon, next_year
        /            the landing page, from frontend/landing.template.html and
                     the text on Settings -> Site
        /_admin/     the full site, for chairs getting ready (marked noindex)
    open
        /            the full site
        /_admin/     a page that sends you to /#/admin

THIS REPLACES `frontend/.showlanding`, which a file in the repository decided
and which the daily snapshot workflow ignored -- so the dashboard came back
every morning. Now every build, on push, on Publish and on the daily refresh,
runs this one script, which asks the database. If it cannot find out the mode
it FAILS rather than guessing: publishing the full site by accident is exactly
the mistake this exists to prevent.

Run it AFTER build_snapshot.py and build_pages.py, which write into
frontend/public in place.
"""

from __future__ import annotations

import argparse
import html
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PUBLIC = ROOT / "frontend" / "public"
TEMPLATE = ROOT / "frontend" / "landing.template.html"
CNAME = ROOT / "frontend" / "CNAME"

MODES = ("coming_soon", "open", "next_year")
EYEBROW = {"coming_soon": "Coming soon", "next_year": "Until next year"}

# What the landing page needs at the root, copied from frontend/public.
LANDING_ASSETS = ["tokens.css", "landing.css",
                  "fonts/literata-400.woff2", "fonts/literata-600.woff2",
                  "fonts/literata-italic-400.woff2",
                  "img/hero.webp", "img/favicon.ico", "img/favicon.png",
                  "img/apple-touch-icon.png"]


# ---------------------------------------------------------------------------
# A very small Markdown: paragraphs, *italic*, **bold**, [links](https://...).
# A paragraph made only of links becomes the row of buttons.
# ---------------------------------------------------------------------------

_LINK = re.compile(r"\[([^\]]+)\]\(((?:https?://|mailto:)[^)\s]+)\)")


def _inline(text: str) -> str:
    out, last = [], 0
    for match in _LINK.finditer(text):
        out.append(_emphasis(html.escape(text[last:match.start()], quote=False)))
        label, url = match.group(1), match.group(2)
        external = url.startswith("http")
        out.append(f'<a href="{html.escape(url)}"'
                   + (' rel="noopener noreferrer"' if external else "")
                   + f">{_emphasis(html.escape(label, quote=False))}</a>")
        last = match.end()
    out.append(_emphasis(html.escape(text[last:], quote=False)))
    return "".join(out)


_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")


def _emphasis(escaped: str) -> str:
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*(.+?)\*", r"<em>\1</em>", escaped)
    # Every email address is a link, as on the rest of the site.
    return _EMAIL.sub(lambda m: f'<a href="mailto:{m.group(0)}">{m.group(0)}</a>', escaped)


def render_body(markdown: str) -> str:
    blocks = [b.strip() for b in re.split(r"\n\s*\n", markdown or "") if b.strip()]
    out = []
    for block in blocks:
        text = " ".join(block.split())
        links = _LINK.findall(text)
        leftover = _LINK.sub("", text).replace("·", "").strip()
        if links and not leftover:
            items = "".join(
                f'<li><a href="{html.escape(url)}"'
                + (' rel="noopener noreferrer"' if url.startswith("http") else "")
                + f">{html.escape(label)}</a></li>"
                for label, url in links)
            out.append(f'    <ul class="landing__buttons">{items}</ul>')
        else:
            out.append(f"    <p>{_inline(text)}</p>")
    return "\n".join(out)


def render_landing(mode: str, title: str, body: str, contact: str,
                   ordinal: str = "", year: str = "") -> str:
    template = TEMPLATE.read_text(encoding="utf-8")
    plain_title = " ".join(title.split())
    page_title = plain_title if "CAJCL" in plain_title else \
        f"{plain_title} · {ordinal} CAJCL State Convention".strip(" ·")
    first_line = re.sub(r"[*\[\]]|\(https?://[^)]*\)", "",
                        (body or "").strip().split("\n")[0]).strip()
    values = {
        "page_title": html.escape(page_title),
        "description": html.escape(first_line or plain_title),
        "eyebrow": html.escape(EYEBROW.get(mode, "")),
        "title": html.escape(plain_title),
        "body": render_body(body),
        "contact": html.escape(contact),
    }
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], template)


# ---------------------------------------------------------------------------
# Reading the database
# ---------------------------------------------------------------------------

def read_state(db_path: str | None) -> dict:
    from backend.lib import settings, site
    from backend.lib.db import connect

    db = connect(db_path)
    try:
        with db.read() as tx:
            state = site.state(tx)
            state["contact"] = settings.get(tx, "convention.contact_email") \
                or "state@uhsjcl.org"
            state["ordinal"] = settings.get(tx, "convention.ordinal")
            state["year"] = settings.get(tx, "convention.year")
        return state
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Assembling
# ---------------------------------------------------------------------------

def _noindex(index_html: str) -> str:
    """The copy at /_admin/ is public but not for search engines."""
    return index_html.replace(
        "<head>", '<head>\n<meta name="robots" content="noindex, nofollow">', 1)


def assemble(out: pathlib.Path, state: dict) -> None:
    mode = state["mode"]
    if mode not in MODES:
        raise SystemExit(f"unknown site mode {mode!r}")
    if out.exists():
        # Windows marks some copied files read-only; clear the bit and retry.
        def unlock(func, path, _exc):
            import os
            import stat
            os.chmod(path, stat.S_IWRITE)
            func(path)
        shutil.rmtree(out, onexc=unlock)

    if mode == "open":
        shutil.copytree(PUBLIC, out)
        admin = out / "_admin"
        admin.mkdir()
        (admin / "index.html").write_text(
            '<!doctype html><meta charset="utf-8">'
            '<meta name="robots" content="noindex, nofollow">'
            '<meta http-equiv="refresh" content="0; url=../#/admin">'
            '<title>Settings</title><a href="../#/admin">Settings</a>\n',
            encoding="utf-8")
    else:
        shutil.copytree(PUBLIC, out / "_admin")
        for index in (out / "_admin" / "index.html",
                      out / "_admin" / "certamen" / "index.html"):
            if index.exists():
                index.write_text(_noindex(index.read_text(encoding="utf-8")),
                                 encoding="utf-8")
        for rel in LANDING_ASSETS:
            source = PUBLIC / rel
            if not source.exists():
                raise SystemExit(f"the landing page needs {rel}, which is missing")
            target = out / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        text = state["landing"][mode]
        page = render_landing(mode, text["title"], text["body"], state["contact"],
                              state.get("ordinal", ""), state.get("year", ""))
        (out / "index.html").write_text(page, encoding="utf-8")
        (out / "404.html").write_text(page, encoding="utf-8")

    if CNAME.exists():
        shutil.copy2(CNAME, out / "CNAME")
    (out / ".nojekyll").touch()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="_site")
    ap.add_argument("--db", default=None,
                    help="a local .db file; default is TURSO_DATABASE_URL")
    ap.add_argument("--mode", choices=MODES, default=None,
                    help="skip the database and use this mode "
                         "(with the default landing text)")
    args = ap.parse_args()

    if args.mode:
        state = {"mode": args.mode, "contact": "state@uhsjcl.org",
                 "ordinal": "72nd", "year": "2027",
                 "landing": {m: {"title": "72nd CAJCL State Convention",
                                 "body": "University High School, Irvine"}
                             for m in ("coming_soon", "next_year")}}
    else:
        state = read_state(args.db)

    out = (ROOT / args.out) if not pathlib.Path(args.out).is_absolute() \
        else pathlib.Path(args.out)
    assemble(out, state)
    where = "the full site at /" if state["mode"] == "open" else \
        "the landing page at /, the full site at /_admin/"
    print(f"site mode: {state['mode']} -> {where} ({out})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
