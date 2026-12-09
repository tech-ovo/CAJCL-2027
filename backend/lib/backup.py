"""Nightly backups of the registration database, kept in Google Drive.

WHAT, WHERE, HOW LONG
    A full SQL export (every table except sessions and login attempts; see
    backend/workers/export.py), gzipped, uploaded through the Apps Script to
    `<drive.contests_root>/Backups/` on the convention's Google account, named
    `cajcl-backup-YYYYMMDD-HHMM.sql.gz` (UTC). Backups older than
    `backup.keep_days` (10) are moved to Drive's trash, which Google empties
    after 30 days.

    It contains names and contact details, so the Backups folder must never be
    shared with anyone. After the post-convention deletion (lib/retention.py)
    every backup made before it is trashed too, and later backups hold only
    the anonymous archive.

WHEN
    Every night (Modal cron `nightly_backup`), every 10 minutes during the
    convention if `LIVE_GRADING` is on (`autoexport`), and from Settings ->
    Operations -> "Back up now".

RESTORING
    docs/RUNBOOK.md, "Restoring from a backup": download the newest file,
    `gunzip`, then load it into a fresh SQLite or Turso database.

A failed backup raises; the cron's failure shows in Modal's dashboard and the
Operations tab shows the time of the last good one.
"""

from __future__ import annotations

import datetime as dt
import gzip
import os
import pathlib
import re
import tempfile

from . import clock, drive, settings

FOLDER = "Backups"
NAME = re.compile(r"^cajcl-backup-(\d{8})-(\d{4})\.sql\.gz$")
MAX_BYTES = 35 * 1024 * 1024          # Apps Script takes ~50 MB of base64


def local_database_copy(work: str) -> str:
    """A real .db file to export from, whichever backend is in use.

    Local development already has one. On Turso this mirrors the live database
    into a file first -- libSQL *is* SQLite, so the result opens in DB Browser
    and loads into a Colab, which is the property the fallbacks depend on.
    """
    url = os.environ.get("TURSO_DATABASE_URL", "dev.db")
    if not url.startswith(("libsql://", "https://", "http://", "wss://", "ws://")):
        return url[5:] if url.startswith("file:") else url
    from ..workers.export import mirror_turso_to_file
    return mirror_turso_to_file(work)


def dump(source_path: str, work: str) -> bytes:
    """The full SQL export of a SQLite file, gzipped."""
    from ..workers import export as exporter
    conn = exporter.open_db(source_path)
    try:
        path = exporter.export_sql(conn, pathlib.Path(work), anonymized=False)
    finally:
        conn.close()
    return gzip.compress(path.read_bytes(), mtime=0)


def folder_id(client: drive.Drive, tx_or_root) -> str:
    root = (tx_or_root if isinstance(tx_or_root, str)
            else settings.get(tx_or_root, "drive.contests_root"))
    return client.mkdir(drive.root_folder(root, "Backups"), FOLDER)


def _taken_at(name: str) -> dt.datetime | None:
    match = NAME.match(name)
    if not match:
        return None
    return dt.datetime.strptime(match.group(1) + match.group(2),
                                "%Y%m%d%H%M").replace(tzinfo=dt.timezone.utc)


def file_url(client: drive.Drive, file_id: str | None) -> str | None:
    """A link that opens the file in Google Drive (none for the local stand-in)."""
    if not file_id or isinstance(client, drive.LocalDrive):
        return None
    return f"https://drive.google.com/file/d/{file_id}/view"


def listing(client: drive.Drive, folder: str) -> list[dict]:
    """The backups in the folder, newest first."""
    rows = []
    for entry in client.list(folder):
        taken = _taken_at(entry.get("name", ""))
        if entry.get("kind") == "file" and taken:
            rows.append({**entry, "taken_at": clock.to_iso(taken),
                         "url": file_url(client, entry.get("id"))})
    return sorted(rows, key=lambda r: r["taken_at"], reverse=True)


def prune(client: drive.Drive, folder: str, keep_days: int,
          *, now: dt.datetime | None = None, everything_before: str | None = None) -> int:
    """Trash backups older than `keep_days`, or every one taken before
    `everything_before` (the deletion). Returns how many."""
    now = now or clock.now_utc()
    cutoff = now - dt.timedelta(days=keep_days)
    trashed = 0
    for row in listing(client, folder):
        taken = clock.parse_iso(row["taken_at"])
        if taken < cutoff or (everything_before and row["taken_at"] < everything_before):
            client.trash(row["id"])
            trashed += 1
    return trashed


def run(db, *, source_path: str | None = None, actor_person_id: int | None = None,
        reason: str = "nightly") -> dict:
    """Make one backup now, then prune. `db` is the live Database, used for
    settings and the audit entry; the dump is read from `source_path` (a local
    copy is made when it is not given)."""
    with db.read() as tx:
        root = settings.get(tx, "drive.contests_root")
        keep_days = settings.get_int(tx, "backup.keep_days", 10) or 10
    client = drive.client("Backups")
    folder = folder_id(client, root)

    with tempfile.TemporaryDirectory() as work:
        source = source_path or local_database_copy(work)
        data = dump(source, work)
    if len(data) > MAX_BYTES:
        raise drive.DriveUnavailable(
            f"The backup is {len(data) // (1024 * 1024)} MB, too large to send "
            "through Apps Script. Export it from Settings -> Operations instead "
            "and tell the Technology Chairs.")

    now = clock.now_utc()
    name = f"cajcl-backup-{now.strftime('%Y%m%d-%H%M')}.sql.gz"
    file_id = client.upload(folder, name, "application/gzip", data)
    trashed = prune(client, folder, keep_days, now=now)

    stamp = clock.to_iso(now)
    with db.tx() as tx:
        tx.run("settings.update", (stamp, stamp, actor_person_id, "backup.last_at"))
        tx.audit("backup.run",
                 f"Backup {name} saved to Drive ({len(data) // 1024} KB, {reason})"
                 + (f"; {trashed} older backup(s) moved to the trash." if trashed else "."),
                 actor_person_id=actor_person_id)
    settings.invalidate()
    return {"name": name, "file_id": file_id, "bytes": len(data),
            "trashed": trashed, "taken_at": stamp,
            "url": file_url(client, file_id)}
