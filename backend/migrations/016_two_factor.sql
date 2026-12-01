-- Emailed sign-in codes (two-factor) for sponsors and convention chairs.
--
-- WHO: anybody holding `sponsor`, or any global scope (`*`, registration,
-- academics, awards, judge, activities, athletics, logistics). Those are the
-- accounts that can see other people's names. Delegates and ordinary adults
-- never get a code. The list lives in auth.TWO_FACTOR_SCOPES.
--
-- HOW: the login token is checked as before; then, unless the browser was
-- trusted in the last 14 days, a six-digit code is emailed (Apps Script,
-- from state@uhsjcl.org) and no session exists until it is entered.
-- Sessions themselves still last 180 days.

-- ---------------------------------------------------------------------------
-- people.login_email
-- ---------------------------------------------------------------------------
-- Where codes go. A NEW column rather than people.email, because
-- people.email may not hold a student's address (a CHECK in 001) and most of
-- the board are students. SQLite cannot drop that CHECK without rebuilding
-- `people`, which half the schema references, so the rule is relaxed HERE
-- instead: a student may have a sign-in email only while they hold a chair
-- role. twofactor.set_login_email enforces that, not a trigger: ANY trigger
-- on `people` makes EXPLAIN QUERY PLAN for every insert list a scan of each
-- table that references it, and scripts/check_query_plans.py then fails.
-- For an adult it starts as their contact email.
--
--   login_email_locked_at     set the first time a code to it is entered.
--                             After that only a Registration Chair or a
--                             Convention President can change it. Chairs'
--                             own addresses are never changeable by them.
--   registration_confirmed_at a sponsor's confirmation email went out.
ALTER TABLE people ADD COLUMN login_email TEXT;
ALTER TABLE people ADD COLUMN login_email_locked_at TEXT;
ALTER TABLE people ADD COLUMN registration_confirmed_at TEXT;

-- ---------------------------------------------------------------------------
-- login_challenges: a login token that was right, waiting for its code
-- ---------------------------------------------------------------------------
-- The browser holds `token` (raw, once); only its hash is here. The code is
-- HMAC'd with the pepper like login tokens are. `email` is where THIS code
-- went: a sponsor who asked for a different address changes it here, and it
-- reaches people.login_email only when a code sent there is entered.
CREATE TABLE login_challenges (
  id             INTEGER PRIMARY KEY,
  person_id      INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  token_hash     TEXT NOT NULL,
  code_hmac      TEXT NOT NULL,
  email          TEXT NOT NULL,
  attempts       INTEGER NOT NULL DEFAULT 0,
  sends          INTEGER NOT NULL DEFAULT 1,
  email_changes  INTEGER NOT NULL DEFAULT 0,
  via_magic_link INTEGER NOT NULL DEFAULT 0,
  created_at     TEXT NOT NULL,
  last_sent_at   TEXT NOT NULL,
  expires_at     TEXT NOT NULL,
  used_at        TEXT,
  user_agent     TEXT,
  ip_hash        TEXT
);
CREATE UNIQUE INDEX idx_login_challenges_token ON login_challenges (token_hash);
-- "How many codes has this person been sent this hour", for the email limit.
CREATE INDEX idx_login_challenges_person ON login_challenges (person_id, created_at);

-- ---------------------------------------------------------------------------
-- trusted_browsers: "remember this browser for 14 days"
-- ---------------------------------------------------------------------------
CREATE TABLE trusted_browsers (
  id          INTEGER PRIMARY KEY,
  person_id   INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  token_hash  TEXT NOT NULL,
  created_at  TEXT NOT NULL,
  expires_at  TEXT NOT NULL,
  user_agent  TEXT
);
CREATE UNIQUE INDEX idx_trusted_browsers_token ON trusted_browsers (token_hash);
CREATE INDEX idx_trusted_browsers_person ON trusted_browsers (person_id);

-- On by default. Turning it off (Settings) lets sponsors and chairs in with
-- their login token alone; it exists for an email outage, not for comfort.
INSERT INTO settings (key, value, value_type, label, group_name, sort_order, updated_at) VALUES
  ('auth.two_factor', '1', 'bool', 'Email sign-in codes to sponsors and chairs',
   'Operations', 60, strftime('%Y-%m-%dT%H:%M:%SZ','now'));
