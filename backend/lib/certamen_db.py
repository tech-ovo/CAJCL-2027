"""The Certamen practice arena's own database.

The question bank (about 370,000 tossups) lives in a SEPARATE Turso database
(TURSO_CERTAMEN_DATABASE_URL / TURSO_CERTAMEN_AUTH_TOKEN in the `cajcl-2027`
Modal secret), so practising can never use up the registration database's
read quota. Locally, and in tests, it falls back to a SQLite file.

Nobody signs in HERE. The arena is a page of the convention site
(`#/certamen`); the site's own session says who is answering, and this
database stores only their numbers:

    certamen_questions   the bank (imported by scripts/import_certamen_questions.py)
    arena_scores         one row per delegate: person id, chapter id, answered, correct
    arena_solved         which questions a delegate has already got right, so a
                         question counts toward the chapter once per person

No names, no free text, nothing a student typed. Names come from the main
database when the leaderboard is drawn, by id.

READS ARE CHEAP BY DESIGN. A random question is a seek on rowid (`rowid >= ?
LIMIT 1`), never ORDER BY RANDOM(), which would read the whole bank on every
question. The leaderboard reads arena_scores, one row per player.
"""

from __future__ import annotations

import json
import os
import random
import re
import sqlite3
import threading
import unicodedata
from pathlib import Path
from typing import Any

REMOTE_SCHEMES = ("libsql://", "https://", "http://")
_HEADER_SAFE = re.compile(r"^[\x20-\x7e]*$")

_tls = threading.local()
_schema_initialized = False
_init_lock = threading.Lock()

INITIAL_QUESTIONS_PATH = Path(__file__).resolve().parent / "certamen_initial_questions.json"

CATEGORIES = ("grammar", "mythology", "history", "culture", "literature")
DIFFICULTIES = ("novice", "intermediate", "advanced")


# ---------------------------------------------------------------------------
# Connection
# ---------------------------------------------------------------------------

def _clean_credential(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if _HEADER_SAFE.match(cleaned) else None


def get_certamen_db_config() -> tuple[str, str | None, bool]:
    url = os.environ.get("TURSO_CERTAMEN_DATABASE_URL")
    token = os.environ.get("TURSO_CERTAMEN_AUTH_TOKEN")
    if url:
        cleaned_url = url.strip()
        is_remote = any(cleaned_url.startswith(s) for s in REMOTE_SCHEMES)
        return cleaned_url, _clean_credential(token), is_remote
    return "certamen.db", None, False


def _get_connection():
    if not hasattr(_tls, "conn") or _tls.conn is None:
        url, token, is_remote = get_certamen_db_config()
        if is_remote:
            import libsql
            _tls.conn = libsql.connect(url, auth_token=token or "", isolation_level=None)
        else:
            local_path = url[5:] if url.startswith("file:") else url
            conn = sqlite3.connect(local_path, timeout=10.0, check_same_thread=False,
                                   isolation_level=None)
            conn.execute("PRAGMA journal_mode = WAL")
            _tls.conn = conn
    return _tls.conn


def _reset_connection():
    if hasattr(_tls, "conn") and _tls.conn is not None:
        try:
            _tls.conn.close()
        except Exception:
            pass
        _tls.conn = None


def _run(sql: str, params: tuple = ()):
    try:
        return _get_connection().execute(sql, params)
    except Exception:
        _reset_connection()            # one retry on a fresh connection
        return _get_connection().execute(sql, params)


def query(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    cursor = _run(sql, params)
    cols = [c[0] for c in (cursor.description or ())]
    return [dict(zip(cols, row)) for row in (cursor.fetchall() or ())] if cols else []


def execute(sql: str, params: tuple = ()) -> int:
    return _run(sql, params).rowcount


def _repair_bank(conn) -> None:
    """Bring a bank imported by hand up to the shape this module reads.

    The live bank was loaded with Turso's CSV import, which named the answers
    column `answers_(json)`, left out power_mark_index, and made no index on
    id. Every answer then failed ("no such column: answers"), and looking a
    question up by id read all ~370,000 rows. Each step checks first, so this
    costs one PRAGMA on a bank that is already right."""
    columns = {row[1] for row in conn.execute(
        "PRAGMA table_info(certamen_questions)").fetchall()}
    if "answers" not in columns and "answers_(json)" in columns:
        conn.execute('ALTER TABLE certamen_questions '
                     'RENAME COLUMN "answers_(json)" TO answers')
    if "power_mark_index" not in columns:
        conn.execute("ALTER TABLE certamen_questions ADD COLUMN power_mark_index INTEGER")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_certamen_questions_id "
                 "ON certamen_questions (id)")


def init_schema():
    global _schema_initialized
    if _schema_initialized:
        return
    with _init_lock:
        if _schema_initialized:
            return
        conn = _get_connection()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS certamen_questions (
                id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                tossup TEXT NOT NULL,
                answers TEXT NOT NULL,
                explanation TEXT,
                source TEXT,
                power_mark_index INTEGER
            )""")
        _repair_bank(conn)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS arena_scores (
                person_id INTEGER PRIMARY KEY,
                school_id INTEGER NOT NULL,
                answered  INTEGER NOT NULL DEFAULT 0,
                correct   INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            )""")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS arena_solved (
                person_id   INTEGER NOT NULL,
                question_id TEXT NOT NULL,
                PRIMARY KEY (person_id, question_id)
            )""")
        try:
            count = conn.execute("SELECT COUNT(*) FROM certamen_questions LIMIT 1").fetchone()[0]
            if count == 0 and INITIAL_QUESTIONS_PATH.exists():
                with open(INITIAL_QUESTIONS_PATH, "r", encoding="utf-8") as f:
                    import_questions(json.load(f), _skip_init=True)
        except Exception as err:
            print(f"[certamen_db] Warning during auto-seed: {err}")
        _schema_initialized = True


def ping() -> dict[str, Any]:
    try:
        init_schema()
        top = query("SELECT MAX(rowid) AS n FROM certamen_questions")
        count = (top[0]["n"] if top else 0) or 0
        _, _, is_remote = get_certamen_db_config()
        return {"success": True, "count": count, "is_remote": is_remote}
    except Exception as err:
        return {"success": False, "count": 0, "is_remote": False, "error": str(err)}


# ---------------------------------------------------------------------------
# Questions
# ---------------------------------------------------------------------------

def _answers(raw) -> list[str]:
    try:
        value = json.loads(raw)
        if isinstance(value, list):
            return [str(a) for a in value]
    except Exception:
        pass
    return [a.strip() for a in str(raw or "").split(",") if a.strip()]


def next_question(category: str | None = None,
                  difficulty: str | None = None) -> dict[str, Any] | None:
    """A random tossup, WITHOUT its answers. Two indexed seeks at most."""
    init_schema()
    top = query("SELECT MAX(rowid) AS n FROM certamen_questions")
    highest = (top[0]["n"] if top else 0) or 0
    if not highest:
        return None
    conditions, args = ["rowid >= ?"], []
    if category in CATEGORIES:
        conditions.append("category = ?")
        args.append(category)
    if difficulty in DIFFICULTIES:
        conditions.append("difficulty = ?")
        args.append(difficulty)
    sql = (f"SELECT id, category, difficulty, tossup FROM certamen_questions "
           f"WHERE {' AND '.join(conditions)} ORDER BY rowid LIMIT 1")
    start = random.randint(1, highest)
    rows = query(sql, (start, *args))
    if not rows:                       # ran off the end: wrap round once
        rows = query(sql, (1, *args))
    return rows[0] if rows else None


def question(question_id: str) -> dict[str, Any] | None:
    init_schema()
    rows = query("SELECT id, category, difficulty, tossup, answers, explanation "
                 "FROM certamen_questions WHERE id = ?", (question_id,))
    if not rows:
        return None
    row = rows[0]
    row["answers"] = _answers(row["answers"])
    return row


def import_questions(questions: list[dict[str, Any]], replace: bool = False,
                     _skip_init: bool = False) -> dict[str, Any]:
    if not _skip_init:
        init_schema()
    conn = _get_connection()
    if replace:
        conn.execute("DELETE FROM certamen_questions")
    rows = [(q["id"], q["category"], q["difficulty"], q["tossup"],
             json.dumps(q.get("answers", [])), q.get("explanation"),
             q.get("source"), q.get("powerMarkIndex")) for q in questions]
    if rows:
        conn.executemany(
            "INSERT OR REPLACE INTO certamen_questions (id, category, difficulty, "
            "tossup, answers, explanation, source, power_mark_index) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)
    return {"success": True, "imported": len(rows)}


# ---------------------------------------------------------------------------
# Checking an answer (ported from the old arena's answerChecker.ts)
# ---------------------------------------------------------------------------

_NUMBERS = {
    "1": ["first", "one", "i", "primus", "prima", "primum", "unus", "una", "unum"],
    "2": ["second", "two", "ii", "secundus", "secunda", "secundum", "duo", "duae"],
    "3": ["third", "three", "iii", "tertius", "tertia", "tertium", "tres", "tria"],
    "4": ["fourth", "four", "iv", "quartus", "quarta", "quartum", "quattuor"],
    "5": ["fifth", "five", "v", "quintus", "quinta", "quintum", "quinque"],
    "6": ["sixth", "six", "vi", "sextus", "sexta", "sextum", "sex"],
    "7": ["seventh", "seven", "vii", "septimus", "septima", "septimum", "septem"],
    "8": ["eighth", "eight", "viii", "octavus", "octava", "octavum", "octo"],
    "9": ["ninth", "nine", "ix", "nonus", "nona", "nonum", "novem"],
    "10": ["tenth", "ten", "x", "decimus", "decima", "decimum", "decem"],
}


def normalize(text: str) -> str:
    """Lower case, no macrons, æ/œ spelled out, punctuation to spaces."""
    text = unicodedata.normalize("NFD", (text or "").lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("æ", "ae").replace("œ", "oe")
    text = re.sub(r"[^\w\s]|_", " ", text)
    return " ".join(text.split())


def _strip_fillers(text: str) -> str:
    for filler in ("the ", "a ", "an ", "to "):
        if text.startswith(filler):
            text = text[len(filler):].strip()
    return text


def check_answer(given: str, accepted: list[str]) -> bool:
    """Generous, like a friendly moderator: the answer counts if it equals an
    accepted answer, contains one, or is a whole word of one (4+ letters,
    "Caesar" for "Julius Caesar"); numbers match their words."""
    user = normalize(given)
    if not user:
        return False
    user_bare = _strip_fillers(user)
    for answer in accepted:
        want = normalize(answer)
        if not want:
            continue
        want_bare = _strip_fillers(want)
        if user in (want, ) or user_bare == want_bare:
            return True
        if want in user or (want_bare and want_bare in user):
            return True
        if len(user) >= 4 and want.find(user) >= 0 and (
                user in want.split(" ") or user_bare in want.split(" ")):
            return True
        for digit, words in _NUMBERS.items():
            if (want == digit or want in words) and (user == digit or user in words):
                return True
    return False


# ---------------------------------------------------------------------------
# Scores
# ---------------------------------------------------------------------------

def record(person_id: int, school_id: int, question_id: str, correct: bool,
           now: str) -> bool:
    """Count one answer. Returns True when it earned a point: right, and a
    question this person had not already got right."""
    init_schema()
    earned = False
    if correct:
        earned = execute("INSERT OR IGNORE INTO arena_solved (person_id, question_id) "
                         "VALUES (?, ?)", (person_id, question_id)) > 0
    execute("""INSERT INTO arena_scores (person_id, school_id, answered, correct, updated_at)
               VALUES (?, ?, 1, ?, ?)
               ON CONFLICT (person_id) DO UPDATE SET
                 school_id = excluded.school_id,
                 answered = answered + 1,
                 correct = correct + excluded.correct,
                 updated_at = excluded.updated_at""",
            (person_id, school_id, 1 if earned else 0, now))
    return earned


def my_score(person_id: int) -> dict[str, int]:
    init_schema()
    rows = query("SELECT answered, correct FROM arena_scores WHERE person_id = ?",
                 (person_id,))
    return rows[0] if rows else {"answered": 0, "correct": 0}


def chapter_totals() -> list[dict[str, Any]]:
    """Per chapter: points (questions got right, each once per person), players."""
    init_schema()
    return query("""SELECT school_id, SUM(correct) AS correct, SUM(answered) AS answered,
                           COUNT(*) AS players
                    FROM arena_scores GROUP BY school_id""")


def forget_person(person_id: int) -> None:
    """Redaction: their points leave their chapter's total."""
    init_schema()
    execute("DELETE FROM arena_scores WHERE person_id = ?", (person_id,))
    execute("DELETE FROM arena_solved WHERE person_id = ?", (person_id,))


def drop_legacy_tables() -> list[str]:
    """The old arena's own accounts (usernames, plaintext PINs, free-text
    chapters) and its attempt log. Nothing reads them any more."""
    init_schema()
    dropped = []
    for table in ("certamen_users", "certamen_attempts"):
        execute(f"DROP TABLE IF EXISTS {table}")
        dropped.append(table)
    return dropped
