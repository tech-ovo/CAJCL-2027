"""The sponsor's roster: preview, idempotent commit, and per-person edits.

THE ONE THING THAT MUST NOT HAPPEN
    A sponsor creating their roster twice. It is the single most damaging
    accident available to them, and it must be impossible -- not unlikely.

    Preview issues a signed idempotency key. Commit stores that key in
    roster_imports, where a UNIQUE constraint makes a second commit return the
    first one's result instead of importing again. A double-click, a flaky
    connection, and an impatient refresh all land on the same guarantee, and it
    is a database constraint rather than an application check because an
    application check loses to two concurrent requests.

PREVIEW WRITES NOTHING
    Not a roster_imports row, not an audit entry, nothing. The key is a signed
    token rather than a database row, so a sponsor who tweaks their paste five
    times leaves nothing behind and we store no copies of abandoned text.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets

from . import auth, clock, drive, olympika, potluck, settings, stats, twofactor
from .db import Tx
from .names import parse_roster

# How long a preview stays committable. Long enough for a sponsor to read
# thirty rows carefully and fix a few; short enough that a key found in a
# browser history months later is inert.
PREVIEW_TTL_MINUTES = 120

# A paste larger than this is refused with a clear message rather than landing
# 5,000 rows in one transaction. Thirty is a normal chapter; the largest
# plausible chapter is well under a hundred.
MAX_PASTE_LINES = 500


class RosterError(Exception):
    """Something the sponsor can fix, phrased so they can fix it."""


def _signing_key() -> bytes:
    """Derived from the code pepper rather than being its own secret.

    One fewer thing in Modal Secrets, one fewer thing to rotate, and one fewer
    way for a future commissioner to deploy with half the secrets configured.
    Rotating the pepper invalidates outstanding preview keys, which is harmless:
    the sponsor previews again.
    """
    return hmac.new(auth._pepper(), b"roster-idempotency-v1", hashlib.sha256).digest()


def roster_fingerprint(existing: list[dict]) -> str:
    """What the chapter's roster looked like at a given moment.

    Ids and nothing else: a rename does not invalidate a preview, and does not
    need to. What matters is whether the SET of people changed while somebody
    was reviewing a paste, because that is the case where two sponsors each
    add the same twenty students and the chapter ends up with forty.
    """
    ids = sorted(int(person["id"]) for person in existing)
    joined = ",".join(str(i) for i in ids)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]


def issue_key(school_id: int, raw_text: str, roster_sha: str) -> str:
    """A signed idempotency key. No database row, no cleanup, no stored text."""
    payload = {
        "school_id": school_id,
        "text_sha": hashlib.sha256(raw_text.encode("utf-8")).hexdigest()[:32],
        # The roster this preview was reviewed against. See verify_key.
        # None is how a key made before this existed looks, and is accepted.
        "roster_sha": roster_sha,
        "issued_at": clock.now_iso(),
        "nonce": secrets.token_urlsafe(9),
    }
    body = base64.urlsafe_b64encode(json.dumps(payload, sort_keys=True).encode()).decode()
    signature = hmac.new(_signing_key(), body.encode(), hashlib.sha256).hexdigest()[:32]
    return f"{body}.{signature}"


def verify_key(key: str, school_id: int, raw_text: str,
               roster_sha: str | None = None) -> dict:
    """Check a key belongs to this school, this text, and is still fresh.

    Binding the key to a hash of the pasted text is what stops a sponsor from
    previewing one roster, editing the textarea, and committing the key against
    different names than the ones they reviewed.
    """
    try:
        body, signature = key.rsplit(".", 1)
        expected = hmac.new(_signing_key(), body.encode(), hashlib.sha256).hexdigest()[:32]
        if not hmac.compare_digest(signature, expected):
            raise ValueError
        payload = json.loads(base64.urlsafe_b64decode(body))
    except Exception:
        raise RosterError(
            "That preview is no longer valid. Paste your roster again and "
            "review it once more before confirming."
        ) from None

    if payload["school_id"] != school_id:
        raise RosterError("That preview belongs to a different chapter.")
    if payload["text_sha"] != hashlib.sha256(raw_text.encode("utf-8")).hexdigest()[:32]:
        raise RosterError(
            "The names changed since you previewed them. Review the list again "
            "before confirming."
        )
    age = (clock.now_utc() - clock.parse_iso(payload["issued_at"])).total_seconds()
    if age > PREVIEW_TTL_MINUTES * 60:
        raise RosterError("That preview has expired. Paste your roster again.")

    # THE ROSTER ITSELF CHANGED WHILE THIS PREVIEW WAS OPEN.
    #
    # A chapter can have two sponsors, and both may write. The key already
    # binds the pasted TEXT, so a sponsor cannot review one list and commit
    # another -- but it said nothing about the roster those names were checked
    # against. Two sponsors pasting the same twenty students at the same time
    # both previewed against an empty roster, both saw no duplicates, and both
    # committed. The chapter ended up with forty.
    #
    # Older keys carry no fingerprint. They are accepted rather than rejected:
    # a preview open across a deploy is a worse failure than the race this
    # closes, and the race needs two sponsors acting inside five minutes.
    if roster_sha is not None and payload.get("roster_sha") not in (None, roster_sha):
        raise RosterError(
            "Somebody else changed this chapter's roster while you were "
            "reviewing this list, so the duplicate check you saw is out of "
            "date. Paste it again and look at the warnings before confirming."
        )
    return payload


# ---------------------------------------------------------------------------
# Preview
# ---------------------------------------------------------------------------

def preview(tx: Tx, school: dict, raw_text: str,
            *, default_person_type: str = "delegate") -> dict:
    """Parse a paste into an editable preview. WRITES NOTHING.

    The existing roster is fetched ONCE and handed to the parser, so duplicate
    detection never issues a query per pasted line.
    """
    line_count = sum(1 for line in raw_text.splitlines() if line.strip())
    if line_count > MAX_PASTE_LINES:
        raise RosterError(
            f"That is {line_count:,} lines, and the most this accepts at once is "
            f"{MAX_PASTE_LINES:,}. Paste your roster in smaller batches."
        )

    existing = [dict(r) for r in tx.all("people.existing_names_for_dedupe", (school["id"],))]
    rows = parse_roster(
        raw_text,
        school_level=school["level"],
        existing=existing,
        default_person_type=default_person_type,
    )
    return {
        "rows": [r.to_dict() for r in rows],
        "idempotency_key": issue_key(school["id"], raw_text,
                                     roster_fingerprint(existing)),
        "parsed_count": len(rows),
        "warning_count": sum(1 for r in rows if r.warnings),
    }


# ---------------------------------------------------------------------------
# Commit
# ---------------------------------------------------------------------------

def commit(tx: Tx, school: dict, actor: auth.Principal, raw_text: str,
           key: str, rows: list[dict]) -> dict:
    """Create the roster. Idempotent on `key`.

    Everything here happens in ONE transaction: the import record, every person,
    every code, the audit entry, and both counter caches. A failure anywhere
    rolls back all of it, which is why a half-imported roster is not a state
    this system can reach.
    """
    # THE DOUBLE-CLICK GUARD RUNS FIRST, AND THE ORDER IS LOAD-BEARING.
    #
    # If this key has been seen, this roster already exists: return what the
    # first commit produced rather than a plausible approximation of it.
    #
    # It has to come before the staleness check below, because the first press
    # is itself what changes the roster. Checked the other way round, the second
    # press of a double-click is rejected as "somebody else changed this
    # roster" -- which is true, and is the same person, half a second ago.
    #
    # Skipping verification here is safe: a key only reaches this row by having
    # been verified when that row was written, and a forged key matches nothing.
    seen = tx.one("roster.import_by_key", (key,))
    if seen is not None:
        created = tx.all("roster.people_of_import", (seen["id"],))
        return {
            "created": [dict(r) for r in created],
            "committed_count": seen["committed_count"],
            "already_committed": True,
        }

    # Now the roster as it is NOW, against what the preview was reviewed
    # against.
    existing = [dict(r) for r in tx.all("people.existing_names_for_dedupe",
                                        (school["id"],))]
    verify_key(key, school["id"], raw_text, roster_fingerprint(existing))

    if not rows:
        raise RosterError("There is nobody in that list to add.")

    delegates_in = sum(1 for r in rows if r.get("person_type", "delegate") == "delegate")
    substitute = (check_substitution(tx, school, actor, "delegate", delegates_in)
                  | check_substitution(tx, school, actor, "adult",
                                       len(rows) - delegates_in))

    created_at = clock.now_iso()
    import_id = tx.insert("roster.import_create", (
        school["id"], actor.person_id, key, raw_text, len(rows), len(rows), created_at,
    ))

    created = []
    for row in rows:
        created.append(_insert_person(tx, school, row, created_at,
                                      import_id=import_id))
        if substitute:
            mark_substitute(tx, created[-1]["id"])

    delegates = sum(1 for r in rows if r.get("person_type") == "delegate")
    adults = len(rows) - delegates
    parts = []
    if delegates:
        parts.append(f"{delegates} delegate{'s' if delegates != 1 else ''}")
    if adults:
        parts.append(f"{adults} adult{'s' if adults != 1 else ''}")

    tx.audit(
        "roster.import",
        f"{actor.display_name} added {' and '.join(parts)} to {school['name']}.",
        actor_person_id=actor.person_id,
        impersonator_person_id=actor.impersonator_person_id,
        school_id=school["id"],
        entity_type="school", entity_id=school["id"],
    )
    stats.recompute(tx, school["id"], settings=settings.fee_settings(tx))

    # THE CODES COME BACK, and this is the only moment they can.
    #
    # They are stored as an HMAC and cannot be read again by anybody, including
    # this program. An earlier version stripped them here on the reasoning that
    # nothing read them -- which was true, and was the bug: the sponsor was
    # sent back to the roster to print a packet that could only ever show
    # blocks, so a pasted roster produced thirty sheets nobody could sign in
    # with.
    #
    # The REPLAY path below cannot return them and does not pretend to. That
    # asymmetry is real and the screen says so rather than papering over it.
    return {
        "created": created,
        "committed_count": len(created),
        "already_committed": False,
    }


# The three-digit half of a printed person number: 07014 is chapter 07, their
# 14th person. Nine hundred and ninety-nine is far beyond any real chapter --
# the largest here brings about sixty -- so this is a backstop against a script
# or a repeated paste, not a rule anybody registers into.
MAX_PER_SCHOOL = 999


def _insert_person(tx: Tx, school: dict, row: dict, created_at: str,
                   *, import_id: int | None = None) -> dict:
    """Insert one parsed row and mint their code.

    The database CHECK constraints are the real enforcement of the person-type
    split; this function simply avoids handing them anything they would reject,
    so a sponsor sees a clear message instead of a constraint violation.
    """
    person_type = row.get("person_type", "delegate")
    is_delegate = person_type == "delegate"
    adult_type = None if is_delegate else (row.get("adult_type") or "chaperone")

    if not (row.get("first_name") or row.get("last_name")):
        raise RosterError("One of those rows has no name at all.")

    # THREE DIGITS, SO NINE HUNDRED AND NINETY-NINE PEOPLE.
    #
    # The largest chapter at this convention brings about sixty, so this is not
    # a limit anybody meets by registering; it is a limit somebody meets by
    # pasting the same list two hundred times or by pointing a script at it.
    # Refused here with a sentence, rather than by the UNIQUE index with a
    # constraint error nobody can act on.
    if tx.value("people.next_school_seq", (school["id"],), default=1) > MAX_PER_SCHOOL:
        raise RosterError(
            f"{school['name']} already has {MAX_PER_SCHOOL} people, which is "
            "as many as one chapter can hold. If that is wrong, a registration "
            "chair can look at what is on the roster.")

    person_id = tx.insert("people.create", (
        school["id"], person_type, adult_type, row.get("adult_type_other"),
        row.get("first_name") or "", row.get("middle_name") or None,
        row.get("last_name") or "", row.get("suffix") or None,
        row.get("raw"),
        row.get("grade") if is_delegate else None,
        row.get("latin_level") if is_delegate else None,
        row.get("meal"),
        None if is_delegate else row.get("cell_phone"),
        None if is_delegate else row.get("email"),
        None if is_delegate else row.get("latin_knowledge"),
        None if is_delegate else row.get("availability_note"),
        f"pending-{secrets.token_hex(16)}",   # replaced by issue_code below
        "DEL" if is_delegate else "VOL", 1, created_at,
        created_at, created_at, import_id,
        school["id"],          # again, for the school_seq subquery
    ))

    role_key = "delegate" if is_delegate else "sponsor" if adult_type == "sponsor" else "delegate"
    role = tx.one("roles.by_key", (role_key,))
    tx.run("people.grant_role", (person_id, role["id"], None, created_at))

    prefix = auth.code_prefix_for(person_type, adult_type)
    # THE CODE IS RETURNED, because this is the only moment it is readable.
    #
    # It used to be minted and dropped on the floor, which was harmless while
    # the only caller was a roster paste -- thirty codes nobody reads, printed
    # later from the packet. It stopped being harmless the moment a screen
    # added ONE person and had to hand them their code: the caller either
    # showed a blank, or minted a second code over the top of the first.
    code = auth.issue_code(tx, person_id, prefix)

    return {
        "id": person_id,
        "first_name": row.get("first_name") or "",
        "last_name": row.get("last_name") or "",
        "person_type": person_type,
        "code": code,
    }


# ---------------------------------------------------------------------------
# Per-person operations
# ---------------------------------------------------------------------------

def cancel(tx: Tx, school: dict, actor: auth.Principal, person: dict) -> str:
    """Mark someone cancelled. Returns the status applied.

    THERE ARE NO REFUNDS. Which of the two cancelled states applies depends on
    whether the chapter has already paid:

      - nothing paid yet  -> 'cancelled', and the invoice falls by their fee.
      - anything paid     -> 'cancelled_paid'. They still count toward the
                             amount owed, so the balance keeps reading zero
                             instead of turning into a credit nobody will refund.

    Decided here, from the payment record, rather than asked of the sponsor --
    a sponsor should not have to know the billing policy to remove a student.
    """
    if person.get("approval") == "pending":
        raise RosterError(
            "That student is still waiting for approval. Approve them to add "
            "them to the roster, or deny them to remove them.")

    paid = tx.value("stats.paid_for_school", (school["id"],), default=0) or 0
    status = "cancelled_paid" if paid > 0 else "cancelled"

    now = clock.now_iso()
    tx.run("people.cancel", (status, now, now, person["id"]))
    # Their sessions die with their registration: they are not attending, and
    # the printed sheet in their bag is now a credential to nothing.
    tx.run("auth.session_revoke_all_for_person", (now, person["id"]))

    name = f"{person['first_name']} {person['last_name']}".strip()
    note = (" Their fee still counts, because the chapter has already paid."
            if status == "cancelled_paid" else "")
    tx.audit(
        "person.cancel",
        f"{actor.display_name} cancelled {name} at {school['name']}.{note}",
        actor_person_id=actor.person_id,
        impersonator_person_id=actor.impersonator_person_id,
        school_id=school["id"], entity_type="person", entity_id=person["id"],
        changed_fields=["status"],
    )
    stats.recompute(tx, school["id"], settings=settings.fee_settings(tx))
    return status


def restore(tx: Tx, school: dict, actor: auth.Principal, person: dict) -> None:
    """Undo a cancellation. Their old code and sessions stay revoked.

    Restoring puts them back on the roster; it does NOT resurrect the sessions
    that were killed when they were cancelled. If they still have their printed
    sheet the code on it works, because the code itself was never changed.
    """
    if person.get("first_name") == "REDACTED":
        raise RosterError("A redacted attendee cannot be restored.")
    tx.run("people.restore", (clock.now_iso(), person["id"]))
    name = f"{person['first_name']} {person['last_name']}".strip()
    tx.audit(
        "person.restore",
        f"{actor.display_name} restored {name} to the roster at {school['name']}.",
        actor_person_id=actor.person_id,
        impersonator_person_id=actor.impersonator_person_id,
        school_id=school["id"], entity_type="person", entity_id=person["id"],
        changed_fields=["status"],
    )
    stats.recompute(tx, school["id"], settings=settings.fee_settings(tx))


# ---------------------------------------------------------------------------
# Substitutes (migration 004)
# ---------------------------------------------------------------------------
#
# Until activity sheets are due (`deadline.forms_due`, February 13), a sponsor
# adds whoever they like. After it, every person they add is a SUBSTITUTE, and
# there must be a free place: each person removed after the due date opens one
# place of the same kind (student or adult). There is no "swap" action; remove,
# then add. After `deadline.substitutions` (February 26) a sponsor can add
# nobody. Registration Chairs and Presidents are not limited (the Friday desk
# adds walk-ons), but what they add after the due date is a substitute too.

def substitution_room(tx: Tx, school: dict, person_type: str) -> int:
    due = stats._due(tx)
    return int(tx.value("people.substitution_room",
                        (school["id"], person_type, due, school["id"], person_type,
                         school["id"]),
                        default=0) or 0)


def substitution_status(tx: Tx, school: dict) -> dict:
    """For the roster: are we past the due date, and how many places are open."""
    due = stats._due(tx)
    closes = settings.get(tx, "deadline.substitutions")
    if not clock.is_past(due):
        return {"active": False}
    return {"active": True, "due": due, "closes": closes,
            "closed": bool(closes and clock.is_past(closes)),
            "delegates": max(0, substitution_room(tx, school, "delegate")),
            "adults": max(0, substitution_room(tx, school, "adult"))}


def check_substitution(tx: Tx, school: dict, actor: auth.Principal,
                       person_type: str, count: int = 1) -> bool:
    """Call BEFORE adding `count` people of one kind. Returns True when they
    will be substitutes; raises RosterError when a sponsor has no room."""
    if count <= 0 or not clock.is_past(stats._due(tx)):
        return False
    if actor.scopes & {"*", "registration"}:
        return True
    closes = settings.get(tx, "deadline.substitutions")
    if closes and clock.is_past(closes):
        raise RosterError(
            f"Substitutions closed on {clock.render_local(closes, with_time=False)}. "
            "For a change now: state@uhsjcl.org.")
    room = substitution_room(tx, school, person_type)
    if room < count:
        kind = "student" if person_type == "delegate" else "adult"
        raise RosterError(
            f"Activity sheets were due on "
            f"{clock.render_local(stats._due(tx), with_time=False)}, so a new "
            f"{kind} can only replace someone. Remove the {kind} they replace "
            f"first; that opens a place." + (f" ({room} open now.)" if room > 0 else ""))
    return True


def mark_substitute(tx: Tx, person_id: int) -> None:
    tx.run("people.set_substitute", (1, clock.now_iso(), person_id))


def registration_finished(tx: Tx, person: dict) -> bool:
    """Has this person finished their part online? A delegate: the activity
    sheet submitted or waived. An adult: their sheet submitted (SCL adults
    have none to fill in)."""
    if person["person_type"] == "delegate":
        if person.get("activity_sheet_waived"):
            return True
        form_type = "student_activity"
    else:
        if person.get("adult_type") == "scl":
            return True
        form_type = "adult_registration"
    row = tx.one("forms.get_submission", (person["id"], form_type))
    return bool(row and row["status"] == "submitted")


def approve(tx: Tx, school: dict, actor: auth.Principal, person: dict) -> None:
    """A sponsor approving a finished registration (Convention Book, Step 3).

    Someone who joined with the join code is counted, billed and fed from this
    moment. Everyone approved stops being able to change their own
    registration; their sponsor and the chairs still can, and the sponsor can
    unlock it again.
    """
    if person.get("status") != "active" or person.get("approval") == "denied":
        raise RosterError("Only someone on the roster can be approved.")
    if person["person_type"] == "adult" and person.get("adult_type") == "sponsor":
        raise RosterError("Sponsors are not approved.")
    if person.get("approved_at"):
        raise RosterError(f"{person['first_name']} is already approved.")
    if not registration_finished(tx, person):
        raise RosterError(
            f"{person['first_name']} has not finished their "
            f"{'activity' if person['person_type'] == 'delegate' else 'registration'} "
            f"sheet yet.")
    joining = person.get("approval") == "pending"
    substitute = (check_substitution(tx, school, actor, person["person_type"])
                  if joining else False)
    now = clock.now_iso()
    tx.run("people.approve_registration", (now, actor.person_id, now, person["id"]))
    if substitute:
        mark_substitute(tx, person["id"])
    name = f"{person['first_name']} {person['last_name']}".strip()
    tx.audit(
        "person.approve",
        f"{actor.display_name} approved {name} at {school['name']}.",
        actor_person_id=actor.person_id,
        impersonator_person_id=actor.impersonator_person_id,
        school_id=school["id"], entity_type="person", entity_id=person["id"],
        changed_fields=["approval", "approved_at"],
    )
    stats.recompute(tx, school["id"], settings=settings.fee_settings(tx))


def unlock(tx: Tx, school: dict, actor: auth.Principal, person: dict) -> None:
    """Let an approved person change their own registration again. They stay
    on the roster and the invoice; approve them again when they are done."""
    if not person.get("approved_at"):
        raise RosterError(f"{person['first_name']} is not approved, so there is "
                          f"nothing to unlock.")
    tx.run("people.unlock_registration", (clock.now_iso(), person["id"]))
    name = f"{person['first_name']} {person['last_name']}".strip()
    tx.audit(
        "person.unlock",
        f"{actor.display_name} unlocked {name}'s registration so they can edit it.",
        actor_person_id=actor.person_id,
        impersonator_person_id=actor.impersonator_person_id,
        school_id=school["id"], entity_type="person", entity_id=person["id"],
        changed_fields=["approved_at"],
    )


def deny(tx: Tx, school: dict, actor: auth.Principal, person: dict) -> None:
    """A sponsor turning a student down. ALL of their data is removed.

    That is the existing redaction, not a new mechanism: every personal field,
    their sessions, their code, their form answers and contest entries, and
    their name in the audit log. What remains is an anonymous row, because the
    audit log and other tables point at `people(id)` and the printed person
    number must never be handed to somebody else.
    """
    if person.get("approval") != "pending":
        raise RosterError("That student is not waiting for approval.")
    redact(tx, school, actor, person)         # marks them 'denied'
    tx.audit(
        "person.deny",
        f"{actor.display_name} denied attendee #{person['id']} at "
        f"{school['name']}. Their details were removed.",
        actor_person_id=actor.person_id,
        impersonator_person_id=actor.impersonator_person_id,
        school_id=school["id"], entity_type="person", entity_id=person["id"],
        changed_fields=["approval"],
    )


def regenerate_code(tx: Tx, school: dict, actor: auth.Principal, person: dict) -> str:
    """Issue a new code and kill everything derived from the old one.

    Returns the new code ONCE. The caller must immediately offer a
    single-attendee reprint: without it the sponsor is holding a packet page
    whose QR no longer works, with no obvious way to produce a new one.
    """
    if person.get("first_name") == "REDACTED":
        raise RosterError("A redacted attendee cannot have their login token reissued.")
    new_code = auth.issue_code(tx, person["id"], person["code_prefix"])
    tx.run("auth.session_revoke_all_for_person", (clock.now_iso(), person["id"]))

    name = f"{person['first_name']} {person['last_name']}".strip()
    tx.audit(
        "person.code_regenerate",
        f"{actor.display_name} issued a new login token for {name}. "
        f"The previous code and every device signed in with it stopped working.",
        actor_person_id=actor.person_id,
        impersonator_person_id=actor.impersonator_person_id,
        school_id=school["id"], entity_type="person", entity_id=person["id"],
        changed_fields=["code_hmac"],
    )
    return new_code


def mark_paper_form(tx: Tx, school: dict, actor: auth.Principal, person: dict,
                    form_type: str, received: bool, kind: str = "scan",
                    recompute: bool = True) -> None:
    """Record a Registration Chair's tick for one form.

    `kind` "scan": the scan is in the chapter's Drive folder (`received`, what
    completion counts). "paper": the signed original arrived in the mail.
    "waive": the form is not needed from this person (counts as both).
    Records the tick ONLY -- no medical information, no file.
    """
    expected = ("student_waiver", "student_medical") if person["person_type"] == "delegate"         else ("adult_medical",)
    if form_type == "medical":
        form_type = "student_medical" if person["person_type"] == "delegate" else "adult_medical"
    if form_type not in expected:
        raise RosterError(f"{form_type.replace('_', ' ').capitalize()} is not a form "
                          f"{person['first_name']} has to return.")
    if kind not in ("scan", "paper", "waive"):
        raise RosterError("Say whether the scan or the paper arrived.")

    query = {"scan": "forms.mark_paper", "paper": "forms.mark_paper_original",
             "waive": "forms.mark_paper_waived"}[kind]
    tx.run(query, (person["id"], form_type, 1 if received else 0,
                   actor.person_id, clock.now_iso()))
    name = f"{person['first_name']} {person['last_name']}".strip()
    label = {"student_waiver": "waiver", "student_medical": "medical form",
             "adult_medical": "medical form"}[form_type]
    if kind == "waive":
        sentence = (f"{actor.display_name} {'waived' if received else 'stopped waiving'} "
                    f"{name}'s {label}.")
    else:
        what = "scan" if kind == "scan" else "signed paper"
        sentence = (f"{actor.display_name} marked {name}'s {label} {what} as "
                    f"{'received' if received else 'not received'}.")
    tx.audit(
        "paper_form.mark",
        sentence,
        actor_person_id=actor.person_id,
        impersonator_person_id=actor.impersonator_person_id,
        school_id=school["id"], entity_type="person", entity_id=person["id"],
        changed_fields=[form_type],
    )
    if recompute:
        stats.recompute(tx, school["id"], settings=settings.fee_settings(tx))


def redact(tx: Tx, school: dict, actor: auth.Principal, person: dict) -> None:
    """Permanently redact a person's details everywhere in the system.

    Fulfills PRIVACY.md (§2.4, §8 item 5):
    - Retains database integrity (row in people is not deleted).
    - Sets all personal detail fields to 'REDACTED' (or NULL where appropriate).
    - Invalidates credentials (code HMAC randomized, sessions revoked).
    - Clears roles and sponsor grants.
    - Unranks and redacts contest entries, quietly trashing associated Drive files.
    - Deletes photo contest entries, quietly trashing the photos and thumbnails.
    - Deletes Olympika sign-ups, and teams the person captained.
    - Takes their name off their chapter's activities-potluck sign-ups.
    - Redacts historical audit log sentences mentioning the person by name.
    - Redacts occurrences in original roster imports.
    - Records an audited 'person.redact' action with no personal details.
    - Recomputes school stats.
    """
    person_id = int(person["id"])
    now = clock.now_iso()

    # A student who never got past "pending" was never billable, so redacting
    # them must not leave a `cancelled_paid` row the invoice would still count.
    # Redacting one IS denying them, whoever pressed the button.
    pending = person.get("approval") == "pending"
    if pending:
        status = "cancelled"
        tx.run("people.set_approval", ("denied", now, person_id))
    elif person.get("status") == "active":
        paid = tx.value("stats.paid_for_school", (school["id"],), default=0) or 0
        status = "cancelled_paid" if paid > 0 else "cancelled"
    else:
        status = person.get("status", "cancelled")

    cancelled_at = person.get("cancelled_at") or now
    code_hmac = f"redacted-{person_id}-{secrets.token_hex(16)}"

    # 1. Overwrite people row
    if person.get("person_type") == "delegate":
        tx.run("people.redact_delegate", (code_hmac, status, cancelled_at, now, person_id))
    else:
        tx.run("people.redact_adult", (code_hmac, status, cancelled_at, now, person_id))

    # 2. Revoke sessions, roles, and grants
    tx.run("auth.session_revoke_all_for_person", (now, person_id))
    tx.run("people.revoke_all_roles", (person_id,))
    tx.run("grants.delete_all_for_person", (person_id,))

    # 3. Contest entries: unrank ballots, trash files, and redact entry fields
    contest_entries = tx.all("contests.entries_for_person", (person_id,))
    for entry in contest_entries:
        tx.run("contests.ballots_reopen_for_entry", (now, entry["id"]))
        tx.run("contests.ballot_places_delete_for_entry", (entry["id"],))
        file_id = entry.get("drive_file_id")
        if file_id:
            try:
                drive.client().trash(file_id)
            except Exception:
                pass
    if contest_entries:
        tx.run("contests.redact_for_person", (now, person_id))

    # 3b. Photo contest entries: a photo may show their face, and its name in
    # Drive is theirs. Both files are trashed and the rows deleted outright.
    photo_entries = tx.all("photos.entries_for_person", (person_id,))
    for entry in photo_entries:
        for file_id in (entry.get("drive_file_id"), entry.get("drive_thumb_id")):
            if file_id:
                try:
                    drive.client().trash(file_id)
                except Exception:
                    pass
    if photo_entries:
        tx.run("photos.entries_delete_for_person", (person_id,))

    # 3c. Olympika: their sign-ups, and any team they were the one delegate
    # signing up. A captain's name is the team's only link to a person.
    olympika.forget_person(tx, person_id, now)

    # 3d. Activities potluck: sign-ups they made stay, nameless.
    potluck.forget_person(tx, person_id)
    twofactor.forget_person(tx, person_id)

    # 3e. Certamen arena: their points (a separate database, so best effort; it
    # holds only ids and numbers, never a name).
    try:
        from . import certamen_db
        certamen_db.forget_person(person_id)
    except Exception as error:      # never block a redaction on the arena
        print(f"[certamen] could not forget person {person_id}: {error}")

    # 4. Roster imports: scrub raw text if imported from a paste
    import_id = person.get("roster_import_id")
    if import_id:
        import_row = tx.one("roster.import_get", (import_id,))
        if import_row and import_row.get("raw_text"):
            raw_text = import_row["raw_text"]
            for token in [person.get("raw_name_input"), f"{person.get('first_name', '')} {person.get('last_name', '')}".strip()]:
                if token and token in raw_text:
                    raw_text = raw_text.replace(token, "REDACTED")
            tx.run("roster.import_update_raw_text", (raw_text, import_id))

    # 5. Audit log: replace candidate names in historical summaries
    first_name = (person.get("first_name") or "").strip()
    last_name = (person.get("last_name") or "").strip()
    full_name = f"{first_name} {last_name}".strip()

    names_to_scrub = []
    if full_name and full_name != "REDACTED":
        names_to_scrub.append(full_name)
    if person.get("middle_name"):
        mid = f"{first_name} {person['middle_name']} {last_name}".strip()
        if mid and mid not in names_to_scrub:
            names_to_scrub.append(mid)
    if person.get("raw_name_input"):
        raw_in = person["raw_name_input"].strip()
        if raw_in and raw_in != "REDACTED" and raw_in not in names_to_scrub:
            names_to_scrub.append(raw_in)
    rev_name = f"{last_name}, {first_name}".strip()
    if rev_name and rev_name != "," and rev_name not in names_to_scrub:
        names_to_scrub.append(rev_name)

    candidate_rows = {}
    for r in tx.all("audit.by_entity_person", (person_id,)):
        candidate_rows[r["id"]] = r["summary"]
    for r in tx.all("audit.by_actor_person", (person_id,)):
        candidate_rows[r["id"]] = r["summary"]
    if full_name and full_name != "REDACTED":
        for r in tx.all("audit.by_school_mentioning_name", (school["id"], f"%{full_name}%")):
            candidate_rows[r["id"]] = r["summary"]

    for row_id, summary in candidate_rows.items():
        new_summary = summary
        for name in names_to_scrub:
            if name in new_summary:
                new_summary = new_summary.replace(name, "REDACTED")
        if first_name and first_name != "REDACTED" and last_name and last_name != "REDACTED":
            if f"{first_name} {last_name}" in new_summary:
                new_summary = new_summary.replace(f"{first_name} {last_name}", "REDACTED")
        while "REDACTED REDACTED" in new_summary:
            new_summary = new_summary.replace("REDACTED REDACTED", "REDACTED")

        if new_summary != summary and "REDACTED" in new_summary:
            tx.run("audit.redact_summary", (new_summary, row_id))

    # 6. Audit this operation (without the person's name)
    tx.audit(
        "person.redact",
        f"{actor.display_name} redacted attendee #{person_id} at {school['name']}.",
        actor_person_id=actor.person_id,
        impersonator_person_id=actor.impersonator_person_id,
        school_id=school["id"],
        entity_type="person",
        entity_id=person_id,
        changed_fields=["first_name", "last_name", "status"],
    )

    # 7. Recompute school stats
    stats.recompute(tx, school["id"], settings=settings.fee_settings(tx))

