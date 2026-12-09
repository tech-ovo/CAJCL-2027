"""Each chapter's Drive folder for scanned forms (migration 006).

Sponsors upload scans of every student's signed waiver and medical form, and
every adult's medical form, to their chapter's own folder. The originals are
still mailed with the check. A Registration Chair ticks "scan received" on the
roster (that is what counts for completion) and "paper received" when the
originals arrive.

THE SITE MAKES AND SHARES THE FOLDERS; IT NEVER OPENS THE FILES.
    Under the folder in `drive.forms_root`, one per chapter, named
    "17 — University High School [HS] — Irvine" (the printed chapter number;
    the city only when there is one). Shared as EDITOR with every active,
    approved sponsor of the chapter -- both their contact address and their
    sign-in address -- without Google's notification email and without letting
    them share it on. An address that stops being anyone's loses its access.
    `forms_folder_shares` remembers what was shared and why a share failed
    (usually: no Google account for that address), so a chair can see it.

WHEN
    `sync(db, school_id)` after a chapter is created (its result goes on the
    chair's screen and into the welcome email), after anything that changes a
    chapter's sponsors or their addresses (as a background task), from
    Chapters → "Scanned forms", and nightly for every chapter.

DELETION
    The post-convention deletion and the demo reset trash every chapter's
    folder (`trash_all`); Drive empties its trash after 30 days.
"""

from __future__ import annotations

import sys

from . import clock, drive, settings

URL = "https://drive.google.com/drive/folders/{}"


def url(folder_id: str | None) -> str | None:
    if not folder_id:
        return None
    if isinstance(drive_client_or_none(), drive.LocalDrive):
        return f"local:{folder_id}"
    return URL.format(folder_id)


def drive_client_or_none():
    try:
        return drive.client("Scanned forms")
    except drive.DriveUnavailable:
        return None


def folder_name(school: dict) -> str:
    """'17 — University High School [HS] — Irvine'."""
    parts = []
    if school.get("number") is not None:
        parts.append(f"{school['number']:02d}")
    level = f" [{school['level']}]" if school.get("level") else ""
    parts.append(f"{school['name']}{level}")
    if school.get("city"):
        parts.append(school["city"])
    return " — ".join(parts)


def _wanted(tx, school_id: int) -> dict[str, str]:
    """address (lower case) -> whose it is."""
    out: dict[str, str] = {}
    for row in tx.all("formsfolder.addresses", (school_id,)):
        name = f"{row['first_name']} {row['last_name']}".strip()
        for address in (row["email"], row["login_email"]):
            address = (address or "").strip().lower()
            if address and "@" in address:
                out.setdefault(address, name)
    return out


def sync(db, school_id: int) -> dict:
    """Make the folder if needed, share it with whoever should have it and
    unshare whoever should not. Never raises for a Drive problem: the answer
    says what happened.

    Returns {folder_id, url, shared: [{email, name}], failed: [{email, name,
    error}], error} -- `error` set when nothing could be done at all.
    """
    with db.read() as tx:
        school = dict(tx.one("formsfolder.school", (school_id,)) or {})
        if not school:
            return {"folder_id": None, "url": None, "shared": [], "failed": [],
                    "error": "No such chapter."}
        root = settings.get(tx, "drive.forms_root")
        wanted = _wanted(tx, school_id)
        known = {r["email"].lower(): dict(r) for r in tx.all("formsfolder.shares",
                                                           (school_id,))}
    result = {"folder_id": school.get("forms_folder_id"), "url": None,
              "shared": [], "failed": [], "error": None}

    client = drive_client_or_none()
    if client is None or not (root or isinstance(client, drive.LocalDrive)):
        result["error"] = ("The Drive connection or the forms folder is not set "
                           "up, so no folder was made.")
        return result

    now = clock.now_iso()
    changes: list[tuple] = []          # ('save', email, state, error) | ('delete', email)
    folder_id = school.get("forms_folder_id")
    made = False
    try:
        if not folder_id:
            folder_id = client.mkdir(drive.root_folder(root, "Scanned forms"),
                                     folder_name(school))
            made = True
        for email, name in sorted(wanted.items()):
            row = known.get(email)
            if row and row["state"] == "shared":
                result["shared"].append({"email": email, "name": name})
                continue
            problem = client.share(folder_id, email)
            if problem:
                result["failed"].append({"email": email, "name": name, "error": problem})
                changes.append(("save", email, "failed", problem[:300]))
            else:
                result["shared"].append({"email": email, "name": name})
                changes.append(("save", email, "shared", None))
        for email, row in known.items():
            if email not in wanted:
                if row["state"] == "shared":
                    client.unshare(folder_id, email)
                changes.append(("delete", email))
    except drive.DriveUnavailable as problem:
        result["error"] = str(problem)
        print(f"[forms folder] chapter {school_id}: {problem}", file=sys.stderr)

    result["folder_id"] = folder_id
    result["url"] = url(folder_id)
    if made or changes:
        with db.tx() as tx:
            if made:
                tx.run("formsfolder.set_folder", (folder_id, now, school_id))
            for change in changes:
                if change[0] == "save":
                    tx.run("formsfolder.share_save", (school_id, change[1], change[2],
                                                      change[3], now))
                else:
                    tx.run("formsfolder.share_delete", (school_id, change[1]))
            shared = sum(1 for c in changes if c[0] == "save" and c[2] == "shared")
            failed = sum(1 for c in changes if c[0] == "save" and c[2] == "failed")
            removed = sum(1 for c in changes if c[0] == "delete")
            bits = []
            if made:
                bits.append("made its forms folder")
            if shared:
                bits.append(f"shared it with {shared} address{'es' if shared != 1 else ''}")
            if failed:
                bits.append(f"could not share it with {failed}")
            if removed:
                bits.append(f"stopped sharing it with {removed}")
            tx.audit("school.forms_folder",
                     f"{school['name']}: " + ", ".join(bits) + ".",
                     school_id=school_id, entity_type="school", entity_id=school_id)
    return result


def sync_quietly(db, school_id: int) -> None:
    """For background tasks: never raises."""
    try:
        sync(db, school_id)
    except Exception as error:   # pragma: no cover - logged, not fatal
        print(f"[forms folder] chapter {school_id}: {error!r}", file=sys.stderr)


def sync_all(db) -> dict:
    """Every active chapter. The nightly job and the chairs' button."""
    with db.read() as tx:
        ids = [r["id"] for r in tx.all("formsfolder.chapters")]
    out = {"chapters": 0, "failed": 0, "errors": []}
    for school_id in ids:
        result = sync(db, school_id)
        out["chapters"] += 1
        out["failed"] += len(result["failed"])
        if result["error"]:
            out["errors"].append(result["error"])
            if "not set up" in result["error"]:
                break
    return out


def report(db) -> dict:
    """For the Registration Chairs: every chapter, how many files its folder
    holds, who it is shared with, and which shares failed and why."""
    with db.read() as tx:
        chapters = [dict(r) for r in tx.all("formsfolder.chapters")]
        root = settings.get(tx, "drive.forms_root")
        shares: dict[int, list[dict]] = {}
        for row in tx.all("formsfolder.all_shares"):
            shares.setdefault(row["school_id"], []).append(dict(row))
        sponsors = {c["id"]: _wanted(tx, c["id"]) for c in chapters}
    counts: dict[str, int] = {}
    error = None
    client = drive_client_or_none()
    if client is None or not (root or isinstance(client, drive.LocalDrive)):
        error = "The Drive connection or the forms folder is not set up."
    else:
        try:
            for entry in client.count(drive.root_folder(root, "Scanned forms")):
                counts[entry["id"]] = int(entry.get("files") or 0)
        except drive.DriveUnavailable as problem:
            error = str(problem)
    rows = []
    for chapter in chapters:
        folder = chapter["forms_folder_id"]
        rows.append({
            "school_id": chapter["id"], "name": chapter["name"],
            "number": chapter["number"], "level": chapter["level"],
            "folder_url": url(folder),
            "files": counts.get(folder) if folder and not error else None,
            "emails": sorted(sponsors.get(chapter["id"], {}).keys()),
            "failed": [{"email": s["email"], "error": s["error"]}
                       for s in shares.get(chapter["id"], []) if s["state"] == "failed"],
        })
    return {"chapters": rows, "error": error}


def trash_all(db) -> int:
    """Trash every chapter's folder and forget them. Returns how many."""
    with db.read() as tx:
        folders = [r["forms_folder_id"] for r in tx.all("formsfolder.all_folders")]
    client = drive_client_or_none()
    trashed = 0
    if client is not None:
        for folder in folders:
            try:
                client.trash(folder)
                trashed += 1
            except drive.DriveUnavailable as problem:
                print(f"[forms folder] could not trash {folder}: {problem}", file=sys.stderr)
    with db.tx() as tx:
        tx.run("formsfolder.forget_all", ())
        tx.run("formsfolder.forget_shares", ())
        tx.audit("school.forms_folder",
                 f"Moved {trashed} chapter forms folder(s) to the Drive trash.")
    return trashed
