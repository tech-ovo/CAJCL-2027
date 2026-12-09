"""Migration 006: chapters' scanned-forms folders, scan/paper ticks, the board
role, and "not attending"."""

from __future__ import annotations

import pytest

from backend import api
from backend.lib import drive, formsfolder

from .helpers import Fixture


@pytest.fixture
def fx(tmp_path, monkeypatch):
    with Fixture(tmp_path) as f:
        monkeypatch.setattr(api, "_db", f.db)
        local = drive.LocalDrive(str(tmp_path / "drive"))
        drive.use(local)
        f.drive = local
        yield f
        drive.use(None)


@pytest.fixture
def client(fx):
    from fastapi.testclient import TestClient
    with TestClient(api.app, raise_server_exceptions=False) as client:
        yield client


def as_(fx, who):
    return {"Authorization": f"Bearer {fx.sign_in(who)}"}


def test_folder_name_has_number_level_and_city():
    assert formsfolder.folder_name({"number": 17, "name": "University High School",
                                    "level": "HS", "city": "Irvine"}) \
        == "17 — University High School [HS] — Irvine"
    assert formsfolder.folder_name({"number": 3, "name": "Rival", "level": "MS",
                                    "city": None}) == "03 — Rival [MS]"


def test_a_new_chapter_gets_a_shared_folder_and_failures_are_named(fx, client):
    response = client.post("/admin/schools", headers=as_(fx, "chair"), json={
        "name": "Folder High School", "level": "HS", "city": "Irvine",
        "sponsors": [
            {"first_name": "Ada", "last_name": "Ok", "email": "ada@example.edu"},
            {"first_name": "John", "last_name": "Doe", "email": "john@nogoogle.test"},
        ]})
    assert response.status_code == 200, response.text
    body = response.json()
    folder = body["forms_folder"]
    assert folder["folder_id"] and folder["url"]
    assert [s["email"] for s in folder["shared"]] == ["ada@example.edu"]
    assert folder["failed"][0]["name"] == "John Doe"
    assert "could not be shared with John Doe" in body["email"]["body"]
    assert folder["url"] in body["email"]["body"]
    assert fx.drive.shared_with(folder["folder_id"]) == ["ada@example.edu"]

    report = client.get("/admin/forms-folders", headers=as_(fx, "chair")).json()
    row = next(r for r in report["chapters"] if r["name"] == "Folder High School")
    assert row["files"] == 0
    assert row["failed"][0]["email"] == "john@nogoogle.test"


def test_a_cancelled_sponsor_loses_access(fx, client):
    first = formsfolder.sync(fx.db, fx.uni_id)
    assert first["shared"]
    headers = as_(fx, "chair")
    assert client.post(f"/sponsor/people/{fx.uni_sponsor_id}/cancel",
                       headers=headers).status_code == 200
    assert fx.drive.shared_with(first["folder_id"]) == []


def test_only_chairs_tick_forms_and_scans_count_for_completion(fx, client):
    sponsor = as_(fx, "uni_sponsor")
    refused = client.post("/sponsor/paper-forms", headers=sponsor, json={
        "person_id": fx.delegate_id, "form_type": "student_waiver", "received": True})
    assert refused.status_code == 403

    chair = as_(fx, "chair")
    done = client.post("/admin/paper-forms", headers=chair, json={
        "person_ids": [fx.delegate_id, fx.chaperone_id], "form_type": "medical",
        "kind": "paper", "received": True})
    assert done.status_code == 200, done.text
    assert done.json()["marked"] == 2
    roster = client.get(f"/sponsor/roster?school_id={fx.uni_id}", headers=chair).json()
    row = next(p for p in roster["people"] if p["id"] == fx.delegate_id)
    assert row["medical_paper"] == 1 and row["medical_received"] == 0

    # A waiver for adults only is refused in words, not a 500.
    adults = client.post("/admin/paper-forms", headers=chair, json={
        "person_ids": [fx.chaperone_id], "form_type": "student_waiver",
        "kind": "scan", "received": True})
    assert adults.status_code in (400, 422), adults.text
    assert "Adults have no waiver" in adults.text


def test_a_board_member_sees_counts_and_posts_announcements(fx, client):
    with fx.db.tx() as tx:
        role = tx.one("roles.by_key", ("board",))
        tx.run("people.grant_role", (fx.delegate_id, role["id"], fx.admin_id,
                                     "2026-12-08T00:00:00Z"))
        tx.audit("person.roles", "Test: board role.")
    headers = as_(fx, "delegate")
    counts = client.get("/board/signups", headers=headers)
    assert counts.status_code == 200, counts.text
    assert "first_name" not in str(counts.json())
    posted = client.post("/admin/announcements", headers=headers,
                         json={"body_md": "Hello from the board"})
    assert posted.status_code == 200, posted.text
    # Still no roster.
    assert client.get(f"/sponsor/roster?school_id={fx.other_id}",
                      headers=headers).status_code == 403


def test_not_attending_leaves_every_count(fx, client):
    before = fx.stats_for(fx.uni_id)
    admin = as_(fx, "admin")
    out = client.post(f"/admin/people/{fx.chaperone_id}/attending", headers=admin,
                      json={"attending": False})
    assert out.status_code == 200, out.text
    after = fx.stats_for(fx.uni_id)
    assert after["adults_active"] == before["adults_active"] - 1


def test_impersonation_takes_the_printed_person_number(fx, client):
    with fx.db.read() as tx:
        person = tx.one("people.get", (fx.delegate_id,))
        school = tx.one("schools.get", (person["school_id"],))
    printed = f"{school['number']:02d}{person['school_seq']:03d}"
    with fx.db.read() as tx:
        assert api._person_from_number(tx, printed) == fx.delegate_id
        assert api._person_from_number(tx, str(fx.delegate_id)) == fx.delegate_id


def test_error_messages_are_sentences():
    assert api.sentence("no such person") == "No such person."
    assert api.sentence("Already fine.") == "Already fine."
