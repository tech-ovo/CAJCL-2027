"""Emailed sign-in codes for sponsors and chairs (backend/lib/twofactor.py)."""

from __future__ import annotations

import sqlite3

import pytest

from backend import api
from backend.lib import auth, clock, settings, twofactor

from .helpers import Fixture, latest_code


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


def redeem(client, fx, key, **extra):
    return client.post("/auth/redeem", json={"code": fx.codes[key], **extra})


def challenge_for(client, fx, key, **extra) -> dict:
    response = redeem(client, fx, key, **extra)
    assert response.status_code == 200, response.text
    body = response.json()
    assert "verify" in body, body
    return body["verify"]


def verify(client, challenge, code, **extra):
    return client.post("/auth/verify",
                       json={"challenge": challenge, "code": code, **extra})


def person(fx, person_id) -> dict:
    with fx.db.read() as tx:
        return dict(tx.one("people.get", (person_id,)))


# ---------------------------------------------------------------------------
# Who is asked
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("key", ["delegate", "chaperone"])
def test_delegates_and_ordinary_adults_get_no_code(fx, client, outbox, key):
    response = redeem(client, fx, key)
    assert response.status_code == 200
    assert "token" in response.json()
    assert outbox == []


@pytest.mark.parametrize("key,email", [
    ("uni_sponsor", "sponsor@example.edu"),
    ("chair", "chair@example.org"),
    ("admin", "admin@example.org"),
])
def test_sponsors_and_chairs_are_emailed_a_code(fx, client, outbox, key, email):
    challenge = challenge_for(client, fx, key)
    assert "token" not in challenge
    assert outbox[-1]["to"] == email
    assert challenge["email"].endswith("@" + email.split("@")[1])
    assert email not in str(challenge), "the full address is never returned"

    response = verify(client, challenge["challenge"], latest_code(outbox))
    assert response.status_code == 200, response.text
    token = response.json()["token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200


def test_judges_and_narrow_chairs_are_asked_too(fx, client, outbox):
    with fx.db.tx() as tx:
        role = tx.one("roles.by_key", ("contest_judge",))
        tx.run("people.grant_role", (fx.chaperone_id, role["id"], None, clock.now_iso()))
        tx.audit("person.update", "test")
    assert "verify" in redeem(client, fx, "chaperone").json()


def test_the_setting_turns_it_off(fx, client, outbox):
    with fx.db.tx() as tx:
        tx.run("settings.update", ("0", clock.now_iso(), None, "auth.two_factor"))
        tx.audit("settings.update", "test")
    settings.invalidate()
    response = redeem(client, fx, "uni_sponsor")
    assert "token" in response.json()
    assert outbox == []


def test_a_chair_with_no_address_cannot_sign_in(fx, client, outbox):
    with fx.db.tx() as tx:
        tx.run("twofactor.clear_login_email", (fx.chair_id,))
        tx.run("people.update_self_adult", (
            None, None, None, "none", None, "other", None, clock.now_iso(), fx.chair_id))
        tx.audit("person.update", "test")
    response = redeem(client, fx, "chair")
    assert response.status_code == 401
    assert "Registration Chairs" in response.json()["error"]


# ---------------------------------------------------------------------------
# Wrong codes, expiry, re-sending
# ---------------------------------------------------------------------------

def test_a_wrong_code_is_refused_and_five_end_the_challenge(fx, client, outbox):
    challenge = challenge_for(client, fx, "uni_sponsor")["challenge"]
    right = latest_code(outbox)
    wrong = "000000" if right != "000000" else "111111"
    for _ in range(4):
        response = verify(client, challenge, wrong)
        assert response.status_code == 422
    assert verify(client, challenge, wrong).status_code == 401
    # Even the right code is no good now.
    assert verify(client, challenge, right).status_code == 401


def test_a_code_works_once(fx, client, outbox):
    challenge = challenge_for(client, fx, "uni_sponsor")["challenge"]
    code = latest_code(outbox)
    assert verify(client, challenge, code).status_code == 200
    assert verify(client, challenge, code).status_code == 401


def test_an_expired_code_is_refused(fx, client, outbox):
    challenge = challenge_for(client, fx, "uni_sponsor")["challenge"]
    challenge_id = _challenge_id(fx, challenge)
    with fx.db.tx() as tx:
        tx.run("twofactor.challenge_resend", (
            "x", clock.now_iso(), clock.plus_minutes(-1), challenge_id))
        tx.audit("auth.code_sent", "test")
    response = verify(client, challenge, latest_code(outbox))
    assert response.status_code == 401
    assert "expired" in response.json()["error"]


def _challenge_id(fx, raw):
    with fx.db.read() as tx:
        return tx.one("twofactor.challenge_by_token", (auth.hash_token(raw),))["id"]


def test_resend_waits_half_a_minute_and_replaces_the_code(fx, client, outbox, monkeypatch):
    challenge = challenge_for(client, fx, "uni_sponsor")["challenge"]
    first = latest_code(outbox)
    assert client.post("/auth/verify/resend",
                       json={"challenge": challenge}).status_code == 429

    monkeypatch.setattr(twofactor, "RESEND_SECONDS", -1)
    assert client.post("/auth/verify/resend",
                       json={"challenge": challenge}).status_code == 200
    second = latest_code(outbox)
    assert len(outbox) == 2
    if first != second:
        assert verify(client, challenge, first).status_code == 422
    assert verify(client, challenge, second).status_code == 200


def test_no_more_than_ten_codes_an_hour(fx, client, outbox):
    for _ in range(twofactor.MAX_EMAILS_PER_HOUR):
        challenge_for(client, fx, "uni_sponsor")
    assert redeem(client, fx, "uni_sponsor").status_code == 429


# ---------------------------------------------------------------------------
# Remembering a browser for 14 days
# ---------------------------------------------------------------------------

def test_a_remembered_browser_skips_the_code_for_fourteen_days(fx, client, outbox):
    challenge = challenge_for(client, fx, "uni_sponsor")["challenge"]
    response = verify(client, challenge, latest_code(outbox), remember=True)
    trusted = response.json()["trusted"]
    sent = len(outbox)

    again = redeem(client, fx, "uni_sponsor", trusted=[trusted])
    assert "token" in again.json()
    assert len(outbox) == sent

    with fx.db.read() as tx:
        row = tx.one("twofactor.trusted_by_token", (auth.hash_token(trusted),))
    assert row["expires_at"][:10] == clock.plus_days(14)[:10]


def test_without_remember_there_is_no_trusted_token(fx, client, outbox):
    challenge = challenge_for(client, fx, "uni_sponsor")["challenge"]
    assert "trusted" not in verify(client, challenge, latest_code(outbox)).json()


def test_an_expired_or_someone_elses_trust_is_ignored(fx, client, outbox):
    challenge = challenge_for(client, fx, "uni_sponsor")["challenge"]
    trusted = verify(client, challenge, latest_code(outbox),
                     remember=True).json()["trusted"]

    # Another account on the same browser still gets a code.
    assert "verify" in redeem(client, fx, "other_sponsor", trusted=[trusted]).json()

    conn = sqlite3.connect(fx.path)
    conn.execute("UPDATE trusted_browsers SET expires_at = ?", (clock.plus_days(-1),))
    conn.commit()
    conn.close()
    assert "verify" in redeem(client, fx, "uni_sponsor", trusted=[trusted]).json()


# ---------------------------------------------------------------------------
# Addresses: preset, first-time change, lock
# ---------------------------------------------------------------------------

def test_a_sponsors_first_code_locks_their_address_and_confirms(fx, client, outbox):
    challenge = challenge_for(client, fx, "uni_sponsor")
    assert challenge["can_change_email"] is True
    verify(client, challenge["challenge"], latest_code(outbox))

    row = person(fx, fx.uni_sponsor_id)
    assert row["login_email"] == "sponsor@example.edu"
    assert row["login_email_locked_at"]
    assert row["registration_confirmed_at"]
    confirmation = outbox[-1]
    assert confirmation["to"] == "sponsor@example.edu"
    assert "University High School" in confirmation["subject"]
    assert fx.join_codes["University High School"] in confirmation["text"]

    # Only once.
    sent = len(outbox)
    again = challenge_for(client, fx, "uni_sponsor")
    assert again["can_change_email"] is False
    verify(client, again["challenge"], latest_code(outbox))
    assert len(outbox) == sent + 1  # the code, and no second confirmation

    refused = client.post("/auth/verify/email", json={
        "challenge": challenge_for(client, fx, "uni_sponsor")["challenge"],
        "email": "elsewhere@example.com"})
    assert refused.status_code == 403


def test_a_sponsor_may_use_a_different_address_the_first_time(fx, client, outbox):
    challenge = challenge_for(client, fx, "uni_sponsor")["challenge"]
    bad = client.post("/auth/verify/email",
                      json={"challenge": challenge, "email": "not an email"})
    assert bad.status_code == 422

    changed = client.post("/auth/verify/email",
                          json={"challenge": challenge, "email": "Home@Example.com"})
    assert changed.status_code == 200, changed.text
    assert outbox[-1]["to"] == "home@example.com"

    # Nothing changes until a code sent there is entered.
    assert person(fx, fx.uni_sponsor_id)["login_email"] is None

    assert verify(client, challenge, latest_code(outbox)).status_code == 200
    row = person(fx, fx.uni_sponsor_id)
    assert row["login_email"] == "home@example.com"
    assert row["email"] == "home@example.com"
    assert row["login_email_locked_at"]

    alert = next(m for m in outbox if m["to"] == "state@uhsjcl.org")
    assert "Sam Sponsor" in alert["subject"]
    assert "sponsor@example.edu" in alert["text"]
    assert "home@example.com" in alert["text"]


def test_chairs_can_never_change_their_own_address(fx, client, outbox):
    challenge = challenge_for(client, fx, "chair")
    assert challenge["can_change_email"] is False
    response = client.post("/auth/verify/email", json={
        "challenge": challenge["challenge"], "email": "me@example.com"})
    assert response.status_code == 403


def test_a_locked_address_cannot_be_edited_on_the_adult_sheet(fx, client, outbox):
    challenge = challenge_for(client, fx, "uni_sponsor")["challenge"]
    token = verify(client, challenge, latest_code(outbox)).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    sheet = client.get("/me/adult-sheet", headers=headers).json()
    assert sheet["person"]["email_locked"] is True
    client.put("/me/adult-sheet", headers=headers, json={
        "latin_knowledge": "advanced", "email": "sneaky@example.com", "selected": []})
    client.patch(f"/sponsor/people/{fx.uni_sponsor_id}", headers=headers,
                 json={"email": "sneaky@example.com"})
    assert person(fx, fx.uni_sponsor_id)["email"] == "sponsor@example.edu"


def test_registration_chairs_set_sign_in_addresses(fx, client, outbox):
    chair = {"Authorization": f"Bearer {fx.sign_in('chair')}"}
    response = client.post(f"/admin/people/{fx.uni_sponsor_id}/login-email",
                           headers=chair, json={"email": "new@example.edu"})
    assert response.status_code == 200, response.text
    assert person(fx, fx.uni_sponsor_id)["login_email"] == "new@example.edu"

    challenge_for(client, fx, "uni_sponsor")
    assert outbox[-1]["to"] == "new@example.edu"

    # Not for somebody who never gets a code.
    response = client.post(f"/admin/people/{fx.delegate_id}/login-email",
                           headers=chair, json={"email": "kid@example.com"})
    assert response.status_code == 422

    # A sponsor may not do it.
    sponsor = {"Authorization": f"Bearer {fx.sign_in('uni_sponsor')}"}
    response = client.post(f"/admin/people/{fx.uni_sponsor_id}/login-email",
                           headers=sponsor, json={"email": "x@example.com"})
    assert response.status_code == 403


def test_a_student_may_have_a_sign_in_email_only_as_a_chair(fx):
    with pytest.raises(Exception):
        with fx.db.tx() as tx:
            twofactor.set_login_email(tx, fx.delegate_id, "kid@example.com")
            tx.audit("person.update", "test")

    with fx.db.tx() as tx:
        role = tx.one("roles.by_key", ("registration_chair",))
        tx.run("people.grant_role", (fx.delegate_id, role["id"], None, clock.now_iso()))
        twofactor.set_login_email(tx, fx.delegate_id, "chair.student@example.org")
        tx.audit("person.update", "test")
    row = person(fx, fx.delegate_id)
    assert row["login_email"] == "chair.student@example.org"
    assert row["email"] is None, "people.email stays empty for a student"


def test_redaction_forgets_the_address_and_trusted_browsers(fx, client, outbox):
    challenge = challenge_for(client, fx, "uni_sponsor")["challenge"]
    verify(client, challenge, latest_code(outbox), remember=True)
    with fx.db.tx() as tx:
        twofactor.forget_person(tx, fx.uni_sponsor_id)
        tx.audit("person.update", "test")
    conn = sqlite3.connect(fx.path)
    assert conn.execute("SELECT COUNT(*) FROM trusted_browsers").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM login_challenges").fetchone()[0] == 0
    conn.close()
    assert person(fx, fx.uni_sponsor_id)["login_email"] is None
