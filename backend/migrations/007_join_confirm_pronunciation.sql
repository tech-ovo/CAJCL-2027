-- 007: the join page's pronunciation guide, and the welcome text.
--
-- 1. people.pronunciation: optional, typed by the person when they join
--    ("ZAY-vee-er"), so whoever reads names aloud at awards gets them right.
--    Blanked by redaction and by the April 12 deletion like the name itself.
-- 2. The welcome page's first sentence, without the repetition.

ALTER TABLE people ADD COLUMN pronunciation TEXT;

UPDATE documents SET updated_at = '2026-12-09T00:00:00Z', body_md =
'The California Junior Classical League gathers to celebrate the Classics over two days. The 72nd State Convention will be held at University High School in Irvine.'
WHERE key = 'welcome_body'
  AND body_md LIKE 'The California Junior Classical League gathers each spring for two days of Certamen, competition, and ceremony.%';
