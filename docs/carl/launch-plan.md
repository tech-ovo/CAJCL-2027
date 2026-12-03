# Launch plan — registration opens mid-December 2026

Written 2 December 2026 from the 12-item request, the answers to the follow-up
questions, the **2027 CAJCL Convention Book** and **Cover Letter**, and a read of
the code at `483c865`. Nothing below is implemented yet unless it is marked ✅.

Legend: ✅ already done (mostly by Carl) · 🔧 I will build it · 📝 text or docs only ·
⏸ later (not before launch) · ❓ needs an answer before I start that step.

Order of work: **A → B → C → D → E**. F and G come after launch. The migration
squash (D3) is deliberately late, because B and C change the schema and it is
cheaper to squash once.

Baseline: `python -m pytest backend/tests -q -p no:warnings` → 1208 passed, 1
skipped (2 Dec, before any change).

---

## Status at the end of 3 December 2026

| Step | State |
|---|---|
| A. Tidy | ✅ PDFs and samples deleted; Documents section on Resources (Google Docs links; Waiver "coming soon"); Drive-folder column and its code removed; "Timothy's Drive" wording gone (Apps Script = mail only); `certamen.db` deleted; repo-is-public corrections; ADM reissue code removed; guardian fields removed and a delegate can hold no phone; Parked list in `todo.md`. ⏸ `bun.lock` goes with F1. |
| B. Site modes, `/_admin/` | ✅ `site.mode` + landing text (Settings → Site), `scripts/build_site.py`, `snapshot.yml` folded into `deploy.yml` (the daily revert is fixed), new landing page (Literata only, tokens, light/dark, no script), President sign-in (`#/president`), Add a board member, tests. |
| C. Registration | ✅ C1 one-form chapter creation with sponsors (city optional, email required, phone optional), C2 welcome-email draft + join sheet PDF, C3 phone lookup, C4 sign-in guidance, C5 adults join (chaperone/SCL), C6 self-delete while pending, C7 grade/level lock, C8 SCL never billed, C9 percentage discount + 75% shortcut, C10 payment-received draft, C11 automatic confirmation email removed, C12 alert subject. ⏳ C13 browser walk-through of the whole sponsor path. |
| D. Docs, text, PDFs | ✅ D1 privacy policy draft, D2 docs pass (README, REGISTRATION, PRIVACY §0, SECURITY, COMPLIANCE Q&A, DEPLOY, RUNBOOK, QUESTIONS, CLAUDE.md), D3 squash (`001_schema.sql` + `002_defaults.sql`, `--accept`), D4 invoice layout, D5 `scripts/render_samples.py`, D6 `docs/TEXT.md`, D7 command block (in the hand-off message). |
| E. Before going public | ⏳ needs you: deploy Apps Script, real sign-in codes, WeasyPrint check, Registration Chairs' review, flip to Open. |
| F. Certamen, guide | ⏸ after launch, as agreed. |
| G. Close the convention | ⏸ by April 12. |

---

## Next steps (updated 3 December 2026, evening)

**What happened with the first run of the commands:** in PowerShell,
`git add -A && git status` is an error (`&&` does not exist in Windows
PowerShell), so nothing new was added. `git commit` then committed only the
files that were already staged, which were the deletions, and `git push`
published that. Meanwhile `setup --reset` and `board` ran from your laptop with
the new code, so the live database has the NEW schema and your board accounts.
Result: the live server is the OLD code on the NEW database (expect errors), and
the public site shows the old dashboard. Step 1 fixes both.

### You

1. **Now:** commit and push everything (`docs/COMMANDS.md` → *Save and publish*).
   The deploy applies migration 003 (payee, catalog), deploys the new server,
   and publishes the Coming soon page. Check state.uhsjcl.org a few minutes
   later. (The *Deploy Apps Script* workflow will fail until step 2; that is
   expected and harmless.)
2. **Apps Script:** `docs/COMMANDS.md` → *Apps Script (clasp), once*.
3. **Try the sign-in codes:** state.uhsjcl.org/_admin/#/president, then sign in
   as one board member with a token from `board-codes.txt`.
4. **Hand out board tokens** from `board-codes.txt` (then delete the file).
5. **Registration Chairs:** read `docs/TEXT.md` (start with section A) and the
   samples (`python scripts/render_samples.py`); send back wording.
6. **Academics Chairs:** check tests and Graphic Arts on Settings → Catalog
   against the White Book.
7. **Mr. Muth:** send `docs/PRIVACY_POLICY.md`; get the Waiver link.
8. **When ready:** Settings → Site → Open.

### Me (Claude), in this order

1. Apply your wording from `docs/TEXT.md` (and regenerate the samples).
2. **Substitute** button on the roster: replaces a person with a new one,
   keeps the billing right, shows the pair to the chairs.
3. **Export plan:** a scheduled, tested export kept outside Turso, and a
   restore drill in `docs/RUNBOOK.md`.
4. Browser walk-through of the whole sponsor path (C13) on a blank chapter.
5. After launch: Certamen as a site page (F1), the screenshot guide (F2),
   multiple contest deadlines, then "Close the convention" (G) by April 12.

---

## Decisions already made (so nobody re-litigates them)

| Topic | Decision |
|---|---|
| Launch | Mid-December. The Book's "December 1" is read as "chapters can start on the CAJCL database". |
| Repository | **Public / open source.** Host-school names may be committed in the seed. Privacy docs that say "private repository" are wrong and get corrected. |
| Drive | Not used for launch. Contest/photo storage is decided before February. No R2/MEGA work now. |
| Automatic emails | Only the **sign-in code** and the **sponsor email-change alert**. Everything else (welcome email to sponsors, "your check arrived") is **drafted by the site, sent by hand** by a chair from state@uhsjcl.org. |
| `/_admin/` President sign-in | The yearly way in (not an emergency path): emails a sign-in code to **conventionpresident@cajcl.org** (a constant in the code; changing it = a commit). Grants `*`. Exists alongside `board.json`/`add_board.py`. |
| Site modes | Three: **Coming Soon**, **Open**, **See You Next Year**. Switching rebuilds through GitHub Actions (1–2 min). |
| Host-school students | No roles by default. Elevated by hand from `/_admin/`. |
| Chapter creation | Chair enters: name, level (MS **or** HS, never both), city (optional), and per sponsor: name, email, phone (optional). |
| Sponsor welcome email | **One email to all of a chapter's sponsors**, each token labelled. |
| Adults | Join with the **same join code** and say who they are when they make their account: **chaperone or SCL only**. |
| Book vs. code | Where they differ, **the Convention Book wins**, and both gaps (adults joining, locked name/grade/level) are fixed before launch. |
| Convention Book, Cover Letter | Google Docs, linked; the PDFs are deleted from `docs/`. |
| Guardian fields | Removed (`guardian_name`, `guardian_phone`). |
| Automatic "Registration confirmed" email | Removed. Mail infrastructure stays, so it is quick to add back. |
| Certamen | Rebuilt as a normal page of the site; React/Vite/npm dropped. |
| Apps Script deploy | Automated: a GitHub Actions workflow runs `clasp push` + `clasp deploy` when `apps-script/` changes. |
| Certamen | Tossups only (boni are just tossups). Approved delegates with a complete activity sheet. Raw chapter total plus a per-delegate column. Question source unchanged. `certamen.db` deleted. |
| Privacy policy | A Markdown file in the repo, for this website only. If an author is needed: "2027 CAJCL State Convention Board". |
| Stakeholder concerns | Folded into existing docs (`RISKS.md`, `COMPLIANCE.md`, FAQ section), no new file. |
| Text inventory | One Markdown table in `docs/` with location, current text and an empty "your version" column. |

---

## Already done (verified in the code)

- ✅ Join codes + pending approval (migration 011): `#/join`, approve/deny, approve-all, close/reopen/replace, 150-pending cap, join-code rate limit.
- ✅ Roster **Joined** column, sortable, for sponsors and for chairs (`roster.js:285`, `:1041`, `:1072`).
- ✅ Emailed sign-in codes (migration 016): sponsors and every global scope; 14-day trusted browser; adults and delegates never asked.
- ✅ Email-change policy, **as you described it**: chairs/admins cannot change their own address (`twofactor.may_change_email` excludes global scopes); a sponsor may change it once before it locks; the change emails an alert to `convention.contact_email` (state@uhsjcl.org). Chairs set addresses with the roster's "Sign-in email" button or `board.json` `email`.
- ✅ Printed wording fixed for the new process (migration 017): "login token", no Drive scans, join code only after paper forms.
- ✅ Mail goes through the Apps Script `send` op, from the `state@uhsjcl.org` alias (`Code.gs` checks `GmailApp.getAliases()`).
- ✅ Paper-form tick boxes (waiver/medical) on the roster; invoice page shows received and balance.
- ✅ Payment recording by chairs (Chapters → Record payment).

What is **built but not verified live**: the mail path end to end (Apps Script deployment under state.uhsjcl@gmail.com, `APPS_SCRIPT_URL/KEY` in Modal), and WeasyPrint on Modal. Both are in E.

---

## Why the landing page keeps reverting (item 8, Q21) — found

`.github/workflows/snapshot.yml` runs **every day at 14:00 UTC** and publishes
`frontend/public` unconditionally. It never looks at `frontend/.showlanding`. So every
morning the dashboard replaces the landing page until the next push. B fixes this by
having both workflows call one build script that reads the mode from the database.

---

## A. Tidy the repository (items 2, 3)

1. 🔧 Delete paper-form PDFs and stale copies from `docs/`:
   `2027 Adult Registration Sheet.pdf`, `2027 Student Activity Sheet.pdf`,
   `2027 Medical Form.pdf`, `2027 CAJCL Student Waiver and Permission.pdf`,
   `Registration Guide.pdf`, `docs/carl/registration-pdfs/` (samples are regenerated in D5).
   ❓ Convention Book and Cover Letter: give me their public URLs (cajcl.org?) and I
   delete them too; otherwise they stay in `docs/` as the source of truth.
2. 🔧 Remove every code reference to those PDFs (`backend/lib/forms.py` docstring,
   `adult.js`, `structure.md`, privacy docs) and point to links instead.
3. 🔧 **Documents** section on `#/resources` (public), from one list in code:
   Convention Book, White Book (`cajcl.org/.../white_book_2026_updated.pdf`),
   Medical Form (Google Doc), CAJCL Waiver ("coming soon", no link), Hotel information
   (Google Doc), CAJCL chapter database (`n442.fmphost.com/fmi/webd#`). Each opens in
   a new tab. The same list feeds the sign-in page and the landing page buttons.
4. 🔧 Remove the medical-scan Drive folder: `schools.drive_folder_id`, its `PATCH`
   branch in `api.py:update_school`, the UI, docs. (No scans are collected.)
5. 🔧 Remove "Timothy's Drive" language: `apps-script/Code.gs` header,
   `apps-script/README.md`, `PRIVACY.md`, `SECURITY.md`, `stack.md`, `DEPLOY.md`,
   `RUNBOOK.md`. New wording: the Apps Script project lives on the
   state.uhsjcl@gmail.com account (managed with `clasp`), is used **only to send mail**
   for now, and file storage is undecided. Drive ops stay in the code (tests use the
   local stand-in) but are documented as unconfigured.
6. 🔧 Delete `certamen.db` (root) and `dev.db` stays local/gitignored. The Turso
   Certamen database and its secrets are removed in F.
7. 🔧 Repository is public: fix `PRIVACY.md`, `PRIVACY_POLICY.md`, `COMPLIANCE.md`,
   `TERMS_OF_SERVICE.md`, `SECURITY.md` wherever they say "private repository".
   `board.json` stays gitignored (it holds sign-in emails), but the comment stops
   pretending names are secret.
8. 🔧 Dead-code sweep. Known candidates, plus whatever a grep turns up:
   the `ADM` token prefix still allowed by the `people.code_prefix` CHECK;
   `frontend/.showlanding` and the hard-coded `frontend/landing/index.html` (replaced in B);
   `snapshot.yml` (folded into `deploy.yml` in B); `certamen-bot/bun.lock` (stale);
   resolved entries in `docs/QUESTIONS.md`; leftover "anonymous / ID-only" wording.
9. 🔧 Guardian fields (your Q12): students are **never asked** for any contact
   information, but `people.guardian_name` / `guardian_phone` exist and a sponsor can
   type them in the roster's **Edit** dialog (`roster.js:442`). ❓ I recommend removing
   both (the paper medical form carries emergency contacts). Confirm.
10. 📝 Move the "later" items into `docs/carl/todo.md` → Parked (done with this plan):
    chapter leaders, sponsors grading pre-convention contests, candidate statements,
    feedback link, event sign-ups beyond Olympika.

## B. Site modes and `/_admin/` (item 8)

1. 🔧 Settings `site.mode` (`coming_soon` | `open` | `next_year`, default
   `coming_soon`) and the landing content: `landing.title`, `landing.subtitle`
   (dates/place), `landing.body` (short Markdown), `landing.buttons` (label + URL list),
   one set per mode. Image stays the committed `hero.webp` (URL field optional).
2. 🔧 `scripts/build_site.py` replaces the "Assemble the site" shell step. It reads the
   mode and landing text **straight from Turso** (like `build_snapshot.py`) and writes
   `_site/`:
   - `coming_soon` / `next_year`: `/` = landing page rendered from
     `frontend/landing.template.html`; `/_admin/` = a full copy of the app
     (it already uses relative paths, so it works in a subfolder); `/certamen/` and
     `/p/` copied under `/_admin/` as well.
   - `open`: `/` = app; `/_admin/` = a tiny page that redirects to `/#/admin`.
   - Fails the build if the mode is unreadable (never silently publishes the app).
3. 🔧 `deploy.yml` gains the daily `schedule` trigger (site-only); `snapshot.yml` is
   deleted. Both paths run the same build, so the daily refresh can never flip the mode.
4. 🔧 Landing redesign: one typeface (the site's self-hosted Literata, no Google Fonts,
   so the CSP stays tight), colours from `tokens.css`, light/dark, phone-first. Same
   template for Coming Soon and See You Next Year.
5. 🔧 **Site** panel on `#/admin` (scope `*` only): mode switch with a one-line
   explanation of each, landing editors per mode, live preview, and **Publish**, which
   saves and dispatches `deploy.yml` with `site_only=true` (reusing
   `pages._post_dispatch`). Shows "rebuilding… / live" from the GitHub run status if the
   token allows it, otherwise "should be live in about two minutes".
6. 🔧 President sign-in (used every year to set the site up): on `#/sign-in`, a quiet link "Convention President sign-in".
   `POST /auth/board/start` emails a six-digit code to the constant
   `BOARD_EMAIL = "conventionpresident@cajcl.org"` (`lib/auth.py`); `POST /auth/board/verify`
   opens a session for a system person **"Convention Board"** (in the existing
   "CAJCL State Board" organization) holding `*`. Limits: 3 codes per hour, 10 wrong
   codes per hour, audit entry for every request. Works in every mode, and needs
   working mail (E2).
7. 🔧 **Setup** panel on `#/admin` (scope `*`): "Host chapters and board" —
   create a host chapter (same form as C1), add a board member (name, chapter, title,
   roles, sign-in email) and get their login token once. Lists everyone holding a global
   role, with their sign-in email. `board.json` + `add_board.py` keep working for bulk.
8. 🔧 Tests: build script per mode, the President sign-in flow, the new routes in
   `tests/test_endpoints.py` `ROUTES`, `/admin/site*` guarded `*`.

## C. Registration process (item 4)

1. 🔧 **Add a chapter** (Chapters page) becomes one form: name, level (MS/HS),
   city (optional), and 1–4 sponsor rows (first, last, email **required**, phone
   optional). `POST /admin/schools` accepts `sponsors: [...]` and creates everything in
   one transaction; email goes to `people.email` (their sign-in address), phone to
   `people.cell_phone`. Discount and "not billed" move to **Edit chapter** only.
   City optional means: the tabula, invoice and dashboards drop the separator when it is
   blank. The "Add the sponsor" dialog on the roster gets the phone field too.
2. 🔧 After creating, the chair sees a **welcome email draft**, shown once (tokens are not
   recoverable): To (all sponsor emails, copy button), Subject, Body (copy button), and
   **Download join sheet (PDF)**. Body comes from a new `documents` row
   `sponsor_welcome_email` with placeholders: `{greeting}` (salvē / salvēte by sponsor
   count), `{sponsor_names}`, `{chapter}`, one `{name}: {token} — signs in with {email}`
   line per sponsor, `{join_code}`, the 2FA note ("codes come from state@uhsjcl.org —
   add it to your contacts / safe senders"), deadlines from settings, and the help line.
   Chairs edit the wording on the Settings page like any other document. If the draft is
   lost: **Reissue tokens and redraft** on the chapter (old tokens stop working).
3. 🔧 **Phone lookup**: a small "Phone lookup" button on Overview and Chapters
   (scopes `registration`, `logistics`, `*`). One search box: chapter name, person
   name, or digits of a number (reverse search on digits only, so `(949) 555-` and
   `949555` both match). Returns adults only (sponsors first): name, role, chapter,
   phone, email. `GET /admin/phones?q=`; every lookup audited.
4. 📝 **Sign-in page guidance** (`signin.js`), three short blocks:
   - *Sponsors*: you get your login token only after you start Convention registration on
     the CAJCL database (link) and are confirmed in good standing (questions: Ms. Masoni,
     treasurer@cajcl.org). A Registration Chair then emails your token from
     state@uhsjcl.org within 24 hours; if it has not come in 24 hours, write to
     state@uhsjcl.org. Sign-in codes come from the same address.
   - *Students and adults*: you join with your chapter's join code from your sponsor,
     given out after your paper forms are in → link to `#/join`.
   - *Lost your login token*: ask your sponsor.
5. 🔧 **Adults join with the join code**: `#/join` first asks *Student* or *Adult*.
   Adult path: name, adult type (chaperone or SCL), no grade/level; created `pending`
   like students. A joined adult never gets sponsor powers (co-sponsors are created by
   chairs, C1), so no 2FA. Same-name refusal, caps and rate limits apply.
6. 🔧 **"I joined by mistake"**: while still `pending`, a person can delete their own
   account from Account (`POST /me/withdraw` → the same tombstone as a denial). After
   approval only the sponsor can remove them.
7. 🔧 **Name, grade and Latin level lock** (Book Step 3): set at join, read-only on the
   delegate's own sheet afterwards; `PUT /me/activity-sheet` refuses changes to them.
   The sponsor's Edit dialog gains grade and Latin level.
8. 🔧 **SCL** (Book: "$75 per adult *(except SCL)* above the ratio"): adult type `scl`
   inside a chapter, never billed and not counted toward the 1:10 ratio. The SCL
   "organization" special case in `stats.py` goes.
9. 🔧 **New school 75% off**: `schools.discount_percent` alongside the fixed discount,
   with a "New school (75% off)" shortcut in Edit chapter. Shown as its own invoice line.
10. 🔧 **Check arrived**: after Record payment, the chair gets a draft email (copy
    buttons, document `payment_received_email`) to send by hand. The site already
    shows the payment on the invoice.
11. ❓ **Carl's automatic "Registration confirmed" email** (`twofactor._confirm_registration`,
    sent on a sponsor's first verified sign-in): this contradicts "only the sign-in code is
    automatic", and the chair's welcome email already carries everything in it. I
    recommend removing it. Confirm.
12. 🔧 Alert subject becomes "Sponsor changed their sign-in email — please confirm"
    (state@uhsjcl.org). Policy otherwise unchanged (see ✅ above).
13. ✅/🔧 Double-check "everything else the sponsor can do": add students (join code or
    paste), add adults, approve/deny, close/replace the join code, tick paper forms,
    chapter note, team counts, potluck decisions, invoice. Missing today: adults joining
    (C5), grade/level edits (C7). I will walk the whole sponsor path in the browser
    against a blank chapter before calling C done.

## D. Text, PDFs, squash, privacy policy (items 5, 9, 12)

1. 📝 Draft privacy policy for Mr. Muth: rewrite `docs/PRIVACY_POLICY.md` for this
   website only, plain language, short sections (what we collect, why, who sees it,
   where it is stored, how long, parents' rights, contact), with `[Mr. Muth: …]`
   markers where CAJCL must decide. Matches the waiver-consent model and the April 12
   deletion.
2. 📝 Docs review (item 12): every file under `docs/` and the README read for next year.
   README rewritten for a new chair first, developer second. Stakeholder concerns
   (parents, districts, sponsors) folded into `COMPLIANCE.md`/`RISKS.md` and an FAQ
   section in the README. `QUESTIONS.md` pruned to what is still open.
3. 🔧 **Migration squash.** After A–C: `001_schema.sql` (all tables, indexes, triggers)
   and `002_defaults.sql` (roles, settings, documents, catalog: every default text in
   one place so editing wording is one file). New `CHECKSUMS.txt`; CI's
   `migrate-from-scratch` assertions updated; `check_query_plans.py` sizes kept.
   Production Turso is wiped and rebuilt (it holds demo data only).
4. 🔧 Invoice layout: in the top tabula, chapter level and city in body type (not
   monospace), only the chapter number in mono; **Total due**, **Received** and
   **Balance** all bold, with a rule above the block.
5. 🔧 `scripts/render_samples.py` writes every PDF from seeded data into a folder you
   choose (join sheet, login token sheets, chapter packet, invoice, exempt invoice), so
   you can look at formatting after each wording edit.
6. 📝 `docs/TEXT.md`: every user-facing string longer than two words — hard-coded
   (file:line) and stored (`documents`/`settings` key) — with an empty column for your
   version. PDF text first.
7. 📝 One command block for you: install, squash checks, wipe/recreate Turso, migrate,
   regenerate board codes from your new `board.json`, deploy in Coming Soon. (Demo-data
   deletion is a separate block for later, as you asked.)

## E. Before registration goes public

1. 🔧 `python -m pytest`, `check_query_plans.py`, CSP hash check, Certamen lint/build.
2. You/Carl: deploy `apps-script/Code.gs` under state.uhsjcl@gmail.com, set
   `APPS_SCRIPT_URL/KEY`, run `modal run backend/app.py::doctor` and
   `scripts/check_puppet.py`, then send a real sign-in code to a school-district address
   and to conventionpresident@cajcl.org.
3. You/Carl: WeasyPrint smoke test on Modal (print one join sheet from production).
4. Registration Chairs: review the welcome email draft, join sheet, login token sheet,
   invoice, chapter packet (D5 samples).
5. Flip the mode to **Open** from `/_admin/`.

## F. After launch (items 11, 6)

1. ⏸ **Certamen in the main site**: tables move into the main database keyed by
   `person_id`; endpoints under `/me/certamen` (approved delegate, complete activity
   sheet); unauthenticated `/certamen/*` routes, PINs, `sync-user`,
   `questions/batch?replace` all deleted; question import stays a script. Gameplay:
   tossups read word by word, buzz, typed answer, no power buzz, no XP — a correct
   answer is one point to the chapter. Leaderboard: chapter total + per delegate.
   ❓ I recommend rewriting it as a normal site page (`#/certamen`, plain ES modules like
   every other page) and dropping React/Vite/npm entirely — it is the only reason the
   repo has a build step and a second design system. Confirm.
2. ⏸ Registration guide with screenshots: a Playwright script captures pages from a
   seeded local site with obviously fake names, draws boxes and arrows, and writes a
   static `/guide/` page plus a PDF. Feasible; Playwright needs installing.

## G. After the convention (item 7) — the plan, built by April 12

- **Today**: local reset is `python scripts/seed.py --db dev.db --reset`. Production has
  no reset tool; D7 wipes it by recreating the database.
- **Plan**: a **Close the convention** panel on `/_admin/` (scope `*`): dry run showing
  exact counts → archive export (person number, chapter, grade, level, placements only)
  → purge everything else (people's names and emails, sessions, uploads, audit details)
  → switch the site to **See You Next Year**. Audit record kept.
- **Handoff**: next year's Technology Chairs get the repo (public; transfer or fork),
  the Modal/Turso/GitHub secrets, and the Apps Script project. They change `BOARD_EMAIL`
  if the address changes, sign in through `/_admin/`, create host chapters and board,
  edit the landing page, and flip to Open. Written up in README → "New chair: start here".

---

## Questions still open

None (answered 3 Dec 2026).
