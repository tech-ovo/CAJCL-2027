-- 003_payee_and_catalog.sql — answers from the Registration Chairs and the
-- 2027 Convention Book, 3 December 2026.
--
-- 1. Checks are payable to "University High School" (not "... JCL").
-- 2. The activity-sheet catalog follows the Convention Book (pages 6-7).
--    Chairs will keep editing it on Settings -> Catalog; this is the start.
--    Items are switched off (active = 0), never deleted.

UPDATE settings
SET value = 'University High School c/o Mark Michalak', updated_at = '2026-12-03T12:00:00Z'
WHERE key = 'invoice.remit_to';

UPDATE documents
SET body_md = REPLACE(body_md, '**University High School JCL**', '**University High School**'),
    updated_at = '2026-12-03T12:00:00Z'
WHERE key = 'invoice_terms';

-- Olympika: the Book's chapter events are Basketball, Volleyball, Dodgeball
-- and Ultimate Frisbee. Kickball is not among them.
UPDATE catalog_items SET active = 0 WHERE category_id = 4 AND name = 'Kickball';
UPDATE catalog_items SET name = 'Track and Field' WHERE category_id = 4 AND name = 'Track';

INSERT INTO catalog_items (category_id, name, description, eligible_latin_levels, item_code,
                           registration_scope, max_sub_selections, min_latin_knowledge,
                           sort_order, active) VALUES
  (4, 'Basketball', NULL, NULL, NULL, 'chapter', NULL, NULL, 42, 1),
  (4, 'Volleyball', NULL, NULL, NULL, 'chapter', NULL, NULL, 44, 1);

-- Ludi: the Book's new and returning lists. No Spelling Bee this year.
UPDATE catalog_items SET active = 0 WHERE category_id = 5 AND name = 'Spelling Bee';
UPDATE catalog_items SET name = 'Percy Jackson Blooket'
WHERE category_id = 5 AND name = 'Percy Jackson Kahoot';
UPDATE catalog_items SET name = 'Ōvō Vēnātiō (Scavenger Hunt)'
WHERE category_id = 5 AND name = 'Scavenger Hunt (Goose Chase)';

INSERT INTO catalog_items (category_id, name, description, eligible_latin_levels, item_code,
                           registration_scope, max_sub_selections, min_latin_knowledge,
                           sort_order, active) VALUES
  (5, 'Cooking Class', NULL, NULL, NULL, 'individual', NULL, NULL, 12, 1),
  (5, 'garum Games', NULL, NULL, NULL, 'individual', NULL, NULL, 14, 1),
  (5, 'Karaoke', NULL, NULL, NULL, 'individual', NULL, NULL, 16, 1),
  (5, 'Latin Word Games', NULL, NULL, NULL, 'individual', NULL, NULL, 18, 1),
  (5, 'Midway Games', NULL, NULL, NULL, 'individual', NULL, NULL, 22, 1),
  (5, 'Star Gazing', NULL, NULL, NULL, 'individual', NULL, NULL, 85, 1),
  (5, 'Streetamen', NULL, NULL, NULL, 'individual', NULL, NULL, 88, 1);
