-- People, the roster, and codes.

-- name: people.get
SELECT p.*, s.name AS school_name, s.level AS school_level, s.kind AS school_kind
FROM people p JOIN schools s ON s.id = p.school_id
WHERE p.id = ?;

-- name: people.create
-- `school_seq` is the three-digit half of the printed person number, counted
-- within this chapter. Assigned here so the single writer settles it, and
-- MAX + 1 so a cancelled person's number is never handed to somebody else.
--
-- The application refuses a chapter its thousandth person before reaching this
-- point; the UNIQUE index on (school_id, school_seq) is the backstop.
INSERT INTO people (
  school_id, person_type, adult_type, adult_type_other,
  first_name, middle_name, last_name, suffix, raw_name_input,
  grade, latin_level, meal, cell_phone,
  email, latin_knowledge, availability_note,
  code_hmac, code_prefix, pepper_version, code_issued_at,
  created_at, updated_at, roster_import_id,
  school_seq
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
          (SELECT COALESCE(MAX(school_seq), 0) + 1 FROM people WHERE school_id = ?));

-- name: people.update_details
-- The sponsor's inline roster edit. Delegates cannot change their own name --
-- they ask their sponsor -- which is enforced at the endpoint, not here.
UPDATE people
SET first_name = ?, middle_name = ?, last_name = ?, suffix = ?,
    grade = ?, latin_level = ?, meal = ?, cell_phone = ?, updated_at = ?
WHERE id = ?;

-- name: people.update_adult_details
UPDATE people
SET first_name = ?, middle_name = ?, last_name = ?, suffix = ?,
    adult_type = ?, adult_type_other = ?, meal = ?, cell_phone = ?,
    email = ?, latin_knowledge = ?, availability_note = ?, updated_at = ?
WHERE id = ?;

-- name: people.update_self_delegate
-- What a delegate may change about themselves on their own activity sheet.
-- Their NAME is deliberately absent from this list.
UPDATE people
SET grade = ?, latin_level = ?, meal = ?, updated_at = ?
WHERE id = ?;

-- name: people.update_self_adult
UPDATE people
SET meal = ?, cell_phone = ?, email = ?, latin_knowledge = ?,
    availability_note = ?, adult_type = ?, adult_type_other = ?, updated_at = ?
WHERE id = ?;

-- name: people.cancel
-- Soft delete. Nothing in `people` is ever hard-deleted: an attendee who can no
-- longer come is marked cancelled and can be restored.
--
-- The status is chosen by the CALLER, not fixed here, because which of the two
-- cancelled states applies depends on whether the chapter has already paid --
-- and there are no refunds. See backend/lib/roster.py.
UPDATE people SET status = ?, cancelled_at = ?, updated_at = ? WHERE id = ?;

-- name: people.restore
UPDATE people SET status = 'active', cancelled_at = NULL, updated_at = ? WHERE id = ?;

-- name: people.set_code
-- Regeneration. The caller MUST revoke this person's sessions in the same
-- transaction, or the old QR keeps working.
UPDATE people
SET code_hmac = ?, code_prefix = ?, pepper_version = ?, code_issued_at = ?, updated_at = ?
WHERE id = ?;

-- name: people.set_forms_unlocked
UPDATE people SET forms_unlocked = ?, updated_at = ? WHERE id = ?;

-- There is deliberately NO query for moving a person between schools.
-- Chapters are completely separate: a middle school and a high school from the
-- same site register as two schools with two sponsors. In the rare case a
-- sponsor enters someone under the wrong chapter, the fix is to cancel that row
-- and enter them again under the right one. A move would have to revalidate the
-- Latin level, every test eligibility, and both schools' invoices -- machinery
-- for an operation that should not happen.

-- name: people.school_of
-- The school-scoping check. Every sponsor endpoint compares this to the
-- caller's own school before touching anything.
SELECT school_id, person_type, status FROM people WHERE id = ?;

-- name: people.existing_names_for_dedupe
-- Feeds the parser's duplicate-in-roster check. Fetched ONCE and passed in, so
-- duplicate detection never issues a query per pasted line.
SELECT id, first_name, last_name
FROM people
WHERE school_id = ? AND status = 'active';

-- name: people.grant_role
INSERT INTO person_roles (person_id, role_id, granted_by, granted_at)
VALUES (?, ?, ?, ?)
ON CONFLICT (person_id, role_id) DO NOTHING;

-- name: people.revoke_role
DELETE FROM person_roles WHERE person_id = ? AND role_id = ?;

-- name: people.rename
-- An admin correcting a board member's name or title. Chapter attendees are
-- renamed by their own sponsor through people.update_details, which also
-- carries the grade and Latin level this one has no business touching.
UPDATE people
SET first_name = ?, middle_name = ?, last_name = ?,
    board_title = ?, updated_at = ?
WHERE id = ?;

-- name: people.set_board_title
-- Just the title, for somebody who has only just been created.
UPDATE people SET board_title = ?, updated_at = ? WHERE id = ?;

-- name: people.set_board_identity
-- What scripts/add_board.py reconciles for somebody already in the database.
--
-- SEPARATE FROM people.rename because it also sets `adult_type`. The admin
-- rename endpoint deliberately cannot change that -- turning a sponsor into a
-- chaperone from a name-correction dialog would be a surprise, and it changes
-- which code prefix that person should hold. board.json declares both, so this
-- is the one path allowed to move it.
UPDATE people
SET first_name = ?, middle_name = ?, last_name = ?,
    person_type = ?, adult_type = ?, adult_type_other = ?,
    board_title = ?, updated_at = ?
WHERE id = ?;

-- name: people.set_meal
-- The seed, recording the meal a delegate chose when they submitted their
-- activity sheet. The application sets this through forms.save_activity_sheet
-- along with everything else on that form; this exists so the seeded data can
-- reach the same state rather than a state the application cannot produce.
UPDATE people SET meal = ?, updated_at = ? WHERE id = ?;

-- name: people.waive_activity_sheet
-- A delegate added at the desk to replace somebody who could not come.
--
-- Their waiver and medical are still required -- those are safety documents --
-- but their activity sheet is waived, because the tests were printed and the
-- food ordered weeks ago and there is nothing left for their answers to
-- change. Without this they would sit in their chapter's completion figure as
-- permanently unfinished.
UPDATE people SET activity_sheet_waived = ?, updated_at = ? WHERE id = ?;

-- name: people.next_school_seq
-- What number the next person added to this chapter would get. Read before an
-- insert so the application can refuse a thousandth person with a sentence
-- rather than letting the UNIQUE index refuse them with a constraint error.
-- Indexed by idx_people_school_seq.
SELECT COALESCE(MAX(school_seq), 0) + 1 AS next FROM people WHERE school_id = ?;

-- name: people.redact_delegate
-- Redact all personal details for a delegate while keeping badge number and school intact.
UPDATE people
SET first_name = 'REDACTED',
    middle_name = NULL,
    last_name = 'REDACTED',
    suffix = NULL,
    raw_name_input = 'REDACTED',
    pronunciation = NULL,
    grade = NULL,
    latin_level = NULL,
    meal = NULL,
    cell_phone = NULL,
    code_hmac = ?,
    status = ?,
    cancelled_at = COALESCE(cancelled_at, ?),
    updated_at = ?
WHERE id = ?;

-- name: people.redact_adult
-- Redact all personal details for an adult while preserving foreign key integrity.
-- CASE WHEN is used to safely redact adult_type_other only if it was populated.
UPDATE people
SET first_name = 'REDACTED',
    middle_name = NULL,
    last_name = 'REDACTED',
    suffix = NULL,
    raw_name_input = 'REDACTED',
    pronunciation = NULL,
    meal = NULL,
    cell_phone = 'REDACTED',
    email = 'REDACTED',
    latin_knowledge = NULL,
    availability_note = 'REDACTED',
    adult_type_other = CASE WHEN adult_type_other IS NOT NULL THEN 'REDACTED' ELSE NULL END,
    board_title = NULL,
    code_hmac = ?,
    status = ?,
    cancelled_at = COALESCE(cancelled_at, ?),
    updated_at = ?
WHERE id = ?;

-- name: people.revoke_all_roles
-- Revoke all assigned roles for a person. Uses idx_person_roles_person.
DELETE FROM person_roles WHERE person_id = ?;


-- name: people.set_approval
-- pending -> approved, pending -> denied, and the join itself (approved ->
-- pending, in the transaction that creates the row).
UPDATE people SET approval = ?, updated_at = ? WHERE id = ?;

-- name: people.pending_count
-- How many students are waiting in a chapter, for the cap on a leaked code.
-- Seeks the partial idx_people_approval, so it reads only the exceptions.
SELECT COUNT(*) AS n FROM people
WHERE school_id = ? AND approval = 'pending' AND status = 'active';

-- name: people.sponsors_of_school
-- A chapter's active sponsors, for the email drafts a chair sends by hand.
-- `email` is where that sponsor's sign-in codes go.
SELECT id, first_name, last_name, cell_phone,
       COALESCE(login_email, email) AS email
FROM people
WHERE school_id = ? AND status = 'active' AND person_type = 'adult'
  AND adult_type = 'sponsor' AND approval = 'approved'
ORDER BY last_name, first_name;

-- name: people.phone_directory
-- Every active adult at an active chapter, with how to reach them, for the
-- chairs' emergency phone lookup (GET /admin/phones). Filtered in Python: it is
-- ~150 rows, and a chair types a chapter, a name OR a fragment of a number.
-- Students are not here: no contact details are kept for them at all.
SELECT p.id, p.first_name, p.last_name, p.adult_type, p.board_title,
       p.cell_phone, COALESCE(p.login_email, p.email) AS email,
       s.id AS school_id, s.name AS school_name, s.city AS school_city
FROM people p
JOIN schools s ON s.id = p.school_id
WHERE p.person_type = 'adult'
  AND p.adult_type IN ('sponsor', 'chaperone', 'scl', 'other')
  AND p.status = 'active' AND p.approval <> 'denied';

-- name: people.substitution_room
-- Places open for substitutes of one kind in one chapter: people removed after
-- the due date (the third `?`), minus substitutes already added. Both halves
-- read idx_people_school. May be negative after a restore; callers floor it.
SELECT
  (SELECT COUNT(*) FROM people
   WHERE school_id = ? AND person_type = ? AND approval = 'approved'
     AND status IN ('cancelled', 'cancelled_paid') AND cancelled_at > ?)
  -
  (SELECT COUNT(*) FROM people
   WHERE school_id = ? AND person_type = ? AND approval = 'approved'
     AND status = 'active' AND is_substitute = 1) AS room
FROM schools WHERE id = ?;

-- name: people.set_substitute
UPDATE people SET is_substitute = ?, updated_at = ? WHERE id = ?;

-- name: people.set_attending
-- A board member who is not coming (migration 006). By primary key.
UPDATE people SET attending = ?, updated_at = ? WHERE id = ?;

-- name: people.registration_chairs
-- Who signs the emails a chair sends by hand. Through idx_person_roles_role.
SELECT p.first_name, p.last_name
FROM roles r
JOIN person_roles pr ON pr.role_id = r.id
JOIN people p ON p.id = pr.person_id
WHERE r.key = 'registration_chair' AND p.status = 'active'
ORDER BY p.last_name, p.first_name;

-- name: people.by_printed_number
-- The person behind a printed person number: chapter number + sequence.
-- schools is small; people by its UNIQUE (school_id, school_seq) index.
SELECT p.id
FROM schools s
JOIN people p ON p.school_id = s.id AND p.school_seq = ?
WHERE s.number = ?;

-- name: people.set_pronunciation
-- The optional pronunciation guide typed when joining (migration 007).
UPDATE people SET pronunciation = ?, updated_at = ? WHERE id = ?;

-- name: people.approve_registration
-- A sponsor (or chair) approves a finished registration (migration 008). A
-- person who joined with the join code becomes approved at the same moment;
-- `approved_at` is what stops them changing it themselves afterwards.
UPDATE people
SET approval = 'approved', approved_at = ?, approved_by_person_id = ?, updated_at = ?
WHERE id = ?;

-- name: people.unlock_registration
-- Lets the person change their own registration again. They stay on the
-- roster and the invoice.
UPDATE people SET approved_at = NULL, approved_by_person_id = NULL, updated_at = ?
WHERE id = ?;

-- name: people.update_self_names
-- A person correcting their own name and its pronunciation, before approval.
UPDATE people SET first_name = ?, last_name = ?, pronunciation = ?, updated_at = ?
WHERE id = ?;
