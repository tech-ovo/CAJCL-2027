-- 001_schema.sql — every table, index, view and trigger.
--
-- This file and 002_defaults.sql replace migrations 001–017 (squashed on
-- 3 December 2026, before registration opened, while the live database held
-- only demonstration data). The comments inside each CREATE TABLE are the
-- documentation for that table; docs/schema.md is the longer version.
--
-- MIGRATIONS ARE FORWARD-ONLY FROM HERE. Once this file has run against the
-- live database it never changes again. A change to the schema is a new file,
-- 003_*.sql, with its checksum added by `python scripts/checksum_migrations.py`.
--
-- Times are UTC ISO-8601 strings everywhere. Money is integer cents.

-- --------------------------------------------------------------------------
-- schools
-- --------------------------------------------------------------------------

CREATE TABLE schools (
  id              INTEGER PRIMARY KEY,
  name            TEXT NOT NULL,
  -- NULL for an organization. SCL is neither a middle nor a high school, and
  -- storing it as 'HS' to satisfy a NOT NULL made every level-gated rule read
  -- a value nobody had chosen. A chapter must still declare one: the CHECK
  -- allows NULL through but not a third spelling.
  level           TEXT CHECK (level IS NULL OR level IN ('MS','HS')),
  kind            TEXT NOT NULL DEFAULT 'chapter' CHECK (kind IN ('chapter','organization')),
  -- Optional. Only there to tell apart two chapters with the same name.
  city            TEXT,
  billing_exempt  INTEGER NOT NULL DEFAULT 0,
  -- An ad-hoc reduction an admin applies by hand: a new-chapter discount, a
  -- hardship arrangement, or the mechanism for honouring a fee change that has
  -- already been invoiced. Subtracted from the computed total, floored at zero.
  --
  -- This is the pressure valve that keeps everything else simple. There is no
  -- fee snapshot per school and no effective date on the fee, because a fee
  -- change is handled by discounting the affected schools and, where money has
  -- already arrived, recording a negative payment. See docs/RUNBOOK.md.
  discount_cents  INTEGER NOT NULL DEFAULT 0 CHECK (discount_cents >= 0),
  discount_reason TEXT,                  -- shown on the invoice; say why in words
  -- A percentage off the computed fees, applied before discount_cents. The
  -- Convention Book offers new schools 75% off; that is this column, set to 75.
  discount_percent INTEGER NOT NULL DEFAULT 0
                    CHECK (discount_percent BETWEEN 0 AND 100),
  status          TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','withdrawn')),
  -- What the CHAPTER said in advance: Certamen machines, roughly when the bus
  -- arrives, when it has to leave. Written by the sponsor, read at the desk.
  notes           TEXT,
  created_at      TEXT NOT NULL,
  updated_at      TEXT NOT NULL,
  -- What the DESK writes on the Friday about what actually turned up.
  checkin_note    TEXT,
  -- 01..99, the chapter half of every printed person number: 07014 is chapter
  -- 07, their 14th person. Assigned by schools.create as MAX + 1 and never
  -- reused. NOT A SECRET -- it is printed beside the access code and is
  -- deliberately guessable, like a seat number.
  number          INTEGER,
  -- XXXX-XXXX without the hyphen. NOT a secret: it is printed and handed out.
  -- Students and adults use it to add themselves (as pending) to this chapter.
  join_code       TEXT,
  join_open       INTEGER NOT NULL DEFAULT 1 CHECK (join_open IN (0, 1)),
  -- A chapter sending both middle and high school delegates registers twice, as
  -- two schools, so name alone is not unique but (name, level) is.
  UNIQUE (name, level)
);
CREATE UNIQUE INDEX idx_schools_number ON schools (number);
CREATE INDEX idx_schools_kind_status_level ON schools (kind, status, level);
CREATE UNIQUE INDEX idx_schools_join_code ON schools (join_code)
  WHERE join_code IS NOT NULL;

-- --------------------------------------------------------------------------
-- people
-- --------------------------------------------------------------------------

CREATE TABLE people (
  id               INTEGER PRIMARY KEY,
  school_id        INTEGER NOT NULL REFERENCES schools(id),
  person_type      TEXT NOT NULL CHECK (person_type IN ('delegate','adult')),
  adult_type       TEXT CHECK (adult_type IN ('sponsor','chaperone','scl','other')),
  adult_type_other TEXT,

  first_name       TEXT NOT NULL,
  middle_name      TEXT,
  last_name        TEXT NOT NULL,
  suffix           TEXT,
  -- Exactly what the sponsor pasted for this row, before parsing. When a
  -- sponsor says "the site got my student's name wrong", this is the evidence.
  raw_name_input   TEXT,

  grade            INTEGER CHECK (grade BETWEEN 6 AND 12),
  latin_level      TEXT CHECK (latin_level IN ('MS-1','MS-2','MS-3','HS-1','HS-2','HS-3','HS-Adv')),
  -- 'none' is for somebody bringing their own, usually for an allergy the
  -- caterer cannot safely cover. Last in the list on the form and never the
  -- default: a meal nobody ordered is a delegate with nothing to eat.
  meal             TEXT CHECK (meal IN ('regular','vegetarian','gluten_free','none')),
  cell_phone       TEXT,

  -- Adults only. Delegates are as young as eleven; we collect no contact
  -- information from them at all and everything routes through the sponsor.
  -- The CHECK at the bottom of this table is what enforces that, not app code.
  -- (login_email below is the one exception: a student holding a convention
  -- role, whose address a chair sets. See lib/twofactor.py.)
  email             TEXT,
  latin_knowledge   TEXT CHECK (latin_knowledge IN ('none','novice','intermediate','advanced')),
  availability_note TEXT,

  -- HMAC-SHA256(pepper, normalized_code). The pepper lives in Modal Secrets and
  -- never in this database, so a dump of this table alone cannot brute-force
  -- the 45 bits of entropy in a code.
  code_hmac        TEXT NOT NULL,
  code_prefix      TEXT NOT NULL CHECK (code_prefix IN ('SPO','DEL','VOL')),
  -- Rotating the pepper means reissuing and reprinting every code. It is a
  -- break-glass procedure, not routine; this column exists so it is possible.
  pepper_version   INTEGER NOT NULL DEFAULT 1,
  code_issued_at   TEXT NOT NULL,

  -- THERE ARE NO REFUNDS. An event this size runs on pre-payment, so the two
  -- cancelled states are not cosmetic -- they are the whole billing rule:
  --
  --   'active'         attending, billable.
  --   'cancelled'      withdrew before their chapter's payment arrived.
  --                    Not attending, NOT billable. The invoice falls.
  --   'cancelled_paid' withdrew after payment. Not attending, STILL billable,
  --                    so the balance continues to read correctly instead of
  --                    showing a credit nobody intends to refund.
  --
  -- Which one applies is decided by whether the school has recorded any payment
  -- at the moment of cancellation -- see backend/lib/roster.py. Both states
  -- block sign-in; neither is ever hard-deleted, and both can be restored.
  status           TEXT NOT NULL DEFAULT 'active'
                     CHECK (status IN ('active','cancelled','cancelled_paid')),
  cancelled_at     TEXT,
  forms_unlocked   INTEGER NOT NULL DEFAULT 0,   -- admin override past the lock date

  created_at       TEXT NOT NULL,
  updated_at       TEXT NOT NULL,

  -- Which roster import created this person, when one did. NULL for people
  -- added one at a time. This is what a repeated commit reads back to return
  -- the first commit's result, and it answers "where did this row come from?"
  -- years later. Declared without a REFERENCES clause because roster_imports is
  -- created in a later migration; the link is by convention and by the index.
  roster_import_id INTEGER,
  -- A convention position -- "Convention President", "Academics Chair" --
  -- shown on their sheet and in the board list. NOT an adult_type: almost
  -- every board member is a DELEGATE at their own chapter who also holds a
  -- convention role, and filing them as adults gave them the adult form
  -- instead of the student activity sheet.
  board_title      TEXT,
  -- A delegate added at the desk on the Friday, replacing somebody who could
  -- not come. Their waiver and medical are still required -- those are safety
  -- documents and nobody is exempt -- but the tests were printed and the food
  -- ordered weeks ago, so nothing is left for their answers to change.
  -- Without this they sit in their chapter's completion figure forever.
  activity_sheet_waived INTEGER NOT NULL DEFAULT 0,
  -- 001..999 within their chapter; see schools.number.
  school_seq       INTEGER,
  -- 'pending' = joined with the chapter's join code and not yet approved by
  -- the sponsor. Pending people fill in forms but count in NO invoice, meal,
  -- public or completion figure. 'denied' rows are anonymous tombstones.
  approval         TEXT NOT NULL DEFAULT 'approved'
                     CHECK (approval IN ('approved', 'pending', 'denied')),
  -- Where emailed sign-in codes go (sponsors and convention roles). Falls back
  -- to `email` for an adult. Locked once a code sent there has been entered.
  login_email      TEXT,
  login_email_locked_at TEXT,

  -- The person-type split is enforced here rather than trusted to application
  -- code, because some future endpoint written in a hurry will forget. Assert
  -- these in tests too: a later migration could quietly drop them.
  CHECK (person_type = 'adult'    OR adult_type IS NULL),
  CHECK (person_type = 'delegate' OR (grade IS NULL AND latin_level IS NULL)),
  CHECK (person_type = 'adult'    OR (email IS NULL AND cell_phone IS NULL AND latin_knowledge IS NULL AND availability_note IS NULL))
);
CREATE UNIQUE INDEX idx_people_code_hmac ON people (code_hmac);
CREATE INDEX idx_people_school ON people (school_id, status, person_type);
CREATE INDEX idx_people_sort   ON people (school_id, last_name, first_name);
CREATE INDEX idx_people_import ON people (roster_import_id)
  WHERE roster_import_id IS NOT NULL;
CREATE INDEX idx_people_board_title ON people (board_title)
  WHERE board_title IS NOT NULL;
CREATE UNIQUE INDEX idx_people_school_seq ON people (school_id, school_seq);
CREATE INDEX idx_people_approval ON people (school_id, approval)
  WHERE approval <> 'approved';
-- The chairs' phone lookup reads adults only (~150 rows of ~1,150).
CREATE INDEX idx_people_adults ON people (adult_type)
  WHERE person_type = 'adult';

-- --------------------------------------------------------------------------
-- settings
-- --------------------------------------------------------------------------

CREATE TABLE settings (
  key         TEXT PRIMARY KEY,
  value       TEXT NOT NULL,
  value_type  TEXT NOT NULL CHECK (value_type IN ('string','int','cents','bool','datetime','markdown')),
  label       TEXT NOT NULL,          -- human label shown in the dashboard
  group_name  TEXT NOT NULL,          -- dashboard section
  sort_order  INTEGER NOT NULL DEFAULT 0,
  updated_at  TEXT NOT NULL,
  updated_by  INTEGER REFERENCES people(id)
);

-- --------------------------------------------------------------------------
-- sessions
-- --------------------------------------------------------------------------

CREATE TABLE sessions (
  id                      INTEGER PRIMARY KEY,
  person_id               INTEGER NOT NULL REFERENCES people(id),
  token_hash              TEXT NOT NULL,
  -- Set only on impersonation sessions. Its presence is what makes a session
  -- read-only by default and what puts both names in the audit log.
  impersonator_person_id  INTEGER REFERENCES people(id),
  impersonation_can_write INTEGER NOT NULL DEFAULT 0,
  created_at              TEXT NOT NULL,
  last_seen_at            TEXT NOT NULL,
  expires_at              TEXT NOT NULL,
  revoked_at              TEXT,
  user_agent              TEXT,
  -- Hashed, never raw. Most subjects here are minors and an IP is personal data.
  ip_hash                 TEXT
);
CREATE UNIQUE INDEX idx_sessions_token  ON sessions (token_hash);
CREATE INDEX idx_sessions_person ON sessions (person_id, revoked_at);

-- --------------------------------------------------------------------------
-- roles
-- --------------------------------------------------------------------------

CREATE TABLE roles (
  id          INTEGER PRIMARY KEY,
  key         TEXT NOT NULL UNIQUE,
  name        TEXT NOT NULL,
  description TEXT,
  is_system   INTEGER NOT NULL DEFAULT 0,   -- system roles cannot be deleted
  created_at  TEXT NOT NULL
);

-- --------------------------------------------------------------------------
-- person_roles
-- --------------------------------------------------------------------------

CREATE TABLE person_roles (
  person_id  INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  role_id    INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
  granted_by INTEGER REFERENCES people(id),
  granted_at TEXT NOT NULL,
  PRIMARY KEY (person_id, role_id)
);
CREATE INDEX idx_person_roles_person ON person_roles (person_id);
CREATE INDEX idx_person_roles_role ON person_roles (role_id);

-- --------------------------------------------------------------------------
-- login_attempts
-- --------------------------------------------------------------------------

CREATE TABLE login_attempts (
  id                  INTEGER PRIMARY KEY,
  attempted_code_hmac TEXT NOT NULL,
  code_prefix         TEXT,
  ip_hash             TEXT NOT NULL,
  succeeded           INTEGER NOT NULL,
  attempted_at        TEXT NOT NULL
);
CREATE INDEX idx_login_attempts_ip   ON login_attempts (ip_hash, attempted_at);
CREATE INDEX idx_login_attempts_code ON login_attempts (attempted_code_hmac, attempted_at);

-- --------------------------------------------------------------------------
-- form_submissions
-- --------------------------------------------------------------------------

CREATE TABLE form_submissions (
  id           INTEGER PRIMARY KEY,
  person_id    INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  form_type    TEXT NOT NULL CHECK (form_type IN ('student_activity','adult_registration')),
  status       TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','submitted')),
  submitted_at TEXT,
  updated_at   TEXT NOT NULL,
  UNIQUE (person_id, form_type)
);

-- --------------------------------------------------------------------------
-- paper_forms
-- --------------------------------------------------------------------------

CREATE TABLE paper_forms (
  person_id           INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  form_type           TEXT NOT NULL CHECK (form_type IN ('student_waiver','student_medical','adult_medical')),
  received            INTEGER NOT NULL DEFAULT 0,
  marked_by_person_id INTEGER REFERENCES people(id),
  marked_at           TEXT,
  PRIMARY KEY (person_id, form_type)
);

-- --------------------------------------------------------------------------
-- catalog_categories
-- --------------------------------------------------------------------------

CREATE TABLE catalog_categories (
  id             INTEGER PRIMARY KEY,
  key            TEXT NOT NULL UNIQUE,
  name           TEXT NOT NULL,
  description    TEXT,
  applies_to     TEXT NOT NULL CHECK (applies_to IN ('delegate','adult')),
  min_selections INTEGER,
  max_selections INTEGER,
  -- 'block' refuses the submission. 'warn' shows a message the person can
  -- submit past. Academic testing blocks at 1-3; adult roles warn at 2.
  enforcement    TEXT NOT NULL DEFAULT 'none' CHECK (enforcement IN ('block','warn','none')),
  sort_order     INTEGER NOT NULL DEFAULT 0,
  active         INTEGER NOT NULL DEFAULT 1
);

-- --------------------------------------------------------------------------
-- catalog_items
-- --------------------------------------------------------------------------

CREATE TABLE catalog_items (
  id                     INTEGER PRIMARY KEY,
  category_id            INTEGER NOT NULL REFERENCES catalog_categories(id),
  name                   TEXT NOT NULL,
  description            TEXT,
  -- CSV of latin_level values; NULL means all levels. CSV rather than a join
  -- table because this is read into memory whole and never queried against.
  eligible_latin_levels  TEXT,
  -- The number printed on the answer sheet and read back by the scanner.
  --
  -- Four digits, and a STRING rather than an integer because it is an
  -- identifier that is read and typed, not a quantity: leading zeros are part
  -- of it, and 0042 is not 42. UNIQUE because two tests sharing one is a stack
  -- of bubble sheets nobody can sort.
  --
  -- Set by the Academics chairs, who do not hold `*` and cannot reach the rest
  -- of the catalog. See `PATCH /admin/academics/item/{id}/code`.
  item_code              TEXT UNIQUE CHECK (item_code IS NULL
                                            OR item_code GLOB '[0-9][0-9][0-9][0-9]'),
  -- NO eligible_school_levels. A chapter is wholly middle or high school --
  -- one sending both registers as two chapters -- and the Latin levels
  -- above already say which: MS-1..MS-3 belong to a middle school and
  -- HS-1..HS-Adv to a high school. Two columns for one fact could
  -- disagree, and the one that lost would have been invisible. Nothing
  -- ever set it.
  -- 'chapter' items are registered once per school by a sponsor or a delegate
  -- the sponsor has promoted to chapter leader -- never by an individual
  -- delegate on their own activity sheet. Kickball, Fugepilam, Ultimate.
  registration_scope     TEXT NOT NULL DEFAULT 'individual'
                           CHECK (registration_scope IN ('individual','chapter')),
  max_sub_selections     INTEGER,
  -- Every current adult role needs either nothing or advanced Latin, but all
  -- four levels are here so a future chair can mark a role as needing
  -- intermediate Latin from the dashboard without a migration.
  min_latin_knowledge    TEXT CHECK (min_latin_knowledge IN ('none','novice','intermediate','advanced')),
  sort_order             INTEGER NOT NULL DEFAULT 0,
  active                 INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX idx_catalog_items_category ON catalog_items (category_id, active, sort_order);

-- --------------------------------------------------------------------------
-- catalog_item_options
-- --------------------------------------------------------------------------

CREATE TABLE catalog_item_options (
  id         INTEGER PRIMARY KEY,
  item_id    INTEGER NOT NULL REFERENCES catalog_items(id) ON DELETE CASCADE,
  name       TEXT NOT NULL,
  sort_order INTEGER NOT NULL DEFAULT 0,
  active     INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX idx_catalog_options_item ON catalog_item_options (item_id, active);

-- --------------------------------------------------------------------------
-- activity_selections
-- --------------------------------------------------------------------------

CREATE TABLE activity_selections (
  id         INTEGER PRIMARY KEY,
  person_id  INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  item_id    INTEGER NOT NULL REFERENCES catalog_items(id),
  created_at TEXT NOT NULL,
  UNIQUE (person_id, item_id)
);
CREATE INDEX idx_activity_selections_person ON activity_selections (person_id);
CREATE INDEX idx_activity_selections_item   ON activity_selections (item_id);

-- --------------------------------------------------------------------------
-- activity_selection_options
-- --------------------------------------------------------------------------

CREATE TABLE activity_selection_options (
  selection_id INTEGER NOT NULL REFERENCES activity_selections(id) ON DELETE CASCADE,
  option_id    INTEGER NOT NULL REFERENCES catalog_item_options(id),
  PRIMARY KEY (selection_id, option_id)
);

-- --------------------------------------------------------------------------
-- chapter_entries
-- --------------------------------------------------------------------------

CREATE TABLE chapter_entries (
  id                   INTEGER PRIMARY KEY,
  school_id            INTEGER NOT NULL REFERENCES schools(id),
  item_id              INTEGER NOT NULL REFERENCES catalog_items(id),
  team_label           TEXT NOT NULL DEFAULT 'A',
  notes                TEXT,
  created_by_person_id INTEGER REFERENCES people(id),
  created_at           TEXT NOT NULL,
  UNIQUE (school_id, item_id, team_label)
);
CREATE INDEX idx_chapter_entries_school ON chapter_entries (school_id);
CREATE INDEX idx_chapter_entries_item   ON chapter_entries (item_id);

-- --------------------------------------------------------------------------
-- adult_role_selections
-- --------------------------------------------------------------------------

CREATE TABLE adult_role_selections (
  person_id  INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  item_id    INTEGER NOT NULL REFERENCES catalog_items(id),
  created_at TEXT NOT NULL,
  PRIMARY KEY (person_id, item_id)
);
CREATE INDEX idx_adult_roles_item ON adult_role_selections (item_id);

-- --------------------------------------------------------------------------
-- payments
-- --------------------------------------------------------------------------

CREATE TABLE payments (
  id                    INTEGER PRIMARY KEY,
  school_id             INTEGER NOT NULL REFERENCES schools(id),
  amount_cents          INTEGER NOT NULL,
  method                TEXT CHECK (method IN ('check','other')),
  reference             TEXT,          -- check number
  received_on           TEXT,          -- calendar date, not a timestamp
  note                  TEXT,
  recorded_by_person_id INTEGER NOT NULL REFERENCES people(id),
  created_at            TEXT NOT NULL
);
CREATE INDEX idx_payments_school ON payments (school_id, created_at);

-- --------------------------------------------------------------------------
-- school_stats
-- --------------------------------------------------------------------------

CREATE TABLE school_stats (
  school_id                INTEGER PRIMARY KEY REFERENCES schools(id),
  delegates_active         INTEGER NOT NULL DEFAULT 0,
  delegates_cancelled      INTEGER NOT NULL DEFAULT 0,
  delegates_cancelled_paid INTEGER NOT NULL DEFAULT 0,
  adults_active            INTEGER NOT NULL DEFAULT 0,
  adults_cancelled         INTEGER NOT NULL DEFAULT 0,
  adults_cancelled_paid    INTEGER NOT NULL DEFAULT 0,
  delegates_complete       INTEGER NOT NULL DEFAULT 0,
  adults_complete          INTEGER NOT NULL DEFAULT 0,
  -- The whole discount in cents (percentage part + fixed part), snapshotted at
  -- recompute time so the invoice can show it without a second lookup.
  discount_cents           INTEGER NOT NULL DEFAULT 0,
  amount_owed_cents        INTEGER NOT NULL DEFAULT 0,
  amount_paid_cents        INTEGER NOT NULL DEFAULT 0,
  updated_at               TEXT NOT NULL,
  -- MEALS AND ADULT KINDS, counted here rather than by a live GROUP BY.
  --
  -- The caterer wants a number and the chairs want to know who is a sponsor
  -- and who is a chaperone. Both are aggregates over `people`, and an
  -- aggregate computed per page view is the one thing this schema refuses:
  -- see the note at the top of backend/queries/stats.sql for the arithmetic.
  -- Counted inside the transaction that changes them, like every other column
  -- in this table.
  meal_regular             INTEGER NOT NULL DEFAULT 0,
  meal_vegetarian          INTEGER NOT NULL DEFAULT 0,
  meal_gluten_free         INTEGER NOT NULL DEFAULT 0,
  meal_unanswered          INTEGER NOT NULL DEFAULT 0,
  -- Bringing their own. Counted apart from `meal_unanswered`: one is a
  -- person to chase, the other is a person to cook nothing for.
  meal_none                INTEGER NOT NULL DEFAULT 0,
  adults_sponsors          INTEGER NOT NULL DEFAULT 0,
  adults_chaperones        INTEGER NOT NULL DEFAULT 0,
  -- SCL members among the billable adults. Never charged and not counted
  -- against the one-free-adult-per-ten ratio (Convention Book: "$75 per adult
  -- (except SCL) above the ratio").
  adults_scl               INTEGER NOT NULL DEFAULT 0,
  -- Students and adults who joined with the join code and wait for approval.
  -- In NO other figure in this row.
  delegates_pending        INTEGER NOT NULL DEFAULT 0,
  -- When this chapter arrived at the Friday desk, or NULL. Arrival is per
  -- CHAPTER, not per person: they arrive together in a bus, and ticking sixty
  -- boxes with a queue behind you is not a thing anybody would do.
  arrived_at               TEXT
);

-- --------------------------------------------------------------------------
-- public_stats_cache
-- --------------------------------------------------------------------------

CREATE TABLE public_stats_cache (
  id         INTEGER PRIMARY KEY CHECK (id = 1),
  schools_ms INTEGER NOT NULL,
  schools_hs INTEGER NOT NULL,
  delegates  INTEGER NOT NULL,
  adults     INTEGER NOT NULL,
  updated_at TEXT NOT NULL
);

-- --------------------------------------------------------------------------
-- audit_log
-- --------------------------------------------------------------------------

CREATE TABLE audit_log (
  id                     INTEGER PRIMARY KEY,
  ts_utc                 TEXT NOT NULL,
  actor_person_id        INTEGER REFERENCES people(id),   -- NULL for system actions
  actor_role_snapshot    TEXT,                            -- roles at the moment of the action
  impersonator_person_id INTEGER REFERENCES people(id),
  action                 TEXT NOT NULL,
  entity_type            TEXT,
  entity_id              INTEGER,
  school_id              INTEGER REFERENCES schools(id),  -- denormalized so filtering is indexed
  -- A complete human-readable sentence, rendered at insert time:
  -- "Mark Michalak added 28 delegates to University High School."
  -- A future commissioner reads this log with no access to the source.
  summary                TEXT NOT NULL,
  -- Field NAMES only, never values. This keeps PII out of the log: the log says
  -- "Bob updated their activity sheet", not what Bob chose.
  changed_fields         TEXT,                            -- JSON array of names
  -- The one exception. Payments carry before/after values, because money
  -- disputes are exactly when you need them.
  value_detail           TEXT,                            -- JSON, payment.record only
  request_id             TEXT,
  ip_hash                TEXT
);
CREATE INDEX idx_audit_ts     ON audit_log (ts_utc);
CREATE INDEX idx_audit_school ON audit_log (school_id, ts_utc);
CREATE INDEX idx_audit_actor  ON audit_log (actor_person_id, ts_utc);
CREATE INDEX idx_audit_entity ON audit_log (entity_type, entity_id);

-- --------------------------------------------------------------------------
-- roster_imports
-- --------------------------------------------------------------------------

CREATE TABLE roster_imports (
  id              INTEGER PRIMARY KEY,
  school_id       INTEGER NOT NULL REFERENCES schools(id),
  actor_person_id INTEGER NOT NULL REFERENCES people(id),
  idempotency_key TEXT NOT NULL UNIQUE,
  raw_text        TEXT NOT NULL,       -- what was pasted, for audit
  parsed_count    INTEGER NOT NULL,
  committed_count INTEGER NOT NULL DEFAULT 0,
  created_at      TEXT NOT NULL
);

-- --------------------------------------------------------------------------
-- announcements
-- --------------------------------------------------------------------------

CREATE TABLE announcements (
  id         INTEGER PRIMARY KEY,
  body_md    TEXT NOT NULL,
  level      TEXT NOT NULL CHECK (level IN ('info','warning','critical')),
  active     INTEGER NOT NULL DEFAULT 0,
  starts_at  TEXT,
  ends_at    TEXT,
  created_by INTEGER REFERENCES people(id),
  created_at TEXT NOT NULL
);
CREATE INDEX idx_announcements_active ON announcements (active, starts_at);

-- --------------------------------------------------------------------------
-- documents
-- --------------------------------------------------------------------------

CREATE TABLE documents (
  id         INTEGER PRIMARY KEY,
  key        TEXT NOT NULL UNIQUE,   -- 'packet_instructions', 'invoice_terms', ...
  title      TEXT NOT NULL,
  body_md    TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  updated_by INTEGER REFERENCES people(id)
);

-- --------------------------------------------------------------------------
-- scores
-- --------------------------------------------------------------------------

CREATE TABLE scores (
  id         INTEGER PRIMARY KEY,
  person_id  INTEGER REFERENCES people(id),
  school_id  INTEGER REFERENCES schools(id),
  item_id    INTEGER REFERENCES catalog_items(id),
  raw_score  REAL,
  placement  INTEGER,
  points     INTEGER NOT NULL DEFAULT 0,
  entered_by INTEGER REFERENCES people(id),
  created_at TEXT NOT NULL
);
CREATE INDEX idx_scores_person ON scores (person_id);
CREATE INDEX idx_scores_school ON scores (school_id);
CREATE INDEX idx_scores_item   ON scores (item_id);

-- --------------------------------------------------------------------------
-- sponsor_school_grants
-- --------------------------------------------------------------------------

CREATE TABLE sponsor_school_grants (
  id                    INTEGER PRIMARY KEY,
  person_id             INTEGER NOT NULL REFERENCES people(id),
  school_id             INTEGER NOT NULL REFERENCES schools(id),
  -- Who did this, kept here as well as in the audit log: the log is the
  -- narrative and this is the current state, and answering "why does this
  -- person have access to Pinnacle Bay" should not need a log search.
  granted_by_person_id  INTEGER REFERENCES people(id),
  granted_at            TEXT NOT NULL,
  -- "Covering while Ms Alvarez is on leave." Optional, and worth asking for:
  -- an access grant nobody can explain is one nobody dares remove.
  note                  TEXT
);
CREATE UNIQUE INDEX sponsor_school_grants_unique
  ON sponsor_school_grants(person_id, school_id);
CREATE INDEX sponsor_school_grants_by_school
  ON sponsor_school_grants(school_id);

-- --------------------------------------------------------------------------
-- contests
-- --------------------------------------------------------------------------

CREATE TABLE contests (
  item_id           INTEGER PRIMARY KEY REFERENCES catalog_items(id),
  key               TEXT NOT NULL UNIQUE,
  entry_kind        TEXT NOT NULL CHECK (entry_kind IN ('file','text','link')),
  entered_by        TEXT NOT NULL CHECK (entered_by IN ('delegate','chapter')),
  divisions         TEXT NOT NULL DEFAULT 'none'
                      CHECK (divisions IN ('none','level','level_grade','latin_level')),
  -- CSV of lower-case extensions, for file entries.
  accepted_types    TEXT,
  needs_title       INTEGER NOT NULL DEFAULT 0,
  min_words         INTEGER,
  max_words         INTEGER,
  -- Points lost per started hundred words outside min_words..max_words.
  words_penalty     INTEGER NOT NULL DEFAULT 0,
  max_chars         INTEGER,
  needs_translation INTEGER NOT NULL DEFAULT 0,
  -- The creator must attend to win. Publicity is the one that does not.
  must_attend       INTEGER NOT NULL DEFAULT 1,
  facets            TEXT,
  rules_md          TEXT,
  sort_order        INTEGER NOT NULL DEFAULT 0
, places INTEGER NOT NULL DEFAULT 3
  CHECK (places BETWEEN 1 AND 20));

-- --------------------------------------------------------------------------
-- contest_entries
-- --------------------------------------------------------------------------

CREATE TABLE contest_entries (
  id                INTEGER PRIMARY KEY,
  item_id           INTEGER NOT NULL REFERENCES contests(item_id),
  school_id         INTEGER NOT NULL REFERENCES schools(id),
  -- NULL for a chapter entry (Publicity).
  person_id         INTEGER REFERENCES people(id),
  division          TEXT NOT NULL,
  title             TEXT,
  body_text         TEXT,
  translation       TEXT,
  link_url          TEXT,
  -- Publicity: which of the contest's facets this portfolio includes.
  facets            TEXT,
  word_count        INTEGER,
  word_count_source TEXT CHECK (word_count_source IN ('counted','declared')),
  drive_file_id     TEXT,
  drive_folder_id   TEXT,
  original_name     TEXT,
  mime_type         TEXT,
  size_bytes        INTEGER,
  submitted_by      INTEGER NOT NULL REFERENCES people(id),
  submitted_at      TEXT NOT NULL,
  updated_at        TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_contest_entries_person
  ON contest_entries (person_id, item_id) WHERE person_id IS NOT NULL;
CREATE UNIQUE INDEX idx_contest_entries_chapter
  ON contest_entries (school_id, item_id) WHERE person_id IS NULL;
CREATE INDEX idx_contest_entries_item   ON contest_entries (item_id, division);
CREATE INDEX idx_contest_entries_school ON contest_entries (school_id, item_id);

-- --------------------------------------------------------------------------
-- contest_ballots
-- --------------------------------------------------------------------------

CREATE TABLE contest_ballots (
  id               INTEGER PRIMARY KEY,
  item_id          INTEGER NOT NULL REFERENCES contests(item_id),
  division         TEXT NOT NULL,
  facet            TEXT NOT NULL DEFAULT '',
  judge_person_id  INTEGER NOT NULL REFERENCES people(id),
  comment          TEXT,
  status           TEXT NOT NULL CHECK (status IN ('draft','submitted')),
  created_at       TEXT NOT NULL,
  updated_at       TEXT NOT NULL,
  UNIQUE (item_id, judge_person_id, division, facet)
);
CREATE INDEX idx_contest_ballots_item ON contest_ballots (item_id, status);

-- --------------------------------------------------------------------------
-- contest_ballot_places
-- --------------------------------------------------------------------------

CREATE TABLE contest_ballot_places (
  ballot_id  INTEGER NOT NULL REFERENCES contest_ballots(id) ON DELETE CASCADE,
  place      INTEGER NOT NULL CHECK (place > 0),
  entry_id   INTEGER NOT NULL REFERENCES contest_entries(id) ON DELETE CASCADE,
  PRIMARY KEY (ballot_id, place),
  UNIQUE (ballot_id, entry_id)
);
CREATE INDEX idx_contest_ballot_places_entry ON contest_ballot_places (entry_id);

-- --------------------------------------------------------------------------
-- photo_categories
-- --------------------------------------------------------------------------

CREATE TABLE photo_categories (
  id               INTEGER PRIMARY KEY,
  name             TEXT NOT NULL,
  description      TEXT,
  accepting        INTEGER NOT NULL DEFAULT 1 CHECK (accepting IN (0, 1)),
  sort_order       INTEGER NOT NULL DEFAULT 0,
  drive_folder_id  TEXT,
  drive_thumbs_id  TEXT,
  created_at       TEXT NOT NULL,
  updated_at       TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_photo_categories_name
  ON photo_categories (name COLLATE NOCASE);

-- --------------------------------------------------------------------------
-- photo_entries
-- --------------------------------------------------------------------------

CREATE TABLE photo_entries (
  id               INTEGER PRIMARY KEY,
  category_id      INTEGER NOT NULL REFERENCES photo_categories(id),
  person_id        INTEGER NOT NULL REFERENCES people(id),
  school_id        INTEGER NOT NULL REFERENCES schools(id),
  caption          TEXT,
  drive_file_id    TEXT NOT NULL,
  drive_thumb_id   TEXT,
  original_name    TEXT NOT NULL,
  mime_type        TEXT NOT NULL,
  size_bytes       INTEGER NOT NULL,
  submitted_at     TEXT NOT NULL,
  updated_at       TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_photo_entries_person
  ON photo_entries (person_id, category_id);
CREATE INDEX idx_photo_entries_category
  ON photo_entries (category_id, submitted_at);

-- --------------------------------------------------------------------------
-- role_scopes
-- --------------------------------------------------------------------------

CREATE TABLE "role_scopes" (
  role_id INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
  scope   TEXT NOT NULL CHECK (scope IN ('*','registration','academics','awards',
                                         'sponsor','delegate','chapter','judge',
                                         'activities','athletics','logistics')),
  PRIMARY KEY (role_id, scope)
);

-- --------------------------------------------------------------------------
-- olympika_events
-- --------------------------------------------------------------------------

CREATE TABLE olympika_events (
  id              INTEGER PRIMARY KEY,
  name            TEXT NOT NULL,
  description     TEXT,
  kind            TEXT NOT NULL CHECK (kind IN ('individual','team')),
  location        TEXT,
  signup_open     INTEGER NOT NULL DEFAULT 0 CHECK (signup_open IN (0, 1)),
  max_per_school  INTEGER CHECK (max_per_school IS NULL OR max_per_school >= 1),
  sort_order      INTEGER NOT NULL DEFAULT 0,
  created_at      TEXT NOT NULL,
  updated_at      TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_olympika_events_name
  ON olympika_events (name COLLATE NOCASE);

-- --------------------------------------------------------------------------
-- olympika_heats
-- --------------------------------------------------------------------------

CREATE TABLE olympika_heats (
  id          INTEGER PRIMARY KEY,
  event_id    INTEGER NOT NULL REFERENCES olympika_events(id),
  number      INTEGER NOT NULL,
  label       TEXT,
  starts_at   TEXT,
  ends_at     TEXT,
  created_at  TEXT NOT NULL,
  updated_at  TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_olympika_heats_event
  ON olympika_heats (event_id, number);

-- --------------------------------------------------------------------------
-- olympika_signups
-- --------------------------------------------------------------------------

CREATE TABLE olympika_signups (
  id             INTEGER PRIMARY KEY,
  event_id       INTEGER NOT NULL REFERENCES olympika_events(id),
  person_id      INTEGER NOT NULL REFERENCES people(id),
  school_id      INTEGER NOT NULL REFERENCES schools(id),
  heat_id        INTEGER REFERENCES olympika_heats(id),
  lane           INTEGER,
  signed_up_at   TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_olympika_signups_event
  ON olympika_signups (event_id, person_id);
CREATE INDEX idx_olympika_signups_person
  ON olympika_signups (person_id);
CREATE INDEX idx_olympika_signups_school
  ON olympika_signups (event_id, school_id);
CREATE INDEX idx_olympika_signups_heat
  ON olympika_signups (heat_id);

-- --------------------------------------------------------------------------
-- olympika_teams
-- --------------------------------------------------------------------------

CREATE TABLE olympika_teams (
  id                 INTEGER PRIMARY KEY,
  event_id           INTEGER NOT NULL REFERENCES olympika_events(id),
  school_id          INTEGER NOT NULL REFERENCES schools(id),
  captain_person_id  INTEGER REFERENCES people(id),
  name               TEXT NOT NULL,
  seed               INTEGER,
  created_at         TEXT NOT NULL,
  updated_at         TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_olympika_teams_captain
  ON olympika_teams (event_id, captain_person_id);
CREATE UNIQUE INDEX idx_olympika_teams_name
  ON olympika_teams (event_id, name COLLATE NOCASE);
CREATE INDEX idx_olympika_teams_school
  ON olympika_teams (event_id, school_id);
CREATE INDEX idx_olympika_teams_person
  ON olympika_teams (captain_person_id);

-- --------------------------------------------------------------------------
-- olympika_matches
-- --------------------------------------------------------------------------

CREATE TABLE olympika_matches (
  id          INTEGER PRIMARY KEY,
  event_id    INTEGER NOT NULL REFERENCES olympika_events(id),
  round       INTEGER NOT NULL,
  slot        INTEGER NOT NULL,
  team_a_id   INTEGER REFERENCES olympika_teams(id),
  team_b_id   INTEGER REFERENCES olympika_teams(id),
  winner_id   INTEGER REFERENCES olympika_teams(id),
  score_a     INTEGER,
  score_b     INTEGER,
  starts_at   TEXT,
  ends_at     TEXT,
  field       TEXT,
  updated_at  TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_olympika_matches_slot
  ON olympika_matches (event_id, round, slot);
CREATE INDEX idx_olympika_matches_team_a ON olympika_matches (team_a_id);
CREATE INDEX idx_olympika_matches_team_b ON olympika_matches (team_b_id);
CREATE INDEX idx_olympika_matches_winner ON olympika_matches (winner_id);

-- --------------------------------------------------------------------------
-- potluck_activities
-- --------------------------------------------------------------------------

CREATE TABLE potluck_activities (
  id          INTEGER PRIMARY KEY,
  name        TEXT NOT NULL,
  description TEXT,
  location    TEXT,
  starts_at   TEXT,
  ends_at     TEXT,
  capacity    INTEGER CHECK (capacity IS NULL OR capacity > 0),
  open        INTEGER NOT NULL DEFAULT 1 CHECK (open IN (0, 1)),
  sort_order  INTEGER NOT NULL DEFAULT 0,
  created_at  TEXT NOT NULL,
  updated_at  TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_potluck_activities_name
  ON potluck_activities (name COLLATE NOCASE);

-- --------------------------------------------------------------------------
-- potluck_signups
-- --------------------------------------------------------------------------

CREATE TABLE potluck_signups (
  person_id            INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
  activity_id          INTEGER NOT NULL REFERENCES potluck_activities(id) ON DELETE CASCADE,
  status               TEXT NOT NULL CHECK (status IN ('pending','approved','declined')),
  requested_at         TEXT NOT NULL,
  decided_at           TEXT,
  decided_by_person_id INTEGER REFERENCES people(id),
  PRIMARY KEY (person_id, activity_id)
);
CREATE INDEX idx_potluck_signups_activity ON potluck_signups (activity_id, status);

-- --------------------------------------------------------------------------
-- schedule_items
-- --------------------------------------------------------------------------

CREATE TABLE "schedule_items" (
  id                  INTEGER PRIMARY KEY,
  title               TEXT NOT NULL,
  description         TEXT,
  location            TEXT,
  starts_at           TEXT NOT NULL,
  ends_at             TEXT,
  published           INTEGER NOT NULL DEFAULT 1 CHECK (published IN (0, 1)),
  source              TEXT NOT NULL DEFAULT 'manual'
                        CHECK (source IN ('manual','olympika','potluck')),
  source_key          TEXT,
  olympika_event_id   INTEGER REFERENCES olympika_events(id),
  potluck_activity_id INTEGER REFERENCES potluck_activities(id),
  created_at          TEXT NOT NULL,
  updated_at          TEXT NOT NULL
);
CREATE INDEX idx_schedule_items_starts ON schedule_items (starts_at, id);
CREATE INDEX idx_schedule_items_event ON schedule_items (olympika_event_id);
CREATE INDEX idx_schedule_items_potluck ON schedule_items (potluck_activity_id);
CREATE UNIQUE INDEX idx_schedule_items_key
  ON schedule_items (source_key) WHERE source_key IS NOT NULL;

-- --------------------------------------------------------------------------
-- site_pages
-- --------------------------------------------------------------------------

CREATE TABLE site_pages (
  id           INTEGER PRIMARY KEY,
  slug         TEXT NOT NULL,
  title        TEXT NOT NULL,
  nav_label    TEXT NOT NULL DEFAULT '',
  show_in_nav  INTEGER NOT NULL DEFAULT 1 CHECK (show_in_nav IN (0, 1)),
  sort_order   INTEGER NOT NULL DEFAULT 0,
  doc_url      TEXT NOT NULL,
  doc_id       TEXT NOT NULL,
  html_file_id TEXT NOT NULL DEFAULT '',
  html_url     TEXT NOT NULL DEFAULT '',
  synced_at    TEXT,
  sync_error   TEXT NOT NULL DEFAULT '',
  created_at   TEXT NOT NULL,
  updated_at   TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_site_pages_slug ON site_pages (slug COLLATE NOCASE);

-- --------------------------------------------------------------------------
-- login_challenges
-- --------------------------------------------------------------------------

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
CREATE INDEX idx_login_challenges_person ON login_challenges (person_id, created_at);

-- --------------------------------------------------------------------------
-- trusted_browsers
-- --------------------------------------------------------------------------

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

-- --------------------------------------------------------------------------
-- Triggers
-- --------------------------------------------------------------------------

CREATE TRIGGER audit_log_no_delete BEFORE DELETE ON audit_log
BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END;

CREATE TRIGGER audit_log_no_update BEFORE UPDATE ON audit_log
WHEN NOT (
    OLD.id = NEW.id
    AND OLD.ts_utc = NEW.ts_utc
    AND (OLD.actor_person_id IS NEW.actor_person_id)
    AND (OLD.actor_role_snapshot IS NEW.actor_role_snapshot)
    AND (OLD.impersonator_person_id IS NEW.impersonator_person_id)
    AND OLD.action = NEW.action
    AND (OLD.entity_type IS NEW.entity_type)
    AND (OLD.entity_id IS NEW.entity_id)
    AND (OLD.school_id IS NEW.school_id)
    AND (OLD.changed_fields IS NEW.changed_fields)
    AND (OLD.value_detail IS NEW.value_detail)
    AND (OLD.request_id IS NEW.request_id)
    AND (OLD.ip_hash IS NEW.ip_hash)
    AND NEW.summary LIKE '%REDACTED%'
)
BEGIN
    SELECT RAISE(ABORT, 'audit_log is append-only');
END;
