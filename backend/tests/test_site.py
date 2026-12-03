"""The public site's mode (Coming soon / Open / See you next year), its landing
text, and the yearly President sign-in at /_admin/."""

from __future__ import annotations

import pytest

from backend import api
from backend.lib import pages, site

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


@pytest.fixture
def rebuilds():
    started = []
    pages.use_dispatcher(lambda: started.append(1))
    yield started
    pages.use_dispatcher(None)


def as_(fx, key):
    return {"Authorization": f"Bearer {fx.sign_in(key)}"}


def president(client, outbox):
    start = client.post("/auth/president", json={})
    assert start.status_code == 200, start.text
    challenge = start.json()["verify"]
    assert outbox[-1]["to"] == site.PRESIDENT_EMAIL
    done = client.post("/auth/verify", json={
        "challenge": challenge["challenge"], "code": latest_code(outbox)})
    assert done.status_code == 200, done.text
    return challenge, done.json()


# --- the President sign-in -----------------------------------------------------

def test_the_president_code_goes_to_the_fixed_address_and_opens_everything(
        fx, client, outbox):
    challenge, body = president(client, outbox)
    assert challenge["can_change_email"] is False, "the address is a constant"
    assert "*" in body["person"]["scopes"]
    headers = {"Authorization": f"Bearer {body['token']}"}
    assert client.get("/admin/site", headers=headers).status_code == 200


def test_the_president_account_is_made_once(fx, client, outbox):
    president(client, outbox)
    president(client, outbox)
    with fx.db.read() as tx:
        rows = tx.all("admin.people_search", (
            [r["id"] for r in tx.all("schools.all_including_organizations")
             if r["name"] == site.BOARD_SCHOOL][0],))
        presidents = [r for r in rows if r["first_name"] == "Convention"]
    assert len(presidents) == 1


def test_a_wrong_president_code_is_refused(fx, client, outbox):
    challenge = client.post("/auth/president", json={}).json()["verify"]
    wrong = "000000" if latest_code(outbox) != "000000" else "111111"
    refused = client.post("/auth/verify", json={
        "challenge": challenge["challenge"], "code": wrong})
    assert refused.status_code in (401, 403, 422)


# --- the mode and the landing text ---------------------------------------------

def test_a_fresh_site_starts_as_coming_soon(fx, client):
    body = client.get("/admin/site", headers=as_(fx, "admin")).json()
    assert body["mode"] == "coming_soon"
    assert body["landing"]["coming_soon"]["title"]
    assert body["president_email"] == site.PRESIDENT_EMAIL


def test_switching_the_mode_saves_and_starts_a_rebuild(fx, client, rebuilds):
    saved = client.put("/admin/site", headers=as_(fx, "admin"), json={
        "mode": "open",
        "landing": {"coming_soon": {"title": "Soon", "body": "Very soon."}}})
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["mode"] == "open"
    assert body["rebuild"]["ok"] is True
    assert rebuilds == [1]
    state = client.get("/admin/site", headers=as_(fx, "admin")).json()
    assert state["landing"]["coming_soon"] == {"title": "Soon", "body": "Very soon."}
    assert "site.update" in fx.audit_actions()


def test_a_save_survives_github_being_unavailable(fx, client):
    def refuse():
        raise pages.RebuildUnavailable("no token")
    pages.use_dispatcher(refuse)
    try:
        saved = client.put("/admin/site", headers=as_(fx, "admin"),
                           json={"mode": "next_year"})
    finally:
        pages.use_dispatcher(None)
    assert saved.status_code == 200
    assert saved.json()["rebuild"]["ok"] is False
    assert client.get("/admin/site", headers=as_(fx, "admin")).json()["mode"] == "next_year"


@pytest.mark.parametrize("payload", [
    {"mode": "maintenance"},
    {"landing": {"next_year": {"title": "", "body": "x"}}},
])
def test_bad_site_settings_are_refused(fx, client, payload, rebuilds):
    refused = client.put("/admin/site", headers=as_(fx, "admin"), json=payload)
    assert refused.status_code == 422
    assert rebuilds == []


def test_only_scope_star_runs_the_site(fx, client):
    assert client.get("/admin/site", headers=as_(fx, "chair")).status_code == 403
    assert client.put("/admin/site", headers=as_(fx, "chair"),
                      json={"mode": "open"}).status_code == 403


# --- setting up a new year ------------------------------------------------------

def test_a_president_adds_a_student_board_member_with_a_fixed_address(
        fx, client, outbox):
    _, body = president(client, outbox)
    headers = {"Authorization": f"Bearer {body['token']}"}
    added = client.post("/admin/board", headers=headers, json={
        "first_name": "Ada", "last_name": "Host", "school_id": fx.uni_id,
        "person_type": "delegate", "roles": ["registration_chair"],
        "board_title": "Registration Chair", "email": "ada.host@example.org"})
    assert added.status_code == 200, added.text
    code = added.json()["code"]

    from .helpers import redeem_http
    challenge = client.post("/auth/redeem", json={"code": code}).json()["verify"]
    assert challenge["can_change_email"] is False
    assert outbox[-1]["to"] == "ada.host@example.org"


def test_a_board_member_needs_a_role_and_an_address(fx, client):
    refused = client.post("/admin/board", headers=as_(fx, "admin"), json={
        "first_name": "No", "last_name": "Role", "school_id": fx.uni_id,
        "roles": [], "email": "nope"})
    assert refused.status_code == 422
