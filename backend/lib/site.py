"""What the public sees at state.uhsjcl.org, and the way in at /_admin/.

THREE MODES (setting `site.mode`)
    coming_soon   the public sees a one-page landing; the full site, for chairs
                  getting ready, lives at /_admin/.
    open          registration is open: the full site is at the root.
    next_year     after the convention: a landing page again, saying see you
                  next year; the site stays at /_admin/.

    The mode is read by `scripts/build_site.py` while GitHub Actions builds the
    site, so switching it means a rebuild (about two minutes) and visitors never
    wait on Modal to find out which page to show. Both landing pages are text a
    President edits on Settings -> Site (`documents` rows `landing_coming_soon`
    and `landing_next_year`): a headline and a short Markdown body.

THE PRESIDENT SIGN-IN
    Login tokens do not survive from one convention to the next, so a new year
    starts with nobody able to sign in. The way in is an emailed six-digit code
    to PRESIDENT_EMAIL, which every Convention President reads. It opens a
    session for one system account, "Convention Presidents", holding scope `*`,
    from which the first chapters and board accounts are made. It is used every
    year, not only in an emergency.

    PRESIDENT_EMAIL is a constant ON PURPOSE: changing who can take over the
    whole site should take a commit, not a form.
"""

from __future__ import annotations

from . import clock, roster, settings
from .db import Tx

PRESIDENT_EMAIL = "conventionpresident@cajcl.org"
PRESIDENT_TITLE = "Convention Presidents"
BOARD_SCHOOL = "CAJCL State Board"

MODES = ("coming_soon", "open", "next_year")
LANDING_KEYS = {"coming_soon": "landing_coming_soon",
                "next_year": "landing_next_year"}


class SiteError(ValueError):
    pass


def mode(tx: Tx) -> str:
    value = settings.get(tx, "site.mode", "coming_soon")
    return value if value in MODES else "coming_soon"


def landing(tx: Tx) -> dict:
    out = {}
    for name, key in LANDING_KEYS.items():
        row = tx.one("documents.get", (key,))
        out[name] = {"title": row["title"] if row else "",
                     "body": row["body_md"] if row else ""}
    return out


def state(tx: Tx) -> dict:
    return {"mode": mode(tx), "landing": landing(tx)}


def save(tx: Tx, payload: dict, actor_id: int | None) -> list[str]:
    """Store the mode and the landing text. Returns the fields that changed."""
    changed = []
    now = clock.now_iso()
    wanted = payload.get("mode")
    if wanted is not None:
        if wanted not in MODES:
            raise SiteError("Choose Coming soon, Open or See you next year.")
        if wanted != mode(tx):
            tx.run("settings.update", (wanted, now, actor_id, "site.mode"))
            settings.invalidate()
            changed.append("mode")
    for name, key in LANDING_KEYS.items():
        text = (payload.get("landing") or {}).get(name)
        if not isinstance(text, dict):
            continue
        title = " ".join(str(text.get("title") or "").split())
        body = str(text.get("body") or "").strip()
        if not title:
            raise SiteError("Give each landing page a headline.")
        if len(title) > 120 or len(body) > 4000:
            raise SiteError("That landing page is too long for one screen.")
        current = tx.one("documents.get", (key,))
        if current is None or current["title"] != title or current["body_md"] != body:
            tx.run("documents.update", (title, body, now, actor_id, key))
            changed.append(key)
    return changed


def president_account(tx: Tx) -> int:
    """The id of the "Convention Presidents" account, made on first use.

    Inside the CAJCL State Board organization (no invoice, no roster, never a
    delegation). Holds `admin` (scope `*`). Its login token is random and never
    shown: the only way in is the code emailed to PRESIDENT_EMAIL. If that
    constant changed in a commit, the stored address follows it here.
    """
    now = clock.now_iso()
    found = tx.one("site.president", (PRESIDENT_TITLE,))
    if found is None:
        board = None
        for row in tx.all("schools.all_including_organizations"):
            if row["name"] == BOARD_SCHOOL:
                board = dict(row)
        if board is None:
            board_id = tx.insert("schools.create", (
                BOARD_SCHOOL, None, "organization", None, 0, 0, 0, None, None,
                now, now))
            tx.run("schools.stats_init", (board_id, now))
            board = dict(tx.one("schools.get", (board_id,)))
        created = roster._insert_person(tx, board, {
            "person_type": "adult", "adult_type": "other",
            "first_name": "Convention", "last_name": "Presidents",
        }, now)
        person_id = created["id"]
        role = tx.one("roles.by_key", ("admin",))
        tx.run("people.grant_role", (person_id, role["id"], None, now))
        tx.run("people.set_board_title", (PRESIDENT_TITLE, now, person_id))
        tx.audit("person.create",
                 "The Convention Presidents account was created for the "
                 "emailed President sign-in.",
                 school_id=board["id"], entity_type="person", entity_id=person_id)
        found = {"id": person_id, "login_email": None}
    if found["login_email"] != PRESIDENT_EMAIL:
        tx.run("twofactor.lock_login_email",
               (PRESIDENT_EMAIL, PRESIDENT_EMAIL, now, now, found["id"]))
    return found["id"]
