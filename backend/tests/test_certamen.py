"""The Certamen practice arena: a signed-in page, chapter points, no accounts
of its own."""

from __future__ import annotations

import pytest

from backend import api
from backend.lib import certamen_db

from .helpers import Fixture


@pytest.fixture
def fx(tmp_path, monkeypatch):
    monkeypatch.setenv("TURSO_CERTAMEN_DATABASE_URL", str(tmp_path / "arena.db"))
    monkeypatch.delenv("TURSO_CERTAMEN_AUTH_TOKEN", raising=False)
    certamen_db._reset_connection()
    certamen_db._schema_initialized = False
    with Fixture(tmp_path) as f:
        monkeypatch.setattr(api, "_db", f.db)
        yield f
    certamen_db._reset_connection()
    certamen_db._schema_initialized = False


@pytest.fixture
def client(fx):
    from fastapi.testclient import TestClient
    with TestClient(api.app, raise_server_exceptions=False) as c:
        yield c


def as_(fx, key):
    return {"Authorization": f"Bearer {fx.sign_in(key)}"}


def submit_sheet(client, fx, key="delegate"):
    sheet = client.get("/me/activity-sheet", headers=as_(fx, key)).json()
    tests = [c for c in sheet["catalog"] if c["name"] == "Academic Testing"][0]
    first = [i["id"] for i in tests["items"] if i["eligible_now"]][:1]
    response = client.put("/me/activity-sheet", headers=as_(fx, key), json={
        "grade": 10, "latin_level": "HS-2", "meal": "regular", "selected": first})
    assert response.status_code == 200, response.text


# --- who may play ---------------------------------------------------------------

def test_the_arena_waits_for_the_activity_sheet(fx, client):
    home = client.get("/me/certamen", headers=as_(fx, "delegate")).json()
    assert home["can_play"] is False
    assert "Activity Sheet" in home["reason"]
    refused = client.get("/me/certamen/question", headers=as_(fx, "delegate"))
    assert refused.status_code == 422


def test_a_delegate_with_a_sheet_can_play(fx, client):
    submit_sheet(client, fx)
    assert client.get("/me/certamen", headers=as_(fx, "delegate")).json()["can_play"]
    question = client.get("/me/certamen/question", headers=as_(fx, "delegate")).json()
    assert question["tossup"]
    assert "answers" not in question, "the answer is never sent before answering"


def test_adults_cannot_play(fx, client):
    assert client.get("/me/certamen/question",
                      headers=as_(fx, "chaperone")).status_code == 403


def test_there_are_no_unauthenticated_arena_routes(client):
    for path in ("/certamen/questions", "/certamen/leaderboard", "/certamen/login"):
        assert client.get(path).status_code in (404, 405)


# --- answering and points ---------------------------------------------------------

def a_question():
    certamen_db.import_questions([{
        "id": "t-1", "category": "mythology", "difficulty": "novice",
        "tossup": "Who carried the sky for Atlas?", "answers": ["Hercules", "Heracles"]}])
    return "t-1"


def test_a_right_answer_is_one_point_for_the_chapter_once(fx, client):
    submit_sheet(client, fx)
    qid = a_question()
    headers = as_(fx, "delegate")
    first = client.post("/me/certamen/answer", headers=headers,
                        json={"question_id": qid, "answer": "hercules"}).json()
    assert first["correct"] and first["earned"]
    again = client.post("/me/certamen/answer", headers=headers,
                        json={"question_id": qid, "answer": "Hēracles"}).json()
    assert again["correct"] and not again["earned"], "once per question per person"
    board = client.get("/me/certamen", headers=headers).json()["leaderboard"]
    uni = [row for row in board if row["chapter"] == "University High School"][0]
    assert uni["correct"] == 1 and uni["players"] == 1 and uni["rank"] == 1


def test_a_wrong_answer_or_a_pass_reveals_the_answer(fx, client):
    submit_sheet(client, fx)
    qid = a_question()
    out = client.post("/me/certamen/answer", headers=as_(fx, "delegate"),
                      json={"question_id": qid, "answer": ""}).json()
    assert out["correct"] is False
    assert "Hercules" in out["answers"]
    assert out["me"] == {"answered": 1, "correct": 0}


def test_the_leaderboard_names_chapters_not_players(fx, client):
    submit_sheet(client, fx)
    a_question()
    client.post("/me/certamen/answer", headers=as_(fx, "delegate"),
                json={"question_id": "t-1", "answer": "Hercules"})
    home = client.get("/me/certamen", headers=as_(fx, "delegate")).json()
    # Only the player's own first name comes back, for the header.
    text = str(home["leaderboard"])
    assert "Dana" not in text and "Delegate" not in text
    assert home["first_name"] and home["chapter"]


def test_redaction_removes_the_points(fx, client):
    submit_sheet(client, fx)
    a_question()
    client.post("/me/certamen/answer", headers=as_(fx, "delegate"),
                json={"question_id": "t-1", "answer": "Hercules"})
    client.post(f"/sponsor/people/{fx.delegate_id}/redact", json={},
                headers=as_(fx, "uni_sponsor"))
    assert certamen_db.chapter_totals() == []


# --- the checker ---------------------------------------------------------------------

@pytest.mark.parametrize("given, accepted, ok", [
    ("amō", ["amo"], True),
    ("the Aeneid", ["Aeneid"], True),
    ("Caesar", ["Julius Caesar"], True),
    ("Jul", ["Julius Caesar"], False),
    ("III", ["3"], True),
    ("tertius", ["third"], True),
    ("Odysseus", ["Ulysses"], False),
    ("", ["anything"], False),
])
def test_the_answer_checker_is_generous_but_not_silly(given, accepted, ok):
    assert certamen_db.check_answer(given, accepted) is ok


def test_a_random_question_never_reads_the_whole_bank(fx):
    """It seeks on rowid; ORDER BY RANDOM() would read all 370,000 rows."""
    import inspect
    source = inspect.getsource(certamen_db.next_question)
    assert "RANDOM()" not in source.upper()
    assert certamen_db.next_question()["tossup"]


# --- a bank imported by hand ------------------------------------------------------

def test_a_bank_imported_by_csv_is_repaired_on_first_use(tmp_path, monkeypatch):
    """The live bank came from Turso's CSV import: the answers column was named
    `answers_(json)`, power_mark_index was missing, and id had no index. Every
    answer failed with "no such column: answers" (December 2026)."""
    import sqlite3
    path = tmp_path / "imported.db"
    conn = sqlite3.connect(path)
    conn.execute('CREATE TABLE "certamen_questions" (`id` text, `category` text, '
                 '`difficulty` text, `tossup` text, `answers_(json)` json, '
                 '`explanation` text, `source` integer)')
    conn.execute("INSERT INTO certamen_questions VALUES "
                 "('q1', 'Mythology', 'Novice', 'Who was king of the gods?', "
                 "'[\"Jupiter\", \"Zeus\"]', NULL, NULL)")
    conn.commit()
    conn.close()
    monkeypatch.setenv("TURSO_CERTAMEN_DATABASE_URL", str(path))
    certamen_db._reset_connection()
    certamen_db._schema_initialized = False
    try:
        question = certamen_db.question("q1")
        assert question["answers"] == ["Jupiter", "Zeus"]
        assert certamen_db.check_answer("zeus", question["answers"])
        plan = " ".join(str(r) for r in certamen_db.query(
            "EXPLAIN QUERY PLAN SELECT answers FROM certamen_questions WHERE id = 'q1'")[0].values())
        assert "idx_certamen_questions_id" in plan
    finally:
        certamen_db._reset_connection()
        certamen_db._schema_initialized = False
