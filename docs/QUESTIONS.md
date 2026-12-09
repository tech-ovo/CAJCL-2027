# Open questions — 2027 CAJCL Convention website

Rewritten 3 December 2026. The long November list (45 items, comparing the
Convention Book, the old PDF forms and the code) was settled by the Technology
Chairs; the decisions are summarised first so nobody reopens them, and what is
still open follows, with whom it waits on.

Where the Convention Book and the website disagree, **the Convention Book
wins**.

## Decided

| Topic | Decision |
|---|---|
| Registration | Website only. No parallel Google Sheet path. Pasting a roster still works for sponsors. |
| Adults joining | Same join code; they choose **chaperone or SCL** when joining. Co-sponsors are created by a Registration Chair. |
| Identity lock | Once a student sets name, grade and Latin level, only the sponsor (or a chair) can change them. |
| Pending | A pending person fills in forms but counts in nothing; they may delete their own account until approved. |
| Consent gate | Operational: sponsors hand out the join code only after the signed waiver and medical form are in. The waiver carries the consent. |
| Paper forms | Waivers and medical forms are mailed with the check, and sponsors upload a scan of each to their chapter's Drive folder (shared with its sponsors and the Registration Chairs). Chairs tick scan received (counts toward completion) and paper received. |
| Student contact data | None. No email, no phone, no guardian fields (removed). Emergency contacts are on the paper medical form. |
| Sign-in codes | Sponsors and every chair get an emailed code; adults and students never. Browser remembered 14 days. Sponsors may change their address once (alert to state@uhsjcl.org); chairs never. |
| Automatic emails | Only sign-in codes and the email-change alert. The welcome email and "check arrived" email are drafted by the site and sent by a chair. |
| New-school discount | A percentage discount on the chapter (75%), set by a chair. |
| SCL | Adults of type SCL inside a chapter: never billed, outside the 1:10 ratio. |
| Public site | Coming soon until registration opens; switched on Settings → Site by a Convention President (code to conventionpresident@cajcl.org). |
| Drive | The convention's Google Drive folder holds contest entries, photos, site pages and nightly backups (migration 004/005). Never paper forms. |
| Lost and found | No link. |
| Feedback | A link to an external form (later). |
| Later, as promised in the Book | Chapter leaders, sponsors grading contests, candidate statements, event sign-ups, live Open Certamen brackets, That's Entertainment auditions, name tags with volunteer assignments. Tracked in `docs/carl/launch-plan.md` → Later. |
| Open source | **CAJCL keeps the code public** (3 Dec 2026). If that is ever reconsidered, `docs/HOSTING.md` says how to move off GitHub Pages. |
| Check payee | **University High School** (migration 003; invoice "Remit to" and wording). |
| Catalog | Moved to the Convention Book's Olympika and Ludi lists (migration 003). The chairs will keep editing it on Settings → Catalog. |
| Substitutions | After Feb 13, a sponsor removes someone, which opens a place; the newcomer is marked as a substitute (built, migration 004). Last day Feb 26. |
| Contest deadlines | The site will support more than one (later). |
| Schedule | Waits for room assignments. |
| Activity sheets | Shown as due Feb 13; actually open until Mar 6 (not advertised). |
| Contest deadlines | One per contest (migration 005): Digital Scrapbook March 13 at 10 AM, the rest March 6. Scrapbook pictures and Digital Scrapbook are link entries. |

## Open

### For Mr. Muth

1. **Privacy policy.** `docs/PRIVACY_POLICY.md` is a draft for you to edit; its
   "For Mr. Muth" lines are the questions.
2. **Waiver wording.** The website relies on the waiver for parental consent to
   online data use and for the photo release. The site shows the waiver as
   "coming soon" until there is a link.
3. **Who is the responsible party** on the privacy policy: CAJCL or the
   Convention Board?

### For the Registration Chairs

4. **Welcome email and PDFs.** Review `docs/TEXT.md` and the samples
   (`python scripts/render_samples.py`).
5. **What is kept after April 12, 2027** (person number, chapter, grade, level,
   placements is the current plan). To discuss later.

### For the Academics Chairs

6. **Academic tests**: the Book says 11; the site offers 16 level-split options
   (including Elementary Greek). And **Graphic Arts**: the Book says 21 options;
   the site has 13. Check on Settings → Catalog against the White Book.

### For the Technology Chairs

7. **Export plan:** done (nightly backups to Drive, kept 10 days; restore drill
   in `docs/RUNBOOK.md`). Try the restore once before February.
