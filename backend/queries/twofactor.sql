-- Emailed sign-in codes. See backend/lib/twofactor.py and migration 016.

-- name: twofactor.challenge_create
INSERT INTO login_challenges (
  person_id, token_hash, code_hmac, email, sends, via_magic_link,
  created_at, last_sent_at, expires_at, user_agent, ip_hash
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);

-- name: twofactor.challenge_by_token
-- SEARCH login_challenges USING INDEX idx_login_challenges_token.
SELECT id, person_id, code_hmac, email, attempts, sends, email_changes,
       via_magic_link, created_at, last_sent_at, expires_at, used_at,
       user_agent, ip_hash
FROM login_challenges
WHERE token_hash = ?;

-- name: twofactor.challenge_failed_attempt
UPDATE login_challenges SET attempts = attempts + 1 WHERE id = ?;

-- name: twofactor.challenge_resend
UPDATE login_challenges
SET code_hmac = ?, sends = sends + 1, attempts = 0, last_sent_at = ?, expires_at = ?
WHERE id = ?;

-- name: twofactor.challenge_change_email
UPDATE login_challenges
SET code_hmac = ?, email = ?, sends = sends + 1, email_changes = email_changes + 1,
    attempts = 0, last_sent_at = ?, expires_at = ?
WHERE id = ?;

-- name: twofactor.challenge_use
UPDATE login_challenges SET used_at = ? WHERE id = ? AND used_at IS NULL;

-- name: twofactor.emails_sent_since
-- Codes emailed to one person since a moment, for the per-hour limit.
-- SEARCH login_challenges USING INDEX idx_login_challenges_person.
SELECT COALESCE(SUM(sends), 0) AS n
FROM login_challenges
WHERE person_id = ? AND created_at >= ?;

-- name: twofactor.challenges_forget_person
DELETE FROM login_challenges WHERE person_id = ?;

-- name: twofactor.trusted_create
INSERT INTO trusted_browsers (person_id, token_hash, created_at, expires_at, user_agent)
VALUES (?, ?, ?, ?, ?);

-- name: twofactor.trusted_by_token
-- SEARCH trusted_browsers USING INDEX idx_trusted_browsers_token.
SELECT id, person_id, expires_at
FROM trusted_browsers
WHERE token_hash = ?;

-- name: twofactor.trusted_forget_person
DELETE FROM trusted_browsers WHERE person_id = ?;

-- name: twofactor.account
-- What decides whether a person gets a code, and where it goes.
SELECT p.id, p.person_type, p.email, p.login_email, p.login_email_locked_at,
       p.registration_confirmed_at, p.first_name, p.last_name, p.school_id,
       s.name AS school_name, s.join_code
FROM people p
JOIN schools s ON s.id = p.school_id
WHERE p.id = ?;

-- name: twofactor.set_login_email
-- Adults' contact email follows their sign-in email, so the two never
-- disagree; a student's people.email stays NULL (001's CHECK).
UPDATE people
SET login_email = ?,
    email = CASE WHEN person_type = 'adult' THEN ? ELSE email END,
    updated_at = ?
WHERE id = ?;

-- name: twofactor.lock_login_email
UPDATE people
SET login_email = ?,
    email = CASE WHEN person_type = 'adult' THEN ? ELSE email END,
    login_email_locked_at = COALESCE(login_email_locked_at, ?),
    updated_at = ?
WHERE id = ?;

-- name: twofactor.mark_confirmed
UPDATE people SET registration_confirmed_at = ? WHERE id = ?;

-- name: twofactor.clear_login_email
UPDATE people
SET login_email = NULL, login_email_locked_at = NULL
WHERE id = ?;
