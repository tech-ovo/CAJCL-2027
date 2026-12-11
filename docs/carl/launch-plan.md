# Plan — 2027 CAJCL State Convention website

The one working tracker for the Technology Chairs. Updated 11 December 2026.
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
| May 12, 2027 | Names, contact details and scanned forms deleted (60 days after; CAJCL's policy sets no period) |

## Batch of December 10, 2026 (built December 11)

Already fixed (bugs, no decision needed):

- **Certamen "Something went wrong"** on every answer. The live question bank
  was loaded with Turso's CSV import, which named the column `answers_(json)`
  and made no index on `id`. The arena now repairs the bank on first use
  (renames the column, adds the index, so each answer reads one row instead of
  ~370,000). `doctor` now checks this read. Regression test added.
- **Scanned-forms folders never created** ("signature rejected" in the nightly
  log). Apps Script signed with the wrong character set, so any folder name
  with an em dash failed. Code.gs now signs as UTF-8. Deploys by itself.
- **Line-ending warnings**: `.gitattributes` makes every text file LF.
- **Deploy #87-style failures**: the Pages step now retries twice.

### A. Privacy Policy, Waiver, Convention Book

- Verdict: no breaking issues in the revised drafts. Not blocking, worth
  sending to Mr. Muth: the bit.ly link must point at the final policy; the
  Book's mailto is statecochair@ but the policy says cochair@; "willful
  misconduct" (W6); the signature block has no grade (W4).
- Privacy page: CAJCL's policy word for word, then a short "This website"
  section (what the site stores, the May 12 deletion). `privacy.js`,
  `PRIVACY.md`, `PRIVACY_POLICY.md`, `TERMS_OF_SERVICE.md` follow.
- Waiver: a one-page printable page filled in for 2027, linked wherever the
  site says "Waiver coming soon" (Resources, join sheet, packet, welcome email).
- Book alignment: pre-convention contests and Scrapbook pictures due March 6
  (the default setting still says February 13); approval only after the
  sheet is finished, and approval locks (B1).

Decisions (December 10): approval locks as proposed, except Unlock keeps the
person counted; Graphic Arts submission on Contests not built yet (text only,
Feb 26 is right); potluck is a chapter sign-up; Olympika Volunteer has days
only; Cloudflare explored (`cloudflare.md`), not set up; website data kept 60
days.

### B. Registration rules

1. **Approval locks.** Until approved, a person edits their own name,
   pronunciation, grade, Latin level and sheet freely (the old grade/level lock
   and its tooltip go). Approve appears once the sheet is finished or waived.
   Approved = read-only for them ("Your sponsor approved your registration; ask
   them to change anything"). Sponsor can Unlock (back to pending, off the
   invoice until approved again). Same for adults. People a sponsor adds are
   approved from the start. Approve all skips unfinished sheets.
2. **Chapter leaders.** A sponsor or chair ticks it in Edit. A leader can enter
   the chapter's chapter-level contest entries (Scrapbook, Digital Scrapbook,
   Publicity), sign the chapter up for potluck activities, and enter Olympika
   teams.
3. **Potluck** (see question 3).
4. **Graphic Arts** (see question 2).

### C. Activity sheets

- Delegate: no "choose up to N" when N is every option; paper forms above the
  Activity header; remove the DELEGATE name block (also on the roster); new
  Graphic Arts text with Contests and White Book links; equal checkbox sizes.
- Adult: volunteer options open when ticked, all checked by default —
  Wherever needed / Ludi: Fri., Sat. AM, Sat. PM, Indoors, Outdoors; Olympika:
  see question 4; Certamen Reader and Scorer/Timer: Semifinals (Fri. 8–9 PM),
  Finals (Sat. 10:30–11:15 AM), Open (Sat. 2:30–4:15 PM). Judges get times:
  Latin Oratory (Fri. 8:30–9:45 PM), Essay Reading (Fri. 9–10 PM), Sight Latin
  Reading (Sat. 9:45 AM–12 PM), Costume (Sat. 11–11:45 AM), English Oratory
  (Sat. 11 AM–12:15 PM), Dramatic Interpretation (Sat. 1:30–2:45 PM); Graphic
  Arts Judge none (the Book has no judging time). "There are no time blocks"
  goes.

### D. Pages

- Contests: drop "You must attend to win" and "California time" everywhere;
  styled file button.
- Certamen: visible countdown until the question is dead; Skip button (no
  point, not counted); N works after an error; signed-in people never see the
  signed-out menu or the sign-in page (public pages load the session; `#/sign-in`
  forwards to their home).
- Roster: buttons are New code, Edit, Cancel. Edit = basics (name,
  pronunciation, grade, Latin level, sign-in email), each item Received /
  Waived / Not received (activity sheet, waiver, medical form), chapter leader,
  and "Open as this person". Sheet column: Not started / In progress /
  Finished / Waived. No tooltip on "No scan". Mark forms = a 2 × 4 grid of
  buttons (Waiver, Medical form × scan received / not received / paper
  received / not received); ticking a row no longer moves the page; less space
  under the buttons. "Copy code", no articles on buttons anywhere.
- Overview absorbs Chapters: one table with the agreed single Complete column
  (delegates done/attending, adults done/attending); no meal column; no "Only
  chapters needing attention"; nav "Chapters" goes (old links redirect).
- Announcements vanish at once when removed.
- Schedule editor: Fri / Sat / Other day buttons (date box only for Other); an
  end on another day; separator line on the right row; Where column centred.

### E. Text

- Every page, PDF, email and database text reread: cut what nobody can act on,
  Oxford commas throughout, plain words. Your TEXT.md edits applied with
  judgement (the "?" rows deleted as repeats).
- `docs/TEXT.md` rewritten by hand: each PDF and email once, filled in with
  sample data, already edited. `scripts/list_text.py` deleted.

### F. Speed

- Deploy builds one minified JS bundle and one CSS file with hashed names
  (source stays plain modules, no local build step); tokens.css no longer
  render-blocking (critical CSS inline); fewer requests; a small service
  worker caches hashed files (GitHub Pages cannot send Expires headers: see
  question 5).
- Layout shift: measure every page, reserve space for late content
  (announcement, nav, status boxes), font metric overrides.
- API: gzip responses, cache headers on public GETs, fewer database round
  trips on the busiest endpoints (roster, sheet, overview), lazy imports for
  a faster cold start.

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
  Retention for the May 12 deletion (preview, confirm, archive, one reminder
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

- **Graphic Arts entries on Contests** (due Feb 26, also brought to the
  convention): category, title, a photo of the piece. The activity sheet
  already points there.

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
