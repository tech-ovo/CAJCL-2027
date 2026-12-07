# Plan — 2027 CAJCL State Convention website

The one working tracker for the Technology Chairs. Updated 6 December 2026.
It replaces Carl's `notes.md`, `questions.md` and `todo.md` (merged here).
Open questions for other people are in `docs/QUESTIONS.md`.

## Key dates

| Date | What |
|---|---|
| Dec 1, 2026 | Chapters begin Convention registration on the CAJCL Database |
| mid-Dec 2026 | Website opens for registration (Settings → Site → Open) |
| Feb 13, 2027 | Registration and payment due; activity sheets "due" (they quietly stay open until Mar 6); substitutions begin |
| Feb 26, 2027 | Last day for substitutions |
| Mar 6, 2027 | Pre-convention contests due; activity sheets actually close |
| Mar 12–13, 2027 | Convention |
| Apr 12, 2027 | Names and contact details deleted |

## Who owns what

- **Registration Chairs** (Aurelian Shen, Yun Jen Yeh): registration, PDFs,
  the wording in `docs/TEXT.md`, what is kept after the convention.
- **Brian Jing** (Logistics): full access.
- **Mr. Muth and the Presidents**: privacy policy, waiver, overall sign-off.
- **Bobby Ihler** (Awards): awards and scoring (waiting on a conversation).
- **Activities Chairs**: That's Entertainment, photo contest, potluck.

## Next steps

### You

1. Push this batch (`docs/COMMANDS.md` → *Save and publish*). It runs migration
   004 (substitutes, the two activity-sheet dates, the Drive folder, the new
   Coming soon text).
2. **Rotate the Apps Script key** (it was committed in `apps-script/README.md`
   in November and the repository is public): Script Properties → `SHARED_KEY`
   → a new long random value; the same value as `APPS_SCRIPT_KEY` in the
   `apps-script` Modal secret; `modal deploy backend/app.py`.
3. `modal run backend/app.py::certamen_cleanup` once, to drop the old arena's
   usernames and PINs from the Certamen database.
4. Try the President sign-in and one board member's sign-in; add any missing
   chair email on Settings → Roles → *Sign-in email*.
5. Send `docs/carl/suggestions.md` to Mr. Muth.
6. Registration Chairs: `docs/TEXT.md` (any time, even after launch).
7. Academics Chairs: tests and Graphic Arts on Settings → Catalog.
8. When ready: Settings → Site → Open.

### Me (Claude)

1. Apply the wording from `docs/TEXT.md` when it comes back.
2. Export plan: a scheduled, tested export kept outside Turso, plus a restore
   drill in `docs/RUNBOOK.md`.
3. Browser walk-through of the whole sponsor path on a blank chapter.
4. More than one contest deadline (Digital Scrapbook: March 13, 10 AM).
5. Registration guide with annotated screenshots (`registration-guide.md` is the
   text it will use). Not before you ask.

## Built (summary)

- Site modes (Coming soon / Open / See you next year) and `/_admin/`;
  President sign-in to conventionpresident@cajcl.org; Add a board member;
  sign-in emails editable on Settings → Roles.
- Chapter creation with sponsors; drafted welcome and payment emails; join
  sheet PDF; phone lookup; adults join as chaperone or SCL; self-delete while
  pending; grade/level lock; SCL never billed; percentage discount.
- Substitutes after February 13 (remove, then add; marked; a paid place is not
  charged twice); last day February 26.
- Activity sheets: shown as due February 13, actually open until March 6.
- Certamen practice is a site page (`#/certamen`) for approved delegates with a
  submitted activity sheet; chapter leaderboard; the React app is gone.
- Every email address on the site is a link.
- Migrations: `001`/`002` baseline, `003` payee and catalog, `004` substitutes
  and dates.

## Decisions (do not reopen)

| Topic | Decision |
|---|---|
| Book vs. code | The Convention Book wins. |
| Repository | Public. Never commit secrets or personal data (see step 2 above). |
| Automatic email | Only sign-in codes and the sponsor email-change alert. Welcome and "check arrived" emails are drafted by the site and sent by hand from state@uhsjcl.org. |
| Sign-in codes | Sponsors and chairs only. Sponsors may change their address once (alert to state@uhsjcl.org); chairs never (a President or Registration Chair sets it). |
| Students | No contact information at all. Paper Waiver and Medical Form only, never scanned. Join code handed out only after both are in. |
| Adults joining | Same join code, as chaperone or SCL. Co-sponsors are created by a Registration Chair. |
| Payee | University High School. |
| Substitutions | No swap action: after Feb 13 a sponsor removes someone, which opens a place; the newcomer is marked as a substitute. |
| Certamen | Tossups only (boni are tossups); a right answer is one point for the chapter, once per question per person. |
| Drive | Folder set for contest entries and site pages (the convention's Google account). No paper forms ever go there. |
| Lost and found | No link. |
| Hosting | GitHub Pages; `docs/HOSTING.md` if that changes. |

## Later (after launch)

From the Convention Book's list of website features, and Carl's notes:

- **Before March:** chapter leaders (sponsor hands contest/team entry to a
  student); sponsors grading pre-convention contests (if any); candidate
  statements; feedback form link; event sign-ups (Open Certamen, Pandora's
  Breakout Box, That's Entertainment auditions with automatic scheduling the
  Activities Chairs can edit); contest/photo storage decision.
- **Name tags** with name, chapter, grade/level and volunteer assignments;
  volunteer assignments edited in the app.
- **Reminder email** about two weeks before February 13 (drafted, sent by hand;
  contents to agree with the Registration Chairs).
- **At convention:** live brackets (Open Certamen, Olympika), the delegate's
  phone view (schedule, map), Graphic Arts voting.
- **Awards and scoring:** score tables, uploads from a Sheet, sponsors seeing
  results, slides. Waiting on Bobby.
- **Close the convention** (by April 12): preview, archive (person number,
  chapter, grade, level, placements), delete everything else, switch to See you
  next year.
- Static asset uploads (PDFs at predictable `/assets/` links) and Docs-driven
  pages for every static page.
