"""Emailed sign-in codes for sponsors and convention chairs.

    login token right ──► needs a code? ──no──► session (as before)
                               │ yes
                               ▼
              browser trusted in the last 14 days? ──yes──► session
                               │ no
                               ▼
         login_challenges row; six-digit code emailed; the browser gets the
         challenge token ──► POST /auth/verify with the code ──► session

WHO: `auth.TWO_FACTOR_SCOPES` -- `sponsor` and every global scope. Delegates
and ordinary adults never see this. Off entirely when the `auth.two_factor`
setting is.

WHERE THE CODE GOES: people.login_email, or for an adult who has none yet,
their contact email (people.email), which is what a chair typed when adding
the sponsor. The first code entered LOCKS that address.

A SPONSOR WHOSE EMAIL NEVER ARRIVES (a district filter, a typo) may give a
different address while their address is not yet locked. The new address
only counts once a code sent to it is entered; then it is locked and the
chairs are emailed to confirm the change. Chairs (any global scope) can never
change their own address: Registration Chairs set it for them.

LIMITS: a code lasts 10 minutes and survives 5 wrong tries; a challenge can
be re-sent 5 times, at most every 30 seconds; nobody is sent more than 10
codes an hour; a sponsor may change the address 3 times per sign-in.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import hmac
import html as _html
import re
import secrets
import sys

from . import auth, clock, mail, settings
from .catalog import ValidationError

CODE_MINUTES = 10
MAX_ATTEMPTS = 5
MAX_SENDS = 5
RESEND_SECONDS = 30
MAX_EMAILS_PER_HOUR = 10
MAX_EMAIL_CHANGES = 3
TRUST_DAYS = 14
MAX_TRUSTED_TOKENS = 10

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SITE_URL = "https://state.uhsjcl.org"


class ChallengeGone(auth.AuthError):
    """The challenge is unknown, used, expired or worn out. Start again."""


# ---------------------------------------------------------------------------
# Small pieces
# ---------------------------------------------------------------------------

def normalize_email(value: str | None) -> str:
    return (value or "").strip().lower()


def valid_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value)) and len(value) <= 254


def mask(email: str) -> str:
    """j•••@school.org -- enough to recognise, not enough to harvest."""
    if "@" not in email:
        return ""
    local, domain = email.split("@", 1)
    return (local[:1] + "•••@" + domain) if local else ("•••@" + domain)


def _new_code() -> str:
    return f"{secrets.randbelow(10 ** 6):06d}"


def _code_hmac(token_hash: str, code: str) -> str:
    """Bound to the challenge, so a code is useless on any other."""
    return hmac.new(auth._pepper(), f"2fa:{token_hash}:{code}".encode(),
                    hashlib.sha256).hexdigest()


def _scopes(tx, person_id: int) -> frozenset[str]:
    return frozenset(r["scope"] for r in tx.all("auth.scopes_for_person", (person_id,)))


def enabled(tx) -> bool:
    return settings.get_bool(tx, "auth.two_factor", True)


def required(tx, person_id: int) -> bool:
    return enabled(tx) and bool(_scopes(tx, person_id) & auth.TWO_FACTOR_SCOPES)


def may_change_email(scopes: frozenset[str], account: dict) -> bool:
    """A sponsor, not a chair, whose address is not locked yet."""
    return ("sponsor" in scopes and not (scopes & auth.GLOBAL_SCOPES)
            and not account["login_email_locked_at"])


def address_for(account: dict) -> str:
    if account["login_email"]:
        return normalize_email(account["login_email"])
    if account["person_type"] == "adult":
        return normalize_email(account["email"])
    return ""


def _emails_this_hour(tx, person_id: int) -> int:
    return tx.value("twofactor.emails_sent_since",
                    (person_id, clock.plus_minutes(-60)), default=0) or 0


def _send_code(email: str, code: str) -> None:
    subject = f"{code} is your CAJCL sign-in code"
    text = (f"Your CAJCL sign-in code is {code}.\n\n"
            f"It works for {CODE_MINUTES} minutes. If you did not just try to "
            "sign in, you can ignore this email; nobody can get in without "
            "this code.\n")
    html = (f"<p>Your CAJCL sign-in code is</p>"
            f"<p style=\"font-size:28px;font-weight:bold;letter-spacing:4px\">{code}</p>"
            f"<p>It works for {CODE_MINUTES} minutes. If you did not just try to "
            "sign in, you can ignore this email; nobody can get in without "
            "this code.</p>")
    mail.client().send(email, subject, text, html)


# ---------------------------------------------------------------------------
# Trusted browsers
# ---------------------------------------------------------------------------

def is_trusted(tx, person_id: int, tokens) -> bool:
    if not isinstance(tokens, list):
        return False
    now = clock.now_iso()
    for raw in tokens[:MAX_TRUSTED_TOKENS]:
        if not isinstance(raw, str) or not raw:
            continue
        row = tx.one("twofactor.trusted_by_token", (auth.hash_token(raw),))
        if row and row["person_id"] == person_id and row["expires_at"] > now:
            return True
    return False


# ---------------------------------------------------------------------------
# Starting: a login token was right
# ---------------------------------------------------------------------------

def start(db, person: dict, *, attempted: str, ip_hash: str,
          user_agent: str | None, via_magic_link: bool) -> dict:
    """Make a challenge and email its code. Returns what the browser needs."""
    with db.read() as tx:
        account = dict(tx.one("twofactor.account", (person["id"],)))
        scopes = _scopes(tx, person["id"])
        sent = _emails_this_hour(tx, person["id"])
    email = address_for(account)
    changeable = may_change_email(scopes, account)

    if not email and not changeable:
        raise auth.AuthError(
            "Your account has no email address for sign-in codes. Ask the "
            "Registration Chairs at state@uhsjcl.org to add one.")
    if sent >= MAX_EMAILS_PER_HOUR:
        raise auth.RateLimited(
            "Too many sign-in codes have been sent to this account. Wait an "
            "hour and try again.")

    raw = secrets.token_urlsafe(32)
    token_hash = auth.hash_token(raw)
    code = _new_code()
    now = clock.now_iso()
    with db.tx() as tx:
        tx.insert("twofactor.challenge_create", (
            person["id"], token_hash, _code_hmac(token_hash, code), email,
            1 if email else 0, 1 if via_magic_link else 0, now, now,
            clock.plus_minutes(CODE_MINUTES), (user_agent or "")[:200], ip_hash))
        tx.run("auth.attempt_record",
               (attempted, person["code_prefix"], ip_hash, 1, now))
        tx.audit("auth.code_sent",
                 f"{person['first_name']} {person['last_name']} entered their "
                 "login token" + (" and was emailed a sign-in code." if email
                                  else " and was asked for an email address."),
                 actor_person_id=person["id"], school_id=person["school_id"],
                 entity_type="person", entity_id=person["id"], ip_hash=ip_hash)
    if email:
        _send_code(email, code)
    return {"challenge": raw, "email": mask(email), "needs_email": not email,
            "can_change_email": changeable}


def _load(tx, raw: str) -> dict:
    if not isinstance(raw, str) or not raw:
        raise ChallengeGone("Sign in again with your login token.")
    row = tx.one("twofactor.challenge_by_token", (auth.hash_token(raw),))
    if row is None or row["used_at"]:
        raise ChallengeGone("Sign in again with your login token.")
    if row["expires_at"] <= clock.now_iso():
        raise ChallengeGone("That code has expired. Sign in again with your "
                            "login token to get a new one.")
    if row["attempts"] >= MAX_ATTEMPTS:
        raise ChallengeGone("Too many wrong codes. Sign in again with your "
                            "login token to get a new one.")
    return dict(row)


# ---------------------------------------------------------------------------
# Re-sending, and a different address
# ---------------------------------------------------------------------------

def resend(db, raw: str) -> dict:
    with db.read() as tx:
        challenge = _load(tx, raw)
        sent = _emails_this_hour(tx, challenge["person_id"])
    if not challenge["email"]:
        raise ValidationError(["Enter an email address first."])
    if challenge["sends"] >= MAX_SENDS or sent >= MAX_EMAILS_PER_HOUR:
        raise auth.RateLimited("That is as many codes as we can send for now. "
                               "Wait an hour and sign in again.")
    if clock.now_iso() < _plus_seconds(challenge["last_sent_at"], RESEND_SECONDS):
        raise auth.RateLimited("Wait half a minute before asking for another code.")

    token_hash = auth.hash_token(raw)
    code = _new_code()
    now = clock.now_iso()
    with db.tx() as tx:
        tx.run("twofactor.challenge_resend", (
            _code_hmac(token_hash, code), now, clock.plus_minutes(CODE_MINUTES),
            challenge["id"]))
        tx.audit("auth.code_sent", "A sign-in code was sent again.",
                 actor_person_id=challenge["person_id"],
                 entity_type="person", entity_id=challenge["person_id"])
    _send_code(challenge["email"], code)
    return {"email": mask(challenge["email"])}


def change_email(db, raw: str, new_email: str) -> dict:
    new_email = normalize_email(new_email)
    with db.read() as tx:
        challenge = _load(tx, raw)
        account = dict(tx.one("twofactor.account", (challenge["person_id"],)))
        scopes = _scopes(tx, challenge["person_id"])
        sent = _emails_this_hour(tx, challenge["person_id"])
    if not may_change_email(scopes, account):
        raise auth.ForbiddenError(
            "This account's email address cannot be changed here. Write to "
            "state@uhsjcl.org.")
    if not valid_email(new_email):
        raise ValidationError(["Enter a whole email address, like name@school.org."])
    if challenge["email_changes"] >= MAX_EMAIL_CHANGES:
        raise auth.RateLimited("That is as many addresses as you can try for "
                               "now. Write to state@uhsjcl.org for help.")
    if challenge["sends"] >= MAX_SENDS or sent >= MAX_EMAILS_PER_HOUR:
        raise auth.RateLimited("That is as many codes as we can send for now. "
                               "Wait an hour and sign in again.")

    token_hash = auth.hash_token(raw)
    code = _new_code()
    now = clock.now_iso()
    with db.tx() as tx:
        tx.run("twofactor.challenge_change_email", (
            _code_hmac(token_hash, code), new_email, now,
            clock.plus_minutes(CODE_MINUTES), challenge["id"]))
        tx.audit("auth.code_sent",
                 f"{account['first_name']} {account['last_name']} asked for "
                 "their sign-in code at a different email address.",
                 actor_person_id=account["id"], school_id=account["school_id"],
                 entity_type="person", entity_id=account["id"],
                 changed_fields=["login_email"])
    _send_code(new_email, code)
    return {"email": mask(new_email)}


def _plus_seconds(iso: str, seconds: int) -> str:
    return clock.to_iso(clock.parse_iso(iso) + _dt.timedelta(seconds=seconds))


# ---------------------------------------------------------------------------
# Verifying
# ---------------------------------------------------------------------------

def verify(db, raw: str, code: str, *, remember: bool, ip: str | None,
           user_agent: str | None):
    """Returns (session token, principal, trusted-browser token or None)."""
    code = re.sub(r"\D", "", code or "")
    token_hash = auth.hash_token(raw) if isinstance(raw, str) else ""
    with db.read() as tx:
        challenge = _load(tx, raw)

    if not challenge["email"]:
        raise ValidationError(["Enter an email address first."])
    if len(code) != 6 or not hmac.compare_digest(
            _code_hmac(token_hash, code), challenge["code_hmac"]):
        # Committed on its own, before raising -- the same reason as
        # auth.check_code's failures.
        with db.tx() as tx:
            tx.run("twofactor.challenge_failed_attempt", (challenge["id"],))
            tx.audit("auth.code_failed", "Someone entered a wrong sign-in code.",
                     entity_type="person", entity_id=challenge["person_id"],
                     ip_hash=auth.hash_ip(ip))
        left = MAX_ATTEMPTS - challenge["attempts"] - 1
        if left <= 0:
            raise ChallengeGone("Too many wrong codes. Sign in again with your "
                                "login token to get a new one.")
        raise ValidationError(["That code is not right. Use the newest email "
                               "if you asked for more than one."])

    now = clock.now_iso()
    trusted_raw = None
    with db.tx() as tx:
        if not tx.run("twofactor.challenge_use", (now, challenge["id"])):
            raise ChallengeGone("Sign in again with your login token.")
        person = dict(tx.one("auth.person_by_id", (challenge["person_id"],)))
        account = dict(tx.one("twofactor.account", (challenge["person_id"],)))
        if person["status"] == "cancelled":
            raise auth.AuthError("That registration was cancelled.")
        if person["school_status"] == "withdrawn":
            raise auth.AuthError("That chapter is no longer registered.")
        previous = address_for(account)
        # A locked address changes only by a chair. If one did while this code
        # was out, the code went to the old address: it must not restore it.
        if account["login_email_locked_at"] and previous != challenge["email"]:
            raise ChallengeGone("Your sign-in email was changed. Sign in again "
                                "with your login token.")
        changed = previous != challenge["email"]
        first_time = not account["login_email_locked_at"]
        tx.run("twofactor.lock_login_email", (
            challenge["email"], challenge["email"], now, now, person["id"]))
        if remember:
            trusted_raw = secrets.token_urlsafe(32)
            tx.insert("twofactor.trusted_create", (
                person["id"], auth.hash_token(trusted_raw), now,
                clock.plus_days(TRUST_DAYS), (user_agent or "")[:200]))
        token, principal = auth.sign_in(
            tx, person, ip_hash=auth.hash_ip(ip), user_agent=user_agent,
            via_magic_link=bool(challenge["via_magic_link"]),
            how="with an emailed code")
        if changed:
            tx.audit("person.login_email",
                     f"{principal.display_name} changed their sign-in email "
                     "on first sign-in; the chairs were asked to confirm it.",
                     actor_person_id=person["id"], school_id=person["school_id"],
                     entity_type="person", entity_id=person["id"],
                     changed_fields=["login_email", "email"])

    if changed and first_time:
        _alert_chairs(db, account, previous, challenge["email"])
    if "sponsor" in principal.scopes and not account["registration_confirmed_at"]:
        _confirm_registration(db, account, challenge["email"])
    return token, principal, trusted_raw


def _send_quietly(to: str, subject: str, text: str, html: str | None = None) -> bool:
    """For emails a sign-in must not fail over."""
    try:
        mail.client().send(to, subject, text, html)
        return True
    except mail.MailUnavailable as error:
        print(f"[mail] could not send {subject!r}: {error}", file=sys.stderr)
        return False


def _alert_chairs(db, account: dict, before: str, after: str) -> None:
    with db.read() as tx:
        to = settings.get(tx, "convention.contact_email") or mail.FROM_ADDRESS
    name = f"{account['first_name']} {account['last_name']}"
    text = (f"{name} ({account['school_name']}) changed their sign-in email the "
            f"first time they signed in.\n\n"
            f"Before: {before or '(none)'}\nAfter:  {after}\n\n"
            "They entered a code sent to the new address, so they can read mail "
            "there. Please confirm the change with them. If it is wrong, a "
            "Registration Chair can set the right address on the chapter's "
            "roster.\n")
    _send_quietly(to, f"Sponsor email changed: {name}, {account['school_name']}", text)


def _confirm_registration(db, account: dict, email: str) -> None:
    name = f"{account['first_name']} {account['last_name']}"
    school = account["school_name"]
    join = account["join_code"] or ""
    join_line = (f"Your chapter's join code is {join}. Give it to a student only "
                 "after their signed waiver and medical form are turned in.\n\n"
                 if join else "")
    text = (f"Dear {name},\n\n"
            f"{school} is registered for the CAJCL State Convention, and this "
            "email address is now the one your sign-in codes go to.\n\n"
            + join_line +
            f"Sign in at {SITE_URL} to see your roster and invoice.\n\n"
            "Questions: state@uhsjcl.org\n")
    esc = _html.escape
    html = (f"<p>Dear {esc(name)},</p>"
            f"<p>{esc(school)} is registered for the CAJCL State Convention, and "
            "this email address is now the one your sign-in codes go to.</p>"
            + (f"<p>Your chapter's join code is <strong>{esc(join)}</strong>. Give "
               "it to a student only after their signed waiver and medical form "
               "are turned in.</p>" if join else "")
            + f"<p>Sign in at <a href=\"{SITE_URL}\">{SITE_URL}</a> to see your "
            "roster and invoice.</p><p>Questions: state@uhsjcl.org</p>")
    if _send_quietly(email, f"Registration confirmed: {school}", text, html):
        with db.tx() as tx:
            tx.run("twofactor.mark_confirmed", (clock.now_iso(), account["id"]))
            tx.audit("mail.registration_confirmed",
                     f"{name} was emailed their registration confirmation.",
                     actor_person_id=account["id"], school_id=account["school_id"],
                     entity_type="person", entity_id=account["id"])


# ---------------------------------------------------------------------------
# Chairs setting somebody's address
# ---------------------------------------------------------------------------

def set_login_email(tx, person_id: int, email: str | None) -> None:
    """For a Registration Chair or President. Keeps any lock as it was: a
    sponsor who has not signed in yet can still use the first-time change."""
    email = normalize_email(email)
    if not email:
        tx.run("twofactor.clear_login_email", (person_id,))
        return
    if not valid_email(email):
        raise ValidationError(["Enter a whole email address, like name@school.org."])
    # THE RELAXED CHECK (migration 016): a student may have an address here
    # only while they hold a chair role. Adults: sponsors and chairs.
    account = tx.one("twofactor.account", (person_id,))
    scopes = _scopes(tx, person_id)
    allowed = (auth.GLOBAL_SCOPES if account["person_type"] == "delegate"
               else auth.TWO_FACTOR_SCOPES)
    if not scopes & allowed:
        raise ValidationError([
            "A student can have a sign-in email only as a convention chair."
            if account["person_type"] == "delegate" else
            "Only sponsors and convention chairs have a sign-in email."])
    tx.run("twofactor.set_login_email", (email, email, clock.now_iso(), person_id))


def forget_person(tx, person_id: int) -> None:
    """For redaction: no address, no challenges, no trusted browsers."""
    tx.run("twofactor.clear_login_email", (person_id,))
    tx.run("twofactor.challenges_forget_person", (person_id,))
    tx.run("twofactor.trusted_forget_person", (person_id,))
