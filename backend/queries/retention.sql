-- The post-convention deletion (backend/lib/retention.py). Run ONCE, after
-- the convention, from Settings -> Retention. Every statement here walks a
-- whole table on purpose; they are exempt from the query-plan check for that
-- reason (scripts/check_query_plans.py).
--
-- KEPT: each person's row (id = person number, chapter, grade, Latin level,
-- person type, status), chapters, payments (amounts), activity and test
-- choices, contest entries' placings (ballots), Olympika results, the schedule,
-- settings and wording. GONE: every name, email, phone, note, login, upload
-- and free-text field.

-- name: retention.preview
SELECT
  (SELECT COUNT(*) FROM people WHERE first_name <> '' OR last_name <> '') AS named_people,
  (SELECT COUNT(*) FROM people WHERE email IS NOT NULL OR cell_phone IS NOT NULL
                                  OR login_email IS NOT NULL) AS people_with_contact,
  (SELECT COUNT(*) FROM sessions) AS sessions,
  (SELECT COUNT(*) FROM roster_imports WHERE raw_text <> '') AS pasted_rosters,
  (SELECT COUNT(*) FROM contest_entries
     WHERE title IS NOT NULL OR body_text IS NOT NULL OR link_url IS NOT NULL
        OR drive_file_id IS NOT NULL) AS contest_entries,
  (SELECT COUNT(*) FROM photo_entries) AS photos,
  (SELECT COUNT(*) FROM audit_log WHERE summary NOT LIKE '%REDACTED%') AS audit_entries,
  (SELECT COUNT(*) FROM schools WHERE kind = 'chapter') AS chapters
FROM settings WHERE key = 'retention.purge_on';

-- name: retention.files
-- Every Drive file a person uploaded: contest entries and photos (+ thumbnails).
SELECT drive_file_id AS id FROM contest_entries WHERE drive_file_id IS NOT NULL
UNION ALL SELECT drive_file_id FROM photo_entries
UNION ALL SELECT drive_thumb_id FROM photo_entries WHERE drive_thumb_id IS NOT NULL;

-- name: retention.people
-- Names and contact details gone; the row, its number, chapter, grade and
-- Latin level stay. The login token becomes unusable (no HMAC can match).
UPDATE people
SET first_name = '', middle_name = NULL, last_name = '', suffix = NULL,
    raw_name_input = NULL, pronunciation = NULL, email = NULL, cell_phone = NULL,
    login_email = NULL, login_email_locked_at = NULL,
    latin_knowledge = NULL, availability_note = NULL, adult_type_other = NULL,
    board_title = NULL, meal = NULL,
    code_hmac = 'deleted-' || id, updated_at = ?;

-- name: retention.sessions
DELETE FROM sessions;

-- name: retention.challenges
DELETE FROM login_challenges;

-- name: retention.trusted
DELETE FROM trusted_browsers;

-- name: retention.attempts
DELETE FROM login_attempts;

-- name: retention.roster_imports
UPDATE roster_imports SET raw_text = '';

-- name: retention.contest_entries
-- The work itself goes; the row stays so ballots (placings) still add up.
UPDATE contest_entries
SET title = NULL, body_text = NULL, translation = NULL, link_url = NULL,
    original_name = NULL, drive_file_id = NULL, drive_folder_id = NULL;

-- name: retention.ballot_comments
UPDATE contest_ballots SET comment = NULL;

-- name: retention.photos
DELETE FROM photo_entries;

-- name: retention.potluck
DELETE FROM potluck_chapter_signups;

-- name: retention.payments
UPDATE payments SET note = NULL;

-- name: retention.schools
UPDATE schools SET notes = NULL, checkin_note = NULL, discount_reason = NULL;

-- name: retention.audit
-- The audit log's own trigger allows exactly this: the summary may be
-- replaced by text containing REDACTED, and nothing else may change.
UPDATE audit_log SET summary = 'REDACTED in the post-convention deletion.'
WHERE summary NOT LIKE '%REDACTED%';
