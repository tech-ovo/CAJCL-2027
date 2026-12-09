"""The printed packet and the invoice.

THERE IS ONE IMPLEMENTATION, NOT TWO.
    The server renders a single HTML document. That same HTML is served to the
    browser as a print view AND fed to WeasyPrint to produce the PDF, because
    WeasyPrint is an HTML/CSS renderer -- the print stylesheet IS the PDF
    stylesheet. Do not write a separate PDF layout. Do not treat the browser
    print view as a fallback for the PDF: both need Modal, because both need
    data only Modal can supply, so building a second path would mean
    maintaining two things that fail together.

WEASYPRINT DOES NOT SUPPORT CSS GRID.
    Everything here lays out with normal flow, tables, and simple flex. If you
    reach for `display: grid` in this file, the browser print view and the PDF
    will disagree, which defeats the entire point of one template.

GRAYSCALE
    Everything must be legible on a school printer. Navy and purple map to
    black, slate to mid grey, `--mist` to light grey; gold and Columbia blue are
    dropped entirely, and hierarchy comes from rule weight and type weight.
"""

from __future__ import annotations

import html
import io

import segno

from . import clock, settings, stats
from .db import Tx


def _esc(value) -> str:
    return html.escape(str(value if value is not None else ""))


def money(cents: int | None) -> str:
    cents = cents or 0
    sign = "-" if cents < 0 else ""
    return f"{sign}${abs(cents) / 100:,.2f}"


def convention_dates(tx: Tx) -> str:
    """March 12-13, 2027.

    This used to render as XII-XIII MARTII MMXXVII. It looked like a classics
    convention, and it also meant a sponsor checking a packet against a calendar
    had to translate first. The dates are the one thing on the page nobody
    should have to decode.
    """
    months = ["January", "February", "March", "April", "May", "June", "July",
              "August", "September", "October", "November", "December"]
    try:
        start = settings.get(tx, "convention.start_date")
        end = settings.get(tx, "convention.end_date")
        year, month, first = (int(part) for part in start.split("-"))
        end_year, end_month, last = (int(part) for part in end.split("-"))

        if (year, month) == (end_year, end_month):
            return f"{months[month - 1]} {first}–{last}, {year}"
        if year == end_year:
            return (f"{months[month - 1]} {first} – "
                    f"{months[end_month - 1]} {last}, {year}")
        return (f"{months[month - 1]} {first}, {year} – "
                f"{months[end_month - 1]} {last}, {end_year}")
    except Exception:
        # A malformed date must not take the packet down; a sponsor needs the
        # codes far more than the dateline.
        return ""


def qr_svg(payload: str) -> str:
    """An inline SVG QR. Scales cleanly to print and needs no image file.

    The code travels in the URL FRAGMENT, never the query string, so it is never
    sent to a server, never lands in an access log, and never leaks through a
    Referer header.
    """
    buffer = io.BytesIO()          # segno's SVG writer emits bytes, not text
    segno.make(payload, error="m").save(
        buffer, kind="svg",
        xmldecl=False,             # this is going inline into an HTML document
        svgns=True,
        scale=1, border=0,
        omitsize=True,             # let CSS size it; keeps the viewBox intact
        svgclass=None, lineclass=None,
        dark="#000000",            # black, so it survives a grayscale printer
    )
    return buffer.getvalue().decode("utf-8")


# ---------------------------------------------------------------------------
# Shared chrome
# ---------------------------------------------------------------------------

PRINT_CSS = """
@page { size: Letter; margin: 0.75in; }

/* The print palette. Navy and purple become black, slate mid grey, mist light
   grey; gold and Columbia blue are dropped. Hierarchy is rule weight and type
   weight, so everything survives a grayscale school printer. */
:root {
  --ink: #000; --slate: #444; --mist: #bbb; --paper: #fff;
}

* { box-sizing: border-box; }
body {
  margin: 0; background: var(--paper); color: var(--ink);
  font-family: "Literata", Georgia, "Times New Roman", serif;
  font-size: 11pt; line-height: 1.45;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
h1, h2, h3 { font-weight: 600; margin: 0 0 0.4em; line-height: 1.2; }
h1 { font-size: 20pt; letter-spacing: -0.01em; }
h2 { font-size: 13pt; }
p { margin: 0 0 0.7em; }
strong { font-weight: 700; }

.meta, th, .label, .rail {
  font-family: "IBM Plex Sans", -apple-system, "Segoe UI", sans-serif;
}
.mono, .code, td.num, .num {
  font-family: "IBM Plex Mono", "SFMono-Regular", Consolas, monospace;
  font-variant-numeric: tabular-nums;
}
.label {
  font-size: 7.5pt; letter-spacing: 0.14em; text-transform: uppercase;
  color: var(--slate); font-weight: 600;
}

/* THE TABULA. A 1px rule box with a second hairline inset 3px on the top and
   bottom edges only -- a restrained echo of inscriptional double-ruling. This
   is the one place to spend boldness; everything around it stays quiet. It is
   the signature element and there is deliberately no second one. */
.tabula {
  border: 1px solid var(--ink);
  padding: 10pt 12pt;
  margin: 0 0 14pt;
  position: relative;
}
.tabula::before, .tabula::after {
  content: ""; position: absolute; left: 0; right: 0;
  border-top: 0.5pt solid var(--ink);
}
.tabula::before { top: 3px; }
.tabula::after { bottom: 3px; }
/* overflow-wrap keeps a very long surname inside the box instead of pushing it
   through the right-hand rule. The parser accepts names of any length -- there
   is no limit in the schema and there should not be one -- so the layout has to
   cope rather than the data being trimmed to fit it. */
.tabula .name {
  font-size: 19pt; font-weight: 600; margin: 2pt 0 6pt;
  overflow-wrap: anywhere; word-wrap: break-word;
}
/* A very long name is set smaller rather than allowed to run to four lines.
 *
 * `overflow-wrap: anywhere` already stops it overflowing the sheet -- it wraps
 * -- but at 19pt an 82-character name takes four lines and pushes the QR and
 * the instructions down the page. Two steps down keeps the longest real name
 * to two lines and is still far larger than anything else on the sheet, which
 * is the point: a sponsor sorting a stack must not hand the wrong page to the
 * wrong student.
 *
 * The threshold is applied in Python, not in CSS, because CSS cannot count
 * characters. See _packet_sheet. */
.tabula .name--long { font-size: 15pt; }
table.grid { width: 100%; border-collapse: collapse; margin: 10pt 0; }
table.grid th, table.grid td {
  border-bottom: 0.5pt solid #B9BEC6; padding: 5pt 4pt; text-align: left;
  font-size: 10pt;
}
table.grid th { font-size: 8pt; letter-spacing: 0.08em; text-transform: uppercase; }
table.grid .tick { width: 30pt; }
table.grid td.tick { border: 0.5pt solid #102A56; height: 18pt; }
table.grid .mid { text-align: center; width: 40pt; }
.tabula .name--verylong { font-size: 12.5pt; }
.tabula .row {
  display: flex; justify-content: space-between; align-items: baseline;
  gap: 12pt;
}
.tabula .code { font-size: 14pt; letter-spacing: 0.06em; font-weight: 500; }

hr.rule { border: 0; border-top: 1px solid var(--ink); margin: 14pt 0; }
hr.hair { border: 0; border-top: 1px solid var(--mist); margin: 10pt 0; }

table { width: 100%; border-collapse: collapse; }
th {
  text-align: left; font-size: 7.5pt; letter-spacing: 0.12em;
  text-transform: uppercase; color: var(--slate);
  border-bottom: 1px solid var(--ink); padding: 4pt 6pt 4pt 0;
}
td { padding: 5pt 6pt 5pt 0; border-bottom: 1px solid var(--mist); }
td.num, th.num { text-align: right; padding-right: 0; }
/* Total due, Received and Balance: set apart from the lines above them. */
tr.sum td { font-weight: 600; border-bottom: 0; }
td.sum-label { text-align: right; padding-right: 12pt; }
tr.sum.first td { border-top: 1.5px solid var(--ink); padding-top: 8pt; }

.footer {
  margin-top: 16pt; padding-top: 6pt; border-top: 1px solid var(--mist);
  font-size: 8pt; color: var(--slate);
}
/* Each sheet starts a new page, expressed as a break BEFORE rather than
 * after. `break-after` with a `:last-child` exemption produced a blank final
 * page every time, because the exemption never matched: `_document` puts the
 * footer div after the body, so the last sheet always had a sibling. Stated
 * this way there is nothing to exempt. */
.sheet + .sheet { break-before: page; }
/* Nobody's credential may split across two pages. */
.tabula, .keep { break-inside: avoid; }

.warn {
  border: 1px solid var(--ink); padding: 8pt 10pt; margin: 12pt 0;
  font-size: 9.5pt;
}
/* The theme, set as an epigraph. Latin in Literata italic at display size,
   the translation beneath in Plex Sans, the citation as letterspaced small
   capitals -- the same treatment as the masthead on screen. */
.epigraph { margin: 14pt 0; max-width: 26em; }
.epigraph .latin { font-style: italic; font-size: 15pt; line-height: 1.25;
                   margin: 0 0 4pt; }
.epigraph .english { font-family: "IBM Plex Sans", sans-serif; font-size: 9.5pt;
                     margin: 0 0 2pt; color: var(--slate); }

.qr { width: 108pt; height: 108pt; }
.qr svg { width: 100%; height: 100%; display: block; }
.split { display: flex; gap: 18pt; align-items: flex-start; }
.split > .body { flex: 1 1 auto; }
.split > .aside { flex: 0 0 auto; text-align: center; }

@media screen {
  body { padding: 0.75in; max-width: 8.5in; margin: 0 auto; }
  .screen-note {
    background: #F8F5EE; border: 1px solid #B9BEC6; padding: 10pt 12pt;
    margin-bottom: 16pt; font-size: 9.5pt;
    font-family: "IBM Plex Sans", sans-serif;
  }
}
@media print { .screen-note { display: none; } }
"""


def _level_and_city(school) -> str:
    """'High school · Irvine', or just 'High school' when there is no city."""
    level = {"HS": "High school", "MS": "Middle school"}.get(
        _field(school, "level"), "")
    city = _field(school, "city") or ""
    return " · ".join(part for part in (level, city) if part)


def _document(title: str, body: str, footer: str) -> str:
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)}</title>
<style>{PRINT_CSS}</style>
</head><body>
{body}
<div class="footer">{footer}</div>
</body></html>"""


def _footer(tx: Tx) -> str:
    """The convention contact address, on the footer of every printed page."""
    return (f"{_esc(settings.get(tx, 'convention.ordinal'))} California Junior "
            f"Classical League State Convention &middot; "
            f"{_esc(settings.get(tx, 'convention.venue_name'))} &middot; "
            f"{_esc(settings.get(tx, 'convention.venue_address'))} &middot; "
            f"{_esc(settings.get(tx, 'convention.contact_email'))}")


def _markdown_ish(text: str) -> str:
    """The small subset of Markdown the editable documents actually use.

    Bold, bullet lists, and paragraphs. Deliberately not a Markdown library: the
    slim image has to cold-start in a couple of seconds, and this is three
    hundred bytes of prose in a printed packet.
    """
    import re

    out, in_list = [], False
    for raw in (text or "").split("\n"):
        line = raw.rstrip()
        stripped = line.strip()
        if stripped.startswith(("- ", "* ")):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{_inline(stripped[2:])}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if stripped:
            out.append(f"<p>{_inline(stripped)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def _inline(text: str) -> str:
    import re
    escaped = _esc(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)


def _document_body(tx: Tx, key: str) -> str:
    row = tx.one("documents.get", (key,))
    return _markdown_ish(row["body_md"]) if row else ""


# ---------------------------------------------------------------------------
# The packet
# ---------------------------------------------------------------------------

def render_packet(tx: Tx, school: dict, *, only_person: int | None = None,
                  only_people: list[int] | None = None,
                  codes: dict[int, str] | None = None,
                  base_url: str = "https://state.uhsjcl.org") -> str:
    """One sheet per attendee, plus a chapter cover and the paper-form checklist.

    `only_person` renders a single sheet, which is what the reprint after a code
    regeneration uses.

    `codes` maps person id to the PLAINTEXT code, and is supplied only by a
    caller that has just minted them -- the roster paste, and a reissue. It is
    never read from the database, because only the HMAC is there. Without it
    every sheet prints blocks where the code would be, which is correct for a
    preview and useless for a packet somebody is about to hand out.

    THE SHEET IS A BEARER CREDENTIAL. It says so, and it shows the attendee's
    name large enough that a sponsor cannot hand the wrong page to the wrong
    student.
    """
    people = [dict(r) for r in tx.all("roster.list", (school["id"],))]
    people = [p for p in people if p["status"] == "active"]
    if only_person is not None:
        people = [p for p in people if p["id"] == only_person]
    elif only_people:
        # Keep the caller's order, so the printed stack matches the list the
        # sponsor just ticked rather than alphabetical order.
        wanted = {p["id"]: p for p in people}
        people = [wanted[i] for i in only_people if i in wanted]
    else:
        # THE WHOLE PACKET IS APPROVED PEOPLE ONLY. A student waiting for
        # approval already holds their own login token, shown to them once
        # when they joined, so there is no readable code to print for them.
        # Asking for one by name (a reissue) is a different matter and is
        # honoured above.
        people = [p for p in people if p["approval"] == "approved"]

    # A subset is a handful of replacement sheets, not a packet. The cover
    # ("this packet contains one sheet per attendee") and the paper-forms page
    # would both be lies on a three-page reprint.
    whole_packet = only_person is None and not only_people

    parts = []
    if whole_packet:
        parts.append(_packet_cover(tx, school, people))

    for person in people:
        parts.append(_packet_sheet(tx, school, person, base_url,
                                   (codes or {}).get(person["id"])))

    if whole_packet:
        parts.append(_paper_forms_page(tx, people))

    note = (
        '<div class="screen-note"><strong>Print view.</strong> '
        'Use your browser&rsquo;s print command, or download the PDF. '
        'Each attendee&rsquo;s sheet starts on its own page.</div>'
    )
    title = (f"Packet - {school['name']}" if whole_packet
             else f"Access sheets - {school['name']}")
    return _document(title, note + "\n".join(parts), _footer(tx))


def _packet_cover(tx: Tx, school: dict, people: list[dict]) -> str:
    delegates = sum(1 for p in people if p["person_type"] == "delegate")
    adults = len(people) - delegates

    # The theme's one privileged placement in this document. It appears on the
    # cover and nowhere else in the packet -- an epigraph on thirty consecutive
    # credential sheets would be ornament, and ornament is what this design has
    # a budget of zero for.
    theme = f"""
  <div class="epigraph">
    <p class="latin">{_esc(settings.get(tx, 'convention.theme_latin'))}</p>
    <p class="english">{_esc(settings.get(tx, 'convention.theme_english'))}</p>
    <p class="label">{_esc(settings.get(tx, 'convention.theme_citation'))}</p>
  </div>"""

    return f"""
<section class="sheet">
  <div class="label rail">{_esc(convention_dates(tx))}</div>
  <h1>{_esc(settings.get(tx, 'convention.ordinal'))} CAJCL State Convention</h1>
  <div class="meta label">Chapter packet</div>
{theme}
  <hr class="rule">

  <div class="tabula">
    <div class="label">Chapter</div>
    <div class="name">{_esc(school['name'])}</div>
    <div class="row">
      <span>{_esc(_level_and_city(school))}</span>
      <span>{delegates} delegates &middot; {adults} adults</span>
    </div>
  </div>

  {_document_body(tx, 'packet_cover')}
</section>"""


def _name_size(name: str) -> str:
    """Which size class a name needs, if any.

    Counted here because CSS cannot count characters. The thresholds are where
    a name stops fitting on two lines at the size above, measured against the
    printed sheet's text column rather than guessed.
    """
    length = len(name)
    if length > 60:
        return " name--verylong"
    if length > 38:
        return " name--long"
    return ""


def _person_number(school: dict, person: dict) -> str:
    """07014 -- chapter 07, their 14th person.

    Read aloud over a phone this identifies somebody exactly, and a stack of
    two chapters' sheets shuffled together sorts back apart without opening the
    site. The old number was `people.id` padded to four digits, which is a row
    id and reads like one.

    NOT A SECRET, and it must never become one. It is printed beside the login
    token and is deliberately guessable, like a seat number. The code itself
    stays nine random characters and encodes nothing about who holds it.
    """
    chapter = _field(school, "number") or 0
    within = _field(person, "school_seq") or 0
    return f"{chapter:02d}{within:03d}"


def _calendar_day(text: str | None) -> str:
    """2026-11-20 -> November 20, 2026. A cheque's date is a calendar day with
    no zone; anything that does not parse is printed as it came."""
    import datetime as _dt
    try:
        day = _dt.date.fromisoformat(str(text)[:10])
    except ValueError:
        return str(text or "")
    return f"{day.strftime('%B')} {day.day}, {day.year}"


def _field(row, key):
    """A column that may be absent. `sqlite3.Row` has no `.get`, and a caller
    passing one straight through should not take the whole page down."""
    try:
        return row[key]
    except (KeyError, IndexError):
        return None


def _packet_sheet(tx: Tx, school: dict, person: dict, base_url: str,
                  code: str | None = None) -> str:
    """One attendee's sheet.

    THE CODE IS NEVER READ FROM THE DATABASE. Only its HMAC is stored, and that
    is the point. `code` is passed in by whichever caller has just minted it,
    lives for one render, and is written nowhere.

    With no code the sheet prints blocks and says the sheet is a preview. That
    is the honest thing for a preview and the wrong thing for a packet, which is
    why the paste and the reissue both pass one.
    """
    name = " ".join(filter(None, [
        person["first_name"], person["middle_name"], person["last_name"],
        person["suffix"]]))
    if person["person_type"] == "delegate":
        kind, instructions = "Delegate", "packet_instructions"
    elif person.get("adult_type") == "sponsor":
        kind, instructions = "Sponsor", "packet_instructions_sponsor"
    elif person.get("adult_type") == "chaperone":
        kind, instructions = "Chaperone", "packet_instructions_adult"
    else:
        kind, instructions = "Adult", "packet_instructions_adult"
    # The code travels in the URL FRAGMENT, which browsers do not send to a
    # server and which stays out of every access log on the way.
    shown = code or (person["code_prefix"] + "-█████"
                                             "-█████")
    magic = f"{base_url}/#/enter/{shown}"
    # A preview has no code, and a QR of the blocks would scan to a sign-in
    # that cannot work. Leave the square out rather than print a dud.
    qr_block = ("" if not code else f"""<div class="aside">
      <div class="qr">{qr_svg(magic)}</div>
      <div class="label" style="margin-top:6pt">Scan to sign in</div>
    </div>""")

    return f"""
<section class="sheet">
  <div class="label rail">{_esc(convention_dates(tx))} &middot; {_esc(school['name'])}</div>

  <div class="tabula keep">
    <div class="label">{_esc(kind.upper())}</div>
    <div class="name{_name_size(name)}">{_esc(name)}</div>
    <div class="row">
      <span class="code mono">{_esc(shown)}</span>
      <span class="mono label">#&nbsp;{_person_number(school, person)}</span>
    </div>
  </div>

  <div class="split">
    <div class="body">
      <h2>{'Finish your registration' if kind == 'Delegate'
           else 'What to do next'}</h2>
      {_document_body(tx, instructions)}
    </div>
    {qr_block}
  </div>

  <div class="warn keep">
    <strong>This sheet is your key.</strong> Anyone holding it can sign in as
    {_esc(person['first_name'])}. Keep it somewhere safe, and do not photograph
    it or post it. If it is lost, ask
    {'a convention chair' if kind == 'Sponsor' else 'your sponsor'}
    for a new login token &mdash; the old one stops working straight away.
  </div>
</section>"""


def _paper_forms_page(tx: Tx, people: list[dict]) -> str:
    """The forms THESE people need, not all three unconditionally.

    A chaperone reading "Student Waiver -- every delegate. Requires a parent or
    guardian signature" has to work out that two of the three lines are not
    about them, which is exactly the kind of reading nobody does on a form.
    """
    has_delegates = any(p["person_type"] == "delegate" for p in people)
    has_adults = any(p["person_type"] != "delegate" for p in people)

    # The Convention Book's names: one Medical Form for everybody, and the
    # CAJCL Waiver for students only.
    lines = []
    if has_delegates:
        lines.append("<li><strong>CAJCL Waiver</strong> &mdash; every "
                     "student. Signed by a parent or guardian.</li>")
    if has_delegates or has_adults:
        lines.append("<li><strong>Medical Form</strong> &mdash; everyone "
                     "attending: students (signed by a parent or guardian), "
                     "sponsors and chaperones.</li>")

    count = {1: "This form is", 2: "These two forms are",
             3: "These three forms are"}.get(len(lines), "These forms are")

    return f"""
<section class="sheet">
  <div class="label rail">{_esc(convention_dates(tx))}</div>
  <h1>Required paper forms</h1>
  <hr class="rule">
  <p>{count} <strong>not</strong> completed online. Print them, sign them by
  hand, and return them to your sponsor.</p>
  <ul>{''.join(lines)}</ul>
  <p>Your sponsor scans {'them' if len(lines) > 1 else 'it'} into your
  chapter&rsquo;s private Google Drive folder and mails the signed paper with
  the chapter&rsquo;s check. The scans are deleted after the convention.</p>
  <p>Legibility and signatures are checked at Friday check-in, so write clearly
  and do not leave a field blank.</p>
</section>"""


# ---------------------------------------------------------------------------
# The join sheet
# ---------------------------------------------------------------------------

def render_join_sheet(tx: Tx, school: dict,
                      *, base_url: str = "https://state.uhsjcl.org") -> str:
    """One page, the same for every student: the chapter's join code, a QR that
    opens the join screen with it filled in, and the instructions.

    THE REPLACEMENT FOR A STACK OF INDIVIDUAL SHEETS. A sponsor who expects
    twenty of forty students prints twenty copies of this and tucks the paper
    forms behind each. Nothing on it belongs to anybody, so there is nothing to
    hand to the right person and nothing to guard: the code only ever creates a
    pending delegate in this chapter, and the sponsor can close or replace it.
    """
    code = school.get("join_code")
    if not code:
        shown = "████-████"
        magic = f"{base_url}/#/join"
    else:
        shown = f"{code[:4]}-{code[4:]}"
        magic = f"{base_url}/#/join/{code}"

    closed = ("" if school.get("join_open", 1) else
              '<div class="warn keep"><strong>Joining is closed.</strong> '
              'This code will not admit anyone until the sponsor reopens it.'
              '</div>')

    sheet = f"""
<section class="sheet">
  <div class="label rail">{_esc(convention_dates(tx))} &middot; {_esc(school['name'])}</div>

  <div class="tabula keep">
    <div class="label">JOIN {_esc(school['name'].upper())}</div>
    <div class="name">Join code</div>
    <div class="row">
      <span class="code mono" style="font-size:26pt">{_esc(shown)}</span>
    </div>
  </div>

  {closed}
  <div class="split">
    <div class="body">
      <h2>How to register</h2>
      {_document_body(tx, 'join_instructions')}
    </div>
    <div class="aside">
      <div class="qr">{qr_svg(magic)}</div>
      <div class="label" style="margin-top:6pt">Scan to join</div>
    </div>
  </div>

  <div class="warn keep">
    <strong>Paper forms first.</strong> Your sponsor gives out this code only
    after your signed paper forms are turned in: the CAJCL Waiver and the
    Medical Form for a student, the Medical Form for an adult. They are never
    completed online.
  </div>
</section>"""
    # THE CONSENT GATE (2027 Convention Book): no student data before a
    # parent has signed. The sponsor enforces it by when they hand this out.
    note = (
        '<div class="screen-note"><strong>Print view.</strong> '
        'Every copy is the same. Give one to a student only after their '
        'signed waiver and medical form are in your hands.</div>'
    )
    return _document(f"Join sheet - {school['name']}", note + sheet, _footer(tx))


# ---------------------------------------------------------------------------
# The invoice
# ---------------------------------------------------------------------------

def invoice_context(tx: Tx, school: dict) -> dict:
    """The numbers behind an invoice, as data. Used by the API and the template.

    Every line the sponsor is charged for is returned separately, including the
    free-adult allowance, so the arithmetic is visible rather than magic. A
    sponsor who cancels a delegate and sees the bill fall by $65 instead of $140
    can find the reason on this page instead of sending an email.
    """
    counters = dict(tx.one("stats.for_school", (school["id"],)) or {})
    fees = settings.fee_settings(tx)
    payments = [dict(r) for r in tx.all("payments.for_school", (school["id"],))]

    delegates, adults = stats.billable_counts({
        "delegates_active": counters.get("delegates_active", 0),
        "delegates_cancelled_paid": counters.get("delegates_cancelled_paid", 0),
        "adults_active": counters.get("adults_active", 0),
        "adults_cancelled_paid": counters.get("adults_cancelled_paid", 0),
        "adults_scl": counters.get("adults_scl", 0),
        "delegates_sub_free": counters.get("delegates_sub_free", 0) or 0,
        "adults_sub_free": counters.get("adults_sub_free", 0) or 0,
    })
    scl = counters.get("adults_scl", 0) or 0

    ratio = fees["fee.adult_ratio"] or 10
    free_adults = -(-delegates // ratio)          # ceil, without importing math
    chargeable_adults = max(0, adults - free_adults)
    owed = counters.get("amount_owed_cents", 0)
    paid = counters.get("amount_paid_cents", 0)
    gross = (delegates * fees["fee.delegate_cents"]
             + chargeable_adults * fees["fee.extra_adult_cents"])
    percent = int(school.get("discount_percent") or 0)
    percent_cents = 0 if school["billing_exempt"] else min(
        gross, stats.percent_off(gross, percent))
    fixed_cents = max(0, (counters.get("discount_cents", 0) or 0) - percent_cents)

    return {
        "school": dict(school),
        "exempt": bool(school["billing_exempt"]),
        "lines": [
            {"label": "Delegates", "count": delegates,
             "unit_cents": fees["fee.delegate_cents"],
             "amount_cents": delegates * fees["fee.delegate_cents"]},
            {"label": "Adults included at no charge",
             "count": min(free_adults, adults), "unit_cents": 0,
             "amount_cents": 0,
             "note": f"one per {ratio} delegates"},
            {"label": "Additional adults", "count": chargeable_adults,
             "unit_cents": fees["fee.extra_adult_cents"],
             "amount_cents": chargeable_adults * fees["fee.extra_adult_cents"]},
            {"label": "SCL members", "count": scl, "unit_cents": 0,
             "amount_cents": 0, "note": "no charge"},
        ],
        "discount_cents": counters.get("discount_cents", 0),
        "discount_percent": percent,
        "discount_percent_cents": percent_cents,
        "discount_fixed_cents": fixed_cents,
        "discount_reason": school.get("discount_reason"),
        "amount_owed_cents": owed,
        "amount_paid_cents": paid,
        "balance_cents": owed - paid,
        "payments": payments,
        "counts": {"delegates_billable": delegates, "adults_billable": adults,
                   "delegates_cancelled_paid": counters.get("delegates_cancelled_paid", 0)},
        "remit_to": settings.get(tx, "invoice.remit_to"),
        "remit_address": settings.get(tx, "invoice.remit_address"),
        "due": clock.render_local(settings.get_datetime(tx, "deadline.payment"),
                                  with_time=False)
        if settings.get_datetime(tx, "deadline.payment") else "",
    }


def render_signin_sheet(tx: Tx, item: dict, people: list[dict]) -> str:
    """A proctor's sign-in sheet for one test or activity.

    Printed and carried into a room. It has to work with no power, no signal
    and a pen -- which is why it is a list with a box beside each name rather
    than anything cleverer.

    Sorted by chapter, then surname, because delegates arrive in chapter
    groups. Grade and Latin level are here so a proctor can spot somebody in
    the wrong room before the paper goes out rather than after.
    """
    rows = []
    for person in people:
        name = " ".join(filter(None, [
            person["first_name"], person.get("middle_name"),
            person["last_name"], person.get("suffix")]))
        rows.append(f"""
  <tr>
    <td class="tick"></td>
    <td>{_esc(name)}</td>
    <td>{_esc(person['school_name'])}</td>
    <td class="mid">{_esc(person.get('grade') or '')}</td>
    <td class="mid">{_esc(person.get('latin_level') or '')}</td>
  </tr>""")

    body = f"""
<section class="sheet">
  <div class="label rail">{_esc(convention_dates(tx))}</div>

  <div class="tabula keep">
    <div class="label">{_esc(item.get('category', '').upper())}</div>
    <div class="name">{_esc(item['name'])}</div>
    <div class="row">
      <span class="mono label">{len(people)} entered</span>
      <span class="mono label">Room _____________</span>
    </div>
  </div>

  <p class="small">Tick each delegate as they arrive. A name not on this list
  is not entered &mdash; send them to the registration desk rather than turning
  them away, because a sponsor may have added them today.</p>

  <table class="grid">
    <thead>
      <tr><th class="tick">Here</th><th>Name</th><th>Chapter</th>
          <th class="mid">Grade</th><th class="mid">Latin</th></tr>
    </thead>
    <tbody>{''.join(rows)}</tbody>
  </table>

  <p class="small">Proctor ________________________________
  &nbsp;&nbsp; Started _________ &nbsp;&nbsp; Collected _________</p>
</section>"""

    note = ('<div class="screen-note"><strong>Print view.</strong> '
            'Use your browser&rsquo;s print command.</div>')
    return _document(f"{item['name']} - sign-in sheet", note + body, _footer(tx))


def render_invoice(tx: Tx, school: dict) -> str:
    ctx = invoice_context(tx, school)

    if ctx["exempt"]:
        # A blank invoice reads as a bug. Say why, in words.
        body = f"""
<div class="label rail">{_esc(convention_dates(tx))}</div>
<h1>Invoice</h1>
<hr class="rule">
<div class="tabula">
  <div class="label">Chapter</div>
  <div class="name">{_esc(school['name'])}</div>
  <div class="row"><span>Nothing due</span>
  <span class="mono label">#&nbsp;{_field(school, 'number') or 0:02d}</span></div>
</div>
{_document_body(tx, 'invoice_exempt_note')}"""
        return _document(f"Invoice - {school['name']}", body, _footer(tx))

    rows = []
    for line in ctx["lines"]:
        if not line["count"] and not line["amount_cents"]:
            continue
        unit = money(line["unit_cents"]) if line["unit_cents"] else "&mdash;"
        # Parenthesised. Without the brackets the line read
        # "Adults included at no charge ONE PER 10 DELEGATES" -- body type
        # running straight into small capitals with no mark to say the voice
        # had changed, which looked like a rendering fault rather than an aside.
        note = (f' <span class="label">({_esc(line["note"])})</span>'
                if line.get("note") else "")
        rows.append(
            f'<tr><td>{_esc(line["label"])}{note}</td>'
            f'<td class="num mono">{line["count"]}</td>'
            f'<td class="num mono">{unit}</td>'
            f'<td class="num mono">{money(line["amount_cents"])}</td></tr>')

    reason = (f' <span class="label">({_esc(ctx["discount_reason"])})</span>'
              if ctx["discount_reason"] else "")
    if ctx["discount_percent_cents"]:
        rows.append(
            f'<tr><td>Discount, {ctx["discount_percent"]}%{reason}</td>'
            f'<td class="num mono"></td><td class="num mono"></td>'
            f'<td class="num mono">-{money(ctx["discount_percent_cents"])}</td></tr>')
        reason = ""
    if ctx["discount_fixed_cents"]:
        rows.append(
            f'<tr><td>Discount{reason}</td><td class="num mono"></td>'
            f'<td class="num mono"></td>'
            f'<td class="num mono">-{money(ctx["discount_fixed_cents"])}</td></tr>')

    payment_rows = "".join(
        f'<tr><td>{_esc(_calendar_day(p["received_on"] or p["created_at"][:10]))}</td>'
        f'<td>{_esc(p["method"] or "")} {_esc(p["reference"] or "")}</td>'
        f'<td class="num mono">{money(p["amount_cents"])}</td></tr>'
        for p in ctx["payments"]) or \
        '<tr><td colspan="3" class="label">No payments recorded yet.</td></tr>'

    cancelled_note = ""
    if ctx["counts"]["delegates_cancelled_paid"]:
        n = ctx["counts"]["delegates_cancelled_paid"]
        cancelled_note = (
            f'<p class="label">Includes {n} attendee{"" if n == 1 else "s"} who '
            f'withdrew after payment was received. There are no refunds, so they '
            f'remain on this invoice.</p>')

    body = f"""
<div class="label rail">{_esc(convention_dates(tx))}</div>
<h1>Invoice</h1>
<hr class="rule">

<div class="tabula">
  <div class="label">Chapter</div>
  <div class="name">{_esc(school['name'])}</div>
  <div class="row">
    <span>{_esc(_level_and_city(school))}</span>
    <span class="mono label">#&nbsp;{_field(school, 'number') or 0:02d}</span>
  </div>
</div>

<table>
  <thead><tr><th>Item</th><th class="num">Count</th>
  <th class="num">Each</th><th class="num">Amount</th></tr></thead>
  <tbody>{''.join(rows)}</tbody>
  <tfoot>
    <tr class="sum first"><td colspan="3" class="sum-label">Total due</td>
        <td class="num mono">{money(ctx['amount_owed_cents'])}</td></tr>
    <tr class="sum"><td colspan="3" class="sum-label">Received</td>
        <td class="num mono">{money(ctx['amount_paid_cents'])}</td></tr>
    <tr class="sum"><td colspan="3" class="sum-label">Balance</td>
        <td class="num mono">{money(ctx['balance_cents'])}</td></tr>
  </tfoot>
</table>
{cancelled_note}

<hr class="hair">
<h2>Payments received</h2>
<table>
  <thead><tr><th>Date</th><th>Method</th><th class="num">Amount</th></tr></thead>
  <tbody>{payment_rows}</tbody>
</table>

<hr class="hair">
<div class="keep">
  <div class="label">Payment due</div>
  <p><strong>{_esc(ctx['due'])}</strong></p>
  <div class="label">Remit to</div>
  <p>{_esc(ctx['remit_to'])}<br>{_esc(ctx['remit_address'])}</p>
  {_document_body(tx, 'invoice_terms')}
</div>"""
    return _document(f"Invoice - {school['name']}", body, _footer(tx))
