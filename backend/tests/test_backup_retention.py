"""Nightly backups to Drive, and the post-convention deletion."""

from __future__ import annotations

import datetime as dt
import gzip

import pytest

from backend import api
from backend.lib import backup, clock, drive, retention, settings

from .helpers import Fixture


@pytest.fixture
def fx(tmp_path, monkeypatch):
    with Fixture(tmp_path) as f:
        monkeypatch.setattr(api, "_db", f.db)
        monkeypatch.setenv("TURSO_DATABASE_URL", f.path)
        monkeypatch.setenv("TURSO_CERTAMEN_DATABASE_URL", str(tmp_path / "arena.db"))
        local = drive.LocalDrive(str(tmp_path / "drive"))
        drive.use(local)
        f.drive = local
        yield f
        drive.use(None)


@pytest.fixture
def client(fx):
    from fastapi.testclient import TestClient
    with TestClient(api.app, raise_server_exceptions=False) as c:
        yield c


def as_(fx, key):
    return {"Authorization": f"Bearer {fx.sign_in(key)}"}


def set_setting(fx, key, value):
    with fx.db.tx() as tx:
        tx.run("settings.update", (value, clock.now_iso(), None, key))
        tx.audit("settings.update", "Test changed a setting.")
    settings.invalidate()


# --- backups ---------------------------------------------------------------------

def test_a_backup_is_a_restorable_gzipped_sql_file_in_drive(fx, client):
    made = client.post("/admin/backups", json={}, headers=as_(fx, "admin"))
    assert made.status_code == 200, made.text
    name = made.json()["name"]
    assert backup.NAME.match(name)

    listed = client.get("/admin/backups", headers=as_(fx, "admin")).json()
    assert [b["name"] for b in listed["backups"]] == [name]
    assert listed["last_at"]

    data = fx.drive.fetch(listed["backups"][0]["id"])
    sql = gzip.decompress(data).decode("utf-8")
    assert "Dana" in sql, "a backup is the FULL data, names included"

    import sqlite3
    restored = sqlite3.connect(":memory:")
    restored.executescript(sql)
    assert restored.execute("SELECT COUNT(*) FROM people").fetchone()[0] > 0


def test_old_backups_are_trashed(fx):
    folder = backup.folder_id(fx.drive, ".")
    for stamp in ("20261101-0300", "20261205-0300"):
        fx.drive.upload(folder, f"cajcl-backup-{stamp}.sql.gz", "application/gzip", b"x")
    fx.drive.upload(folder, "notes.txt", "text/plain", b"not a backup")
    now = dt.datetime(2026, 12, 7, tzinfo=dt.timezone.utc)
    assert backup.prune(fx.drive, folder, 10, now=now) == 1
    names = [e["name"] for e in fx.drive.list(folder)]
    assert "cajcl-backup-20261205-0300.sql.gz" in names
    assert "cajcl-backup-20261101-0300.sql.gz" not in names
    assert "notes.txt" in names, "only backups are ever pruned"


def test_only_presidents_back_up(fx, client):
    assert client.post("/admin/backups", json={},
                       headers=as_(fx, "chair")).status_code == 403


# --- the deletion --------------------------------------------------------------------

def test_the_deletion_waits_for_the_convention_to_end(fx, client):
    state = client.get("/admin/retention", headers=as_(fx, "admin")).json()
    assert state["can_run"] is False
    assert state["counts"]["named_people"] > 0
    refused = client.post("/admin/retention", json={"confirm": "DELETE"},
                          headers=as_(fx, "admin"))
    assert refused.status_code == 422


def test_the_deletion_needs_the_word(fx, client):
    set_setting(fx, "convention.end_date", "2026-01-01")
    refused = client.post("/admin/retention", json={"confirm": "yes"},
                          headers=as_(fx, "admin"))
    assert refused.status_code == 422
    assert "DELETE" in refused.text


def test_the_deletion_keeps_numbers_and_removes_everything_personal(fx, client):
    set_setting(fx, "convention.end_date", "2026-01-01")
    with fx.db.read() as tx:
        root = settings.get(tx, "drive.contests_root")
    folder = backup.folder_id(fx.drive, root)
    fx.drive.upload(folder, "cajcl-backup-20260101-0300.sql.gz", "application/gzip", b"old")

    done = client.post("/admin/retention", json={"confirm": "DELETE"},
                       headers=as_(fx, "admin"))
    assert done.status_code == 200, done.text
    report = done.json()["report"]
    assert report.get("archived") is True

    with fx.db.read() as tx:
        people = [dict(r) for r in tx.all("admin.people_search", (fx.uni_id,))]
        dana = dict(tx.one("people.get", (fx.delegate_id,)))
        assert dana["first_name"] == "" and dana["grade"] == 10
        assert dana["latin_level"] == "HS-2"
        assert tx.value("retention.preview", default=None) is not None
        counts = dict(tx.one("retention.preview"))
        assert counts["named_people"] == 0 and counts["people_with_contact"] == 0
        assert counts["sessions"] == 0 and counts["audit_entries"] == 0
        assert settings.get(tx, "site.mode") == "next_year"
        assert settings.get(tx, "retention.purged_at")
    assert people, "the rows themselves stay"

    # Every backup from before is trashed; the anonymous archive is kept.
    backups = [e["name"] for e in fx.drive.list(folder)]
    assert "cajcl-backup-20260101-0300.sql.gz" not in backups
    archive = fx.drive.list(fx.drive.mkdir(root, "Archive"))
    assert archive and "Dana" not in gzip.decompress(
        fx.drive.fetch(archive[0]["id"])).decode()

    # Nobody can sign in with an old token (the next year starts with the
    # President sign-in), and it cannot run twice.
    with pytest.raises(Exception):
        fx.sign_in("delegate")
    with pytest.raises(ValueError):
        retention.run(fx.db, None)


def test_the_reminder_starts_a_week_before(fx):
    with fx.db.read() as tx:
        assert retention.reminder_due(tx) is False        # April 2027 is far off
    set_setting(fx, "retention.purge_on", clock.plus_days(3))
    with fx.db.read() as tx:
        assert retention.reminder_due(tx) is True
        subject, text = retention.reminder_text(tx)
    assert "DELETE" in text and "Reminder" in subject


def test_the_reminder_goes_once_to_both_addresses(fx):
    assert "state@uhsjcl.org" in retention.REMINDER_TO
    assert "conventionpresident@cajcl.org" in retention.REMINDER_TO
    set_setting(fx, "retention.purge_on", clock.plus_days(3))
    retention.mark_reminder_sent(fx.db)
    with fx.db.read() as tx:
        assert retention.reminder_due(tx) is False
