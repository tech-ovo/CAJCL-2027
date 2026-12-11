-- 008_approval_lock_potluck_chapters.sql — 11 December 2026.
--
-- 1. APPROVAL LOCKS. Convention Book, Step 3: once a student finishes their
--    registration, their sponsor approves them individually. Until then they
--    may change their own name, grade, Latin level and sheet; afterwards only
--    their sponsor (or a chair) can. `approved_at` is that approval. NULL for
--    everyone already on a roster, so nobody is locked out by this migration.
-- 2. A paper form may be WAIVED by a Registration Chair (it then counts as
--    received), like the activity sheet already can be.
-- 3. THE POTLUCK IS A CHAPTER SIGN-UP. The Convention Book lists "event potluck
--    sign-ups" among the sponsor's chapter details: a sponsor or chapter
--    leader signs the chapter up to help with an activity. One row per
--    chapter and activity; the per-person table goes. Approved per-person
--    sign-ups become their chapter's.
-- 4. Adult volunteer roles get choices (days, indoors/outdoors, Certamen
--    rounds), and the judging roles their times from the Convention Book.
-- 5. The Convention Book's dates: pre-convention contests due March 6, and
--    the website's data kept 60 days after the convention (May 12), each
--    only if nobody has already changed the setting.

ALTER TABLE people ADD COLUMN approved_at TEXT;
ALTER TABLE people ADD COLUMN approved_by_person_id INTEGER REFERENCES people(id);

ALTER TABLE paper_forms ADD COLUMN waived INTEGER NOT NULL DEFAULT 0
  CHECK (waived IN (0, 1));

CREATE TABLE potluck_chapter_signups (
  activity_id            INTEGER NOT NULL REFERENCES potluck_activities(id) ON DELETE CASCADE,
  school_id              INTEGER NOT NULL REFERENCES schools(id),
  signed_up_by_person_id INTEGER REFERENCES people(id),
  signed_up_at           TEXT NOT NULL,
  PRIMARY KEY (activity_id, school_id)
);
CREATE INDEX idx_potluck_chapter_signups_school ON potluck_chapter_signups (school_id);

INSERT OR IGNORE INTO potluck_chapter_signups (activity_id, school_id,
                                               signed_up_by_person_id, signed_up_at)
SELECT s.activity_id, p.school_id, s.decided_by_person_id,
       COALESCE(s.decided_at, s.requested_at)
FROM potluck_signups s
JOIN people p ON p.id = s.person_id
WHERE s.status = 'approved' AND p.status = 'active';

DROP TABLE potluck_signups;

-- The choices under an adult's volunteer role, as activity_selection_options
-- is for a delegate's events.
CREATE TABLE adult_role_options (
  person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  item_id   INTEGER NOT NULL REFERENCES catalog_items(id),
  option_id INTEGER NOT NULL REFERENCES catalog_item_options(id),
  PRIMARY KEY (person_id, item_id, option_id)
);

INSERT INTO catalog_item_options (item_id, name, sort_order, active)
SELECT i.id, o.name, o.sort_order, 1
FROM catalog_items i
JOIN (SELECT 'Fri.' AS name, 10 AS sort_order UNION ALL
      SELECT 'Sat. AM', 20 UNION ALL
      SELECT 'Sat. PM', 30 UNION ALL
      SELECT 'Indoors', 40 UNION ALL
      SELECT 'Outdoors', 50) o
WHERE i.category_id = 7 AND i.name IN ('Wherever needed!', 'Ludi Volunteer');

INSERT INTO catalog_item_options (item_id, name, sort_order, active)
SELECT i.id, o.name, o.sort_order, 1
FROM catalog_items i
JOIN (SELECT 'Fri.' AS name, 10 AS sort_order UNION ALL
      SELECT 'Sat. AM', 20 UNION ALL
      SELECT 'Sat. PM', 30) o
WHERE i.category_id = 7 AND i.name = 'Olympika Volunteer';

INSERT INTO catalog_item_options (item_id, name, sort_order, active)
SELECT i.id, o.name, o.sort_order, 1
FROM catalog_items i
JOIN (SELECT 'Semifinals (Fri. 8–9 PM)' AS name, 10 AS sort_order UNION ALL
      SELECT 'Finals (Sat. 10:30–11:15 AM)', 20 UNION ALL
      SELECT 'Open Certamen (Sat. 2:30–4:15 PM)', 30) o
WHERE i.category_id = 7 AND i.name IN ('Certamen Reader', 'Certamen Scorer/Timer');

UPDATE catalog_items SET description = 'Fri. 8:30–9:45 PM'
WHERE category_id = 7 AND name = 'Latin Oratory Judge';
UPDATE catalog_items SET description = 'Fri. 9–10 PM'
WHERE category_id = 7 AND name = 'Essay Reading Judge';
UPDATE catalog_items SET description = 'Sat. 9:45 AM–12 PM'
WHERE category_id = 7 AND name = 'Sight Latin Reading Judge';
UPDATE catalog_items SET description = 'Sat. 11–11:45 AM'
WHERE category_id = 7 AND name = 'Costume Judge';
UPDATE catalog_items SET description = 'Sat. 11 AM–12:15 PM'
WHERE category_id = 7 AND name = 'English Oratory Judge';
UPDATE catalog_items SET description = 'Sat. 1:30–2:45 PM'
WHERE category_id = 7 AND name = 'Dramatic Interpretation Judge';

UPDATE catalog_categories SET description = 'Please choose at least two.'
WHERE key = 'adult_roles';

UPDATE catalog_categories SET description =
'Entries must be submitted on the website (under [Contests](#/contests)) by February 26, and brought to Convention for judging. For more information, see the [White Book](https://www.cajcl.org/uploads/1/0/2/9/102953942/white_book_2026_updated.pdf).'
WHERE key = 'graphic_arts';

UPDATE settings SET value = '2027-03-07T07:59:59Z', updated_at = '2026-12-11T00:00:00Z'
WHERE key = 'deadline.contests' AND value = '2027-02-14T07:59:59Z';

UPDATE settings SET value = '2027-05-12T07:00:00Z', updated_at = '2026-12-11T00:00:00Z'
WHERE key = 'retention.purge_on' AND value = '2027-04-12T07:00:00Z';

-- 6. The printed and emailed wording, shorter: only what a reader can act on,
--    once each. Only documents nobody has edited on the site (updated_by
--    IS NULL) are replaced. The two sheet introductions were never shown
--    anywhere and go.

DELETE FROM documents WHERE key IN ('activity_sheet_intro', 'adult_sheet_intro')
  AND updated_by IS NULL;

UPDATE documents SET updated_at = '2026-12-11T00:00:00Z', title = 'How to finish your registration', body_md =
'Scan the square code with your phone camera, or go to **state.uhsjcl.org** and type the login token printed above.

Once you are signed in, fill in your activity sheet: your grade, Latin level, meal, and the events you want to enter. You can change it until your sponsor approves it.

Give your sponsor two signed paper forms: the **CAJCL Waiver** and the **Medical Form**.

No phone or computer? Your sponsor can fill in the sheet for you.'
WHERE key = 'packet_instructions' AND updated_by IS NULL;

UPDATE documents SET updated_at = '2026-12-11T00:00:00Z', body_md =
'Scan the square code with your phone camera, or go to **state.uhsjcl.org** and type the login token printed above.

Once you are signed in, fill in your adult registration sheet: your contact details, meal, and the jobs you can help with. You can change it until your sponsor approves it.

Give your sponsor your signed **Medical Form**.'
WHERE key = 'packet_instructions_adult' AND updated_by IS NULL;

UPDATE documents SET updated_at = '2026-12-11T00:00:00Z', body_md =
'Scan the square code with your phone camera, or go to **state.uhsjcl.org** and type the login token printed above. Each time you sign in on a new browser, we also email you a six-digit code.

To register your chapter:

1. Collect each student''s signed waiver and medical form, and each adult''s medical form (yours too).
2. Then give that person the join sheet.
3. When someone has finished their sheet, check it and approve them on your roster.
4. Fill in your own adult registration sheet.
5. Scan each signed form into your chapter''s Google Drive folder, linked on your roster.
6. Mail the signed forms and one check to the address on your invoice.'
WHERE key = 'packet_instructions_sponsor' AND updated_by IS NULL;

UPDATE documents SET updated_at = '2026-12-11T00:00:00Z', body_md =
'One sheet per attendee. Each sheet has that person''s login token: give it only to them, once their signed forms are in.'
WHERE key = 'packet_cover' AND updated_by IS NULL;

UPDATE documents SET updated_at = '2026-12-11T00:00:00Z', body_md =
'These are signed on paper, not online. Sign them and give them to your sponsor by {due}.

- **CAJCL Waiver**: every student, signed by a parent or guardian (or by the student if 18 or older). Print it from **state.uhsjcl.org/#/waiver**.
- **Medical Form**: everyone attending (students, sponsors, and chaperones), signed by a parent or guardian for a student.'
WHERE key = 'packet_paper_forms' AND updated_by IS NULL;

UPDATE documents SET updated_at = '2026-12-11T00:00:00Z', body_md =
'1. Scan the square code, or go to **state.uhsjcl.org**, choose **Join**, and type the join code above.

2. Confirm that your forms are in, then enter your name. Students also give their grade and Latin level.

3. Write down the login token the site shows you, or take a screenshot. You need it to sign in again.

4. Fill in your activity sheet (adults: the adult registration sheet). Your sponsor approves it once it is finished.'
WHERE key = 'join_instructions' AND updated_by IS NULL;

UPDATE documents SET updated_at = '2026-12-11T00:00:00Z', body_md =
'Make checks payable to **University High School**, with your chapter''s name on the memo line.

The amount changes if your roster changes. The invoice on the website is always current.'
WHERE key = 'invoice_terms' AND updated_by IS NULL;

UPDATE documents SET updated_at = '2026-12-11T00:00:00Z', body_md =
'This chapter is not billed, so there is nothing to pay.'
WHERE key = 'invoice_exempt_note' AND updated_by IS NULL;

UPDATE documents SET updated_at = '2026-12-11T00:00:00Z', body_md =
'{greeting} {sponsor_names},

{chapter} is now set up on the CAJCL State Convention website, {site}.

{tokens}

To sign in, go to {site}, choose Sign in, and type your login token. Then enter the six-digit code we email you from state@uhsjcl.org. If it does not arrive, check your spam folder and add state@uhsjcl.org to your contacts. You can change the address the first time you sign in.

Scan each signed waiver and medical form into your chapter''s folder: {forms_folder}{forms_folder_note}. Mail the signed originals with your check.

Your chapter''s join code is {join_code}, and the join sheet is attached. Give it to each student once their signed waiver and medical form are in, and to each chaperone or SCL member once their medical form is in. The waiver is at {site}/#/waiver.

When someone has finished their sheet, check it and approve them on your roster.

Registration and payment are due {payment_deadline}. The Convention Book has the full process.

If anything here is wrong, reply to this email.

{registration_chairs}, Registration Chairs
CAJCL State Convention'
WHERE key = 'sponsor_welcome_email' AND updated_by IS NULL;

-- 7. Serial commas, throughout.
UPDATE documents SET body_md = replace(body_md, 'every delegate, sponsor and chaperone', 'every delegate, sponsor, and chaperone')
WHERE key = 'landing_next_year' AND updated_by IS NULL;
UPDATE contests SET rules_md = replace(replace(replace(replace(rules_md,
    'HS-III and HS-Advanced', 'HS-III, and HS-Advanced'),
    'PDF, GIF or PNG', 'PDF, GIF, or PNG'),
    'Latin, Greek or classical studies', 'Latin, Greek, or classical studies'),
    'promoting Latin, Greek or JCL', 'promoting Latin, Greek, or JCL');
