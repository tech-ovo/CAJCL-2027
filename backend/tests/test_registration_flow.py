"""The registration process as the 2027 Convention Book describes it.

Chapter creation by a Registration Chair (name, level, optional city, and each
sponsor's name, email and optional phone), the welcome email the chair sends by
hand, adults joining with the join code, a pending person withdrawing, the
grade/Latin-level lock, the new-school percentage discount, SCL never billed,
the phone lookup, and the payment-received draft.
"""

from __future__ import annotations

import pytest

from backend import api

from .helpers import Fixture, redeem_http


@pytest.fixture
def fx(tmp_path, monkeypatch):
    with Fixture(tmp_path) as f:
        monkeypatch.setattr(api, "_db", f.db)
        yield f


@pytest.fixture
def client(fx):
    from fastapi.testclient import TestClient
    with TestClient(api.app, raise_server_exceptions=False) as c:
        yield c


def as_(fx, key):
    return {"Authorization": f"Bearer {fx.sign_in(key)}"}


def new_chapter(client, fx, **extra):
    body = {"name": "Brand New High School", "level": "HS",
            "sponsors": [
                {"first_name": "Nia", "last_name": "Okafor",
                 "email": "Nia@Example.edu", "phone": "714-555-0123"},
                {"first_name": "Leo", "last_name": "Marsh",
                 "email": "leo@example.edu"}]}
    body.update(extra)
    return client.post("/admin/schools", json=body, headers=as_(fx, "chair"))


# --- creating a chapter -------------------------------------------------------

def test_a_chair_creates_a_chapter_and_its_sponsors_in_one_step(fx, client, outbox):
    made = new_chapter(client, fx)
    assert made.status_code == 200, made.text
    body = made.json()
    assert body["city"] is None, "the city is optional"
    assert len(body["join_code"]) == 8
    assert [s["first_name"] for s in body["sponsors"]] == ["Nia", "Leo"]
    assert all(s["code"].startswith("SPO-") for s in body["sponsors"])
    assert body["sponsors"][0]["email"] == "nia@example.edu"

    # Nothing is emailed by the site: the chair sends the draft by hand.
    assert outbox == []
    email = body["email"]
    assert email["to"] == ["nia@example.edu", "leo@example.edu"]
    assert "Brand New High School" in email["subject"]
    assert email["body"].startswith("Salvēte Nia Okafor and Leo Marsh,")
    for sponsor in body["sponsors"]:
        assert sponsor["code"] in email["body"]
        assert sponsor["email"] in email["body"]
    assert body["join_code"][:4] in email["body"]
    assert "{" not in email["body"], "every placeholder was filled"

    # The token works, and sign-in codes go to the address the chair typed.
    signed_in = redeem_http(client, body["sponsors"][0]["code"], outbox)
    assert signed_in.status_code == 200, signed_in.text
    assert outbox[-1]["to"] == "nia@example.edu"


def test_the_sponsor_phone_is_stored(fx, client):
    body = new_chapter(client, fx).json()
    roster = client.get(f"/sponsor/roster?school_id={body['id']}",
                        headers=as_(fx, "chair")).json()
    nia = [p for p in roster["people"] if p["first_name"] == "Nia"][0]
    assert nia["cell_phone"] == "714-555-0123"


@pytest.mark.parametrize("change, message", [
    ({"level": None}, "middle school or high school"),
    ({"name": "  "}, "name"),
    ({"sponsors": [{"first_name": "A", "last_name": "B", "email": "nope"}]},
     "email"),
    ({"sponsors": [{"first_name": "", "last_name": "B", "email": "b@x.org"}]},
     "first and last name"),
])
def test_chapter_creation_explains_what_is_missing(fx, client, change, message):
    made = new_chapter(client, fx, **change)
    assert made.status_code == 422
    assert message in made.text


def test_the_same_chapter_cannot_be_created_twice(fx, client):
    assert new_chapter(client, fx).status_code == 200
    again = new_chapter(client, fx, name="brand new high school", sponsors=[])
    assert again.status_code == 422
    assert "already registered" in again.text


def test_one_more_sponsor_gets_their_own_draft(fx, client):
    added = client.post(f"/admin/schools/{fx.uni_id}/people",
                        json={"first_name": "Pat", "last_name": "Second",
                              "email": "pat@example.edu"},
                        headers=as_(fx, "chair"))
    assert added.status_code == 200, added.text
    body = added.json()
    assert body["email"]["to"] == ["pat@example.edu"]
    assert body["email"]["body"].startswith("Salvē Pat Second,")
    assert body["code"] in body["email"]["body"]


# --- fees -------------------------------------------------------------------

def test_a_new_school_discount_is_a_percentage(fx, client):
    before = fx.stats_for(fx.uni_id)["amount_owed_cents"]
    assert before > 0
    response = client.patch(f"/admin/schools/{fx.uni_id}",
                            json={"discount_percent": 75,
                                  "discount_reason": "New school"},
                            headers=as_(fx, "chair"))
    assert response.status_code == 200, response.text
    after = fx.stats_for(fx.uni_id)
    assert after["amount_owed_cents"] == before - (before * 75 + 50) // 100
    invoice = client.get(f"/sponsor/invoice.html?school_id={fx.uni_id}",
                         headers=as_(fx, "chair")).text
    assert "Discount, 75%" in invoice


def test_an_out_of_range_percentage_is_refused(fx, client):
    response = client.patch(f"/admin/schools/{fx.uni_id}",
                            json={"discount_percent": 120},
                            headers=as_(fx, "chair"))
    assert response.status_code == 422


def test_scl_members_are_never_billed(fx, client):
    before = fx.stats_for(fx.uni_id)["amount_owed_cents"]
    for n in range(3):
        added = client.post("/sponsor/people", headers=as_(fx, "uni_sponsor"), json={
            "person_type": "adult", "adult_type": "scl",
            "first_name": "Scl", "last_name": f"Member{n}"})
        assert added.status_code == 200, added.text
    after = fx.stats_for(fx.uni_id)
    assert after["amount_owed_cents"] == before
    assert after["adults_scl"] == 3


# --- joining as an adult, and leaving ---------------------------------------

def join_adult(client, fx, adult_type="chaperone", first="Casey", last="Chaperone2"):
    return client.post("/auth/join", json={
        "join_code": fx.join_codes["University High School"], "kind": "adult",
        "adult_type": adult_type, "first_name": first, "last_name": last})


def test_an_adult_joins_with_the_same_join_code(fx, client):
    joined = join_adult(client, fx)
    assert joined.status_code == 200, joined.text
    roster = client.get("/sponsor/roster", headers=as_(fx, "uni_sponsor")).json()
    casey = [p for p in roster["people"] if p["first_name"] == "Casey"][0]
    assert casey["person_type"] == "adult"
    assert casey["adult_type"] == "chaperone"
    assert casey["approval"] == "pending"
    # Pending adults are in no billed figure.
    assert fx.stats_for(fx.uni_id)["delegates_pending"] == 1


def test_an_adult_cannot_join_as_a_sponsor(fx, client):
    refused = join_adult(client, fx, adult_type="sponsor")
    assert refused.status_code == 422


def test_a_pending_person_can_withdraw_themselves(fx, client):
    token = join_adult(client, fx).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    gone = client.post("/me/withdraw", json={}, headers=headers)
    assert gone.status_code == 200, gone.text
    assert client.get("/auth/me", headers=headers).status_code == 401
    assert fx.stats_for(fx.uni_id)["delegates_pending"] == 0


def test_an_approved_person_cannot_withdraw_themselves(fx, client):
    refused = client.post("/me/withdraw", json={}, headers=as_(fx, "delegate"))
    assert refused.status_code == 422
    assert "sponsor" in refused.text


# --- grade and Latin level: the student's until approval --------------------

def test_a_student_may_change_their_own_grade_and_level_before_approval(fx, client):
    headers = as_(fx, "delegate")
    sheet = client.get("/me/activity-sheet", headers=headers).json()
    tests = next(c for c in sheet["catalog"] if c["key"] == "academic_testing")
    first = [i["id"] for i in tests["items"] if i["eligible_now"]][:1]
    changed = client.put("/me/activity-sheet", headers=headers, json={
        "grade": 12, "latin_level": "HS-3", "meal": "regular", "selected": first})
    assert changed.status_code == 200, changed.text


def test_the_sponsor_can_change_grade_and_level(fx, client):
    response = client.patch(f"/sponsor/people/{fx.delegate_id}",
                            json={"grade": 12, "latin_level": "HS-3"},
                            headers=as_(fx, "uni_sponsor"))
    assert response.status_code == 200, response.text
    wrong = client.patch(f"/sponsor/people/{fx.delegate_id}",
                         json={"latin_level": "MS-1"},
                         headers=as_(fx, "uni_sponsor"))
    assert wrong.status_code == 422


# --- phone lookup -------------------------------------------------------------

@pytest.mark.parametrize("query", ["Chaperone", "university", "555-0199",
                                   "(949) 555", "9495550199"])
def test_the_phone_lookup_finds_by_chapter_name_or_number(fx, client, query):
    found = client.get("/admin/phones", params={"q": query},
                       headers=as_(fx, "chair")).json()["results"]
    assert any(r["first_name"] == "Chris" and r["cell_phone"] == "(949) 555-0199"
               for r in found)
    assert all(r.get("grade") is None for r in found)


def test_the_phone_lookup_never_lists_students(fx, client):
    found = client.get("/admin/phones", params={"q": "Delegate"},
                       headers=as_(fx, "chair")).json()["results"]
    assert found == []


def test_sponsors_cannot_use_the_phone_lookup(fx, client):
    refused = client.get("/admin/phones", params={"q": "uni"},
                         headers=as_(fx, "uni_sponsor"))
    assert refused.status_code == 403


# --- payment received ---------------------------------------------------------

def test_recording_a_payment_returns_a_draft_not_an_email(fx, client, outbox):
    paid = client.post("/admin/payments", headers=as_(fx, "chair"), json={
        "school_id": fx.uni_id, "amount_cents": 14000,
        "received_on": "2027-02-01"})
    assert paid.status_code == 200, paid.text
    email = paid.json()["email"]
    assert email["to"] == ["sponsor@example.edu"]
    assert "$140.00" in email["body"]
    assert "February 1, 2027" in email["body"]
    assert outbox == []


# --- substitutes (after activity sheets are due) ------------------------------

def set_setting(fx, key, value):
    from backend.lib import settings
    with fx.db.tx() as tx:
        tx.run("settings.update", (value, "2026-12-06T00:00:00Z", None, key))
        tx.audit("settings.update", "Test moved a deadline.")
    settings.invalidate()


def past_due(fx, substitutions_open=True):
    set_setting(fx, "deadline.forms_due", "2026-01-01T07:59:59Z")
    set_setting(fx, "deadline.substitutions",
                "2099-01-01T07:59:59Z" if substitutions_open else "2026-01-02T07:59:59Z")


def add(client, fx, first, key="uni_sponsor", **extra):
    return client.post("/sponsor/people", headers=as_(fx, key), json={
        "person_type": "delegate", "first_name": first, "last_name": "Sub",
        "grade": 10, "latin_level": "HS-2", **extra})


def roster_row(client, fx, first):
    rows = client.get("/sponsor/roster", headers=as_(fx, "uni_sponsor")).json()["people"]
    return [p for p in rows if p["first_name"] == first][0]


def test_before_the_due_date_nobody_is_a_substitute(fx, client):
    assert add(client, fx, "Early").status_code == 200
    assert roster_row(client, fx, "Early")["is_substitute"] == 0


def test_after_the_due_date_a_sponsor_must_remove_someone_first(fx, client):
    past_due(fx)
    refused = add(client, fx, "Late")
    assert refused.status_code == 409
    assert "Remove the student they replace first" in refused.text

    cancel = client.post(f"/sponsor/people/{fx.delegate_id}/cancel", json={},
                         headers=as_(fx, "uni_sponsor"))
    assert cancel.status_code == 200, cancel.text
    status = client.get("/sponsor/roster",
                        headers=as_(fx, "uni_sponsor")).json()["substitutions"]
    assert status["active"] and status["delegates"] == 1

    assert add(client, fx, "Late").status_code == 200
    assert roster_row(client, fx, "Late")["is_substitute"] == 1
    assert add(client, fx, "Another").status_code == 409, "one removal, one place"


def test_a_substitute_in_a_paid_place_is_not_charged_again(fx, client):
    client.post("/admin/payments", headers=as_(fx, "chair"),
                json={"school_id": fx.uni_id, "amount_cents": 100})
    before = fx.stats_for(fx.uni_id)["amount_owed_cents"]
    past_due(fx)
    client.post(f"/sponsor/people/{fx.delegate_id}/cancel", json={},
                headers=as_(fx, "uni_sponsor"))
    assert fx.stats_for(fx.uni_id)["amount_owed_cents"] == before, "no refunds"
    assert add(client, fx, "Paidseat").status_code == 200
    after = fx.stats_for(fx.uni_id)
    assert after["amount_owed_cents"] == before, "the substitute takes the paid place"
    assert after["substitutes"] == 1


def test_no_substitutions_after_the_last_day(fx, client):
    past_due(fx, substitutions_open=False)
    client.post(f"/sponsor/people/{fx.delegate_id}/cancel", json={},
                headers=as_(fx, "uni_sponsor"))
    refused = add(client, fx, "Toolate")
    assert refused.status_code == 409
    assert "Substitutions closed" in refused.text


def test_a_chair_may_add_after_the_due_date_and_it_is_marked(fx, client):
    past_due(fx)
    made = client.post("/sponsor/people", headers=as_(fx, "chair"), json={
        "school_id": fx.uni_id, "person_type": "delegate", "first_name": "Desk",
        "last_name": "Walkon", "grade": 10, "latin_level": "HS-2"})
    assert made.status_code == 200, made.text
    assert roster_row(client, fx, "Desk")["is_substitute"] == 1


def test_approving_a_late_joiner_needs_a_free_place(fx, client):
    past_due(fx)
    joined = join_adult(client, fx, first="Latecomer")
    assert joined.status_code == 200
    mine = {"Authorization": f"Bearer {joined.json()['token']}"}
    sheet = client.put("/me/adult-sheet", headers=mine, json={
        "meal": "regular", "latin_knowledge": "none", "selected": []})
    assert sheet.status_code == 200, sheet.text
    person = roster_row(client, fx, "Latecomer")
    refused = client.post(f"/sponsor/people/{person['id']}/approve", json={},
                          headers=as_(fx, "uni_sponsor"))
    assert refused.status_code == 409
    client.post(f"/sponsor/people/{fx.chaperone_id}/cancel", json={},
                headers=as_(fx, "uni_sponsor"))
    ok = client.post(f"/sponsor/people/{person['id']}/approve", json={},
                     headers=as_(fx, "uni_sponsor"))
    assert ok.status_code == 200, ok.text
    assert roster_row(client, fx, "Latecomer")["is_substitute"] == 1


def test_the_sheet_shows_the_advertised_date_not_the_real_close(fx, client):
    sheet = client.get("/me/activity-sheet", headers=as_(fx, "delegate")).json()
    assert sheet["deadline"].startswith("2027-02-14")
