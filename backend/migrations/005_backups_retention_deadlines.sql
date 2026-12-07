-- 005_backups_retention_deadlines.sql — 7 December 2026.
--
-- 1. A contest may have its own deadline (the Convention Book: the Digital
--    Scrapbook is due March 13 at 10 AM, everything else March 6). NULL means
--    the general one, `deadline.contests`.
-- 2. The two Scrapbook contests the Book lists as "on the convention website".
--    Their rules are the White Book's; the Academics/Creative Chairs should
--    check the text and file types on Contests → Rules and places.
-- 3. Settings for the nightly backup to Drive and for the post-convention
--    deletion (lib/backup.py, lib/retention.py).

ALTER TABLE contests ADD COLUMN deadline TEXT;

INSERT INTO catalog_items (category_id, name, description, eligible_latin_levels, item_code,
                           registration_scope, max_sub_selections, min_latin_knowledge,
                           sort_order, active) VALUES
  (6, 'Scrapbook (pictures)', NULL, NULL, NULL, 'individual', NULL, NULL, 60, 1),
  (6, 'Digital Scrapbook', NULL, NULL, NULL, 'individual', NULL, NULL, 70, 1);

INSERT INTO contests (item_id, key, entry_kind, entered_by, divisions, accepted_types,
                      needs_title, min_words, max_words, words_penalty, max_chars,
                      needs_translation, must_attend, facets, rules_md, sort_order,
                      places, deadline)
SELECT id, 'scrapbook', 'link', 'chapter', 'level', NULL, 0, NULL,
       NULL, 0, NULL, 0, 0, NULL,
       'A link to your scrapbook pictures (a Google Drive folder or Google Photos album), viewable by anyone with the link. The physical scrapbook is turned in at Chapter Registration at the convention. See the White Book for the rules.',
       60, 3, NULL
FROM catalog_items WHERE category_id = 6 AND name = 'Scrapbook (pictures)';

INSERT INTO contests (item_id, key, entry_kind, entered_by, divisions, accepted_types,
                      needs_title, min_words, max_words, words_penalty, max_chars,
                      needs_translation, must_attend, facets, rules_md, sort_order,
                      places, deadline)
SELECT id, 'digital_scrapbook', 'link', 'chapter', 'level', NULL, 0, NULL,
       NULL, 0, NULL, 0, 0, NULL,
       'A link to your chapter''s Digital Scrapbook, viewable by anyone with the link. Due Saturday, March 13 at 10 AM. See the White Book for the rules.',
       70, 3, '2027-03-13T18:00:00Z'
FROM catalog_items WHERE category_id = 6 AND name = 'Digital Scrapbook';

INSERT INTO settings (key, value, value_type, label, group_name, sort_order, updated_at, updated_by) VALUES
  ('retention.purge_on', '2027-04-12T07:00:00Z', 'datetime', 'Delete names and contact details on', 'Retention', 10, '2026-12-07T00:00:00Z', NULL),
  ('retention.purged_at', '', 'string', 'Deleted on (set by the deletion, never by hand)', 'Retention', 20, '2026-12-07T00:00:00Z', NULL),
  ('backup.keep_days', '10', 'int', 'Days to keep nightly backups', 'Operations', 70, '2026-12-07T00:00:00Z', NULL),
  ('backup.last_at', '', 'string', 'Last backup (set by the backup)', 'Operations', 80, '2026-12-07T00:00:00Z', NULL);
