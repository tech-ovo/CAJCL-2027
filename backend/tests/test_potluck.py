"""The activities potluck: the chair's list, a chapter's sign-ups (by its
sponsor or chapter leader), the cap, overlaps, the master schedule, and
erasure.
"""

from __future__ import annotations

import pytest

from backend import api
from backend.lib import potluck
from backend.lib.catalog import ValidationError

from .helpers import Fixture


@pytest.fixture
def fx(tmp_path, monkeypatch):
    with Fixture(tmp_path) as f:
        monkeypatch.setattr(api, "_db", f.db)
        with f.db.tx() as tx:
            f.activities_id = f._person(
                tx, "activities", f.board_id, person_type="adult", adult_type="other",
                first="Ace", last="Activities", role="activities_chair",
                email="act@example.org")
            tx.audit("person.create", "Test fixture added an Activities chair.")
        yield f


@pytest.fixture
def client(fx):
    from fastapi.testclient import TestClient
    with TestClient(api.app, raise_server_exceptions=False) as client:
        yield client


def as_(fx, who):
    return {"Authorization": f"Bearer {fx.sign_in(who)}"}


def make(client, fx, name="Face painting", **extra):
    body = {"name": name, "description": "Paint faces.", **extra}
    response = client.post("/admin/potluck", headers=as_(fx, "activities"), json=body)
    assert response.status_code == 200, response.text
    return response.json()["activity"]


def save(client, headers, ids, school_id=None):
    body = {"activity_ids": ids}
    if school_id:
        body["school_id"] = school_id
    return client.put("/sponsor/potluck", headers=headers, json=body)


def signed_up(client, headers):
    return client.get("/sponsor/potluck", headers=headers).json()["selected"]


def make_leader(client, fx):
    response = client.post(f"/sponsor/people/{fx.delegate_id}/chapter-leader",
                           headers=as_(fx, "uni_sponsor"), json={"granted": True})
    assert response.status_code == 200, response.text


# ---------------------------------------------------------------------------
# The chair's activities
# ---------------------------------------------------------------------------

def test_the_chair_adds_an_activity_and_sponsors_see_it(fx, client):
    activity = make(client, fx, location="Quad", capacity=3)
    assert activity["capacity"] == 3 and activity["open"] is True

    view = client.get("/sponsor/potluck", headers=as_(fx, "uni_sponsor")).json()
    assert [a["name"] for a in view["activities"]] == ["Face painting"]
    assert view["selected"] == []

    # Not on anybody's own sheet any more (migration 008).
    sheet = client.get("/me/activity-sheet", headers=as_(fx, "delegate")).json()
    assert "potluck" not in sheet
    adult = client.get("/me/adult-sheet", headers=as_(fx, "chaperone")).json()
    assert "potluck" not in adult


def test_two_activities_cannot_share_a_name(fx, client):
    make(client, fx)
    again = client.post("/admin/potluck", headers=as_(fx, "activities"),
                        json={"name": "face PAINTING"})
    assert again.status_code == 422
    assert "already an activity" in again.json()["error"]


def test_activity_rules_are_checked():
    for bad in ({"name": ""}, {"name": "x", "capacity": 0}, {"name": "x", "capacity": "two"},
                {"name": "x", "date": "2027-03-12", "start": "10:00", "end": "09:00"},
                {"name": "x", "date": "2027-03-12"}):
        with pytest.raises(ValidationError):
            potluck.check_activity(bad)
    fields = potluck.check_activity({"name": "  Sand  art ", "capacity": ""})
    assert fields["name"] == "Sand art" and fields["capacity"] is None
    assert fields["starts_at"] is None


# ---------------------------------------------------------------------------
# A chapter's sign-ups
# ---------------------------------------------------------------------------

def test_a_sponsor_signs_the_chapter_up_and_the_chair_sees_it(fx, client):
    activity = make(client, fx)
    response = save(client, as_(fx, "uni_sponsor"), [activity["id"]])
    assert response.status_code == 200, response.text
    assert signed_up(client, as_(fx, "uni_sponsor")) == [activity["id"]]

    chair = client.get("/admin/potluck", headers=as_(fx, "activities")).json()
    chapters = chair["activities"][0]["chapters"]
    assert [c["school_name"] for c in chapters] == ["University High School"]
    assert "Sam Sponsor" in chapters[0]["sponsors"]
    assert chair["activities"][0]["taken"] == 1

    # Unticking withdraws.
    save(client, as_(fx, "uni_sponsor"), [])
    assert signed_up(client, as_(fx, "uni_sponsor")) == []


def test_a_chapter_leader_can_sign_up_but_an_ordinary_delegate_cannot(fx, client):
    activity = make(client, fx)
    refused = save(client, as_(fx, "delegate"), [activity["id"]])
    assert refused.status_code == 403

    make_leader(client, fx)
    allowed = save(client, as_(fx, "delegate"), [activity["id"]])
    assert allowed.status_code == 200, allowed.text
    assert signed_up(client, as_(fx, "uni_sponsor")) == [activity["id"]]


def test_a_chaperone_cannot_sign_up(fx, client):
    activity = make(client, fx)
    assert save(client, as_(fx, "chaperone"), [activity["id"]]).status_code == 403


def test_a_sponsor_cannot_sign_up_another_chapter(fx, client):
    activity = make(client, fx)
    response = save(client, as_(fx, "uni_sponsor"), [activity["id"]],
                    school_id=fx.other_id)
    assert response.status_code == 403


def test_a_full_activity_takes_no_more_chapters(fx, client):
    activity = make(client, fx, capacity=1)
    assert save(client, as_(fx, "uni_sponsor"), [activity["id"]]).status_code == 200
    full = save(client, as_(fx, "other_sponsor"), [activity["id"]])
    assert full.status_code == 422
    assert "all the chapters" in full.json()["error"]
    # The chapter already in keeps its place when it saves again.
    assert save(client, as_(fx, "uni_sponsor"), [activity["id"]]).status_code == 200


def test_a_closed_activity_takes_no_new_chapters_but_keeps_the_old(fx, client):
    activity = make(client, fx)
    save(client, as_(fx, "uni_sponsor"), [activity["id"]])
    client.patch(f"/admin/potluck/{activity['id']}", headers=as_(fx, "activities"),
                 json={"open": False})
    refused = save(client, as_(fx, "other_sponsor"), [activity["id"]])
    assert refused.status_code == 422 and "not taking" in refused.json()["error"]
    view = client.get("/sponsor/potluck", headers=as_(fx, "uni_sponsor")).json()
    assert view["selected"] == [activity["id"]]


def test_overlapping_sign_ups_warn_but_save(fx, client):
    first = make(client, fx, "Face painting", date="2027-03-12", start="10:00", end="11:00")
    second = make(client, fx, "Sand art", date="2027-03-12", start="10:30", end="11:30")
    third = make(client, fx, "Bubbles", date="2027-03-12", start="11:00", end="12:00")
    sponsor = as_(fx, "uni_sponsor")

    response = save(client, sponsor, [first["id"], second["id"]])
    assert response.status_code == 200
    assert any("Face painting" in w and "Sand art" in w
               for w in response.json()["warnings"])

    # Back to back is not an overlap.
    back_to_back = save(client, sponsor, [first["id"], third["id"]])
    assert not [w for w in back_to_back.json()["warnings"] if "same time" in w]


# ---------------------------------------------------------------------------
# The master schedule
# ---------------------------------------------------------------------------

def schedule_rows(client):
    return client.get("/public/schedule").json()["items"]


def test_an_activity_with_a_time_is_on_the_schedule_and_follows_it(fx, client):
    assert schedule_rows(client) == []
    activity = make(client, fx, location="Quad",
                    date="2027-03-12", start="10:00", end="11:00")
    rows = schedule_rows(client)
    assert [(r["title"], r["source"], r["location"], r["start"]) for r in rows] == [
        ("Face painting", "potluck", "Quad", "10:00")]

    client.patch(f"/admin/potluck/{activity['id']}", headers=as_(fx, "activities"),
                 json={"name": "Face art", "start": "10:15"})
    rows = schedule_rows(client)
    assert [(r["title"], r["start"]) for r in rows] == [("Face art", "10:15")]


    # Taking the time away takes it off.
    client.patch(f"/admin/potluck/{activity['id']}", headers=as_(fx, "activities"),
                 json={"date": "", "start": "", "end": ""})
    assert schedule_rows(client) == []


def test_an_activity_without_a_time_is_not_on_the_schedule(fx, client):
    make(client, fx)
    assert schedule_rows(client) == []


def test_the_logistics_chair_cannot_edit_a_potluck_row(fx, client):
    with fx.db.tx() as tx:
        fx._person(tx, "logistics", fx.board_id, person_type="adult",
                   adult_type="other", first="Lo", last="Gistics",
                   role="logistics_chair", email="lo@example.org")
        tx.audit("person.create", "Test fixture added a Logistics chair.")
    make(client, fx, date="2027-03-12", start="10:00")
    item = client.get("/admin/schedule", headers=as_(fx, "logistics")).json()["items"][0]
    assert item["editable"] is False
    response = client.patch(f"/admin/schedule/{item['id']}",
                            headers=as_(fx, "logistics"), json={"title": "Mine"})
    assert response.status_code == 422 and "potluck" in response.json()["error"].lower()


def test_deleting_an_activity_removes_its_sign_ups_and_schedule_row(fx, client):
    activity = make(client, fx, date="2027-03-12", start="10:00")
    save(client, as_(fx, "uni_sponsor"), [activity["id"]])
    response = client.delete(f"/admin/potluck/{activity['id']}",
                             headers=as_(fx, "activities"))
    assert response.status_code == 200
    assert schedule_rows(client) == []
    assert client.get("/sponsor/potluck", headers=as_(fx, "uni_sponsor")
                      ).json()["activities"] == []


# ---------------------------------------------------------------------------
# Erasure
# ---------------------------------------------------------------------------

def test_redacting_the_person_who_signed_up_keeps_the_chapters_sign_up(fx, client):
    activity = make(client, fx)
    make_leader(client, fx)
    save(client, as_(fx, "delegate"), [activity["id"]])
    response = client.post(f"/sponsor/people/{fx.delegate_id}/redact",
                           headers=as_(fx, "uni_sponsor"), json={})
    assert response.status_code == 200, response.text
    with fx.db.read() as tx:
        rows = tx.all("potluck.signups_for_school", (fx.uni_id,))
    assert [(r["activity_id"], r["signed_up_by_person_id"]) for r in rows] == [
        (activity["id"], None)]
