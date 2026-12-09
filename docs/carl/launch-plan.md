# Plan — 2027 CAJCL State Convention website

The one working tracker for the Technology Chairs. Updated 8 December 2026.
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
| Apr 12, 2027 | Names, contact details and scanned forms deleted |

## Next steps (updated December 8, 2026)

### You

1. Push this batch (`docs/COMMANDS.md` → *Save and publish*). The deploy
   updates the database (board role, scanned-forms folders, the new activity
   sheet items and Olympika events, the new email wording).
2. Redeploy the Apps Script (the *Apps Script* workflow on GitHub) so it can
   share folders. No new Google permission is needed.
3. `modal run backend/app.py::board` so everyone on the board gets the Board
   role.
4. On the site: Scans → *Set up missing folders*, and check that each
   chapter's folder is shared with its sponsors.
5. Send `docs/carl/suggestions.md` to Mr. Muth (P1 now mentions the scans).
6. Registration Chairs: `docs/TEXT.md`.
7. When ready: Settings → Site → Open.

### Me (Claude)

1. Apply the wording from `docs/TEXT.md` when it comes back.
2. Then the Later list, in the order you choose (name tags and volunteer
   assignments are the next most useful before March).
3. The screenshot guide, when you ask.

## Built (summary)

- Site modes (Coming soon / Open / See you next year) and `/_admin/`;
  President sign-in to conventionpresident@cajcl.org; Add a board member;
  sign-in emails editable on Settings → Roles.
- Chapter creation with sponsors; drafted welcome and payment emails signed by
  all Registration Chairs; join sheet PDF; phone lookup; adults join as
  chaperone or SCL; self-delete while pending; grade/level lock; SCL never
  billed; percentage discount.
- Scanned forms: a Drive folder per chapter shared with its sponsors; chairs
  tick "scan received" and "paper received" for several people at once.
- Roster Edit opens the site as that person with editing on.
- Board page for every board member (signup counts, announcements); "Not
  attending" for board members who are not coming.
- Substitutes after February 13 (remove, then add; marked; a paid place is not
  charged twice); last day February 26.
- Activity sheets: shown as due February 13, actually open until March 6;
  status box and red dot until finished.
- Certamen arena (word-by-word reading, Space to buzz) for approved delegates
  with a submitted activity sheet; chapter leaderboard.
- Nightly backups to Drive (kept 10 days) with a restore drill; Settings →
  Retention for the April 12 deletion (preview, confirm, archive, one reminder
  a week before).
- A deadline per contest; Scrapbook pictures and Digital Scrapbook contests.

## Decisions (do not reopen)

| Topic | Decision |
|---|---|
| Book vs. code | The Convention Book wins. |
| Repository | Public. Never commit secrets or personal data. |
| Automatic email | Only sign-in codes and the sponsor email-change alert. Welcome and "check arrived" emails are drafted by the site and sent by hand from state@uhsjcl.org. |
| Sign-in codes | Sponsors and board members only. Sponsors may change their address once (alert to state@uhsjcl.org); chairs never (a President or Registration Chair sets it). |
| Students | No contact information at all. Paper Waiver and Medical Form, mailed with the check and scanned into the chapter's Drive folder. Join code handed out only after both are in. |
| Adults joining | Same join code, as chaperone or SCL. Co-sponsors are created by a Registration Chair. |
| Payee | University High School. |
| Substitutions | No swap action: after Feb 13 a sponsor removes someone, which opens a place; the newcomer is marked as a substitute. |
| Certamen | Tossups only (boni are tossups); a right answer is one point for the chapter, once per question per person. |
| Drive | The convention's Google account holds contest entries, photos, site pages, backups and each chapter's scanned forms. |
| Lost and found | No link. |
| Hosting | GitHub Pages; `docs/HOSTING.md` if that changes. |

## Later (after launch)

From the Convention Book's list of website features, and Carl's notes:

- **Before March:** chapter leaders (sponsor hands contest/team entry to a
  student); sponsors grading pre-convention contests (if any); candidate
  statements; feedback form link; event sign-ups (Open Certamen, Pandora's
  Breakout Box, That's Entertainment auditions with automatic scheduling the
  Activities Chairs can edit).
- **Name tags** with name, chapter, grade/level and volunteer assignments;
  volunteer assignments edited in the app.
- **Reminder email** about two weeks before February 13 (drafted, sent by hand;
  contents to agree with the Registration Chairs).
- **At convention:** live brackets (Open Certamen, Olympika), the delegate's
  phone view (schedule, map), Graphic Arts voting.
- **Awards and scoring:** score tables, uploads from a Sheet, sponsors seeing
  results, slides. Waiting on the Awards Chair.
- Static asset uploads (PDFs at predictable `/assets/` links) and Docs-driven
  pages for every static page.
