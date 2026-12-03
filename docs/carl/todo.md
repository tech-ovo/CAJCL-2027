# CAJCL 2027 — Master Working To-Do List

**Last Updated:** November 30, 2026  
**Key Dates:**
- **Dec 1, 2026** — Registration Launch (MVP deadline)
- **Feb 13, 2027** — Registration & payment deadline; activity sheets lock
- **Feb 26, 2027** — Substitution window closes
- **Mar 6, 2027** — Pre-convention contests due
- **Mar 12–13, 2027** — 72nd Annual CAJCL State Convention
- **Apr 12, 2027** — Mandatory PII purge & archive (30 days post-convention)

**Stakeholders & Sign-Offs:**
- **Registration Chairs** — Own registration; review & approve all registration flows, PDFs, Registration Guide, and PII retention rules.
- **Brian (Logistics Chair)** — Needs full access to everything in the system.
- **Mr. Muth & Presidents** — Overall system view; Mr. Muth provides updated Privacy Policy & Student Waiver PDFs.
- **Bobby (Awards Chair)** — Owns awards & scoring (deferred until discussion).
- **Activities Chairs** — Own *That's Entertainment* schedule edits (plus photo contest & potluck).

---

## Phase 1: Registration Launch MVP (Target: Dec 1, 2026)

*Everything required so sponsors can go to the website and register cleanly on December 1.*

### 1.4 Registration PDFs Review & Sign-Off (`Blocker: Registration Chairs`)
- [ ] Run a WeasyPrint remote smoke test on the Modal container to verify production PDF rendering.
- [ ] Show generated PDFs to the **Registration Chairs** and incorporate any requested edits before launch.

### 1.5 Privacy Policy & Waiver PDFs (`Blocker: Mr. Muth`)
- [ ] Obtain Mr. Muth's updated **Privacy Policy** and **Student Waiver** PDFs.
- [ ] Replace the existing PDFs on the site and ensure clear download links are in the **Documents / Resources** section.
- [ ] Verify `#/privacy` and user-facing registration copy reflect the updated policy (and contain no leftover anonymization/ID-only language).

### 1.6 Registration Guide (`Sign-Off: Registration Chairs`)
- [ ] Publish Registration guide as a **Google Doc text page** via `#/site-pages` so it is easy to update without code changes.
- [ ] Review with **Registration Chairs** and link prominently in navigation / Resources.

### 1.7 Launch Access & Readiness
- [ ] Grant **Brian (Logistics Chair)** full access to everything in the system (verify role/scope assignment).
- [ ] Walk **Mr. Muth** and the **Presidents** through an overall view of the live/staging system.
- [ ] Verify chapter & sponsor seeding, Apps Script deployment, end-to-end 2FA/confirmation email delivery from `state@uhsjcl.org`, and flip the site live for registration on Dec 1.

---

## Phase 2: Site Administration, Static Assets & Docs (Dec 2026 – Jan 2027)

*Make the site self-service for future chairs and clean up repository documentation.*

### 2.1 `/_admin/` Site Mode Switcher & Editable Static Pages
- [ ] Build `/_admin/` management page (gated by admin 2FA from Phase 1.2) with three public site modes:
  - `Registration` (full live app)
  - `Coming Soon`
  - `Come Back Next Year`
- [ ] Store mode + page content in Turso/Modal and trigger a **GitHub Actions static rebuild** on save/switch (zero cold-start for visitors).
- [ ] Ensure admins and sponsors can still reach the full app (e.g., via `/_admin/` or `#/signin`) while `Coming Soon` or `Come Back Next Year` is active.
- [ ] Build **structured-field editors** for `Coming Soon` and `Come Back Next Year` (title, body text/markdown, hero image, optional CTA links/buttons to advertise events like Ludi/Scram).
- [ ] Make **every static page** editable by future chairs without touching code (extend `#/site-pages` / static page management as needed).

### 2.2 Static Asset Upload Pipeline (Drive → Rebuild → Predictable URLs)
- [ ] Build an admin file-upload flow (primarily for PDFs: waivers, privacy policy, convention book, flyers).
- [ ] Save uploaded files to Google Drive (via Apps Script) and trigger a GitHub Actions rebuild that bundles them into static assets served at predictable URLs (e.g., `/assets/<filename>`).
- [ ] Point the Documents / Resources links to these predictable URLs so replacing a PDF never requires a code change.

### 2.3 Documentation Overhaul & Removing Anonymization
- [ ] Audit the entire repository (`docs/`, `README.md`, code comments, UI strings) and **remove all anonymization** / superseded ID-only registration references.
- [ ] Rewrite `README.md` as the #1 landing page oriented toward **both registration chairs and developers** (clear, actionable next steps for a new chair rather than opening with dev setup commands).
- [ ] Update stale documentation files in `docs/` to match the current architecture and workflows.

---

## Phase 3: Pre-Convention & Convention Operations (Jan – Mar 2027)

### 3.1 Name Tags & Volunteer Assignments (`Sign-Off: Registration Chairs`)
- [ ] Build in-app UI for chairs/admins to **create and edit volunteer assignments**.
- [ ] Build printable **Name Tags** PDF generator including:
  - Name
  - School
  - Grade / Latin Level
  - Volunteer Assignments
- [ ] Review generated Name Tags PDF with **Registration Chairs**.

### 3.2 *That's Entertainment* Auditions & Scheduling (`Stakeholder: Activities Chairs`)
- [ ] Build delegate audition sign-up flow.
- [ ] Build automatic audition time-slot scheduling.
- [ ] Build an **Activities Chair** schedule editor so chairs can adjust/reorder scheduled audition slots.
- [ ] *(TBD)* Design and build judging workflow once judging format is decided.

### 3.3 Lost & Found and Feedback Form
- [ ] Add clean, accessible links to the **Lost & Found** and **Feedback Form** (external Google Forms / Sheets) in the site navigation / Resources section.

---

## Phase 4: PII Management & Post-Convention Sunset (By Apr 12, 2027)

### 4.1 Robust PII Management & Admin Deletion UI (`Blocker: Registration Chairs`)
- [ ] Confirm with **Registration Chairs** exactly what data is kept (de-identified archive) vs. deleted after convention.
- [ ] Build the automated purge pipeline (`scripts/purge_convention_data.py` + backend endpoint) covering Turso PII, Drive contest/photo folders, and backup sheets.
- [ ] Build an **Admin UI to preview, trigger, and verify PII deletion**:
  - Dry-run preview showing exact record/file counts to be deleted and archived
  - Explicit confirmation gate to trigger deletion
  - Post-purge verification summary and audit log record

---

## Parked / Deferred / External Dependencies

*Tracked here so nothing is forgotten; out of active scope for now.*

- **[LATER — promised in the 2027 Convention Book, approved as feasible]** Not needed for the mid-December launch (see `launch-plan.md`):
  - Assign chapter leaders (sponsor delegates contest/team management to a student).
  - Sponsors grade pre-convention contests (if applicable).
  - Input scores / judge certain events; view student test scores after convention.
  - View candidate statements (everyone).
  - Feedback form link. (No lost-and-found link.)
  - Event sign-ups: Open Certamen, Pandora's Breakout Box, That's Entertainment auditions; live brackets for Open Certamen.

- **[DEFERRED] Additional Automated Emails (Pre-Deadline Reminder & Sponsor Email Copy)**
  - Right now automated emails are scoped strictly to **registration confirmation and 2FA** (Phase 1.2). Additional email features are deferred/low priority (confirm exact contents with Registration Chairs before drafting).
  - *Saved notes:* Single manually-approved template sent ~2 weeks before 2/13 from `state@uhsjcl.org` via GmailApp (`clasp`): remind sponsors to get attendees to join (or create accounts & print login tokens), list delegates with incomplete activity sheets, remind to lock join code, include live delegate/adult counts & total cost, remind of 2/13 payment deadline. Plus a quick way to copy sponsor email addresses for a school.
- **[DEFERRED — WAITING ON BOBBY] Awards, Scoring & Slideshow**
  - Waiting on discussion with **Bobby (Awards Chair)** and presidents.
  - *Saved notes:* Score tables listing every score, Google Sheet template + upload (including Olympika scoring), post-convention score viewing for sponsors/delegates, printable scores & slideshow conversion.
- **[UNKNOWN / SEPARATE TRACK] Delegate Convention Frontend**
  - Will be scoped and built separately once room assignments and the final schedule are ready.
