# CAJCL 2027 — notes for Claude

The 72nd CAJCL State Convention site. Read `README.md` first (layout, the five
rules), then `docs/design.md` for the visual rules.

## Layout
- `frontend/public/` — the site. Plain ES modules, no build step.
  `tokens.css` is the ONLY place colours/fonts/spacing are defined; `app.css`
  is the design system (`.masthead`, `.nav`, `.btn`, `.field`, `.table`,
  `.tabula`, `.stats`, `.dialog`, `.empty`, `.waking`, …). Light/dark via
  `data-theme` on `<html>` + `localStorage["theme"]`.
- Site modes (`lib/site.py`, setting `site.mode`: `coming_soon` | `open` |
  `next_year`, edited on Settings → Site, scope `*`, `GET/PUT /admin/site`).
  `scripts/build_site.py` (last build step in `deploy.yml`, which also runs
  daily at 14:00 UTC site-only; `snapshot.yml` is gone) reads the mode FROM
  TURSO and assembles `_site/`: coming_soon/next_year → landing page at `/`
  (`frontend/landing.template.html` + `frontend/public/landing.css`, no script,
  one typeface, text from documents `landing_coming_soon`/`landing_next_year`)
  and the full app at `/_admin/` (noindex); open → app at `/`, `/_admin/`
  redirects to `/#/admin`. The app must use RELATIVE paths (it is served from
  a subfolder). Saving the Site tab dispatches the rebuild (`pages.request_rebuild`).
- President sign-in: typing the login token `DEL-PRESI-DENTS` on the normal
  sign-in page (`signin.js` `PRESIDENTS_TOKEN`; not a secret, `#/president`
  still works for old links) calls `POST /auth/president`, which emails a code to
  `site.PRESIDENT_EMAIL` (conventionpresident@cajcl.org, a constant on purpose)
  and, through the normal `/auth/verify`, opens the system account
  "Convention Presidents" (board_title, CAJCL State Board org, role `admin`),
  created on first use by `site.president_account`. It is the yearly way in,
  not break-glass. `POST /admin/board` adds a board member who is on no roster
  (roles + login email + token once); `board.json`/`add_board.py` still work.
- `backend/` — FastAPI (`api.py`), Modal wrapper (`app.py`), SQL in `queries/`.
  `app.py` attaches two Modal secrets: `cajcl-2027` (database, pepper, …) and
  `apps-script` (only `APPS_SCRIPT_URL`/`APPS_SCRIPT_KEY`); a missing one fails
  the deploy. `modal run backend/app.py::doctor` shows what the container sees.
  Every route needs a `guard(...)` AND a row in `tests/test_endpoints.py`
  `ROUTES`; every named query needs a Python caller; a new migration needs
  `python scripts/checksum_migrations.py` (migrations were squashed on 3 Dec
  2026 into `001_schema.sql` + `002_defaults.sql`, recorded with `--accept`;
  until the live database first runs them they may still be edited, then
  `--accept` again; after that, forward-only); a new table needs a block in
  `docs/schema.md` and a size entry in `scripts/check_query_plans.py`.
- Join page (migration 007): three steps — the join code in 8 boxes
  (`js/codeboxes.js`, shared with sign-in; only letters/digits can be typed)
  checked by public `POST /auth/join/check` (same per-IP limit; returns the
  chapter, convention days and deadlines); a confirmation (forms handed in, can
  attend); then the details, with optional `people.pronunciation` (shown on the
  roster, blanked by redaction/retention).
- Join codes and pending delegates (migration 011): the PREFERRED way a student
  registers. Each chapter has `schools.join_code` (8 chars of the access-code
  alphabet, plaintext, NOT a secret) and `join_open`; every new chapter gets one
  (`create_school`), existing ones were backfilled. Student: `#/join[/CODE]`
  (`js/pages/join.js`) → `POST /auth/join` (`lib/joining.py`) creates a delegate
  with `people.approval = 'pending'`, signs them in, returns the login token
  once. Pending ≠ blocked (they fill in forms) but they are in NO invoice,
  public count, meal, completion, academics or whole-packet figure: every SUM in
  `stats.count_school` carries `approval = 'approved'`; `school_stats.delegates_pending`
  is the separate count (Chapters/Overview show it as "preliminary"). Sponsor:
  roster page has `js/pages/joincode.js` (show/copy/print `GET /sponsor/join-sheet`,
  close/reopen `POST /sponsor/join/open`, replace `POST /sponsor/join/code`) and a
  "Waiting for approval" panel (`/sponsor/people/{id}/approve|deny`,
  `/sponsor/approve-all`). Deny = `roster.redact` (anonymous tombstone,
  `approval = 'denied'`, status always `cancelled`, never billable); redacting a
  pending person is a denial. Same name already in the chapter is refused.
  Limits: 150 pending per chapter, 30 wrong join codes per IP per 15 min (stored
  in `login_attempts` with a leading `j`, so sign-in limits don't see them).
  ADULTS JOIN TOO: `kind: "adult"` + `adult_type` chaperone|scl (never
  sponsor; `joining.ADULT_JOIN_TYPES`); `delegates_pending` counts pending
  adults as well. A pending person may delete themselves (`POST /me/withdraw`,
  Account page → same tombstone as a denial). APPROVAL LOCKS (migration 008,
  Convention Book Step 3): until approved, a person edits their own name,
  pronunciation, grade, Latin level and sheet (both sheets send
  `first_name/last_name/pronunciation`); `roster.approve` needs a finished
  sheet (`roster.registration_finished`: submitted, waived, or SCL) and sets
  `people.approved_at` (+ approval='approved' for a joiner); then
  `forms.assert_self_may_edit` refuses the person's own saves (403), not a
  sponsor's, chair's, or a chair editing as them. `POST /sponsor/people/{id}/unlock`
  clears it (they stay counted). Approve all skips unfinished sheets. Sponsors
  are never approved. Convention Book wins over old decisions.
  Pasting a roster still works and yields approved people. Printed prose is the
  `join_instructions` document. CI `migrate-from-scratch` checks the approved
  attendees (`public_stats_cache`) and 3 pending delegates seeded at Uni. Per the
  **2027 CAJCL Convention Book** and CAJCL leadership's decision, the prior ID-only
  proposal is superseded: parental consent for online attendee data use is added
  to the physical CAJCL Waiver, and sponsors distribute Join Codes ONLY after a
  student's signed waiver and medical form are turned in. Since Dec 2026 sponsors
  ALSO scan each form into their chapter's Drive folder (see "Scanned forms"
  below). Open product/policy ambiguities
  between the Convention Book, Mr. Muth's email, and current code are tracked in
  `docs/QUESTIONS.md`.
- Chapter creation (`POST /admin/schools`): name, level (MS|HS, required),
  city (OPTIONAL, `printing._level_and_city`), `sponsors: [{first_name,
  last_name, email (required), phone}]` created in one tx; returns each token
  ONCE plus `email` = a draft from `lib/drafts.py` (document
  `sponsor_welcome_email`, `{placeholders}` via `drafts.fill`). Drafts are
  shown with copy buttons (`js/draft.js`) and SENT BY HAND; the site's only
  automatic mail is sign-in codes and the email-change alert (the old automatic
  "registration confirmed" email was removed). `POST /admin/payments` returns a
  `payment_received_email` draft. `POST /sponsor/join-sheet.pdf` (Modal
  renderer, `document="join_sheet"`). Discounts: `schools.discount_percent`
  (new school 75%) then `discount_cents`, `stats.percent_off`. SCL adults
  (`adult_type='scl'`) are never billed and outside the 1:10 ratio
  (`school_stats.adults_scl`). Phone lookup: `GET /admin/phones?q=` (scopes
  registration, logistics; adults only, digits match any punctuation; audited),
  `js/phones.js` on Overview, Chapters and the schedule editor. Students have NO
  contact data: guardian_name/guardian_phone removed, and a CHECK keeps
  `cell_phone` NULL for delegates.
- Terminology: a **join code** is the chapter's `XXXX-XXXX`; a **login token**
  is a person's own sign-in `ABC-XXXXX-XXXXX` (previously "access code" in the
  UI, docs and printed sheets; code identifiers, the `access_code` field names
  and the old migrations keep the old word). Never call either one just "code".
  `joinCodePanel` takes `forChair` (copy for someone who is not approving),
  `onDone` (adds its own Close, for popups) and `margin`. Dashboard popups sit
  in a wrapper with `margin-bottom: var(--space-7)`.
- Emailed sign-in codes (migration 016, `lib/twofactor.py`, `lib/mail.py`,
  `js/verify.js`): anyone holding `sponsor` or a global scope
  (`auth.TWO_FACTOR_SCOPES`) gets a six-digit code by email after a correct
  login token, unless the browser sends a `trusted` token from the last 14
  days. `/auth/redeem` then answers `{verify: {challenge, ...}}` instead of a
  session; `/auth/verify[/resend|/email]` finish it. `auth.redeem()` (scripts,
  tests, `fx.sign_in`) skips codes; `auth.check_code` + `auth.sign_in` are the
  pieces. Address: `people.login_email`, falling back to an adult's
  `people.email`; locked on first verified code. Only a sponsor (no global
  scope) may change it, only before it is locked (chairs get an alert email);
  chairs set it with `POST /admin/people/{id}/login-email` (roster button
  "Sign-in email"), `POST /admin/board`, or `board.json` `email`. A STUDENT may have a login_email
  only while holding a global scope, enforced in `twofactor.set_login_email`
  (no trigger: any trigger on `people` breaks `check_query_plans`). A first-time
  address change emails an alert to `convention.contact_email`. Mail goes
  through the puppet's `send` op (`MAIL_SCRIPT_URL/KEY` if set, else
  `APPS_SCRIPT_URL/KEY`; local dev prints to stderr; tests use the autouse
  `outbox` fixture and `helpers.redeem_http`). Setting `auth.two_factor`
  switches it off. Printed wording was corrected in migration 017 (login
  token, no Drive scans, join code only after paper forms).
- Audit log (`js/pages/audit.js`): names appear inline as "Name (#id)" linking
  to `#/roster/{school}/person/{id}`; the roster highlights that row (`.is-target`,
  `table(..., {rowId})`) and un-hides cancelled people. `audit.recent*` queries
  join the subject person for `entity_first_name`/`entity_last_name`. A second
  `#` in a route never matches, so deep links use path segments.
- Pre-convention contests (migrations 008, 009): `lib/contests.py` (rules, divisions,
  word counts, ballots, ranking), `lib/drive.py` (Apps Script puppet client, or
  `DRIVE_LOCAL_DIR` folder stand-in locally/tests), `queries/contests.sql`,
  endpoints under `/me/contests`, `/sponsor/contests`, `/judge/...`,
  `/admin/contests/...`. Pages: `js/pages/contests.js` (`#/contests`,
  `#/chapter-contests`, `#/contest-submissions`) and `js/pages/judging.js` (`#/judging[/id]` for
  judges, `#/contest-results[/id[/rules]]` for Academics/Awards chairs, nav
  "Results"). No rubric (dropped in 009): per division (and Publicity
  category) each judge hands in a ballot ranking their top N
  (`contest_ballots` + `contest_ballot_places`, `PUT /judge/contests/{id}/ballot`);
  N is `contests.places` (default 3), set on the "Rules and places" tab and
  changeable any time. `contests.rank` scores a judge's 1st as N points down to
  1 for Nth, sums across submitted ballots, breaks ties on count of 1sts, then
  2nds, …, and shares a place if still level. Replacing/withdrawing an entry
  removes it from ballots and reopens them as drafts (`api._unrank`).
  `#/contest-submissions` (nav "Submissions" for registration chairs) lists
  every entry with names and chapters, no scores, from
  `GET /admin/contests/submissions`. Sponsors see their delegates' entries on
  `#/chapter-contests` and download files from
  `GET /sponsor/contests/entries/{id}/file` (entry's own school checked).
  Scope `judge` (role `contest_judge`) is global but NOT in
  `auth.ADMIN_SCOPES`; judging endpoints take `judge` only and
  `_judge_only()` refuses anyone holding `academics`. Digital Art divisions
  are by Latin level (MS-I..MS-III, HS-I..HS-III, HS-Advanced);
  divisions have no editing screen. Judges never receive names, chapters or original file
  names; files come back through the API as `Entry {id}.ext`. File bytes
  travel base64 in JSON (20 MB cap; the body-size middleware exempts only
  `POST /me/contests/{id}`). Settings: `deadline.contests`,
  `drive.contests_root`.
- At-convention photo contest (migration 012): `lib/photos.py` (JPG/PNG
  check from bytes, Exif/XMP/IPTC stripping, category validation, Drive names),
  `queries/photos.sql`, tables `photo_categories` (name unique NOCASE,
  `accepting` switch, cached `drive_folder_id`/`drive_thumbs_id`) and
  `photo_entries` (one per delegate per category; replace on re-upload).
  New role `activities_chair` → scope `activities`: global but NOT in
  `auth.ADMIN_SCOPES` (like `judge`; it opens no roster); it also runs the
  activities potluck (below). Endpoints:
  `/me/photos[/{category_id}[/file?size=thumb]]` (delegates only, adults
  refused, upload only while `accepting`, withdraw any time) and
  `/admin/photos`, `/admin/photos/categories[/{id}]` (POST/PATCH/DELETE —
  delete removes its photos), `/admin/photos/entries/{id}[/file]` (GET/DELETE
  = take down). Files go through the same Drive puppet and root
  (`drive.contests_root`) under `Photo Contest/<category>/` with thumbnails in
  `Thumbnails/`. The browser (`js/pages/photos.js`) re-encodes each photo to a
  ≤2400 px JPEG + 480 px thumbnail before sending (base64 in JSON; the
  body-size middleware exempts `POST /me/photos/{id}` too). Pages: `#/photos`
  (delegate nav "Photos") and `#/photo-contest[/categories]` (nav "Photo
  contest" for `activities`); thumbnails lazy-load 4 at a time. Redaction
  deletes a person's photos. Seed adds Marguerite Okonkwo (Activities chair)
  and opens two categories, but writes no photos. Tests: `test_photos.py`.
- Activities potluck (migration 014; CHAPTER sign-ups since migration 008):
  activities that need help. `lib/potluck.py` (rules, `chapter_view`,
  `save_chapter`, `sync_schedule`, `forget_person`), `queries/potluck.sql`,
  tables `potluck_activities` (name, blurb, location, UTC `starts_at/ends_at`,
  `capacity` = chapters wanted, `open`) and `potluck_chapter_signups`
  (activity, school, who signed up). A sponsor or chapter leader (`chapter`
  scope) ticks activities on the Chapter page (`#/teams`, `js/pages/teams.js`,
  `GET/PUT /sponsor/potluck`, whole list each save); nothing to approve; not on
  anybody's sheet. The cap counts chapters; `open=0` stops NEW sign-ups;
  overlaps only warn. The Activities chair keeps activities at `#/potluck`
  (`/admin/potluck`) and sees the chapters with their sponsors' names and
  emails. An activity with a time is pushed to `schedule_items`
  (`source = 'potluck'`, `source_key` `potluck:<id>`) by `potluck.sync_schedule`
  in the same transaction; anything that changes an activity's
  name/blurb/place/time MUST call it. Redaction blanks who signed up. Tests:
  `test_potluck.py`. Seed: three activities, University signed up for two.
- Master schedule and Olympika (migration 013): `lib/schedule.py` (entry rules,
  `parse_span`), `lib/olympika.py` (event rules, `deal_heats`, `draw_bracket`,
  `time_games`, `record_result`, `sync_schedule`), `queries/schedule.sql` and
  `queries/olympika.sql`. Two new narrow global scopes, NOT in
  `auth.ADMIN_SCOPES` (`auth.CONVENTION_SCOPES`): `logistics` (role
  `logistics_chair`, keeps `schedule_items`) and `athletics` (role
  `athletics_director`, runs Olympika). Times are UTC instants like everywhere;
  editors send a California `date` + `start`/`end` ("HH:MM") and the server
  converts (`clock.local_to_utc`); every entry comes back as `date/start/end`
  pieces, so `js/when.js` never does zone arithmetic. Pages: `js/pages/schedule.js`
  (`#/schedule`, PUBLIC, nav "Schedule" for everyone; `#/schedule/edit` for
  `logistics`), `js/pages/olympika.js` (`#/olympika`, delegates, nav
  "Olympika"), `js/pages/athletics.js` (`#/athletics[/id]`, nav "Athletics").
  Endpoints: `GET /public/schedule` (the only unauthenticated one, cached 20 s),
  `/admin/schedule*`, `/me/olympika[/{event}]`, `/admin/athletics/...`.
  `olympika_events.kind` is `individual` (heats; "Assign heats" deals entrants,
  sizes within one, a chapter spread across heats, lanes shuffled) or `team`
  (ONE delegate signs up per team and is its captain; "Draw bracket" makes a
  single-elimination bracket with byes for the top seeds, chapters kept apart in
  round one, optionally timing every game by waves across named fields). Events
  are rows the Director adds/edits/deletes; migration 013 seeds only "Ultimate
  Frisbee" (closed). **What the Director schedules is pushed to
  `schedule_items`** by `sync_schedule` inside the same transaction (a heat =
  one row, a bracket = one row per ROUND; `source = 'olympika'`, `source_key`
  `heat:12`/`round:3:2`); the Logistics endpoints refuse to edit/delete those
  rows. Anything that changes a heat, a game's time, or an event's name/place
  MUST call `olympika.sync_schedule(tx, event_id, now)`. Only `active` +
  `approved` delegates appear in any list or are dealt; a pending delegate may
  not sign up. `roster.redact` calls `olympika.forget_person` (sign-ups
  deleted; a captain's team deleted unless a bracket exists, then orphaned
  nameless). Tests: `test_olympika.py`. Seed adds Theodora Vance (Athletics
  Director), Rafael Quintero (Logistics chair), a two-day schedule, events in
  every state and a six-team Frisbee bracket with one game scored. The older
  activity-sheet "Olympika" catalog items and the sponsor's `#/teams` counts are
  non-binding planning input and do not feed these tables.
- Text pages from Google Docs (migration 015, `docs/PAGES.md`): an administrator
  (scope `registration` or `academics`, plus `*`; viewing is public) adds a page on `#/site-pages`
  (`js/pages/sitepages.js`) with a title and a Google Doc link;
  the Publish button walks the pages calling `POST /admin/pages/{id}/convert` (ONE page per request: the web function times out at 60 s, Drive convert at 55 s) and then `POST /admin/pages/rebuild`; convert uses the Drive puppet's `convert` op
  (`apps-script/Code.gs`, `Drive.convert` in `lib/drive.py`) rewrite
  `page-<id>.html` (stable public link, under `<drive.contests_root>/Site Pages/`),
  stores the link in `site_pages` (`lib/pages.py`, `queries/pages.sql`), then
  calls GitHub `workflow_dispatch` on `deploy.yml` with `site_only=true`
  (`GITHUB_DISPATCH_TOKEN`, optional `GITHUB_REPO`/`GITHUB_WORKFLOW`/`GITHUB_REF_NAME`
  in the `cajcl-2027` Modal secret; no token = Docs convert, rebuild reported as
  not started). `site_only` skips the migrate/API-deploy job
  (`publish-site` runs on `!cancelled()`). The build step `scripts/build_pages.py`
  (after `build_snapshot.py`) reads the unauthenticated `GET /public/pages`, downloads
  each `html_url`, re-cleans with `lib/htmlclean.py` (allowlist; the Drive copy is
  NOT trusted; Code.gs `cleanDocHtml` is a first pass kept in parity by a node
  test), and writes `frontend/public/p/<slug>.html` (frame in
  `frontend/page.template.html`; masthead/footer/theme script + CSP hash copied from
  the built `index.html`) plus `pages.json` (both gitignored). `main.js` reads
  `pages.json` into `state.textPages` for the nav bar and Resources. A page that
  cannot be fetched or is empty FAILS the build (never silently dropped). A
  failed conversion keeps the old copy (`sync_error`). Pictures: Code.gs exports the
  Doc as a ZIP and embeds png/jpeg/gif as `data:` URIs; `htmlclean` keeps ONLY those
  (alt kept); the build `extract_images` writes them to `p/img/<hash>.ext` after a
  magic-byte check and `photos.strip_metadata` (limits: 4 MB each, 40 per page).
  Static pages show the signed-out menu. `.doc` styles are in `app.css`.
- Certamen practice: the React/Vite arena in `certamen-bot/` (word-by-word
  reading, Space to buzz, timer, sounds, local stats, settings), built by
  `deploy.yml` (`npm ci && npm run build`) into `frontend/public/certamen/`
  (gitignored) and served at `certamen/` (`#/certamen` redirects there). It
  reads the site's session from `localStorage["cajcl.session"]` and the API base
  from `../config.js`; no usernames, PINs, power, bank editor or individual
  leaderboard. Open to APPROVED delegates whose activity sheet is submitted
  (`_arena_player` in `api.py`). Endpoints `GET /me/certamen` (can_play, own
  score, chapter leaderboard), `GET /me/certamen/question` (mixed, no answers
  sent), `POST /me/certamen/answer` (checked server-side by
  `certamen_db.check_answer`). One chapter point per question per person. The
  bank (~370k tossups) stays in its OWN Turso database
  (`TURSO_CERTAMEN_DATABASE_URL/_AUTH_TOKEN`, local `certamen.db` fallback) with
  `arena_scores` and `arena_solved`. Random questions seek on rowid, never
  ORDER BY RANDOM(). Redaction calls `certamen_db.forget_person`. Import:
  `scripts/import_certamen_questions.py`. Type-check: `cd certamen-bot && npx
  tsc --noEmit`.
- Migration 006 (board, scans, catalog): role `board` → scope `board` (global,
  so 2FA; NOT in `ADMIN_SCOPES`): `#/board` (`js/pages/board.js`, signup counts
  from `GET /board/signups`, no names) + the announcement banner
  (`js/announcements.js`, shared with Settings). Everyone in board.json has it.
  `people.attending` (Settings → Roles, `POST /admin/people/{id}/attending`,
  scope `*`): 0 keeps sign-in and roles but leaves every count, meal, invoice,
  name tag and event list (`AND p.attending = 1` in the stats/academics/
  olympika/potluck queries) and hides the Registration tab.
- Scanned forms (migration 006, `lib/formsfolder.py`, `queries/formsfolder.sql`):
  each chapter gets a Drive folder "17 — Name [HS] — City" under
  `drive.forms_root`, shared as editor (no notification, no re-sharing) with its
  sponsors' sign-in addresses; `forms_folder_shares` records shared/failed.
  `formsfolder.sync` runs after chapter creation, adding a sponsor, sponsor
  edits/cancel/restore/redact, sign-in email changes (background task) and
  nightly; it never raises for Drive trouble. Failures appear on the creation
  screen and in the welcome email (`{forms_folder}{forms_folder_note}`). Chair
  page `#/scanned-forms` (nav "Scans", `GET /admin/forms-folders`, walk with
  `POST /admin/schools/{id}/forms-folder`). `paper_forms.received` = scan
  received (counts toward completion); `paper_received` = signed paper arrived.
  ONLY Registration Chairs tick them (`POST /admin/paper-forms` bulk, roster
  "Mark forms"; `/sponsor/paper-forms` is registration-only); sponsors and
  delegates see both states read-only. Folders are trashed by the May 12
  deletion and the demo reset (which also deletes backups).
- Roster rows have three buttons: New code, Edit, Cancel. Edit is one dialog:
  details (name, pronunciation via `PATCH /sponsor/people/{id}`, grade, Latin
  level, sign-in email), then lines that act at once: sheet (Open, Waive,
  Reopen), Approval (Approve/Unlock), Waiver and Medical form (chairs: scan
  and paper received or not, Waive: `paper_forms.waived`, migration 008,
  counts as received), chapter leader, and "Open the site as" = impersonation
  WITH editing (`/auth/impersonate` `edit: true`; scopes `*` and
  `registration`, never someone holding a global scope: `holds_global`). The
  chair's own token is asked once per page load (memory only). Stop returns to
  the roster (`sessionStorage["impersonation.return"]`). Step-up failures are
  403, never 401 (a 401 signs the browser out). Sheet column: Not started /
  In progress (signed in, `has_signed_in`) / Finished / Waived. Mark forms is a
  2 × 4 grid of buttons. Settings → Operations opens a read-only view by
  printed person number ("01005"). Overview now contains the old Chapters
  table (`dashboard.js` embedded; `#/dashboard` routes to Overview).
- Substitutes (migration 004): after `deadline.forms_due` (Feb 13) every person
  a sponsor adds or approves is `people.is_substitute = 1` and needs a free
  place: people of that kind removed after the due date minus active
  substitutes (`roster.check_substitution`, `people.substitution_room`); none
  after `deadline.substitutions` (Feb 26); `registration`/`*` are not limited.
  A substitute in an already-paid place is not billed (`school_stats.*_sub_free`).
  `GET /sponsor/roster` returns `substitutions`. Activity sheets: the shown date
  is `deadline.forms_due` (`forms.due_date`), the real lock `deadline.forms_lock`
  (Mar 6), unadvertised.
- Backups (`lib/backup.py`, migration 005): Modal cron `nightly_backup` (and
  `autoexport` every 10 min when `LIVE_GRADING`) mirrors the DB, writes the
  full SQL export gzipped to `<drive.contests_root>/Backups/` via the puppet,
  prunes files older than `backup.keep_days` (10) by their name's timestamp,
  sets `backup.last_at`. Settings → Operations shows them (`GET/POST
  /admin/backups`, scope `*`). `drive.Drive.list` (the puppet's `list` op).
- Post-convention deletion (`lib/retention.py`, `queries/retention.sql`,
  Settings → Retention, `GET/POST /admin/retention` with `confirm: "DELETE"`,
  only after `convention.end_date`): last backup → trash uploaded files → ONE
  tx blanks names/contacts/notes/logins/uploads, deletes sessions/photos/
  potluck sign-ups, sets every audit summary to "REDACTED ..." (the trigger's
  allowed path), sets `retention.purged_at` and `site.mode = next_year` → trash
  older backups, save an anonymised archive to `Archive/` → rebuild. On Modal it
  is spawned as `close_convention` (`MODAL_TASK_ID` set); elsewhere inline.
  Cron `retention_reminder` sends ONE email to state@uhsjcl.org and
  conventionpresident@cajcl.org a week before `retention.purge_on`
  (`retention.reminder_sent_at`). Retention queries are exempt
  in `check_query_plans.py`.
- Contest deadlines (migration 005): `contests.deadline` (UTC, NULL = the
  general `deadline.contests`); `contests.load` puts the effective one in
  `deadline`, the column in `own_deadline`, and `closed`; `_contests_open(tx,
  contest)`; edited on Rules and places (`PUT /admin/contests/{id}` with
  `deadline` date + optional `deadline_time`). 005 also adds the chapter LINK
  contests `scrapbook` and `digital_scrapbook` (Mar 13, 10 AM); a link contest
  without facets needs no categories.
- `scripts/add_board.py`: a student in board.json with an email but no chair
  role gets no sign-in email (noted in the report, not an error);
  `modal run backend/app.py::board --new-codes` reissues every board token.
  `catalog.ValidationError` accepts a single string.
- Every email address in text is a mailto link automatically (`ui.js`
  `appendText`; the landing page via `build_site._emphasis`).
- Privacy and compliance: `docs/PRIVACY.md`, `docs/PRIVACY_POLICY.md`,
  `docs/COMPLIANCE.md`, and `docs/TERMS_OF_SERVICE.md` (updated Nov 2026 to
  match the 2027 CAJCL Convention Book and CAJCL leadership's guidelines:
  parental-consent-gated single-system model with full attendee names, paper
  waivers/medical forms mailed with the check plus a scan in the chapter's
  private Drive folder (Dec 2026; waiver unchanged), sponsor
  one-time codes on sign-in, PUBLIC code repository (CAJCL confirmed Dec 2026),
  Modal & Turso vetted, deletion May 12, 2027 keeping only person
  number + chapter + grade + level + placements). Diagram source
  `docs/privacy/data-flow.dot` (re-rendered `.svg`/`.pdf`).
  A change to what is collected, who sees it, where it goes, or how long it
  is kept must update `PRIVACY.md`.
- `docs/` specifications: `DEPLOY.md` (deployment runbook),
  `PRIVACY.md` (regulatory & privacy spec), `PRIVACY_POLICY.md` (platform
  privacy policy draft), `COMPLIANCE.md` (regulatory narrative),
  `TERMS_OF_SERVICE.md` (terms of service), `REGISTRATION.md` (chair SOP),
  `RISKS.md` (risk register), `RUNBOOK.md` (incident & ops runbook),
  `SECURITY.md` (threat model & security spec), `TODO.md` (product roadmap &
  tracker), `QUESTIONS.md` (open questions for collaborators from the 2027
  Convention Book & CAJCL leadership guidelines), `design.md` (design system
  standard), `schema.md` (DDL & API spec), `stack.md` (architecture blueprint),
  `structure.md` (PRD & functional spec), `PAGES.md` (Google Docs text pages
  guide). Working notes, Q&A, and the active working tracker live in
  `docs/carl/` (`launch-plan.md` = the plan and the Later list,
  `registration-guide.md`, Mr. Muth's `privacy-draft.md` and
  `student-waiver-template-draft.md`, and our `suggestions.md` on them).
- Speed: `scripts/build_assets.py` (deploy only; the source stays plain
  modules) bundles `js/main.js` with esbuild from `certamen-bot/node_modules`
  into `js/app.<hash>.js` and inlines tokens.css + app.css minified into
  index.html; `sw.js` keeps the bundle, fonts and images on the device (not on
  localhost). Layout shift: `.route-app` (inline head script) hides the
  welcome snapshot on other routes, `.nav` and `main` reserve height, fonts
  are `font-display: optional` with preloads, banners are cached in
  `localStorage["cajcl.banners"]`. API: GZip, CORS preflight cached 2 h,
  `@modal.concurrent(max_inputs=16)` on `web`. Cloudflare in front of Pages:
  `docs/carl/cloudflare.md` (not set up).
- Privacy page (`#/privacy`) = the CAJCL Privacy Policy verbatim
  (`docs/carl/privacy-draft.md`) + "This website" (60-day deletion, May 12,
  2027). `#/waiver` (`js/pages/waiver.js`) is the CAJCL Student Waiver filled
  in for 2027, one printed page. Adult volunteer roles have choices
  (`adult_role_options`, all ticked when the role is ticked) and judging times
  in `catalog_items.description`.
- `docs/TEXT.md` is every PDF and email written out by hand with sample data
  (no generator any more).
- `apps-script/`, `scripts/`, `docs/`. `scripts/render_samples.py` renders sample PDFs and the welcome email. `scripts/seed.py` seeds demo data (`--reset` to wipe/re-migrate); seeds entries for Slogans & Publicity and a submitted ballot by Rosalind Achebe for English slogans (`contest_ballots`). Bulk question import: `python scripts/import_certamen_questions.py --file <path.json|path.csv>`.

## Checks
- `python -m pytest backend/tests -q` (on this machine the installed starlette
  lacks `StarletteDeprecationWarning`, which `pytest.ini` references; run
  single files with `-p no:warnings` until that is fixed).
- `pip install esprima` or ~24 frontend tests skip silently. esprima 4 cannot
  parse `??` or `?.`, so the site's JS avoids them.
- `python scripts/check_query_plans.py`.
- `backend/tests/test_site_pages.py` runs the Code.gs cleaner under `node` (skipped
  if node is absent).
- `backend/tests/test_frontend.py` fails on any hex colour outside
  `tokens.css`.

## Known loose ends
- The Apps Script (state.uhsjcl@gmail.com, deployed by
  `.github/workflows/apps-script.yml`) sends mail, and since migration 004
  `drive.contests_root` points at that account's folder, so contest entries,
  photos and site pages go there once those features open. Mail shows "via
  gmail.com" (consumer Gmail signs with gmail.com's DKIM; fixing it needs
  Workspace for uhsjcl.org or a mail API).
- Never put real Apps Script URLs/keys (or any secret) in committed files; the
  repository is public. (A key committed in Nov 2026 was rotated in Dec 2026.)
- `scripts/render_samples.py` writes every PDF/email from a throwaway seeded
  database (Chromium-printed; production uses WeasyPrint).
