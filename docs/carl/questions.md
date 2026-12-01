# Follow-Up Questions on `docs/carl/notes.md`

Answer inline under each `> **Answer:**` line (short answers or "skip / TBD" are totally fine). Once you're done, I'll turn your notes and answers into a comprehensive, prioritized to-do list.

---

## 1. Timeline, Priorities & Ownership

1. **Launch target & strict MVP:** `docs/TODO.md` lists Dec 1, 2026 as the registration launch target. What is your actual target date to open registration to sponsors, and which items from your notes *must* be done before launch vs. after?
   > **Answer:** We want to open registration on December 1st, so everything on the registration end must be done by then. The sponsors should be able to go to the website and register.

2. **Where should the final to-do list live?** Should I update `docs/TODO.md` directly, create a separate working tracker in `docs/carl/todo.md`, or both?
   > **Answer:** Create a separate tracker.

3. **Collaborators / blockers:** Who are the specific people/roles to tag as owners or blockers (e.g., reg chairs, Mr. Muth, Bobby, presidents, Brian)?
   > **Answer:** Registration chairs are in charge of registration - I have to run everything by them. Mr. Muth and the presidents will get an overall view of the system. Bobby is in charge of awards. Brian should have access to everything, since he is the logistics chair.

---

## 2. 2FA & Authentication

4. **Who needs 2FA?** Just sponsors, or also admins/chairs (registration, logistics, athletics, activities, judges)? Should `/_admin/` use the same 2FA or something separate?
   > **Answer:** Sponsors and admins only. No delegates and no regular adults/chaperones (adults can't see other student data — only sponsors and admins can).

5. **2FA method:** Do you want email one-time codes (sent from `state@uhsjcl.org` via Apps Script), an authenticator app (TOTP), or something else?
   > **Answer:** Email codes from state@uhsjcl.org via Apps Script.

6. **2FA frequency & fallback:** Should 2FA be required on every sign-in, or can a browser be remembered for X days? What should happen if a school district email filter blocks the 2FA email?
   > **Answer:** The browser can be remembered for 14 days.
   > - **Admins:** We pre-set their emails for them, and they cannot change them (they're either students who can DM us to change it, or host-school sponsors).
   > - **Sponsors:** We pre-set their email, and they receive the initial 2FA/confirmation email. If they don't get it (e.g., blocked by a school district filter), they can change it the **first time** — and if they do, an automated alert email is sent to `state@uhsjcl.org` asking us to confirm the sponsor's email change. Once 2FA and confirmation are set up, there is no way to alter the email address.

---

## 3. Site Mode Switcher (`/_admin/`) & Static Asset Uploads

7. **How should `/_admin/` switch between `Registration`, `Coming Soon`, and `Come Back Next Year`?**
   - Option A: Stored in Turso/Modal and read dynamically on page load (instant toggle, no rebuild, slight cold-start if Modal is asleep).
   - Option B: Stored in Turso/Modal and triggers a GitHub Actions static rebuild (like `.showlanding` / `#/site-pages` — zero cold-start, takes ~1–2 min to go live).
   - Preference?
   > **Answer:** B

8. **Access while in Coming Soon / Come Back Next Year mode:** When one of those pages is active, should admins/sponsors still be able to reach the full app (e.g., via `/_admin/` or `#/signin`), or should only `/_admin/` be accessible?
   > **Answer:** they should be able to reach the full app

9. **Editing Coming Soon / Come Back Next Year content:** Would you rather edit them via simple structured fields (title, body text/markdown, hero image, optional buttons/links for Ludi/Scram), or reuse the Google Docs text-pages pipeline (`#/site-pages`)?
   > **Answer:** structured fields

10. **Static asset uploads (Drive → rebuild → static files):** What file types and sizes do you want future tech chairs to upload (e.g., PDFs like waivers/privacy policy/convention book, images, flyers)? Do you want predictable public URLs like `/assets/<filename>` so they can be linked anywhere?
    > **Answer:** mostly pdfs (any document we've created so far like waivers, privacy policy, convention book) and yes to the predictable links

11. **Other easy-to-update pages:** Besides the landing/coming-soon/next-year pages and the existing Google Docs text pages (`#/site-pages`), which specific pages or content do you want future chairs to edit without touching code?
    > **Answer:** future chairs should be able to edit any static page.

---

## 4. Automated Email System

12. **Confirm scope of automated emails:** Your later notes say only **one** automated template is needed (the ~2-week pre-deadline reminder before 2/13, manually approved/triggered). Does that mean we should drop the "Check Receipt Email Notification" listed in `docs/TODO.md`, or keep both?
    > **Answer:** Right now, we're only using automated email for a confirmation of registration and 2fa.

13. **Sending flow for the 2-week reminder:** Should an admin preview and click "Send" per school, or review a batch summary and send to all schools at once?
    > **Answer:** 

14. **Copying sponsor emails:** Do you want a "Copy sponsor emails" button per school (e.g., on the chapter/roster view), a "Copy all sponsor emails" button across all chapters, or both?
    > **Answer:** 

15. **`clasp` / Apps Script setup:** Are you already set up with `clasp` for `state@uhsjcl.org`, or should "set up `clasp` and document Apps Script deployment" be a task on the list?
    > **Answer:** We should set up clasp and document the deployment.

---

## 5. Registration Procedure, Roster & PDFs

16. **Convention Book reconciliation:** You wrote *"see the prompts I typed out earlier"* regarding changing the registration procedure to match the Convention Book. Where are those prompts, or what specific gaps do you already know about? (Or should we start with a full audit of the codebase against `docs/2027 CAJCL Convention Book .pdf`?)
    > **Answer:** This is fixed already.

17. **Join date & sorting:** On the sponsor roster, should `joined_at` (and sort-by-join-date) appear for all delegates or specifically highlight recently joined / pending delegates? Should chairs also see it?
    > **Answer:** for both sponsors and chairs, they should see when delegates joined and should be able to sort.

18. **PDF review:** Which generated PDFs need to be reviewed and shown to the reg chairs? (e.g., join code sheet, login token sheet, invoices, chapter packet, anything else?)
    > **Answer:** join code sheet, login token sheet, invoices, chapter packet, and name tags.

19. **Registration Guide:** For the `registration guide` item, are you updating `docs/Registration Guide.pdf`, turning it into a web page / Google Doc text page on the site, or writing a new guide from scratch?
    > **Answer:** write a new guide from scratch (turn into a google doc text page).

20. **Ease of access:** What specifically did you have in mind for `ease of access` (e.g., mobile responsiveness, keyboard/screen-reader accessibility, fewer clicks to log in, clearer navigation)?
    > **Answer:** make the system easier to use on mobile and desktop (clear navigation).

21. **Name tags & volunteer assignments:**
    - What needs to be printed on name tags (name, school, grade/level, badge ID, meals, schedule, QR code)?
    - For volunteer assignments, do you need a way to assign/edit them in the app, or just a printable report/view of existing assignments?
    > **Answer:** name tags: name, school, grade/level, volunteer assignments - edit in the app.

---

## 6. Documentation, Privacy Policy, Waiver & PII

22. **Removing anonymization from docs:** Do you mean removing all leftover references to the old "ID-only / anonymous registration" proposal across `docs/` and code comments, or is there anything else?
    > **Answer:** remove all anonymization.

23. **README & repo onboarding for a new chair:** Who should `README.md` be written for — next year's tech chair (possibly non-technical or new to the stack), registration chairs, or developers? What's the #1 thing a new chair should see when they open the GitHub repo?
    > **Answer:** both registration chairs and developers. the number one thing is the Readme.

24. **Privacy policy & waiver links on the site:** Where should the download links live (footer, `#/join`, sponsor dashboard, a Documents/Resources section, all of the above)? Will Mr. Muth's final files be static PDFs uploaded to the site or Google Drive links?
    > **Answer:** documents/resources section. Mr. Muth will give us pdfs and we will replace the existing pdfs.

25. **Robust PII management & deletion:** Beyond per-person redaction (already built) and the April 12, 2027 purge script (`scripts/purge_convention_data.py`), what else do you want here? (e.g., an admin UI to preview/trigger/verify deletion, automated cleanup of Drive folders and Sheet backups, a retention checklist?)
    > **Answer:** admin UI to preview/trigger/verify deletion.

---

## 7. Awards, Scoring & Slideshow (Low Priority)

Let's worry about this later - I will talk to the awards chair.

26. **Scope of scoring tables & uploads:** Which competitions should the score table + Google Sheet upload cover — Academic tests (Scantron), Graphic/Creative Arts, Olympika, Certamen, or all of them?
    > **Answer:** 

27. **Who can view scores later:** Should sponsors only see their own school's scores, or should delegates also be able to log in and view their own individual scores?
    > **Answer:** 

28. **Converting scores to a slideshow:** What output format do you envision (auto-generated Google Slides via Apps Script, downloadable PPTX/PDF, or a fullscreen presentation mode in the web app)?
    > **Answer:** 

---

## 8. Convention-Time & Delegate Features (Low Priority)

29. **Delegate convention frontend:** Once room assignments and the final schedule are ready, what are the core things a delegate should see/do on their phone during convention? (e.g., personal schedule, campus map, live Olympika brackets, photo contest, announcements?)
    > **Answer:** We will do this separately. Flag it as an unknown for now.

30. ***That's Entertainment*:** Do you want full audition sign-up, time-slot scheduling, and judging inside the app, or a simpler sign-up/schedule view?
    > **Answer:** Full audition sign-up with automatic scheduling that can be edited later on by the activities chairs. I don't know how judging will work yet.

31. **Lost & Found and Feedback Form:** Should these be built natively into the website (with an admin/chair view) or just links/embeds to a Google Form / Sheet?
    > **Answer:** links
