"""Email drafts a chair copies into their own mail and sends by hand.

The site sends exactly two kinds of email by itself: the six-digit sign-in code
and the alert when a sponsor changes their sign-in address (lib/twofactor.py).
Everything else a sponsor receives from the convention -- their login token, the
news that their check arrived -- is read by a person first. This module only
WRITES those emails; a Registration Chair checks them and sends them from
state@uhsjcl.org.

The wording is in the `documents` table (`sponsor_welcome_email`,
`payment_received_email`), editable on Settings -> Printed wording. The title is
the subject line. Placeholders are `{name}`; an unknown one is left as written,
so a typo shows up in the draft instead of crashing the page.
"""

from __future__ import annotations

import re

from . import clock, joining, settings
from .db import Tx

SITE = "state.uhsjcl.org"

_PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")


def fill(template: str, values: dict) -> str:
    return _PLACEHOLDER.sub(
        lambda m: str(values[m.group(1)]) if m.group(1) in values else m.group(0),
        template)


def _names(people: list[dict]) -> str:
    names = [f"{p['first_name']} {p['last_name']}".strip() for p in people]
    if len(names) <= 1:
        return "".join(names)
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + ", and " + names[-1]


def _greeting(people: list[dict]) -> str:
    return "Salvē" if len(people) == 1 else "Salvēte"


def _due(tx: Tx) -> str:
    deadline = settings.get(tx, "deadline.payment")
    return clock.render_local(deadline, with_time=False) if deadline else "the deadline"


def _draft(tx: Tx, key: str, values: dict, to: list[str]) -> dict:
    row = tx.one("documents.get", (key,))
    if row is None:
        return {"to": to, "subject": "", "body": ""}
    body = fill(row["body_md"], values).strip() + "\n"
    # One Registration Chair signs as one.
    chairs = str(values.get("registration_chairs") or "")
    if chairs and " and " not in chairs:
        body = body.replace(f"{chairs}, Registration Chairs", f"{chairs}, Registration Chair")
    return {"to": to, "subject": fill(row["title"], values), "body": body}


def registration_chairs(tx: Tx, fallback: str) -> str:
    """'Aurelian Shen and Yun Jen Yeh': whoever holds the Registration Chair
    role, so the email is signed by all of them, not just whoever sent it."""
    people = [dict(r) for r in tx.all("people.registration_chairs")]
    return _names(people) or fallback


def _folder_values(folder: dict | None) -> dict:
    if not folder or not folder.get("url"):
        return {"forms_folder": "(we will send the link separately)",
                "forms_folder_note": ""}
    failed = folder.get("failed") or []
    note = ""
    if failed:
        note = (" (could not be shared with "
                + _names([{"first_name": f.get("name") or f["email"], "last_name": ""}
                          for f in failed])
                + ")")
    return {"forms_folder": folder["url"], "forms_folder_note": note}


def sponsor_welcome(tx: Tx, school: dict, sponsors: list[dict],
                    chair_name: str, folder: dict | None = None) -> dict:
    """`sponsors` carry their freshly issued `code` and `email`.

    One email to every sponsor of the chapter, each token on its own labelled
    line: sponsors of one chapter work together and can remind each other.
    """
    lines = []
    for sponsor in sponsors:
        name = f"{sponsor['first_name']} {sponsor['last_name']}".strip()
        lines.append(f"Login token for {name}: {sponsor['code']}\n"
                     f"    Sign-in codes go to: {sponsor.get('email') or '(no address yet)'}")
    values = {
        "greeting": _greeting(sponsors),
        "sponsor_names": _names(sponsors),
        "chapter": school["name"],
        "site": SITE,
        "tokens": "\n\n".join(lines),
        "join_code": joining.display(school.get("join_code")) or "(none yet)",
        "payment_deadline": _due(tx),
        "chair_name": chair_name,
        "registration_chairs": registration_chairs(tx, chair_name),
        **_folder_values(folder),
    }
    to = [s["email"] for s in sponsors if s.get("email")]
    return _draft(tx, "sponsor_welcome_email", values, to)


def payment_received(tx: Tx, school: dict, sponsors: list[dict], *,
                     amount_cents: int, received_on: str, balance_cents: int,
                     chair_name: str) -> dict:
    from .printing import _calendar_day, money
    values = {
        "greeting": _greeting(sponsors),
        "sponsor_names": _names(sponsors) or "sponsor",
        "chapter": school["name"],
        "site": SITE,
        "amount": money(amount_cents),
        "received_on": _calendar_day(received_on),
        "balance": money(balance_cents),
        "chair_name": chair_name,
        "registration_chairs": registration_chairs(tx, chair_name),
    }
    to = [s["email"] for s in sponsors if s.get("email")]
    return _draft(tx, "payment_received_email", values, to)


def sponsors_of(tx: Tx, school_id: int) -> list[dict]:
    """Active sponsors of a chapter, with the address their mail should go to."""
    return [dict(r) for r in tx.all("people.sponsors_of_school", (school_id,))]
