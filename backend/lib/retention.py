"""Deleting personal information after the convention ("Close the convention").

THE PROMISE (docs/PRIVACY.md, docs/PRIVACY_POLICY.md): 30 days after the
convention -- `retention.purge_on`, April 12, 2027 -- every name, email, phone
number, login, upload and free-text field is deleted. What stays is an
anonymous record: each person's number, chapter, grade, Latin level and
placings, the chapters and their payments.

HOW
    Settings -> Retention shows exactly what will go (`preview`) and, once the
    convention is over, a button that needs the phrase "DELETE" typed. Then,
    in order:

    1. one last full backup, so a mistake in the next step can be undone for as
       long as Drive keeps it (it is trashed in step 4, with every other);
    2. the uploaded files (contest entries, photos) are moved to Drive's trash;
    3. ONE transaction rewrites the database (queries/retention.sql);
    4. every backup taken before now is trashed; an anonymous archive is saved
       in `<drive.contests_root>/Archive/` and kept;
    5. the public site switches to "See you next year" and rebuilds.

    Drive's trash is emptied by Google after 30 days, so files are fully gone
    by then.

    It cannot be undone, and there is no automatic run: a President presses
    the button. A daily reminder is emailed to the Convention Presidents from a
    week before `retention.purge_on` until it is done (app.py
    `retention_reminder`).

The work runs on Modal (`close_convention`) because trashing hundreds of files
takes longer than a web request may; locally and in tests it runs inline.
"""

from __future__ import annotations

import gzip
import pathlib
import tempfile

from . import backup, clock, drive, settings, site

CONFIRM = "DELETE"


def status(tx) -> dict:
    purge_on = settings.get(tx, "retention.purge_on")
    purged_at = settings.get(tx, "retention.purged_at")
    end = settings.get(tx, "convention.end_date")
    over = bool(end) and clock.is_past(clock.end_of_day_utc(end))
    counts = dict(tx.one("retention.preview") or {})
    return {"purge_on": purge_on or None, "purged_at": purged_at or None,
            "convention_over": over, "counts": counts,
            "can_run": over and not purged_at, "confirm": CONFIRM}


def run(db, actor_person_id: int | None, *, source_path: str | None = None) -> dict:
    """Do the whole deletion. Raises before changing anything if refused."""
    with db.read() as tx:
        state = status(tx)
        root = settings.get(tx, "drive.contests_root")
        files = [r["id"] for r in tx.all("retention.files") if r["id"]]
    if state["purged_at"]:
        raise ValueError("The deletion has already been done.")
    if not state["convention_over"]:
        raise ValueError("The convention is not over yet.")

    report = {"files_trashed": 0, "file_errors": 0}

    # 1. A last full backup (best effort: no Drive must not block deletion).
    try:
        backup.run(db, source_path=source_path, actor_person_id=actor_person_id,
                   reason="before the post-convention deletion")
    except Exception as error:                     # noqa: BLE001
        report["backup_error"] = str(error)

    # 2. Uploaded files.
    try:
        client = drive.client("Deletion")
    except drive.DriveUnavailable:
        client = None
    for file_id in files:
        try:
            if client:
                client.trash(file_id)
                report["files_trashed"] += 1
        except Exception:                          # noqa: BLE001
            report["file_errors"] += 1

    # 2b. Every chapter's folder of scanned forms (lib/formsfolder.py).
    try:
        from . import formsfolder
        report["forms_folders_trashed"] = formsfolder.trash_all(db)
    except Exception as error:                     # noqa: BLE001
        report["forms_folder_error"] = str(error)

    # 3. The database, in one transaction.
    now = clock.now_iso()
    with db.tx() as tx:
        tx.run("retention.people", (now,))
        for name in ("retention.sessions", "retention.challenges", "retention.trusted",
                     "retention.attempts", "retention.roster_imports",
                     "retention.contest_entries", "retention.ballot_comments",
                     "retention.photos", "retention.potluck", "retention.payments",
                     "retention.schools", "retention.audit"):
            tx.run(name)
        tx.run("settings.update", (now, now, actor_person_id, "retention.purged_at"))
        tx.run("settings.update", ("next_year", now, actor_person_id, "site.mode"))
        tx.audit("retention.purge",
                 "Names, contact details, logins and uploads were deleted after "
                 f"the convention ({report['files_trashed']} file(s) trashed). "
                 "REDACTED: the anonymous record stays.",
                 actor_person_id=actor_person_id)
    settings.invalidate()

    # The arena's numbers are keyed by person id; they go too (best effort).
    try:
        from . import certamen_db
        certamen_db.execute("DELETE FROM arena_scores")
        certamen_db.execute("DELETE FROM arena_solved")
    except Exception:                              # noqa: BLE001
        pass

    # 4. Old backups out; the anonymous archive in.
    if client is not None:
        try:
            folder = backup.folder_id(client, root)
            report["backups_trashed"] = backup.prune(client, folder, 10_000,
                                                     everything_before=now)
            archive = client.mkdir(drive.root_folder(root, "Archive"), "Archive")
            with tempfile.TemporaryDirectory() as work:
                source = source_path or backup.local_database_copy(work)
                from ..workers import export as exporter
                conn = exporter.open_db(source)
                try:
                    path = exporter.export_sql(conn, pathlib.Path(work), anonymized=True)
                finally:
                    conn.close()
                data = gzip.compress(path.read_bytes(), mtime=0)
            year = now[:4]
            client.upload(archive, f"cajcl-{year}-archive.sql.gz", "application/gzip", data)
            report["archived"] = True
        except Exception as error:                 # noqa: BLE001
            report["archive_error"] = str(error)

    # 5. "See you next year".
    try:
        from . import pages
        pages.request_rebuild()
        report["rebuild"] = True
    except Exception as error:                     # noqa: BLE001
        report["rebuild_error"] = str(error)
    return report


REMINDER_TO = ("state@uhsjcl.org", site.PRESIDENT_EMAIL)


def reminder_due(tx) -> bool:
    """Once: the first morning within a week of the deletion date, unless it
    is already done or the reminder already went."""
    if settings.get(tx, "retention.purged_at"):
        return False
    if settings.get(tx, "retention.reminder_sent_at"):
        return False
    purge_on = settings.get(tx, "retention.purge_on")
    if not purge_on:
        return False
    # Due when the deletion date is at most a week away (or already past).
    return clock.parse_iso(purge_on) <= clock.parse_iso(clock.plus_days(7))


def reminder_text(tx) -> tuple[str, str]:
    purge_on = settings.get(tx, "retention.purge_on")
    when = clock.render_local(purge_on, with_time=False) if purge_on else "soon"
    subject = f"Reminder: delete the convention's personal data by {when}"
    text = (f"The privacy policy promises that names, contact details and uploads "
            f"from the convention are deleted on {when}.\n\n"
            f"Sign in at https://state.uhsjcl.org/#/sign-in with the login token "
            f"DEL-PRESI-DENTS (a code goes to this address) and open "
            f"Settings -> Retention. It shows exactly what will be deleted, and "
            f"needs the word {CONFIRM} typed to run.\n\n"
            "This is the only reminder.\n")
    return subject, text


PRESIDENT_EMAIL = site.PRESIDENT_EMAIL


def mark_reminder_sent(db) -> None:
    now = clock.now_iso()
    with db.tx() as tx:
        tx.run("settings.update", (now, now, None, "retention.reminder_sent_at"))
        tx.audit("retention.reminder",
                 "Emailed the reminder to delete the convention's personal data.")
    settings.invalidate()
