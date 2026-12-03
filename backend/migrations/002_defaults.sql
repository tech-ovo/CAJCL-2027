-- 002_defaults.sql — the rows a new convention starts with.
--
-- Roles and their scopes, settings, the printed/emailed wording (`documents`),
-- the activity-sheet catalog, the pre-convention contests, one photo category
-- and one Olympika event. Almost everything here can be edited afterwards on
-- the Settings page; this is only where it starts.
--
-- WORDING: every default sentence a sponsor or student reads in a PDF or an
-- email lives in the `documents` rows below. Edit them here BEFORE this file
-- first runs against the live database; after that, edit them on the site
-- (Settings → Documents) or write a new migration.

-- settings
INSERT INTO settings (key, value, value_type, label, group_name, sort_order, updated_at, updated_by) VALUES
  ('convention.year', '2027', 'string', 'Convention year', 'Convention', 10, '2026-12-03T00:00:00Z', NULL),
  ('convention.ordinal', '72nd', 'string', 'Ordinal', 'Convention', 20, '2026-12-03T00:00:00Z', NULL),
  ('convention.start_date', '2027-03-12', 'string', 'First day', 'Convention', 30, '2026-12-03T00:00:00Z', NULL),
  ('convention.end_date', '2027-03-13', 'string', 'Last day', 'Convention', 40, '2026-12-03T00:00:00Z', NULL),
  ('convention.venue_name', 'University High School', 'string', 'Host school', 'Convention', 50, '2026-12-03T00:00:00Z', NULL),
  ('convention.venue_address', '4771 Campus Drive, Irvine, CA 92612', 'string', 'Venue address', 'Convention', 60, '2026-12-03T00:00:00Z', NULL),
  ('convention.theme_latin', 'aequam mementō rēbus in arduīs servāre mentem', 'string', 'Theme (Latin)', 'Convention', 70, '2026-12-03T00:00:00Z', NULL),
  ('convention.theme_english', 'Remember to keep a calm and steady mind in hard times.', 'string', 'Theme (translation)', 'Convention', 80, '2026-12-03T00:00:00Z', NULL),
  ('convention.theme_citation', 'Horace, Odes II.3.1–2', 'string', 'Theme (citation)', 'Convention', 90, '2026-12-03T00:00:00Z', NULL),
  ('convention.contact_email', 'state@uhsjcl.org', 'string', 'Contact address', 'Convention', 100, '2026-12-03T00:00:00Z', NULL),
  ('fee.delegate_cents', '14000', 'cents', 'Fee per delegate', 'Fees', 10, '2026-12-03T00:00:00Z', NULL),
  ('fee.extra_adult_cents', '7500', 'cents', 'Fee per chargeable adult', 'Fees', 20, '2026-12-03T00:00:00Z', NULL),
  ('fee.adult_ratio', '10', 'int', 'Delegates per free adult', 'Fees', 30, '2026-12-03T00:00:00Z', NULL),
  ('deadline.forms_lock', '2027-02-14T07:59:59Z', 'datetime', 'Forms lock', 'Deadlines', 10, '2026-12-03T00:00:00Z', NULL),
  ('deadline.payment', '2027-02-14T07:59:59Z', 'datetime', 'Payment due', 'Deadlines', 20, '2026-12-03T00:00:00Z', NULL),
  ('convention.hosts', 'is hosted by University and Woodbridge High School', 'string', 'Hosts', 'Convention', 55, '2026-12-03T00:00:00Z', NULL),
  ('invoice.remit_to', 'University High School JCL c/o Mark Michalak', 'string', 'Remit to', 'Invoice', 10, '2026-12-03T00:00:00Z', NULL),
  ('invoice.remit_address', 'University High School, 4771 Campus Drive, Irvine, CA 92612', 'string', 'Remit address', 'Invoice', 20, '2026-12-03T00:00:00Z', NULL),
  ('ops.warm_until', '', 'datetime', 'Keep containers warm until', 'Operations', 10, '2026-12-03T00:00:00Z', NULL),
  ('ops.autoexport_enabled', '0', 'bool', 'Automatic export enabled', 'Operations', 20, '2026-12-03T00:00:00Z', NULL),
  ('ops.autoexport_until', '', 'datetime', 'Automatic export shuts off', 'Operations', 30, '2026-12-03T00:00:00Z', NULL),
  ('ops.autoexport_interval_minutes', '10', 'int', 'Automatic export interval', 'Operations', 40, '2026-12-03T00:00:00Z', NULL),
  ('ops.demo_mode', '0', 'bool', 'Demonstration data marker', 'Operations', 50, '2026-12-03T00:00:00Z', NULL),
  ('deadline.contests', '2027-02-14T07:59:59Z', 'datetime', 'Pre-convention contests due', 'Deadlines', 30, '2026-12-03T00:00:00Z', NULL),
  ('drive.contests_root', '1Oh8odNUmX_yCxCjIl1zwuHIdqx8VWof1', 'string', 'Drive folder ID for contest entries', 'Operations', 60, '2026-12-03T00:00:00Z', NULL),
  ('auth.two_factor', '1', 'bool', 'Email sign-in codes to sponsors and chairs', 'Operations', 60, '2026-12-03T00:00:00Z', NULL),
  ('site.mode', 'coming_soon', 'string', 'What the public sees', 'Site', 10, '2026-12-03T00:00:00Z', NULL);

-- roles
INSERT INTO roles (id, key, name, description, is_system, created_at) VALUES
  (1, 'admin', 'Administrator', 'Everything: announcements, audit log, exports, roles, impersonation, Drive links.', 1, '2026-12-03T00:00:00Z'),
  (2, 'registration_chair', 'Registration Chair', 'Rosters, schools, payments, check-in.', 1, '2026-12-03T00:00:00Z'),
  (3, 'academics_chair', 'Academics Chair', 'Tests and activity registration, contests, grading, Certamen.', 1, '2026-12-03T00:00:00Z'),
  (4, 'awards_chair', 'Awards Chair', 'Score entry, test printing, tabulation.', 1, '2026-12-03T00:00:00Z'),
  (5, 'sponsor', 'Sponsor', 'Manages one chapter''s roster, packet, and invoice.', 1, '2026-12-03T00:00:00Z'),
  (6, 'delegate', 'Delegate', 'Completes their own activity sheet.', 1, '2026-12-03T00:00:00Z'),
  (7, 'chapter_leader', 'Chapter Leader', 'A delegate a sponsor has promoted to manage chapter team entries.', 1, '2026-12-03T00:00:00Z'),
  (8, 'contest_judge', 'Contest Judge', 'Scores pre-convention contest entries. Sees the entries, never the names or chapters behind them.', 1, '2026-12-03T00:00:00Z'),
  (9, 'activities_chair', 'Activities Chair', 'Runs the at-convention photo contest and the activities potluck: the categories, the activities, every photo, and who is helping.', 1, '2026-12-03T00:00:00Z'),
  (10, 'athletics_director', 'Athletics Director', 'Runs Olympika: its events, every sign-up, the heats and brackets, and when each is played.', 1, '2026-12-03T00:00:00Z'),
  (11, 'logistics_chair', 'Logistics Chair', 'Keeps the master convention schedule: what happens, where, and when.', 1, '2026-12-03T00:00:00Z');

-- catalog_categories
INSERT INTO catalog_categories (id, key, name, description, applies_to, min_selections, max_selections, enforcement, sort_order, active) VALUES
  (1, 'academic_testing', 'Academic Testing', 'Choose between one and three tests. Which tests you may take depends on your Latin level.', 'delegate', 1, 3, 'block', 10, 1),
  (2, 'creative_arts', 'Academic and Creative Arts', NULL, 'delegate', NULL, NULL, 'none', 20, 1),
  (3, 'graphic_arts', 'Graphic Arts', 'Entries are brought to convention. Some categories have sub-categories.', 'delegate', NULL, NULL, 'none', 30, 1),
  (4, 'olympika', 'Olympika', 'Chess and Track are entered by individual delegates. Kickball, Fugepilam, and Ultimate Frisbee are chapter teams, entered by your sponsor or chapter leader.', 'delegate', NULL, NULL, 'none', 40, 1),
  (5, 'ludi', 'Ludi', NULL, 'delegate', NULL, NULL, 'none', 50, 1),
  (6, 'preconvention', 'Pre-Convention Contests', 'Submitted online before convention, from the Contests page.', 'delegate', NULL, NULL, 'none', 60, 0),
  (7, 'adult_roles', 'Volunteer Roles', 'Please sign up for at least two. There are no time blocks — tell us which events you are willing to run.', 'adult', 2, NULL, 'warn', 10, 1);

-- catalog_items
INSERT INTO catalog_items (id, category_id, name, description, eligible_latin_levels, item_code, registration_scope, max_sub_selections, min_latin_knowledge, sort_order, active) VALUES
  (1, 1, 'Elementary Greek', NULL, NULL, NULL, 'individual', NULL, NULL, 5, 1),
  (2, 1, 'Classical Art', NULL, NULL, NULL, 'individual', NULL, NULL, 10, 1),
  (3, 1, 'Daily Life', NULL, NULL, NULL, 'individual', NULL, NULL, 20, 1),
  (4, 1, 'Derivatives', NULL, NULL, NULL, 'individual', NULL, NULL, 30, 1),
  (5, 1, 'Geography', NULL, NULL, NULL, 'individual', NULL, NULL, 40, 1),
  (6, 1, 'Grammar 1', NULL, 'MS-1,MS-2,HS-1', NULL, 'individual', NULL, NULL, 50, 1),
  (7, 1, 'Grammar 2', NULL, 'MS-3,HS-2', NULL, 'individual', NULL, NULL, 60, 1),
  (8, 1, 'Grammar 3', NULL, 'HS-3,HS-Adv', NULL, 'individual', NULL, NULL, 70, 1),
  (9, 1, 'History', NULL, NULL, NULL, 'individual', NULL, NULL, 80, 1),
  (10, 1, 'Mottos/Quotes/Abbreviations', NULL, NULL, NULL, 'individual', NULL, NULL, 90, 1),
  (11, 1, 'Mythology', NULL, NULL, NULL, 'individual', NULL, NULL, 100, 1),
  (12, 1, 'Pentathlon', NULL, NULL, NULL, 'individual', NULL, NULL, 110, 1),
  (13, 1, 'Reading Comprehension 1', NULL, 'MS-1,MS-2,HS-1', NULL, 'individual', NULL, NULL, 120, 1),
  (14, 1, 'Reading Comprehension 2', NULL, 'MS-3,HS-2', NULL, 'individual', NULL, NULL, 130, 1),
  (15, 1, 'Reading Comprehension 3', NULL, 'HS-3,HS-Adv', NULL, 'individual', NULL, NULL, 140, 1),
  (16, 1, 'Vocabulary', NULL, NULL, NULL, 'individual', NULL, NULL, 150, 1),
  (17, 2, 'Costume', NULL, NULL, NULL, 'individual', NULL, NULL, 10, 1),
  (18, 2, 'Dramatic Interpretation', NULL, NULL, NULL, 'individual', NULL, NULL, 20, 1),
  (19, 2, 'English Oratory', NULL, NULL, NULL, 'individual', NULL, NULL, 30, 1),
  (20, 2, 'Essay', NULL, NULL, NULL, 'individual', NULL, NULL, 40, 1),
  (21, 2, 'Latin Oratory', NULL, NULL, NULL, 'individual', NULL, NULL, 50, 1),
  (22, 2, 'Sight Latin Reading', NULL, NULL, NULL, 'individual', NULL, NULL, 60, 1),
  (23, 3, 'Cartoons', NULL, NULL, NULL, 'individual', NULL, NULL, 10, 1),
  (24, 3, 'Charts/Maps', NULL, NULL, NULL, 'individual', NULL, NULL, 20, 1),
  (25, 3, 'Drawing/Painting', NULL, NULL, NULL, 'individual', 8, NULL, 30, 1),
  (26, 3, 'Greeting Cards', NULL, NULL, NULL, 'individual', NULL, NULL, 40, 1),
  (27, 3, 'Illustrated Quotes', NULL, NULL, NULL, 'individual', NULL, NULL, 50, 1),
  (28, 3, 'Impromptu Art', NULL, NULL, NULL, 'individual', NULL, NULL, 60, 1),
  (29, 3, 'Jewelry', NULL, NULL, NULL, 'individual', NULL, NULL, 70, 1),
  (30, 3, 'Models (Large & Small)', NULL, NULL, NULL, 'individual', NULL, NULL, 80, 1),
  (31, 3, 'Mosaics', NULL, NULL, NULL, 'individual', NULL, NULL, 90, 1),
  (32, 3, 'Photography (Computer Enhanced)', NULL, NULL, NULL, 'individual', NULL, NULL, 100, 1),
  (33, 3, 'Photography (Traditional)', NULL, NULL, NULL, 'individual', NULL, NULL, 110, 1),
  (34, 3, 'Pottery/Sculpture', NULL, NULL, NULL, 'individual', NULL, NULL, 120, 1),
  (35, 3, 'Textile Arts', NULL, NULL, NULL, 'individual', NULL, NULL, 130, 1),
  (36, 4, 'Chess', NULL, NULL, NULL, 'individual', NULL, NULL, 10, 1),
  (37, 4, 'Track', NULL, NULL, NULL, 'individual', NULL, NULL, 20, 1),
  (38, 4, 'Fugepilam (Dodgeball)', NULL, NULL, NULL, 'chapter', NULL, NULL, 30, 1),
  (39, 4, 'Kickball', NULL, NULL, NULL, 'chapter', NULL, NULL, 40, 1),
  (40, 4, 'Ultimate Frisbee', NULL, NULL, NULL, 'chapter', NULL, NULL, 50, 1),
  (41, 5, 'Edible Mosaics', NULL, NULL, NULL, 'individual', NULL, NULL, 10, 1),
  (42, 5, 'Open Certamen', NULL, NULL, NULL, 'individual', NULL, NULL, 20, 1),
  (43, 5, 'Pandora''s Breakout Box', NULL, NULL, NULL, 'individual', NULL, NULL, 30, 1),
  (44, 5, 'Percy Jackson Kahoot', NULL, NULL, NULL, 'individual', NULL, NULL, 40, 1),
  (45, 5, 'Project Runway', NULL, NULL, NULL, 'individual', NULL, NULL, 50, 1),
  (46, 5, 'Roman Rap Battle', NULL, NULL, NULL, 'individual', NULL, NULL, 60, 1),
  (47, 5, 'Roman Speed Dating', NULL, NULL, NULL, 'individual', NULL, NULL, 70, 1),
  (48, 5, 'Scavenger Hunt (Goose Chase)', NULL, NULL, NULL, 'individual', NULL, NULL, 80, 1),
  (49, 5, 'Spelling Bee', NULL, NULL, NULL, 'individual', NULL, NULL, 90, 1),
  (50, 5, 'STEM Challenge', NULL, NULL, NULL, 'individual', NULL, NULL, 100, 1),
  (51, 5, 'That''s Entertainment', NULL, NULL, NULL, 'individual', 2, NULL, 110, 1),
  (52, 6, 'Modern Myth', NULL, NULL, NULL, 'individual', NULL, NULL, 10, 1),
  (53, 6, 'Original Poetry', NULL, NULL, NULL, 'individual', NULL, NULL, 20, 1),
  (54, 6, 'Original Slogan (English)', NULL, NULL, NULL, 'individual', NULL, NULL, 30, 1),
  (55, 6, 'Original Slogan (Latin)', NULL, NULL, NULL, 'individual', NULL, NULL, 40, 1),
  (56, 7, 'Wherever needed!', NULL, NULL, NULL, 'individual', NULL, NULL, 10, 1),
  (57, 7, 'Certamen Reader', NULL, NULL, NULL, 'individual', NULL, 'advanced', 20, 1),
  (58, 7, 'Certamen Scorer/Timer', NULL, NULL, NULL, 'individual', NULL, NULL, 30, 1),
  (59, 7, 'Graphic Arts Judge', NULL, NULL, NULL, 'individual', NULL, NULL, 40, 1),
  (60, 7, 'Olympika Volunteer', NULL, NULL, NULL, 'individual', NULL, NULL, 50, 1),
  (61, 7, 'Ludi Volunteer', NULL, NULL, NULL, 'individual', NULL, NULL, 60, 1),
  (62, 7, 'Latin Oratory Judge', NULL, NULL, NULL, 'individual', NULL, 'advanced', 70, 1),
  (63, 7, 'Sight Latin Reading Judge', NULL, NULL, NULL, 'individual', NULL, 'advanced', 80, 1),
  (64, 7, 'Essay Reading Judge', NULL, NULL, NULL, 'individual', NULL, NULL, 90, 1),
  (65, 7, 'Costume Judge', NULL, NULL, NULL, 'individual', NULL, NULL, 100, 1),
  (66, 7, 'English Oratory Judge', NULL, NULL, NULL, 'individual', NULL, NULL, 110, 1),
  (67, 7, 'Dramatic Interpretation Judge', NULL, NULL, NULL, 'individual', NULL, 'advanced', 120, 1),
  (68, 6, 'Digital Art/Poster', NULL, NULL, NULL, 'individual', NULL, NULL, 5, 1),
  (69, 6, 'Publicity', NULL, NULL, NULL, 'individual', NULL, NULL, 50, 1);

-- catalog_item_options
INSERT INTO catalog_item_options (id, item_id, name, sort_order, active) VALUES
  (1, 25, 'Acrylic or Oil', 10, 1),
  (2, 25, 'Black Pencil', 20, 1),
  (3, 25, 'Chalk or Pastel', 30, 1),
  (4, 25, 'Charcoal', 40, 1),
  (5, 25, 'Colored Pencil', 50, 1),
  (6, 25, 'Ink (colored or black, including block printing)', 60, 1),
  (7, 25, 'Watercolor (including water markers done with a brush)', 70, 1),
  (8, 25, 'Mixed Media (any combination of the other seven)', 80, 1),
  (9, 30, 'Large', 10, 1),
  (10, 30, 'Small', 20, 1),
  (11, 37, '100m', 10, 1),
  (12, 37, '200m', 20, 1),
  (13, 37, '400m', 30, 1),
  (14, 51, 'Auditioning', 10, 1),
  (15, 51, 'Watching', 20, 1);

-- documents
INSERT INTO documents (id, key, title, body_md, updated_at, updated_by) VALUES
  (1, 'packet_instructions', 'How to finish your registration', 'Your login token is printed above. Scan the square code with your phone camera, or type the token into **state.uhsjcl.org**.

**Keep this sheet.** Anyone holding it can sign in as you. If you lose it, ask your sponsor for a new login token — the old one stops working immediately.

Once you are signed in, complete your Student Activity Sheet. It asks for your grade, your Latin level, your meal preference, and the events you would like to enter. None of your event choices are binding; they let the Academics, Activities, and Athletics chairs plan.

Two forms are **not** online and must be signed on paper by you and a parent or guardian: the **CAJCL Waiver** and the **Medical Form**. Your sponsor needs both.

If you have no access to a phone or computer at all, your sponsor can print a paper copy of this form and type your answers in for you. Please avoid this if you can: it is slow, and mistakes are harder to catch.', '2026-12-03T00:00:00Z', NULL),
  (2, 'packet_cover', 'Sponsor packet cover', 'This packet contains one sheet per attendee. Each sheet carries that person''s login token, so hand each sheet only to the person named on it.

To finish your chapter''s registration:

1. Collect each student''s signed waiver and medical form, and each adult''s medical form.
2. Give each attendee their sheet once their forms are in.
3. Mark each form received in your roster on the site.
4. Mail the paper forms and your check to the address on the invoice.', '2026-12-03T00:00:00Z', NULL),
  (3, 'packet_paper_forms', 'Required paper forms', 'These two forms are **not** completed online. Print them, sign them by hand, and return them to your sponsor.

- **CAJCL Waiver** — every student. Signed by a parent or guardian.
- **Medical Form** — everyone attending: students (signed by a parent or guardian), sponsors and chaperones.

Your sponsor collects them, marks them received in the roster, and mails the paper with the chapter''s check. They are never scanned or uploaded.

Legibility and signatures are checked at Friday check-in, so write clearly and do not leave a field blank.', '2026-12-03T00:00:00Z', NULL),
  (4, 'invoice_terms', 'Invoice terms', 'Please make checks payable to **University High School JCL**. Write your chapter name on the memo line so we can match the payment to your invoice.

If your delegate or adult count changes before the deadline, the amount due changes with it — sign in to the site for the current figure rather than working from a printed copy.', '2026-12-03T00:00:00Z', NULL),
  (5, 'invoice_exempt_note', 'Invoice note for non-billed chapters', 'This chapter is not billed for the state convention, so there is nothing to pay and no check to send. Your registration is complete once your attendees have finished their forms and returned their paper waivers and medical forms.', '2026-12-03T00:00:00Z', NULL),
  (6, 'packet_instructions_adult', 'Packet instructions for adults', 'Your login token is printed above. Scan the square code with your phone camera, or type the token into **state.uhsjcl.org**.

**Keep this sheet.** Anyone holding it can sign in as you. If you lose it, ask your chapter''s sponsor for a new login token — the old one stops working immediately.

Once you are signed in, complete your **Adult Registration Form**. It asks for your contact details, your meal preference, how much Latin you know, and which jobs you are willing to help with over the weekend. Nothing there commits you to a role; it tells the chairs who they can ask.

One form is **not** online and must be signed on paper: the **Medical Form**. Sign it by hand and give it to your chapter''s sponsor.', '2026-12-03T00:00:00Z', NULL),
  (7, 'packet_instructions_sponsor', 'Packet instructions for sponsors', 'Your login token is printed above. Scan the square code with your phone camera, or type the token into **state.uhsjcl.org**. On a new browser we also email a six-digit code to your address on file.

**Keep this sheet.** Anyone holding it can sign in as you, and your account can see and change your whole chapter. If you lose it, ask a convention chair for a new login token — the old one stops working immediately.

Signing in gives you your chapter''s roster, your invoice, and your chapter''s join code. To finish your chapter''s registration:

1. Collect each student''s signed waiver and medical form.
2. Only then give that student the join sheet (or their own sheet), and approve them on your roster once they have joined.
3. Complete your own **Adult Registration Form**, the same as any other adult.
4. Tick off each paper form in your roster as it arrives.
5. Mail the paper forms and your chapter''s check to the address on the invoice.

The **Medical Form** applies to you as well as to your chaperones.', '2026-12-03T00:00:00Z', NULL),
  (8, 'welcome_body', 'Welcome page body', 'The California Junior Classical League gathers each spring for two days of Certamen, competition, and ceremony. The 72nd State Convention will be held at University High School in Irvine.

Registration runs through your chapter''s sponsor. If you are a delegate, your sponsor will give you your chapter''s join code once your signed waiver and medical form are turned in.', '2026-12-03T00:00:00Z', NULL),
  (9, 'activity_sheet_intro', 'Activity sheet introduction', 'Choose the events you would like to enter. **None of these choices are binding** — they exist so the Academics, Activities, and Athletics chairs know how many students to prepare materials for. You can change your answers until the deadline.', '2026-12-03T00:00:00Z', NULL),
  (10, 'adult_sheet_intro', 'Adult sheet introduction', 'Tell us which events you are willing to help run. There are no time blocks to choose — chairs build the schedule around who is available, and the notes field below is where to explain anything they should know.', '2026-12-03T00:00:00Z', NULL),
  (11, 'join_instructions', 'How to join your chapter', '1. Go to **state.uhsjcl.org** and choose **Join your chapter**, or scan the square code.

2. Type the **join code** above and choose student or adult. Students give their name, grade and Latin level; chaperones and SCL members give their name.

3. The site shows you your **login token** once. Write it down or take a screenshot: it is the only way back in, and your sponsor can issue a new one if you lose it.

4. Finish your Student Activity Sheet (adults: the Adult Registration Form). You do not have to wait for your sponsor to approve you; until they do, your registration is marked **preliminary** and does not count toward your chapter''s total.', '2026-12-03T00:00:00Z', NULL),
  (12, 'sponsor_welcome_email', '{chapter}: your login token for the CAJCL State Convention', '{greeting} {sponsor_names},

{chapter} is now set up on the CAJCL State Convention website, {site}.

{tokens}

To sign in, go to {site}, choose Sign in, and type your login token. We then email a six-digit code to the address above, from state@uhsjcl.org. Please add state@uhsjcl.org to your contacts (or ask your school to allow it) so the code is not filtered out. If it never arrives, you can change the address the first time you sign in.

Your chapter''s join code is {join_code}, and the join sheet is attached. Give it to a student only after their signed waiver and medical form are turned in. Chaperones and SCL members use the same code.

Registration and payment are due {payment_deadline}. The Convention Book has the full process.

If anything here is wrong, reply to this email.

{chair_name}
Registration Chairs, CAJCL State Convention', '2026-12-03T00:00:00Z', NULL),
  (13, 'payment_received_email', '{chapter}: your payment has arrived', '{greeting} {sponsor_names},

We received {chapter}''s payment of {amount} on {received_on}. Your balance is now {balance}.

You can see the invoice at any time on {site}.

{chair_name}
Registration Chairs, CAJCL State Convention', '2026-12-03T00:00:00Z', NULL),
  (14, 'landing_coming_soon', '72nd CAJCL State Convention', 'University High School, Irvine · March 12–13, 2027

*aequam mementō rēbus in arduīs servāre mentem*

Registration on this website opens in December. Sponsors can start now: begin Convention registration on the CAJCL database, and a Registration Chair will email your login token.

[Convention Book](https://docs.google.com/document/d/1q5xBGyAozf3JtL6N8blXZFfsGHOnn_J1VQzP8TvCXeY/edit?usp=sharing) [CAJCL database](https://n442.fmphost.com/fmi/webd#) [White Book](https://www.cajcl.org/uploads/1/0/2/9/102953942/white_book_2026_updated.pdf)', '2026-12-03T00:00:00Z', NULL),
  (15, 'landing_next_year', 'Grātiās vōbīs agimus', 'The 72nd CAJCL State Convention was held at University High School, Irvine, on March 12–13, 2027. Thank you to every delegate, sponsor and chaperone who came.

See you next year.

[cajcl.org](https://www.cajcl.org)', '2026-12-03T00:00:00Z', NULL);

-- contests
INSERT INTO contests (item_id, key, entry_kind, entered_by, divisions, accepted_types, needs_title, min_words, max_words, words_penalty, max_chars, needs_translation, must_attend, facets, rules_md, sort_order, places) VALUES
  (52, 'modern_myth', 'file', 'delegate', 'level_grade', 'pdf,docx,txt', 1, 500, 1200, 3, NULL, 0, 1, NULL, 'Enter **one** modern myth, in prose or poetry, written since the last state convention. Divisions: middle school, high school grades 9–10, and grades 11–12.

**Length: 500 to 1,200 words**, counting articles and prepositions. A myth outside that range loses 3 points for every 100 words it is over or under.

Choose one topic:

- An original myth explaining something in nature or modern culture. Use Greek **or** Roman mythological characters, not both; new characters with classical names are allowed.
- A classical myth in a modern setting, recognizable from its plot rather than its character names. Name the original myth in a postscript.
- A new myth using classical figures, with minor new characters — a new Hercules story, for example.

Do not contradict existing myths. New characters and adventures are fine; changing basic, traditional mythology is not.

Do not put your name or your chapter in the file. Judges read entries without knowing whose they are.', 20, 3),
  (53, 'poetry', 'file', 'delegate', 'level_grade', 'pdf,docx,txt', 1, NULL, NULL, 0, NULL, 0, 1, NULL, 'Enter **one** original poem in English, in any meter or verse, on the convention theme. Divisions: middle school, high school grades 9–10, and grades 11–12.

Do not put your name or your chapter in the file. Judges read entries without knowing whose they are.', 30, 3),
  (54, 'slogan_english', 'text', 'delegate', 'level_grade', NULL, 0, NULL, NULL, 0, 100, 0, 1, NULL, 'A slogan that publicizes Latin or JCL, short enough for a bumper sticker or a button. Divisions: middle school, high school grades 9–10, and grades 11–12.

You may enter two slogans in all: one in English and one in Latin. Once submitted, a slogan becomes the property of CAJCL and may be used for publicity.', 40, 3),
  (55, 'slogan_latin', 'text', 'delegate', 'level_grade', NULL, 0, NULL, NULL, 0, 100, 1, 1, NULL, 'A Latin slogan that publicizes Latin or JCL, short enough for a bumper sticker or a button. **Include an English translation.** Divisions: middle school, high school grades 9–10, and grades 11–12.

You may enter two slogans in all: one in English and one in Latin. Once submitted, a slogan becomes the property of CAJCL and may be used for publicity.', 50, 3),
  (68, 'digital_art', 'file', 'delegate', 'latin_level', 'jpg,jpeg,tif,tiff,pdf,gif,png', 1, NULL, NULL, 0, NULL, 0, 1, NULL, 'Create an entirely digital piece of art on a classical theme, **or** design a digital poster to promote JCL and the Classics.

Judged by Latin level, in seven divisions: MS-I, MS-II, MS-III, HS-I, HS-II, HS-III and HS-Advanced.

- The concept and the execution must be your own. This is **not** a graphic design contest: work assembled in Canva is likely to be disqualified for using material that is not your creation.
- Any size and any medium, but submit it as a single JPG, TIFF, PDF, GIF or PNG file. Horizontal or vertical is fine.
- Use the highest resolution you can: at least 300 dpi, and 600 dpi or more is better.
- By entering you confirm that the work is entirely your own and infringes nobody''s rights. CAJCL may contact you about using a promotional poster in the future.
- You must attend convention to win.', 10, 3),
  (69, 'publicity', 'link', 'chapter', 'level', NULL, 0, NULL, NULL, 0, NULL, 0, 0, 'Media
School-Affiliated Media
School-Affiliated Posters/Displays outside of school
Posters/Displays at school
Miscellaneous
Best Club Swag
Best Recruitment Presentation
Best Overall Portfolio', 'Every chapter in good standing may enter, in a middle school or high school division. **Nobody needs to attend convention to win.**

Everything must be essentially about the JCL, Latin, Greek or classical studies, written or started by your club, and published or available to the public between the close of the last convention and the deadline.

Submit **one portfolio**: a shared Google document holding your best entry for each category, in the order listed, each clearly labelled. Every item needs a picture or a working link and up to 150 words saying why it was the best in the state — how many people saw it, how many were made, how it was received.

- **Media** — newspapers, radio, TV, websites, podcasts, and outside social media accounts sharing your posts. Not school media.
- **School-Affiliated Media** — school or district media, but not your chapter''s own accounts.
- **School-Affiliated Posters/Displays outside of school**
- **Posters/Displays at school**
- **Miscellaneous** — parade floats, answering-machine messages, flyers, decorated pumpkins, bookmarks.
- **Best Club Swag** — clothing, key chains, bumper stickers, made or ordered by your club. Nothing bought from others at State or Nationals.
- **Best Recruitment Presentation** — on or off campus, recruiting students or promoting Latin, Greek or JCL.
- **Best Overall Portfolio** — three places.

Portfolios submitted after the deadline are not judged. Falsifying an entry makes the school ineligible for the whole contest that year.', 60, 3);

-- photo_categories
INSERT INTO photo_categories (id, name, description, accepting, sort_order, drive_folder_id, drive_thumbs_id, created_at, updated_at) VALUES
  (1, 'Best flower photo', 'A flower you found at convention. Taken by you, during convention.', 0, 10, NULL, NULL, '2026-12-03T00:00:00Z', '2026-12-03T00:00:00Z');

-- role_scopes
INSERT INTO role_scopes (role_id, scope) VALUES
  (1, '*'),
  (2, 'registration'),
  (3, 'academics'),
  (4, 'awards'),
  (5, 'sponsor'),
  (6, 'delegate'),
  (7, 'chapter'),
  (5, 'chapter'),
  (8, 'judge'),
  (9, 'activities'),
  (10, 'athletics'),
  (11, 'logistics');

-- olympika_events
INSERT INTO olympika_events (id, name, description, kind, location, signup_open, max_per_school, sort_order, created_at, updated_at) VALUES
  (1, 'Ultimate Frisbee', 'Teams of any size from one chapter. One delegate signs up for the team and is its captain.', 'team', NULL, 0, NULL, 50, '2026-12-03T00:00:00Z', '2026-12-03T00:00:00Z');
