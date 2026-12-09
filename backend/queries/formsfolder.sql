-- Chapters' Drive folders for scanned forms (migration 006, lib/formsfolder.py).

-- name: formsfolder.addresses
-- Everyone the chapter's folder is shared with: its active, approved
-- sponsors, at both their contact address and their sign-in address.
SELECT id, first_name, last_name, email, login_email
FROM people
WHERE school_id = ? AND status = 'active' AND person_type = 'adult'
  AND adult_type = 'sponsor' AND approval = 'approved'
ORDER BY last_name, first_name;

-- name: formsfolder.shares
SELECT email, state, error, updated_at FROM forms_folder_shares WHERE school_id = ?;

-- name: formsfolder.all_shares
-- Every chapter's shares, for the chairs' report. A few hundred rows at most.
SELECT school_id, email, state, error FROM forms_folder_shares ORDER BY school_id, email;

-- name: formsfolder.share_save
INSERT INTO forms_folder_shares (school_id, email, state, error, updated_at)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT (school_id, email) DO UPDATE SET
  state = excluded.state, error = excluded.error, updated_at = excluded.updated_at;

-- name: formsfolder.share_delete
DELETE FROM forms_folder_shares WHERE school_id = ? AND email = ?;

-- name: formsfolder.set_folder
UPDATE schools SET forms_folder_id = ?, updated_at = ? WHERE id = ?;

-- name: formsfolder.chapters
-- Every chapter with its folder, for the nightly check and the chairs' report.
SELECT id, name, level, city, number, forms_folder_id
FROM schools WHERE kind = 'chapter' AND status = 'active' ORDER BY number, name;

-- name: formsfolder.forget_all
-- The deletion and the demo reset: the folders are trashed in Drive.
UPDATE schools SET forms_folder_id = NULL WHERE forms_folder_id IS NOT NULL;

-- name: formsfolder.forget_shares
DELETE FROM forms_folder_shares WHERE school_id IN (SELECT id FROM schools);

-- name: formsfolder.school
SELECT id, name, level, city, number, forms_folder_id FROM schools WHERE id = ?;

-- name: formsfolder.all_folders
-- Every folder ever made, withdrawn chapters too: the deletion trashes them all.
SELECT id, forms_folder_id FROM schools WHERE forms_folder_id IS NOT NULL;
