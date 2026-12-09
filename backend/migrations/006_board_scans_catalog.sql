-- 006_board_scans_catalog.sql — 8 December 2026.
--
-- 1. Board role (scope `board`): every board member holds it on top of their
--    own job. It opens the Signups page (how many chose each activity, no
--    names) and lets them post announcements.
-- 2. "Not attending" (people.attending = 0): a board member who keeps their
--    sign-in and their powers but is not coming. They leave every count,
--    meal, invoice and name tag, and have no Registration tab.
-- 3. Scanned forms. Sponsors upload scans of the waiver and medical forms to
--    their chapter's own Drive folder (made and shared by the site, under
--    `drive.forms_root`). A Registration Chair ticks "scan received", which is
--    what counts for completion (paper_forms.received), and separately "paper
--    received" when the originals arrive in the mail (paper_received).
--    schools.forms_folder_id is the chapter's folder; forms_folder_shares is
--    who it is shared with, and why a share failed.
-- 4. The Activity Sheet catalog, per the chairs (Ludi, Olympika, Academics),
--    and the Olympika events the Athletics Director will open (all closed).
-- 5. The deletion reminder is one email, the week before (not daily).

ALTER TABLE people ADD COLUMN attending INTEGER NOT NULL DEFAULT 1
  CHECK (attending IN (0, 1));

ALTER TABLE paper_forms ADD COLUMN paper_received INTEGER NOT NULL DEFAULT 0;
ALTER TABLE paper_forms ADD COLUMN paper_marked_by_person_id INTEGER REFERENCES people(id);
ALTER TABLE paper_forms ADD COLUMN paper_marked_at TEXT;

ALTER TABLE schools ADD COLUMN forms_folder_id TEXT;

CREATE TABLE forms_folder_shares (
  school_id   INTEGER NOT NULL REFERENCES schools(id) ON DELETE CASCADE,
  email       TEXT NOT NULL COLLATE NOCASE,
  -- 'shared' (Drive accepted it) or 'failed' (error says why). A row is
  -- deleted when the address stops being anyone's at that chapter and the
  -- share has been removed.
  state       TEXT NOT NULL CHECK (state IN ('shared', 'failed')),
  error       TEXT,
  updated_at  TEXT NOT NULL,
  PRIMARY KEY (school_id, email)
);

-- role_scopes lists its scopes in a CHECK; SQLite changes a CHECK only by
-- rebuilding the table (a few dozen rows; nothing references it).
CREATE TABLE role_scopes_006 (
  role_id INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
  scope   TEXT NOT NULL CHECK (scope IN ('*','registration','academics','awards',
                                         'sponsor','delegate','chapter','judge',
                                         'activities','athletics','logistics',
                                         'board')),
  PRIMARY KEY (role_id, scope)
);
INSERT INTO role_scopes_006 (role_id, scope) SELECT role_id, scope FROM role_scopes;
DROP TABLE role_scopes;
ALTER TABLE role_scopes_006 RENAME TO role_scopes;

INSERT INTO roles (key, name, description, is_system, created_at) VALUES
  ('board', 'Board', 'Every member of the State Board: the Signups page (how many chose each activity, no names) and announcements.', 1, '2026-12-08T00:00:00Z');
INSERT INTO role_scopes (role_id, scope)
SELECT id, 'board' FROM roles WHERE key = 'board';

INSERT INTO settings (key, value, value_type, label, group_name, sort_order, updated_at, updated_by) VALUES
  ('drive.forms_root', '1Z7gcVhTLWeagDSXREWDpS71_569Eukzi', 'string', 'Drive folder for chapters'' scanned forms', 'Operations', 90, '2026-12-08T00:00:00Z', NULL),
  ('retention.reminder_sent_at', '', 'string', 'Deletion reminder sent (set by the reminder)', 'Retention', 30, '2026-12-08T00:00:00Z', NULL);

-- Still the demonstration phase: the reset stays available.
UPDATE settings SET value = '1' WHERE key = 'ops.demo_mode';

-- Ludi
UPDATE catalog_items SET name = 'Stargazing' WHERE category_id = 5 AND name = 'Star Gazing';
UPDATE catalog_items SET name = '*garum* Games' WHERE category_id = 5 AND name = 'garum Games';
-- No sign-up needed for these two: anyone may join in.
UPDATE catalog_items SET active = 0 WHERE category_id = 5
  AND name IN ('Latin Word Games', 'Ōvō Vēnātiō (Scavenger Hunt)');
INSERT INTO catalog_items (category_id, name, description, eligible_latin_levels, item_code,
                           registration_scope, max_sub_selections, min_latin_knowledge,
                           sort_order, active) VALUES
  (5, 'Game Show', NULL, NULL, NULL, 'individual', NULL, NULL, 24, 1),
  (5, 'Matcha Stand', NULL, NULL, NULL, 'individual', NULL, NULL, 26, 1),
  (5, 'World Series of Certamen', NULL, NULL, NULL, 'individual', NULL, NULL, 115, 1),
  (2, 'Latin Composition Contest', NULL, NULL, NULL, 'individual', NULL, NULL, 35, 1);

-- Olympika
UPDATE catalog_items SET name = 'Track' WHERE category_id = 4 AND name = 'Track and Field';
UPDATE catalog_categories SET description =
  'Chess and Track are entered by individual delegates. Basketball, Volleyball, Fugepilam, and Ultimate Frisbee are chapter teams. This tells the Athletics Director what you are interested in; you sign up for the events themselves on the Olympika page once they open.'
WHERE key = 'olympika';

-- Academics
UPDATE catalog_categories SET description =
  'N.B. Competitive Certamen Semifinals is Fri. 8:15–9 PM and Finals is Sat. 10:30–11:15 AM.'
WHERE key = 'creative_arts';

INSERT INTO olympika_events (name, description, kind, location, signup_open, max_per_school,
                             sort_order, created_at, updated_at)
SELECT v.name, v.description, v.kind, NULL, 0, NULL, v.sort_order,
       '2026-12-08T00:00:00Z', '2026-12-08T00:00:00Z'
FROM (SELECT 'Basketball' AS name, 'Teams from one chapter. One delegate signs up for the team and is its captain.' AS description, 'team' AS kind, 20 AS sort_order
      UNION ALL SELECT 'Volleyball', 'Teams from one chapter. One delegate signs up for the team and is its captain.', 'team', 30
      UNION ALL SELECT 'Fugepilam (Dodgeball)', 'Teams from one chapter. One delegate signs up for the team and is its captain.', 'team', 40
      UNION ALL SELECT 'Chess', NULL, 'individual', 60
      UNION ALL SELECT 'Track', NULL, 'individual', 70) AS v
WHERE NOT EXISTS (SELECT 1 FROM olympika_events e WHERE e.name = v.name COLLATE NOCASE);

-- Emails: signed by every Registration Chair, and the scanned-forms folder.
UPDATE documents SET updated_at = '2026-12-08T00:00:00Z', body_md =
'{greeting} {sponsor_names},

{chapter} is now set up on the CAJCL State Convention website, {site}.

{tokens}

To sign in, go to {site}, choose Sign in, and type your login token. We then email a six-digit code to the address above, from state@uhsjcl.org. Please add state@uhsjcl.org to your contacts (or ask your school to allow it) so the code is not filtered out. If it never arrives, you can change the address the first time you sign in.

Scan each signed waiver and medical form into your chapter''s folder: {forms_folder}{forms_folder_note}. Mail the signed originals with your check.

Your chapter''s join code is {join_code}, and the join sheet is attached. Give it to a student only after their signed waiver and medical form are turned in. Chaperones and SCL members use the same code.

Registration and payment are due {payment_deadline}. The Convention Book has the full process.

If anything here is wrong, reply to this email.

{registration_chairs}, Registration Chairs
CAJCL State Convention'
WHERE key = 'sponsor_welcome_email';

UPDATE documents SET updated_at = '2026-12-08T00:00:00Z', body_md =
'{greeting} {sponsor_names},

We received {chapter}''s payment of {amount} on {received_on}. Your balance is now {balance}.

You can see the invoice at any time on {site}.

{registration_chairs}, Registration Chairs
CAJCL State Convention'
WHERE key = 'payment_received_email';

-- Printed sheets: sponsors scan the forms into the chapter's folder; the
-- Registration Chairs mark them received.
UPDATE documents SET updated_at = '2026-12-08T00:00:00Z', body_md =
'These two forms are **not** completed online. Print them, sign them by hand, and return them to your sponsor.

- **CAJCL Waiver** — every student. Signed by a parent or guardian.
- **Medical Form** — everyone attending: students (signed by a parent or guardian), sponsors and chaperones.

Your sponsor scans them into your chapter''s private Google Drive folder, shared only with your sponsors and the Registration Chairs, and mails the signed paper with the chapter''s check. The scans are deleted after the convention.

Legibility and signatures are checked at Friday check-in, so write clearly and do not leave a field blank.'
WHERE key = 'packet_paper_forms';

UPDATE documents SET updated_at = '2026-12-08T00:00:00Z', body_md =
'This packet contains one sheet per attendee. Each sheet carries that person''s login token, so hand each sheet only to the person named on it.

To finish your chapter''s registration:

1. Collect each student''s signed waiver and medical form, and each adult''s medical form.
2. Give each attendee their sheet once their forms are in.
3. Scan each form into your chapter''s Google Drive folder (the link is on your roster). The Registration Chairs mark it received.
4. Mail the paper forms and your check to the address on the invoice.'
WHERE key = 'packet_cover';

UPDATE documents SET updated_at = '2026-12-08T00:00:00Z', body_md =
'Your login token is printed above. Scan the square code with your phone camera, or type the token into **state.uhsjcl.org**. On a new browser we also email a six-digit code to your address on file.

**Keep this sheet.** Anyone holding it can sign in as you, and your account can see and change your whole chapter. If you lose it, ask a convention chair for a new login token — the old one stops working immediately.

Signing in gives you your chapter''s roster, your invoice, and your chapter''s join code. To finish your chapter''s registration:

1. Collect each student''s signed waiver and medical form.
2. Only then give that student the join sheet (or their own sheet), and approve them on your roster once they have joined.
3. Complete your own **Adult Registration Form**, the same as any other adult.
4. Scan each signed form into your chapter''s Google Drive folder (the link is on your roster). The Registration Chairs mark it received.
5. Mail the paper forms and your chapter''s check to the address on the invoice.

The **Medical Form** applies to you as well as to your chaperones.'
WHERE key = 'packet_instructions_sponsor';
