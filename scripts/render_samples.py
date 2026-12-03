"""Render a sample of every printed document, for checking wording and layout.

    python scripts/render_samples.py                     # into ./samples
    python scripts/render_samples.py --out ~/Desktop/pdfs

Builds a throwaway database from the migrations and the demo seed (never the
live one), then writes, for University High School:

    join-sheet          the handout carrying the chapter's join code
    login-tokens        one sheet for three people, with real-looking tokens
    chapter-packet      the whole packet: cover, every sheet, paper-form page
    invoice             with the seed's payment and a 75% new-school discount
    welcome-email.txt   the drafted email a chair sends a new chapter

Each document is written as .html (exactly what the browser print view and the
Modal PDF renderer receive) and, if Playwright is installed, as .pdf printed by
Chromium. Production PDFs come from WeasyPrint, so spacing can differ by a
line or two; wording and structure are identical.

Edit the wording on Settings -> Printed wording, or in
backend/migrations/002_defaults.sql before the database is first created.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def build_db(path: str) -> None:
    os.environ.setdefault("CODE_PEPPER", "samples-only-not-a-secret")
    import scripts.seed as seed
    from backend.lib.db import connect

    from backend.lib import settings

    db = connect(path)
    try:
        settings.invalidate()
        seed.migrate(db)
        seed.Seeder(db).run()
    finally:
        db.close()


def render(db_path: str, out: pathlib.Path) -> list[pathlib.Path]:
    from backend.lib import auth, clock, drafts, printing, settings, stats
    from backend.lib.db import connect

    db = connect(db_path)
    written = []
    try:
        with db.tx() as tx:
            school = next(dict(r) for r in tx.all("schools.list")
                          if r["name"] == "University High School")
            exempt = next((dict(r) for r in tx.all("schools.list")
                           if r["billing_exempt"]), None)
            # The new-school discount, so the invoice shows that line too.
            tx.run("schools.update", (
                school["name"], school["level"], school["city"], 0, 0, 75,
                "New school", school["status"], school["notes"],
                clock.now_iso(), school["id"]))
            stats.recompute(tx, school["id"], settings=settings.fee_settings(tx))
            tx.audit("school.update", "Sample documents: discount and fresh tokens.",
                     school_id=school["id"])
            school = dict(tx.one("schools.get", (school["id"],)))

            people = [dict(r) for r in tx.all("roster.list", (school["id"],))
                      if r["status"] == "active"]
            # Fresh tokens for three people (a sponsor, a chaperone, a student),
            # because only hashes are stored and a sheet needs the real thing.
            chosen = []
            for kind in ("sponsor", "chaperone", None):
                match = next((p for p in people if (p["adult_type"] == kind
                              if kind else p["person_type"] == "delegate")), None)
                if match:
                    chosen.append(match)
            codes = {p["id"]: auth.issue_code(
                tx, p["id"], auth.code_prefix_for(p["person_type"], p["adult_type"]))
                for p in chosen}
            all_codes = dict(codes)
            for p in people:
                if p["id"] not in all_codes:
                    all_codes[p["id"]] = auth.issue_code(
                        tx, p["id"], auth.code_prefix_for(p["person_type"], p["adult_type"]))

            documents = {
                "join-sheet": printing.render_join_sheet(tx, school),
                "login-tokens": printing.render_packet(
                    tx, school, only_people=list(codes), codes=codes),
                "chapter-packet": printing.render_packet(tx, school, codes=all_codes),
                "invoice": printing.render_invoice(tx, school),
            }
            if exempt:
                documents["invoice-exempt"] = printing.render_invoice(tx, exempt)

            sponsors = [{**s, "code": all_codes.get(s["id"], "SPO-XXXXX-XXXXX")}
                        for s in drafts.sponsors_of(tx, school["id"])]
            email = drafts.sponsor_welcome(tx, school, sponsors, "Aurelian Shen")
    finally:
        db.close()

    out.mkdir(parents=True, exist_ok=True)
    for name, html in documents.items():
        path = out / f"{name}.html"
        path.write_text(html, encoding="utf-8")
        written.append(path)
    text = (f"To: {', '.join(email['to'])}\nSubject: {email['subject']}\n\n"
            f"{email['body']}")
    (out / "welcome-email.txt").write_text(text, encoding="utf-8")
    written.append(out / "welcome-email.txt")

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright is not installed, so only HTML was written. For PDFs:\n"
              "    pip install playwright && python -m playwright install chromium")
        return written
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        for name in documents:
            page.goto((out / f"{name}.html").resolve().as_uri(), wait_until="networkidle")
            pdf = out / f"{name}.pdf"
            page.pdf(path=str(pdf), format="Letter", print_background=True,
                     prefer_css_page_size=True)
            written.append(pdf)
        browser.close()
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="samples")
    args = ap.parse_args()
    out = pathlib.Path(args.out).expanduser().resolve()
    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(pathlib.Path(tmp) / "samples.db")
        build_db(db_path)
        for path in render(db_path, out):
            print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
