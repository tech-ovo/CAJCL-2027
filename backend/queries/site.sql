-- The site's public mode and the President sign-in (backend/lib/site.py).

-- name: site.president
-- The one "Convention Presidents" system account. idx_people_board_title.
SELECT id, login_email FROM people
WHERE board_title = ? AND status = 'active'
ORDER BY id LIMIT 1;
