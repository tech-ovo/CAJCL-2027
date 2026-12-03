# CAJCL State Convention website

Registration, forms, invoices, schedule and contests for the CAJCL State
Convention. Built for the 72nd convention (University High School, Irvine,
March 12–13, 2027) and meant to be handed to next year's host.

The site is **state.uhsjcl.org**. Questions: **state@uhsjcl.org**.

---

## New chair? Start here

**Registration Chair:** read [`docs/REGISTRATION.md`](docs/REGISTRATION.md). It
covers adding a chapter and its sponsors, the welcome email the site drafts for
you, payments, and the phone lookup. You never need this repository.

**Convention President, setting up a new year:**

1. Go to **state.uhsjcl.org/_admin/#/president** (or **/#/president** once the
   site is open) and press *Email me a sign-in
   code*. The code goes to conventionpresident@cajcl.org.
2. **Settings → Site**: write the Coming soon page, and keep the mode on
   *Coming soon* until registration opens.
3. **Chapters → Add a chapter** for each host chapter. **Settings → Roles →
   Add a board member** for each chair (name, chapter, title, roles, the email
   their sign-in codes go to). Send each their login token yourself.
4. **Settings → Values**: dates, fees, deadlines, contact address.
   **Settings → Printed wording**: every sentence on the PDFs and the drafted
   emails.
5. When registration opens: **Settings → Site → Open**. After the convention:
   *See you next year*.

**Technology Chair:** [`docs/COMMANDS.md`](docs/COMMANDS.md) for every command
you might need; [`docs/DEPLOY.md`](docs/DEPLOY.md) to go live (Modal,
Turso, GitHub Pages, Apps Script for mail);
[`docs/RUNBOOK.md`](docs/RUNBOOK.md) when something breaks;
[`docs/carl/launch-plan.md`](docs/carl/launch-plan.md) for what is done and what
is left.

**A parent, school, or CAJCL officer asking about privacy:**
[`docs/PRIVACY_POLICY.md`](docs/PRIVACY_POLICY.md) in plain language, and
[`docs/COMPLIANCE.md`](docs/COMPLIANCE.md) → *Questions stakeholders ask*.

---

## How registration works (the 2027 Convention Book)

1. The sponsor registers the chapter on the **CAJCL database** and is confirmed
   in good standing.
2. A Registration Chair adds the chapter and its sponsors here, and emails the
   sponsors their **login tokens** and the chapter's **join code** (drafted by
   the site, sent by hand from state@uhsjcl.org).
3. Sponsors collect each student's signed **CAJCL Waiver** and **Medical Form**
   on paper, and only then hand out the join code. Students and adults
   (chaperones, SCL) join, and the sponsor approves them.
4. Everyone fills in their own sheet online by February 13. The sponsor mails
   one check and all the paper forms.

Sponsors and chairs get a six-digit code by email when they sign in on a new
browser. Students and other adults do not.

---

## For developers

```bash
pip install -r backend/requirements.txt
pip install pytest httpx esprima fonttools brotli

export CODE_PEPPER="anything-for-local-work"
python scripts/seed.py --db dev.db --reset      # demo chapters, ~190 people
uvicorn backend.api:app --reload --port 8000

# in a second terminal
python -m http.server 8080 --directory frontend/public
```

Open <http://localhost:8080>. The seed prints the login tokens you need. Run the
tests with `python -m pytest backend/tests -q -p no:warnings`. Rules for working
in the code are in [`CLAUDE.md`](CLAUDE.md) and the five rules below.

The public site's mode (Coming soon / Open / See you next year) is read from the
database at build time by `scripts/build_site.py`; see `backend/lib/site.py`.

---

## What lives where

```
frontend/public      the site. Plain ES modules, no bundler, no build step.
frontend/landing.template.html   the Coming soon / See you next year page
  tokens.css         EVERY colour, font, and spacing step. The only one.
  app.css            the design system
  js/                one module per page
  fonts/             self-hosted woff2 subsets, Latin Extended-A included
backend
  api.py             every endpoint. No Modal import, so it runs anywhere.
  app.py             the thin Modal wrapper: two images, three crons
  lib/               the actual logic, one concern per file
  queries/           ALL SQL. Nothing anywhere else builds a statement.
  migrations/        forward-only; 001/002 are the 2027 baseline
  workers/           fat-image jobs; each runs standalone in a Colab
  tests/
apps-script          the Apps Script (mail; Drive ops off), deployed by
                     .github/workflows/apps-script.yml
scripts              seed, exports, font build, query-plan check, usage
certamen-bot         the Certamen practice arena (React + Vite). Builds into
                     frontend/public/certamen/ and links the site's own
                     tokens.css and app.css, so it re-skins with the site.
docs                 the specification, the risks, and the runbook
```

---

## The five rules

Everything here follows from these. If a change fights one of them, the change
is wrong.

**1. Reads are the only quota that can be blown, and only by bad queries.**
In Turso a "row read" is a row *scanned*. Exceeding the monthly quota returns
`BLOCKED` and the database stops answering — you cannot pay your way out during
convention. So: every index is declared in the migration that creates its table,
every list view is one query with a JOIN, aggregates are never computed live,
and CI runs `EXPLAIN QUERY PLAN` over every query and fails on a `SCAN` of any
table over 200 rows.

**2. Brand and layout are code. Convention operations are data.**
Next year's commissioners *will* edit the palette, the typeface, and the
masthead — that is what `tokens.css` is for. They must never have to edit code
to change a fee, a deadline, a venue, the activity catalog, or a line of printed
prose. If running a convention requires a deploy, something is in the wrong
layer.

**3. Nothing changes data without an audit entry, in the same transaction.**
Enforced in `backend/lib/db.py`, not by reviewer discipline: a transaction that
mutated and did not audit refuses to commit.

**4. Scopes reach a person only through roles.**
`person_roles → roles → role_scopes`. There is no `person_scopes` table and
there must never be one — every authorization test checks that path and only
that path.

**5. No real student data and no secrets in the repo.**
The repository is public (open source), so nothing secret or personal may ever
be committed: `board.json`, `codes.txt`, `*.db` and `.clasprc.json` are
gitignored, and secrets live in Modal and GitHub Actions. Every name
in the seed is invented. Delegates have no email addresses and the database
refuses to store one. Medical forms and waivers stay on paper and never touch
this system.

---

## The things most likely to break

| | |
|---|---|
| **A sponsor commits a roster twice** | The single most damaging accident available to them. Prevented by a `UNIQUE` idempotency key, not by an application check — an application check loses to two concurrent requests. |
| **The theme's macrons vanish** | `ā ē ī ō ū` live in Latin Extended-A, which default font subsetting silently drops, and the failure is tofu boxes on the one line the design is built around. `scripts/build_fonts.py` fails the build on it. |
| **A deadline is an hour wrong** | Deadlines are UTC instants meaning "end of day in California". Always set them through the dashboard, which computes the offset — including whether the date is PST or PDT. |
| **One sponsor reads another school's roster** | The realistic attack. Every endpoint is hit by tests with a wrong-scope and a wrong-school credential, and a route added without a guard fails the suite. |

---

## Measured, not assumed

Extrapolated to 50 chapters, 1,000 delegates and 150 adults
(`python scripts/measure_usage.py --db dev.db`):

| | Projected | Free tier | Headroom |
|---|---|---|---|
| Storage | 2.2 MB | 5 GB | 2,200× |
| Reads, normal month | 434,000 | 500 M | 1,150× |
| Reads, convention month | 1.7 M | 500 M | 288× |

Every page load is an indexed lookup. The public welcome page costs **one** row
read; a thirty-person roster costs about thirty-four.

---

## Reading the code

Start with `docs/structure.md` for what the site does, then
`backend/queries/` for every question it asks the database. Both are meant to
be read straight through.

Comments explain *why*, never *what*. Where a comment sounds emphatic, it is
usually marking a place where the obvious approach is wrong and something
already went wrong once.
