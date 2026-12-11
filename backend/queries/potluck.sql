-- The activities potluck: activities that need help, and which chapters
-- signed up to give it (migration 008: a chapter sign-up, made by a sponsor or
-- chapter leader).
--
-- potluck_activities is a dozen or two rows and is read whole.
-- potluck_chapter_signups is one row per chapter and activity: by activity
-- through the primary key's leading column, by chapter through
-- idx_potluck_chapter_signups_school.

-- name: potluck.activities
-- Every activity with how many chapters have signed up (what the cap counts).
SELECT a.id, a.name, a.description, a.location, a.starts_at, a.ends_at,
       a.capacity, a.open, a.sort_order,
       (SELECT COUNT(*) FROM potluck_chapter_signups s
         WHERE s.activity_id = a.id) AS taken
FROM potluck_activities a
ORDER BY a.sort_order, a.name COLLATE NOCASE;

-- name: potluck.activity_get
SELECT * FROM potluck_activities WHERE id = ?;

-- name: potluck.activity_create
INSERT INTO potluck_activities (name, description, location, starts_at, ends_at,
                                capacity, open, sort_order, created_at, updated_at)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);

-- name: potluck.activity_update
UPDATE potluck_activities
SET name = ?, description = ?, location = ?, starts_at = ?, ends_at = ?,
    capacity = ?, open = ?, sort_order = ?, updated_at = ?
WHERE id = ?;

-- name: potluck.activity_delete
DELETE FROM potluck_activities WHERE id = ?;

-- name: potluck.taken
-- Chapters signed up for one activity, not counting one chapter (re-saving).
SELECT COUNT(*) AS n FROM potluck_chapter_signups
WHERE activity_id = ? AND school_id <> ?;

-- name: potluck.signups_for_school
SELECT activity_id, signed_up_by_person_id, signed_up_at
FROM potluck_chapter_signups WHERE school_id = ?;

-- name: potluck.signup_add
INSERT INTO potluck_chapter_signups (activity_id, school_id,
                                     signed_up_by_person_id, signed_up_at)
VALUES (?, ?, ?, ?);

-- name: potluck.signup_delete
DELETE FROM potluck_chapter_signups WHERE activity_id = ? AND school_id = ?;

-- name: potluck.forget_signer
-- Redaction: the sign-up stays (it is the chapter's), without who made it.
-- A small table; see scripts/check_query_plans.py.
UPDATE potluck_chapter_signups SET signed_up_by_person_id = NULL
WHERE signed_up_by_person_id = ?;

-- name: potluck.chapters_for_activity
-- The Activities Chair's list for one activity: the chapters, with their
-- sponsors' names and email addresses so the chair can arrange the details.
SELECT sc.id AS school_id, sc.name AS school_name, sc.level AS school_level,
       (SELECT GROUP_CONCAT(p.first_name || ' ' || p.last_name
                            || COALESCE(' <' || COALESCE(p.login_email, p.email) || '>', ''), ', ')
          FROM people p
         WHERE p.school_id = sc.id AND p.person_type = 'adult'
           AND p.adult_type = 'sponsor' AND p.status = 'active') AS sponsors
FROM potluck_chapter_signups s
JOIN schools sc ON sc.id = s.school_id
WHERE s.activity_id = ?
ORDER BY sc.name COLLATE NOCASE;

-- name: potluck.signups_delete_for_activity
DELETE FROM potluck_chapter_signups WHERE activity_id = ?;
