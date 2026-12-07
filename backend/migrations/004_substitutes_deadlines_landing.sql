-- 004_substitutes_deadlines_landing.sql — 6 December 2026.
--
-- 1. SUBSTITUTES. After activity sheets are due (February 13), a sponsor may
--    remove people; each removal opens one place, of the same kind (student or
--    adult), for a substitute. Substitutes are marked. No "swap" action.
--    A substitute filling a place that was already paid for is not charged
--    again (backend/lib/stats.py). The Convention Book's last day for
--    substitutions is February 26.
-- 2. TWO DATES FOR ACTIVITY SHEETS. Everybody is told February 13
--    (`deadline.forms_due`); the sheets actually stay open until March 6
--    (`deadline.forms_lock`), unadvertised.
-- 3. The Drive folder for contest entries and site pages.
-- 4. The Coming soon page's text.

ALTER TABLE people ADD COLUMN is_substitute INTEGER NOT NULL DEFAULT 0
  CHECK (is_substitute IN (0, 1));

-- Substitutes in the chapter right now, for the roster and the chairs; and how
-- many of them fill an already-paid place (so are not billed), per kind.
ALTER TABLE school_stats ADD COLUMN substitutes INTEGER NOT NULL DEFAULT 0;
ALTER TABLE school_stats ADD COLUMN delegates_sub_free INTEGER NOT NULL DEFAULT 0;
ALTER TABLE school_stats ADD COLUMN adults_sub_free INTEGER NOT NULL DEFAULT 0;

INSERT INTO settings (key, value, value_type, label, group_name, sort_order, updated_at, updated_by) VALUES
  ('deadline.forms_due', '2027-02-14T07:59:59Z', 'datetime', 'Activity sheets due (the date everyone is told)', 'Deadlines', 5, '2026-12-06T00:00:00Z', NULL),
  ('deadline.substitutions', '2027-02-27T07:59:59Z', 'datetime', 'Last day for substitutions', 'Deadlines', 15, '2026-12-06T00:00:00Z', NULL);

UPDATE settings
SET value = '2027-03-07T07:59:59Z',
    label = 'Activity sheets actually close (not advertised)',
    updated_at = '2026-12-06T00:00:00Z'
WHERE key = 'deadline.forms_lock';

UPDATE settings
SET value = '1jOJ5Reu2epkRI338-VrDGtRhmaPXlbxk', updated_at = '2026-12-06T00:00:00Z'
WHERE key = 'drive.contests_root';

UPDATE documents
SET body_md = '[University High School, Irvine](https://maps.app.goo.gl/emG9g29X7rrybZdR8) · March 12–13, 2027

Registration for convention will open in mid-December. Before then, sponsors should complete CAJCL registration on the CAJCL Database. Chapters in good standing will receive an email with instructions on accessing this new website.

[Convention Book](https://docs.google.com/document/d/1q5xBGyAozf3JtL6N8blXZFfsGHOnn_J1VQzP8TvCXeY/edit?usp=sharing) [CAJCL Database](https://n442.fmphost.com/fmi/webd#) [White Book](https://www.cajcl.org/uploads/1/0/2/9/102953942/white_book_2026_updated.pdf)',
    updated_at = '2026-12-06T00:00:00Z'
WHERE key = 'landing_coming_soon';
