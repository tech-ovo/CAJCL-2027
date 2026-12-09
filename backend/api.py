"""The FastAPI application. All business logic; the only thing that talks to
the database.

This module is deliberately free of Modal imports so the whole API can be
exercised by the test suite with `TestClient` and run locally with
`uvicorn backend.api:app`. `backend/app.py` is the thin Modal wrapper.

EVERY ENDPOINT DECLARES ITS SCOPE AND ITS SCHOOL RULE
    Not in a comment -- in `Guard`, which is a real object the test suite walks.
    `test_endpoints.py` enumerates every route and asserts that each one rejects
    a wrong-scope credential and a wrong-school credential. A route added
    without a Guard fails that test, which is the point.

    The repository is public, so every endpoint here is documented to anyone
    curious. The realistic threat is not a database dump; it is a sponsor at one
    school reading another school's roster because an endpoint checked identity
    but not scope.
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import random
import re
import uuid
import sys
from dataclasses import dataclass

from fastapi import BackgroundTasks, Body, Depends, FastAPI, Header, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response

from .lib import (auth, catalog, clock, codes, contests, drafts, drive, forms, formsfolder, joining, mail,
                  olympika, pages, photos, potluck, printing, roster, schedule, settings,
                  site, stats, twofactor)
from .lib.db import connect

# GitHub Pages plus the custom domain, and nothing else. The frontend never
# holds a database credential and never talks to Turso.
ALLOWED_ORIGINS = [
    "https://state.uhsjcl.org",
    "https://tech-ovo.github.io",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    # Local development: the README serves the site on 8080.
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]

# No /docs, /redoc, or /openapi.json. The repository is public so the endpoints
# are already documented to anyone curious -- but an auto-generated schema is a
# route with no declared scope, and this app allows none of those.
app = FastAPI(title="CAJCL 2027 Convention",
              docs_url=None, redoc_url=None, openapi_url=None)
# An unbounded request body is a free way to make a container work hard: the
# roster paste is capped at 500 lines, but that check runs after FastAPI has
# already read and parsed however much was sent.
#
# 1 MB is roughly forty times the largest legitimate paste (500 lines of names)
# and larger than any other body this API accepts. Anything above it is a
# mistake or a probe, and either way the answer is the same.
MAX_BODY_BYTES = 1_048_576

# THE TWO EXCEPTIONS: a pre-convention contest entry and a photo contest
# entry, which carry their file base64-encoded. contests.MAX_FILE_BYTES is the
# real limit and is checked on the decoded bytes; this is that, plus base64's
# third, plus room for the rest of the form and a photo's thumbnail. Only
# those two paths, and only POST.
MAX_UPLOAD_BODY_BYTES = contests.MAX_FILE_BYTES * 4 // 3 + 1_048_576
_UPLOAD_PATH = re.compile(r"^/me/(?:contests|photos)/\d+$")


# AN UNEXPECTED ERROR MUST STILL BE AN ANSWER. Registered first, so it sits
# INSIDE the CORS middleware: without it a crash came back with no CORS
# headers, the browser refused to read it, and the page said "Could not reach
# the server" -- the wrong diagnosis, with nothing in it to search the logs
# for. Now the page shows a reference and Modal's log has the traceback.
@app.middleware("http")
async def _unexpected_errors(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception:                                  # noqa: BLE001
        import traceback
        reference = uuid.uuid4().hex[:8]
        print(f"[error {reference}] {request.method} {request.url.path}\n"
              + traceback.format_exc(), file=sys.stderr)
        return JSONResponse({
            "error": f"Something went wrong on our side (reference {reference}). "
                     "Try again; if it keeps happening, tell state@uhsjcl.org "
                     "with that reference.",
            "kind": "server"}, status_code=500)


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    declared = request.headers.get("content-length")
    if declared is not None:
        try:
            upload = (request.method == "POST"
                      and bool(_UPLOAD_PATH.match(request.url.path)))
            limit = MAX_UPLOAD_BODY_BYTES if upload else MAX_BODY_BYTES
            if upload and int(declared) > limit:
                message = (f"That file is too large. The limit is "
                           f"{contests.MAX_FILE_BYTES // 1048576} MB.")
                return JSONResponse(status_code=413,
                                    content={"error": message, "detail": message})
            if int(declared) > limit:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "That is too large to send. If you are "
                                       "pasting a roster, paste it in smaller "
                                       "batches."})
        except ValueError:
            return JSONResponse(status_code=400,
                                content={"detail": "Malformed request."})
    return await call_next(request)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Headers every response carries.

    None of these is the control that keeps a roster private -- that is the
    scope check on each endpoint. These close the gaps around it: a hostile
    page framing the sign-in form and collecting a code typed into it, and a
    browser guessing that a JSON body is really HTML.

    `frame-ancestors 'none'` is the modern form and `X-Frame-Options` is the
    old one; both are sent because the audience includes school Chromebooks
    that are not always current.
    """
    response = await call_next(request)
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    # FRAME-ANCESTORS AND BASE-URI ONLY, deliberately.
    #
    # A `default-src 'none'` here would also apply to the two responses that
    # are real HTML documents -- the printed packet and the printed invoice --
    # both of which carry an inline <style> and would have rendered as
    # unstyled text. The packet is the most important thing this system
    # produces on paper, and a policy that breaks it to defend a JSON endpoint
    # is a bad trade.
    #
    # What is left is the part that was actually missing: nothing may frame
    # this API, and nothing may retarget its relative URLs.
    response.headers["Content-Security-Policy"] = (
        "frame-ancestors 'none'; base-uri 'none'")
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,   # the token travels in a header, never a cookie
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Request-Id"],
)

_db = None


def database():
    """One Database per container. It is a connection factory, not a connection."""
    global _db
    if _db is None:
        _db = connect()
    return _db


# ---------------------------------------------------------------------------
# Guards
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Guard:
    """What an endpoint requires. Enumerated by the authorization tests."""

    scopes: tuple[str, ...]
    # 'own'    -- identity scopes are limited to the caller's own school
    # 'any'    -- administrative scope required; school comes from the request
    # 'self'   -- acts only on the caller's own person row
    # 'public' -- no credential at all
    school_rule: str = "own"
    writes: bool = False


GUARDS: dict[str, Guard] = {}


def guard(name: str, *scopes: str, school_rule: str = "own", writes: bool = False):
    """Register an endpoint's requirements and return its dependency."""
    GUARDS[name] = Guard(scopes, school_rule, writes)

    def dependency(request: Request,
                   authorization: str | None = Header(default=None)) -> auth.Principal:
        principal = _authenticate(request, authorization)
        if scopes:
            auth.require_scope(principal, *scopes)
        if writes:
            auth.require_writable(principal)
        return principal

    return Depends(dependency)


def _authenticate(request: Request, authorization: str | None) -> auth.Principal:
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    # A READ transaction. Authentication happens on every request, and libSQL
    # has one writer -- opening a write transaction here meant every request
    # queued behind every other one, and two clicks in quick succession
    # returned SQLITE_BUSY to somebody standing at a check-in desk.
    with database().read() as tx:
        principal = auth.authenticate(tx, token)

    # The last-seen timestamp, if it has actually gone stale: a separate, tiny
    # write that the request does not wait on the lock for. Failing to record
    # it is not worth failing the request over -- it is a column shown on the
    # account page, not a fact anything depends on.
    if principal.needs_touch:
        try:
            with database().tx() as tx:
                auth.touch_session(tx, principal.session_id)
        except Exception:
            pass

    request.state.principal = principal
    return principal


def any_session(request: Request,
                authorization: str | None = Header(default=None)) -> auth.Principal:
    return _authenticate(request, authorization)


# ---------------------------------------------------------------------------
# Errors -- one shape, always, so the frontend never guesses
# ---------------------------------------------------------------------------

def sentence(message) -> str:
    """Every message a person reads starts with a capital and ends with a full
    stop, however it was written where it was raised ("no such person")."""
    text = str(message or "").strip()
    if not text:
        return text
    text = text[0].upper() + text[1:]
    return text if text[-1] in ".!?)" else text + "."


@app.exception_handler(auth.AuthError)
async def _auth_error(request: Request, exc: auth.AuthError):
    return JSONResponse({"error": sentence(exc), "kind": "auth"}, status_code=401)


@app.exception_handler(auth.ForbiddenError)
async def _forbidden(request: Request, exc: auth.ForbiddenError):
    return JSONResponse({"error": sentence(exc), "kind": "forbidden"}, status_code=403)


@app.exception_handler(auth.RateLimited)
async def _rate_limited(request: Request, exc: auth.RateLimited):
    return JSONResponse({"error": sentence(exc), "kind": "rate_limited"}, status_code=429)


@app.exception_handler(catalog.ValidationError)
async def _validation(request: Request, exc: catalog.ValidationError):
    errors = [sentence(e) for e in exc.errors]
    return JSONResponse({"error": errors[0] if errors else "", "errors": errors,
                         "kind": "validation"}, status_code=422)


@app.exception_handler(mail.MailUnavailable)
async def _mail_unavailable(request: Request, exc: mail.MailUnavailable):
    return JSONResponse({
        "error": "We could not send the email with your sign-in code. Try again "
                 "in a few minutes, or contact state@uhsjcl.org.",
        "kind": "mail"}, status_code=503)


@app.exception_handler(roster.RosterError)
async def _roster_error(request: Request, exc: roster.RosterError):
    return JSONResponse({"error": sentence(exc), "kind": "roster"}, status_code=409)


def request_id(request: Request) -> str:
    return request.headers.get("X-Request-Id") or uuid.uuid4().hex[:16]


def client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


# ===========================================================================
# Public -- no credential, cached, cheap
# ===========================================================================

@app.get("/public/stats")
def public_stats():
    """Served from public_stats_cache. ONE row read per request.

    COUNT(*) over `people` here would be 1,150 reads per hit on an endpoint
    crawlers can reach. See docs/stack.md.
    """
    with database().read() as tx:
        row = tx.one("stats.public")
    body = dict(row) if row else {
        "schools_ms": 0, "schools_hs": 0, "delegates": 0, "adults": 0,
        "updated_at": None,
    }
    return JSONResponse(body, headers={"Cache-Control": "public, max-age=60"})


@app.get("/public/convention")
def public_convention():
    with database().read() as tx:
        body = settings.public_convention(tx)
        body["demo_mode"] = settings.get_bool(tx, "ops.demo_mode")
    return JSONResponse(body, headers={"Cache-Control": "public, max-age=300"})


@app.get("/public/announcements")
def public_announcements():
    now = clock.now_iso()
    with database().read() as tx:
        rows = [dict(r) for r in tx.all("announcements.active", (now, now))]
    return JSONResponse({"announcements": rows},
                        headers={"Cache-Control": "public, max-age=30"})


# ===========================================================================
# Auth
# ===========================================================================

@app.post("/auth/redeem")
def redeem(request: Request, payload: dict = Body(...)):
    """Exchange a code for a session token.

    `via_magic_link` only affects the audit entry. The code itself travels in
    the POST body either way -- the QR puts it in the URL FRAGMENT, which the
    browser never sends to a server, and the frontend reads `location.hash` and
    posts it here before calling history.replaceState() to strip it.
    """
    db = database()
    person, attempted, ip_hash = auth.check_code(
        db, (payload.get("code") or "").strip(), ip=client_ip(request))
    user_agent = request.headers.get("User-Agent")
    via_magic_link = bool(payload.get("via_magic_link"))

    # SPONSORS AND CHAIRS are emailed a code unless this browser was trusted
    # in the last 14 days. No session exists until it is entered: the answer
    # is a challenge for POST /auth/verify. See backend/lib/twofactor.py.
    with db.read() as tx:
        needs_code = (twofactor.required(tx, person["id"])
                      and not twofactor.is_trusted(tx, person["id"],
                                                   payload.get("trusted")))
    if needs_code:
        return {"verify": twofactor.start(
            db, person, attempted=attempted, ip_hash=ip_hash,
            user_agent=user_agent, via_magic_link=via_magic_link)}

    with db.tx() as tx:
        token, principal = auth.sign_in(
            tx, person, ip_hash=ip_hash, user_agent=user_agent,
            attempted=attempted, via_magic_link=via_magic_link)
    return _signed_in(token, principal)


@app.post("/auth/president")
def president_sign_in(request: Request):
    """The yearly way in: email a sign-in code to the Convention Presidents.

    No login token. The answer is the same challenge /auth/redeem gives a
    chair, finished at /auth/verify, and opens the "Convention Presidents"
    account (scope `*`). The address is a constant in lib/site.py, so nobody
    can point it elsewhere from a form. Sends at most ten codes an hour.
    """
    db = database()
    with db.tx() as tx:
        person_id = site.president_account(tx)
    with db.read() as tx:
        person = dict(tx.one("auth.person_by_id", (person_id,)))
    return {"verify": twofactor.start(
        db, person, attempted="president", ip_hash=auth.hash_ip(client_ip(request)),
        user_agent=request.headers.get("User-Agent"), via_magic_link=False)}


def _signed_in(token: str, principal: auth.Principal) -> dict:
    # `demo_mode` so the caller does not have to turn round and ask /auth/me
    # for it. Signing in used to cost two requests -- one to exchange the code,
    # one to find out who that was -- which on a cold container is two waits
    # where the delegate can see only the second one.
    #
    # `sessions` is deliberately NOT here. It is a list that grows with every
    # device a person has ever used, only the account page wants it, and that
    # page fetches /auth/me for itself.
    with database().read() as tx:
        demo = settings.get_bool(tx, "ops.demo_mode")
        own = tx.one("forms.own_completeness", (principal.person_id,))

        # OLYMPIKA: the tab appears once the Athletics Director opens an event,
        # with a dot until this delegate has signed up for something.
        olympika_state = None
        if own is not None and own["person_type"] == "delegate":
            open_events = sum(1 for e in tx.all("olympika.events") if e["signup_open"])
            mine = (len(tx.all("olympika.signups_for_person", (principal.person_id,)))
                    + len(tx.all("olympika.teams_for_captain", (principal.person_id,))))
            olympika_state = {"open_events": open_events, "signed_up": mine > 0}

    body = principal.to_public_dict()
    body["demo_mode"] = demo
    # So the navigation can mark their own Registration tab from the first
    # frame, rather than only after /auth/me is next called.
    body["registration_complete"] = _own_registration_complete(own)
    body["registration_state"] = _own_registration_state(own)
    body["olympika"] = olympika_state
    body["attending"] = bool(own["attending"]) if own is not None else True
    return {"token": token, "person": body}


@app.post("/auth/verify")
def verify_code(request: Request, payload: dict = Body(...)):
    """Finish signing in with the emailed code. Public: the challenge token
    from /auth/redeem is the credential. With `remember`, the answer carries
    `trusted`, which the browser sends back to /auth/redeem for 14 days."""
    token, principal, trusted = twofactor.verify(
        database(), payload.get("challenge") or "", str(payload.get("code") or ""),
        remember=bool(payload.get("remember")), ip=client_ip(request),
        user_agent=request.headers.get("User-Agent"))
    body = _signed_in(token, principal)
    if trusted:
        body["trusted"] = trusted
    return body


@app.post("/auth/verify/resend")
def resend_code(payload: dict = Body(...)):
    return twofactor.resend(database(), payload.get("challenge") or "")


@app.post("/auth/verify/email")
def change_code_email(payload: dict = Body(...)):
    """A sponsor's first sign-in only: send the code somewhere else."""
    return twofactor.change_email(database(), payload.get("challenge") or "",
                                  payload.get("email") or "")


@app.post("/auth/join/check")
def join_check(request: Request, payload: dict = Body(...)):
    """Step one of the join page: is this join code real and open? Public, and
    rate-limited exactly like /auth/join (a wrong code counts the same)."""
    return joining.check(database(), payload.get("join_code") or "",
                         ip=client_ip(request))


@app.post("/auth/join")
def join_chapter(request: Request, payload: dict = Body(...)):
    """Join a chapter with its join code. Public: the code is the credential.

    Creates a PENDING delegate, signs them in, and returns their login token
    ONCE -- the same kind of code a pasted roster produces, which is the only
    way back in afterwards. They may fill in their forms at once; their sponsor
    approves them later. See backend/lib/joining.py.
    """
    result = joining.join(
        database(), payload.get("join_code") or "", payload,
        ip=client_ip(request), user_agent=request.headers.get("User-Agent"))

    with database().read() as tx:
        demo = settings.get_bool(tx, "ops.demo_mode")
    body = result.principal.to_public_dict()
    body["demo_mode"] = demo
    body["registration_complete"] = False
    return {
        "token": result.token,
        "person": body,
        "code": result.code,
        "school": {"id": result.school["id"], "name": result.school["name"]},
        "note": "This is the only time this login token is shown. Write it "
                "down or take a screenshot: it is how you sign in again.",
    }


@app.get("/auth/me")
def me(principal: auth.Principal = Depends(any_session)):
    with database().read() as tx:
        sessions = [dict(r) for r in tx.all("auth.sessions_for_person",
                                            (principal.person_id,))]
        demo = settings.get_bool(tx, "ops.demo_mode")
        # IS THEIR OWN REGISTRATION FINISHED? One row, by primary key, so the
        # navigation can mark the tab that still needs them. Same definition
        # the chapter counters use, so a delegate and their sponsor never
        # disagree about whether that person is done.
        own = tx.one("forms.own_completeness", (principal.person_id,))

        # THE EXTRA CHAPTERS, and only when there are any -- which for almost
        # everybody is never. This is what lets the roster page offer a chapter
        # to switch to; without it a sponsor granted a second chapter would
        # have access they could not reach.
        other_schools = []
        if principal.granted_school_ids:
            other_schools = [
                {"id": row["school_id"], "name": row["school_name"],
                 "level": row["school_level"], "number": row["school_number"]}
                for row in tx.all("grants.list_for_person",
                                  (principal.person_id,))]

    body = principal.to_public_dict()
    body["sessions"] = sessions
    body["demo_mode"] = demo
    body["registration_complete"] = _own_registration_complete(own)
    body["registration_state"] = _own_registration_state(own)
    body["attending"] = bool(own["attending"]) if own is not None else True
    # Their own chapter first: it is where their number comes from, and it is
    # the one the roster opens on.
    body["schools"] = ([body["school"]] + other_schools) if other_schools else []
    return body


def _own_registration_complete(row) -> bool:
    if row is None:
        return False
    if not row["attending"]:
        return True
    if not row["form_done"]:
        return False
    if row["person_type"] == "delegate":
        return bool(row["waiver_received"] and row["medical_received"])
    return bool(row["adult_medical_received"])


def _own_registration_state(row) -> str:
    """The dot on the Registration tab: `not_started` / `in_progress` (red),
    `forms_missing` (sheet done, a scan not yet received: grey), `done` (no
    dot), `not_attending` (no tab at all)."""
    if row is None:
        return "not_started"
    if not row["attending"]:
        return "not_attending"
    if not row["form_done"]:
        return "in_progress" if row["form_status"] else "not_started"
    return "done" if _own_registration_complete(row) else "forms_missing"


@app.post("/auth/logout")
def logout(principal: auth.Principal = Depends(any_session)):
    with database().tx() as tx:
        auth.logout(tx, principal)
    return {"ok": True}


@app.post("/auth/sessions/{session_id}/revoke")
def revoke_session(session_id: int, principal: auth.Principal = Depends(any_session)):
    with database().tx() as tx:
        auth.revoke_session(tx, principal, session_id)
    return {"ok": True}


def _person_from_number(tx, given) -> int:
    """A person's internal id, from either the PRINTED person number on their
    sheet (five digits: chapter 01 + person 005 = "01005") or the internal id."""
    text = "".join(ch for ch in str(given or "") if ch.isdigit())
    if not text:
        return 0
    if len(text) >= 5:
        row = tx.one("people.by_printed_number", (int(text[-3:]), int(text[:-3])))
        if row:
            return row["id"]
    return int(text)


@app.post("/auth/impersonate")
def impersonate(request: Request, payload: dict = Body(...),
                principal: auth.Principal = guard("auth.impersonate", "*",
                                                  "registration",
                                                  school_rule="any")):
    """See (and with `edit`, change) exactly what another person sees.

    The roster's Edit button sends `edit: true`; Settings → Operations opens a
    read-only view.

    Requires a STEP-UP re-entry of the admin's own code, expires in 30 minutes,
    is read-only unless explicitly toggled, and never reveals the target's code.
    The frontend shows a permanent banner naming both identities.
    """
    with database().tx(request_id=request_id(request)) as tx:
        token, target = auth.start_impersonation(
            tx, principal,
            _person_from_number(tx, payload.get("target_person_id")),
            (payload.get("admin_code") or "").strip(),
            ip=client_ip(request),
            user_agent=request.headers.get("User-Agent"),
            can_write=bool(payload.get("edit")),
        )
    with database().read() as tx:
        demo = settings.get_bool(tx, "ops.demo_mode")
    body = target.to_public_dict()
    body["demo_mode"] = demo
    return {"token": token, "person": body}


@app.post("/auth/impersonate/end")
def impersonate_end(principal: auth.Principal = Depends(any_session)):
    with database().tx() as tx:
        auth.end_impersonation(tx, principal)
    return {"ok": True}


# ===========================================================================
# Sponsor
# ===========================================================================

def _school_of(tx, principal: auth.Principal, school_id: int | None) -> dict:
    """Resolve which school this request acts on, and check the caller may.

    An administrative scope may name any school. An identity scope means the
    caller's own school and nothing else.

    A named school that is not the caller's is REFUSED, not quietly replaced
    with their own. Silently serving a sponsor their own roster when they asked
    for someone else's would hide the bug -- or the probe -- behind a page that
    looks entirely correct, and it would make the wrong-school tests pass
    without proving anything.
    """
    if school_id and not (principal.scopes & auth.ADMIN_SCOPES):
        # `school_ids` is their own chapter plus any granted to them, which for
        # almost everybody is just the one. See migration 007.
        if int(school_id) not in principal.school_ids:
            raise auth.ForbiddenError("that belongs to a different school")

    target = int(school_id) if school_id else principal.school_id
    auth.require_school(principal, target)
    school = tx.one("schools.get", (target,))
    if school is None:
        raise auth.ForbiddenError("no such school")
    return dict(school)


def _person_of(tx, principal: auth.Principal, person_id: int) -> dict:
    """Resolve one person this request acts on, and check the caller may.

    The scope check comes FIRST and is not optional. Every endpoint that names
    a person in its path is one missing line away from letting a sponsor at one
    chapter edit a delegate at another, and the two steps were written out by
    hand at seven call sites. Here they cannot be separated.
    """
    auth.require_person_in_scope(tx, principal, person_id)
    person = tx.one("people.get", (person_id,))
    if person is None:
        raise auth.ForbiddenError("no such person")
    return dict(person)


def _person_and_school(tx, principal: auth.Principal,
                       person_id: int) -> tuple[dict, dict]:
    """The same, plus the school they belong to -- which `roster` needs in
    order to recount it after the change."""
    person = _person_of(tx, principal, person_id)
    school = tx.one("schools.get", (person["school_id"],))
    if school is None:
        raise auth.ForbiddenError("no such school")
    return person, dict(school)


@app.get("/sponsor/roster")
def get_roster(school_id: int | None = Query(default=None),
               principal: auth.Principal = guard("sponsor.roster", "sponsor",
                                                 "registration")):
    """ONE query with four indexed LEFT JOINs. Never a query per delegate."""
    with database().read() as tx:
        school = _school_of(tx, principal, school_id)
        people = [dict(r) for r in tx.all("roster.list", (school["id"],))]
        counters = tx.one("stats.for_school", (school["id"],))
        entries = [dict(r) for r in tx.all("forms.chapter_entries_for_school",
                                           (school["id"],))]
        # Whether the deadline has passed at all. Reopening a form is only
        # meaningful once it has: before that every form is already open, and a
        # "Reopen form" button on every row is a control that does nothing.
        forms_closed = clock.is_past(
            settings.get_datetime(tx, "deadline.forms_lock"))
        # Delegates' offers to help at the potluck that wait on this chapter's
        # sponsor.
        potluck_requests = [_potluck_request_view(r) for r in tx.all(
            "potluck.requests_for_school", (school["id"],))]
        substitutions = roster.substitution_status(tx, school)
    return {
        "substitutions": substitutions,
        "school": _school_public(school, principal),
        "people": people,
        "potluck_requests": potluck_requests,
        "stats": dict(counters) if counters else {},
        "chapter_entries": entries,
        "forms_closed": forms_closed,
    }


def _school_public(school: dict, principal: auth.Principal) -> dict:
    body = dict(school)
    # The chapter's Drive folder for scanned forms, as a link.
    body["forms_folder_url"] = formsfolder.url(body.pop("forms_folder_id", None))
    return body


@app.post("/sponsor/roster/parse")
def parse_roster(payload: dict = Body(...),
                 principal: auth.Principal = guard("sponsor.roster.parse",
                                                   "sponsor", "registration")):
    """Preview a paste. WRITES NOTHING -- not a row, not an audit entry.

    Returns a signed idempotency key. An abandoned preview leaves nothing
    behind and stores no copy of the pasted text.
    """
    with database().read() as tx:
        school = _school_of(tx, principal, payload.get("school_id"))
        return roster.preview(
            tx, school, payload.get("text") or "",
            default_person_type=payload.get("person_type") or "delegate")


@app.post("/sponsor/roster/commit")
def commit_roster(request: Request, payload: dict = Body(...),
                  principal: auth.Principal = guard("sponsor.roster.commit",
                                                    "sponsor", "registration",
                                                    writes=True)):
    """Create the roster. IDEMPOTENT on the key issued with the preview.

    A double-click, a flaky connection, and an impatient refresh all land here
    and all produce exactly one roster.
    """
    with database().tx(request_id=request_id(request)) as tx:
        school = _school_of(tx, principal, payload.get("school_id"))
        return roster.commit(
            tx, school, principal,
            payload.get("text") or "",
            payload.get("idempotency_key") or "",
            payload.get("rows") or [],
        )


@app.post("/sponsor/people")
def add_person(request: Request, payload: dict = Body(...),
               principal: auth.Principal = guard("sponsor.people.add", "sponsor",
                                                 "registration", writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        school = _school_of(tx, principal, payload.get("school_id"))
        substitute = roster.check_substitution(
            tx, school, principal, payload.get("person_type") or "delegate")
        created = roster._insert_person(tx, school, payload, clock.now_iso())
        if substitute:
            roster.mark_substitute(tx, created["id"])
            created["is_substitute"] = 1
        name = f"{created['first_name']} {created['last_name']}".strip()
        tx.audit("person.create",
                 f"{principal.display_name} added {name} to {school['name']}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=school["id"], entity_type="person",
                 entity_id=created["id"])
        stats.recompute(tx, school["id"], settings=settings.fee_settings(tx))
        return created


def _refresh_forms_folder(background: BackgroundTasks, school_id: int) -> None:
    """After the response: share the chapter's forms folder with whoever its
    sponsors now are, and stop sharing with whoever they no longer are."""
    background.add_task(formsfolder.sync_quietly, database(), school_id)


@app.patch("/sponsor/people/{person_id}")
def edit_person(person_id: int, request: Request, background: BackgroundTasks, payload: dict = Body(...),
                principal: auth.Principal = guard("sponsor.people.edit", "sponsor",
                                                  "registration", writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        person = _person_of(tx, principal, person_id)
        if person.get("first_name") == "REDACTED":
            raise auth.ForbiddenError("A redacted attendee cannot be edited.")
        now = clock.now_iso()

        if person["person_type"] == "delegate":
            # The sponsor is the one person who may change a student's grade
            # and Latin level after they join (Convention Book, Step 3).
            forms._check_delegate_basics(
                person["school_level"],
                payload.get("grade", person["grade"]),
                payload.get("latin_level", person["latin_level"]), None)
            tx.run("people.update_details", (
                payload.get("first_name", person["first_name"]),
                payload.get("middle_name", person["middle_name"]),
                payload.get("last_name", person["last_name"]),
                payload.get("suffix", person["suffix"]),
                payload.get("grade", person["grade"]),
                payload.get("latin_level", person["latin_level"]),
                payload.get("meal", person["meal"]),
                None,   # delegates have no phone number on file
                now, person_id))
        else:
            tx.run("people.update_adult_details", (
                payload.get("first_name", person["first_name"]),
                payload.get("middle_name", person["middle_name"]),
                payload.get("last_name", person["last_name"]),
                payload.get("suffix", person["suffix"]),
                payload.get("adult_type", person["adult_type"]),
                payload.get("adult_type_other", person["adult_type_other"]),
                payload.get("meal", person["meal"]),
                payload.get("cell_phone", person["cell_phone"]),
                # A sign-in address is changed only by a chair, separately.
                person["email"] if person.get("login_email")
                else payload.get("email", person["email"]),
                payload.get("latin_knowledge", person["latin_knowledge"]),
                payload.get("availability_note", person["availability_note"]),
                now, person_id))

        name = f"{payload.get('first_name', person['first_name'])} " \
               f"{payload.get('last_name', person['last_name'])}".strip()
        tx.audit("person.update",
                 f"{principal.display_name} updated {name}'s details.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=person["school_id"], entity_type="person",
                 entity_id=person_id,
                 changed_fields=sorted(payload.keys()))
        stats.recompute(tx, person["school_id"], settings=settings.fee_settings(tx))
    _refresh_forms_folder(background, person["school_id"])
    return {"ok": True}


@app.post("/sponsor/people/{person_id}/cancel")
def cancel_person(person_id: int, request: Request, background: BackgroundTasks,
                  principal: auth.Principal = guard("sponsor.people.cancel",
                                                    "sponsor", "registration",
                                                    writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        person, school = _person_and_school(tx, principal, person_id)
        status = roster.cancel(tx, school, principal, person)
    _refresh_forms_folder(background, school["id"])
    return {"ok": True, "status": status}


@app.post("/sponsor/people/{person_id}/restore")
def restore_person(person_id: int, request: Request, background: BackgroundTasks,
                   principal: auth.Principal = guard("sponsor.people.restore",
                                                     "sponsor", "registration",
                                                     writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        person, school = _person_and_school(tx, principal, person_id)
        roster.restore(tx, school, principal, person)
    _refresh_forms_folder(background, school["id"])
    return {"ok": True}


@app.post("/sponsor/people/{person_id}/redact")
def redact_person(person_id: int, request: Request, background: BackgroundTasks,
                  principal: auth.Principal = guard("sponsor.people.redact",
                                                    "sponsor", "registration",
                                                    writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        person, school = _person_and_school(tx, principal, person_id)
        roster.redact(tx, school, principal, person)
    _refresh_forms_folder(background, school["id"])
    return {"ok": True}



@app.post("/me/withdraw")
def withdraw_self(request: Request,
                  principal: auth.Principal = guard("me.withdraw", "delegate",
                                                    writes=True)):
    """"I joined by mistake." A person still waiting for approval deletes
    their own account: the same anonymous tombstone as a sponsor's denial.

    Only while PENDING. After approval they are on an invoice, and removing
    them is their sponsor's call.
    """
    with database().tx(request_id=request_id(request)) as tx:
        person = dict(tx.one("people.get", (principal.person_id,)))
        if person.get("approval") != "pending" or person["status"] != "active":
            raise catalog.ValidationError([
                "Your sponsor has already approved you. Ask them to remove "
                "you from the roster."])
        school = dict(tx.one("schools.get", (person["school_id"],)))
        roster.redact(tx, school, principal, person)
    return {"ok": True}


@app.post("/sponsor/people/{person_id}/regenerate-code")
def regenerate(person_id: int, request: Request,
               principal: auth.Principal = guard("sponsor.people.regenerate",
                                                 "sponsor", "registration",
                                                 writes=True)):
    """Returns the new code ONCE, with a reprint link.

    The reprint is not a nicety: without it the sponsor is holding a packet page
    whose QR no longer works and no obvious way to produce a new one.
    """
    with database().tx(request_id=request_id(request)) as tx:
        person, school = _person_and_school(tx, principal, person_id)
        code = roster.regenerate_code(tx, school, principal, person)
    return {
        "code": code,
        "person_id": person_id,
        "reprint_url": f"/sponsor/packet?person_id={person_id}",
        "note": "This is the only time this code is shown. Reprint the sheet now.",
    }


@app.post("/sponsor/regenerate-codes")
def regenerate_many(request: Request, payload: dict = Body(...),
                    principal: auth.Principal = guard(
                        "sponsor.people.regenerate_many",
                        "sponsor", "registration", writes=True)):
    """Issue new codes for a chosen few, and return them with their sheets.

    WHY THIS IS A LIST AND NOT A BUTTON THAT SAYS "EVERYONE"
        A code is stored only as an HMAC, so a code that was never written down
        cannot be recovered -- the packet prints blocks where it would go. The
        way out is to mint new ones, and the way that stays safe is to mint them
        for the people who actually need them. A whole-chapter reissue would
        sign out every delegate who was already using the site, most of whom
        have their sheet and are perfectly fine.

        The caller therefore names each person. There is no "all" shortcut on
        purpose; the checklist in the roster is the safeguard.

    Every code comes back ONCE, together with a print link, because a code
    nobody printed is exactly the problem this endpoint exists to fix.
    """
    ids = payload.get("person_ids")
    if not isinstance(ids, list) or not ids:
        raise catalog.ValidationError(["Choose at least one person."])
    if len(ids) > 200:
        raise catalog.ValidationError(["That is more people than one chapter has."])

    try:
        wanted = [int(raw) for raw in ids]
    except (TypeError, ValueError):
        raise catalog.ValidationError(["That is not a list of people."])

    school_id = payload.get("school_id")
    issued = []

    with database().tx(request_id=request_id(request)) as tx:
        school = _school_of(tx, principal, school_id)
        for person_id in wanted:
            auth.require_person_in_scope(tx, principal, person_id)
            person = tx.one("people.get", (person_id,))
            if person is None:
                raise auth.ForbiddenError("no such person")
            if person["school_id"] != school["id"]:
                raise auth.ForbiddenError("that belongs to a different school")

            code = roster.regenerate_code(tx, school, principal, dict(person))
            issued.append({
                "person_id": person_id,
                "name": f"{person['first_name']} {person['last_name']}".strip(),
                "code": code,
            })

    return {
        "issued": issued,
        "print_url": "/sponsor/packet?person_ids="
                     + ",".join(str(row["person_id"]) for row in issued),
        "note": "These codes are shown once. Print the sheets before leaving "
                "this page.",
    }


@app.post("/sponsor/people/{person_id}/approve")
def approve_person(person_id: int, request: Request,
                   principal: auth.Principal = guard("sponsor.people.approve",
                                                     "sponsor", "registration",
                                                     writes=True)):
    """Accept a student who joined with the chapter's join code."""
    with database().tx(request_id=request_id(request)) as tx:
        person, school = _person_and_school(tx, principal, person_id)
        roster.approve(tx, school, principal, person)
    return {"ok": True}


@app.post("/sponsor/people/{person_id}/deny")
def deny_person(person_id: int, request: Request,
                principal: auth.Principal = guard("sponsor.people.deny",
                                                  "sponsor", "registration",
                                                  writes=True)):
    """Turn a joining student down. Removes ALL of their data; see roster.deny."""
    with database().tx(request_id=request_id(request)) as tx:
        person, school = _person_and_school(tx, principal, person_id)
        roster.deny(tx, school, principal, person)
    return {"ok": True}


@app.post("/sponsor/approve-all")
def approve_all(request: Request, payload: dict = Body(default={}),
                principal: auth.Principal = guard("sponsor.approve_all",
                                                  "sponsor", "registration",
                                                  writes=True)):
    """Approve everyone currently waiting in the chapter, in one transaction."""
    with database().tx(request_id=request_id(request)) as tx:
        school = _school_of(tx, principal, payload.get("school_id"))
        waiting = [dict(r) for r in tx.all("roster.list", (school["id"],))
                   if r["approval"] == "pending" and r["status"] == "active"]
        for person in waiting:
            roster.approve(tx, school, principal, person)
    return {"ok": True, "approved": len(waiting)}


@app.post("/sponsor/join/code")
def regenerate_join_code(request: Request, payload: dict = Body(default={}),
                         principal: auth.Principal = guard("sponsor.join.regenerate",
                                                           "sponsor", "registration",
                                                           writes=True)):
    """Replace the chapter's join code. The old one stops working at once.

    Not a secret like a login token, so it is returned and shown whenever it is
    wanted. Students who already joined keep their own login tokens.
    """
    with database().tx(request_id=request_id(request)) as tx:
        school = _school_of(tx, principal, payload.get("school_id"))
        code = joining.regenerate(tx, school, principal)
    return {"join_code": code, "join_open": bool(school["join_open"])}


@app.post("/sponsor/join/open")
def set_join_open(request: Request, payload: dict = Body(...),
                  principal: auth.Principal = guard("sponsor.join.open",
                                                    "sponsor", "registration",
                                                    writes=True)):
    """Close or reopen joining without changing the code."""
    is_open = bool(payload.get("open"))
    with database().tx(request_id=request_id(request)) as tx:
        school = _school_of(tx, principal, payload.get("school_id"))
        code = joining.ensure_code(tx, school)
        joining.set_open(tx, school, principal, is_open)
    return {"join_code": code, "join_open": is_open}


@app.post("/sponsor/people/{person_id}/chapter-leader")
def set_chapter_leader(person_id: int, request: Request, payload: dict = Body(...),
                       principal: auth.Principal = guard("sponsor.chapter_leader",
                                                         "sponsor", "registration",
                                                         writes=True)):
    """Grant or revoke the chapter_leader ROLE on an existing account.

    A scope is never attached to a person directly. The only path is
    person_roles -> roles -> role_scopes, and this endpoint inserts or deletes
    exactly one person_roles row. There is never a second code.
    """
    grant = bool(payload.get("granted", True))
    with database().tx(request_id=request_id(request)) as tx:
        person = _person_of(tx, principal, person_id)
        if person["person_type"] != "delegate":
            raise catalog.ValidationError(["Only a delegate can be a chapter leader."])
        role = tx.one("roles.by_key", ("chapter_leader",))
        name = f"{person['first_name']} {person['last_name']}".strip()
        if grant:
            tx.run("people.grant_role",
                   (person_id, role["id"], principal.person_id, clock.now_iso()))
            tx.audit("role.grant",
                     f"{principal.display_name} made {name} a chapter leader.",
                     actor_person_id=principal.person_id,
                     impersonator_person_id=principal.impersonator_person_id,
                     school_id=person["school_id"], entity_type="person",
                     entity_id=person_id)
        else:
            tx.run("people.revoke_role", (person_id, role["id"]))
            tx.audit("role.revoke",
                     f"{principal.display_name} removed chapter leader from {name}.",
                     actor_person_id=principal.person_id,
                     impersonator_person_id=principal.impersonator_person_id,
                     school_id=person["school_id"], entity_type="person",
                     entity_id=person_id)
        # Their existing sessions carry the old scope set, so a promotion would
        # not take effect until they signed in again. Revoking is blunt but
        # honest, and a chapter leader is promoted once.
        tx.run("auth.session_revoke_all_for_person", (clock.now_iso(), person_id))
    return {"ok": True, "granted": grant}


@app.put("/sponsor/chapter-note")
def put_chapter_note(request: Request, payload: dict = Body(...),
                     principal: auth.Principal = guard("sponsor.chapter_note",
                                                       "sponsor", "registration",
                                                       writes=True)):
    """A note about the chapter, tied to no particular person.

    How many Certamen machines they are bringing, roughly when they expect to
    arrive, that their bus has to leave by four. None of it belongs on a
    delegate's row, and all of it was going in emails that the person on the
    desk in March never saw.

    TEXT, NOT A TIME. "Some time after three, depending on traffic" is the true
    answer and a time field cannot hold it. A field that forces a precision
    nobody has gets filled in with a lie.

    Distinct from `checkin_note`, which the desk writes on the Friday about
    what actually turned up.
    """
    note = (payload.get("note") or "").strip() or None
    with database().tx(request_id=request_id(request)) as tx:
        school = _school_of(tx, principal, payload.get("school_id"))
        tx.run("schools.set_note", (note, clock.now_iso(), school["id"]))
        tx.audit("school.update",
                 f"{principal.display_name} "
                 + ("updated" if note else "cleared")
                 + f" the chapter note for {school['name']}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=school["id"], entity_type="school",
                 entity_id=school["id"], changed_fields=["notes"])
    return {"ok": True, "note": note}


@app.post("/sponsor/paper-forms")
def mark_paper(request: Request, payload: dict = Body(...),
               principal: auth.Principal = guard("sponsor.paper_forms",
                                                 "registration", writes=True)):
    """A Registration Chair ticks one form: `kind` "scan" (in the chapter's
    Drive folder; counts for completion) or "paper" (the original arrived).
    Sponsors see these ticks and cannot change them."""
    with database().tx(request_id=request_id(request)) as tx:
        person_id = int(payload.get("person_id") or 0)
        person, school = _person_and_school(tx, principal, person_id)
        roster.mark_paper_form(tx, school, principal, person,
                               payload.get("form_type") or "",
                               bool(payload.get("received")),
                               payload.get("kind") or "scan")
    return {"ok": True}


@app.post("/admin/paper-forms")
def mark_paper_bulk(request: Request, payload: dict = Body(...),
                    principal: auth.Principal = guard("admin.paper_forms",
                                                      "registration", writes=True)):
    """The same tick for several people of one chapter at once: `person_ids`,
    `form_type` ("student_waiver", or "medical" for each person's own medical
    form), `kind` ("scan" | "paper"), `received`."""
    ids = [int(i) for i in (payload.get("person_ids") or []) if str(i).isdigit()]
    if not ids:
        raise catalog.ValidationError(["Choose at least one person."])
    if len(ids) > 300:
        raise catalog.ValidationError(["That is more people than one chapter has."])
    form_type = payload.get("form_type") or ""
    with database().tx(request_id=request_id(request)) as tx:
        school = None
        skipped = 0
        for person_id in ids:
            person, school_of = _person_and_school(tx, principal, person_id)
            if school is None:
                school = school_of
            elif school_of["id"] != school["id"]:
                raise catalog.ValidationError(["Choose people from one chapter at a time."])
            if form_type == "student_waiver" and person["person_type"] != "delegate":
                skipped += 1        # adults have no waiver
                continue
            roster.mark_paper_form(tx, school, principal, person, form_type,
                                   bool(payload.get("received")),
                                   payload.get("kind") or "scan", recompute=False)
        if skipped == len(ids):
            raise catalog.ValidationError(
                ["Adults have no waiver. Choose Medical form, or tick delegates."])
        stats.recompute(tx, school["id"], settings=settings.fee_settings(tx))
    return {"ok": True, "marked": len(ids) - skipped, "skipped": skipped}


@app.get("/sponsor/chapter-entries")
def list_chapter_entries(school_id: int | None = Query(default=None),
                         principal: auth.Principal = guard("sponsor.chapter_entries.list",
                                                           "chapter", "registration")):
    with database().read() as tx:
        school = _school_of(tx, principal, school_id)
        return {
            "entries": [dict(r) for r in tx.all("forms.chapter_entries_for_school",
                                                (school["id"],))],
            "available": catalog.chapter_items(tx, school_level=school["level"]),
        }


@app.post("/sponsor/chapter-entries")
def create_chapter_entry(request: Request, payload: dict = Body(...),
                         principal: auth.Principal = guard("sponsor.chapter_entries.create",
                                                           "chapter", "registration",
                                                           writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        school = _school_of(tx, principal, payload.get("school_id"))
        item_id = int(payload.get("item_id") or 0)
        item = catalog.load(tx)["items_by_id"].get(item_id)
        if item is None or item["registration_scope"] != "chapter":
            raise catalog.ValidationError(["That is not a chapter team entry."])
        entry_id = tx.insert("forms.chapter_entry_create", (
            school["id"], item_id, (payload.get("team_label") or "A").strip()[:8],
            payload.get("notes"), principal.person_id, clock.now_iso()))
        tx.audit("chapter_entry.create",
                 f"{principal.display_name} entered a {item['name']} team for "
                 f"{school['name']}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=school["id"], entity_type="chapter_entry",
                 entity_id=entry_id)
    return {"ok": True, "id": entry_id}


@app.delete("/sponsor/chapter-entries/{entry_id}")
def delete_chapter_entry(entry_id: int, request: Request,
                         principal: auth.Principal = guard("sponsor.chapter_entries.delete",
                                                           "chapter", "registration",
                                                           writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        entry = tx.one("forms.chapter_entry_get", (entry_id,))
        if entry is None:
            raise auth.ForbiddenError("no such entry")
        auth.require_school(principal, entry["school_id"])
        tx.run("forms.chapter_entry_delete", (entry_id, entry["school_id"]))
        tx.audit("chapter_entry.delete",
                 f"{principal.display_name} withdrew a chapter team entry.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=entry["school_id"], entity_type="chapter_entry",
                 entity_id=entry_id)
    return {"ok": True}


@app.get("/sponsor/invoice")
def invoice(school_id: int | None = Query(default=None),
            principal: auth.Principal = guard("sponsor.invoice", "sponsor",
                                              "registration")):
    with database().read() as tx:
        school = _school_of(tx, principal, school_id)
        return printing.invoice_context(tx, school)


# ===========================================================================
# Attendee
# ===========================================================================

@app.get("/me/activity-sheet")
def get_activity_sheet(principal: auth.Principal = guard("me.activity_sheet",
                                                         "delegate",
                                                         school_rule="self")):
    with database().read() as tx:
        person = _self(tx, principal)
        sheet = forms.activity_sheet(tx, person)
    # A chair editing as them (roster → Edit) may change grade and Latin level.
    sheet["can_change_basics"] = bool(principal.is_impersonating
                                      and principal.impersonation_can_write)
    return sheet


@app.put("/me/activity-sheet")
def put_activity_sheet(request: Request, payload: dict = Body(...),
                       principal: auth.Principal = guard("me.activity_sheet.save",
                                                         "delegate",
                                                         school_rule="self",
                                                         writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        person = _self(tx, principal)
        return forms.save_activity_sheet(tx, principal, person, payload)


@app.get("/sponsor/people/{person_id}/activity-sheet")
def get_activity_sheet_for(person_id: int,
                           principal: auth.Principal = guard(
                               "sponsor.activity_sheet", "sponsor",
                               "registration")):
    """A delegate's activity sheet, opened by their sponsor or a chair.

    THE SAME FORM, NOT A COPY OF IT. The delegate's own screen and this one
    read and write the same shape, so a rule enforced on one is enforced on the
    other -- the test-count minimum, the eligibility gating, all of it.

    Why this exists: a delegate who has lost their sheet, or who is eleven and
    has given up, leaves their sponsor with a roster row that says "Not yet"
    and no way to move it. The sponsor is the person the chapter holds
    responsible for that row.
    """
    with database().read() as tx:
        person = _person_of(tx, principal, person_id)
        if person["person_type"] != "delegate":
            raise auth.ForbiddenError("that form is for delegates")
        school = tx.one("schools.get", (person["school_id"],))
        person = {**person, "school_level": school["level"],
                  "school_name": school["name"],
                  "school_number": school["number"]}
        return forms.activity_sheet(tx, person)


@app.put("/sponsor/people/{person_id}/activity-sheet")
def put_activity_sheet_for(person_id: int, request: Request,
                           payload: dict = Body(...),
                           principal: auth.Principal = guard(
                               "sponsor.activity_sheet.save", "sponsor",
                               "registration", writes=True)):
    """Save a delegate's sheet on their behalf.

    Audited as the SPONSOR's action, because it is one. `save_activity_sheet`
    writes the audit entry from the principal it is handed, so the log says who
    actually did this rather than crediting it to the delegate -- which is the
    difference between a record and a fiction.
    """
    with database().tx(request_id=request_id(request)) as tx:
        person = _person_of(tx, principal, person_id)
        if person["person_type"] != "delegate":
            raise auth.ForbiddenError("that form is for delegates")
        school = tx.one("schools.get", (person["school_id"],))
        person = {**person, "school_level": school["level"]}
        return forms.save_activity_sheet(tx, principal, person, payload)


@app.get("/me/adult-sheet")
def get_adult_sheet(principal: auth.Principal = Depends(any_session)):
    with database().read() as tx:
        person = _self(tx, principal)
        if person["person_type"] != "adult":
            raise auth.ForbiddenError("that form is for adults")
        return forms.adult_sheet(tx, person)


@app.put("/me/adult-sheet")
def put_adult_sheet(request: Request, background: BackgroundTasks,
                    payload: dict = Body(...),
                    principal: auth.Principal = Depends(any_session)):
    auth.require_writable(principal)
    with database().tx(request_id=request_id(request)) as tx:
        person = _self(tx, principal)
        if person["person_type"] != "adult":
            raise auth.ForbiddenError("that form is for adults")
        result = forms.save_adult_sheet(tx, principal, person, payload)
    if person.get("adult_type") == "sponsor":
        _refresh_forms_folder(background, person["school_id"])
    return result


def _self(tx, principal: auth.Principal) -> dict:
    """The caller's own person row, joined to their school.

    Under impersonation this is the TARGET's row, which is the whole point: an
    admin debugging a confused sponsor sees exactly what that sponsor sees.
    """
    person = dict(tx.one("people.get", (principal.person_id,)))
    school = tx.one("schools.get", (person["school_id"],))
    person["school_level"] = school["level"]
    person["school_name"] = school["name"]
    # The chapter half of the number printed beside their name: 07014.
    person["school_number"] = school["number"]
    return person


# ===========================================================================
# Pre-convention contests
# ===========================================================================
#
# THREE AUDIENCES, THREE SETS OF ENDPOINTS.
#   /me/contests        a delegate's own entries
#   /sponsor/contests   a chapter's Publicity portfolio, and its delegates' entries
#   /judge/...          entries WITHOUT names, and the judge's own rankings.
#                       Scope `judge` ONLY: the chairs who read the results
#                       with names attached do not also rank the entries.
#   /admin/contests     results WITH names, the rules and N, for the chairs
#
# A file entry is two steps that cannot share a transaction: Drive first, then
# the row. Drive is slow, and holding the single write lock across a 20 MB
# upload would queue every other request on the site behind one student. If
# the row then fails to write, the file just uploaded is put in Drive's trash.

def _contest_error(message: str) -> catalog.ValidationError:
    return catalog.ValidationError([message])


def contest_deadline(tx, contest: dict | None) -> str:
    """A contest's own deadline (e.g. Digital Scrapbook: March 13, 10 AM), or
    the general one, `deadline.contests` (March 6). contests.load has already
    put the effective one in `deadline`."""
    return ((contest or {}).get("deadline")
            or settings.get(tx, "deadline.contests"))


def _contests_open(tx, contest: dict | None = None) -> None:
    deadline = contest_deadline(tx, contest)
    if deadline and clock.is_past(deadline):
        name = (contest or {}).get("name") or "Pre-convention contests"
        raise _contest_error(
            f"{name} closed on {clock.render_local(deadline)}. Entries can no "
            f"longer be submitted, changed or withdrawn.")


def _deadline_view(tx) -> dict:
    deadline = settings.get(tx, "deadline.contests")
    return {"deadline": deadline or None,
            "closed": bool(deadline) and clock.is_past(deadline)}


def _own_entry_view(row) -> dict:
    """An entry as the person who made it sees it -- including the file name
    they chose, which a judge never sees."""
    if row is None:
        return None
    return {
        "id": row["id"],
        "division": row["division"],
        "title": row["title"],
        "text": row["body_text"] if not row["drive_file_id"] else None,
        "translation": row["translation"],
        "link_url": row.get("link_url"),
        "facets": contests.split_lines(row.get("facets")),
        "word_count": row["word_count"],
        "word_count_source": row["word_count_source"],
        "original_name": row["original_name"],
        "size_bytes": row["size_bytes"],
        "has_file": bool(row["drive_file_id"]),
        "submitted_at": row["submitted_at"],
        "updated_at": row["updated_at"],
    }


def _decode_upload(payload: dict, key: str = "file") -> tuple[str, bytes] | None:
    upload = payload.get(key)
    if not upload:
        return None
    if not isinstance(upload, dict):
        raise _contest_error("That file did not arrive intact. Try again.")
    name = str(upload.get("name") or "").strip()[:200]
    try:
        data = base64.b64decode(str(upload.get("data") or ""), validate=True)
    except (binascii.Error, ValueError):
        raise _contest_error("That file did not arrive intact. Try again.") from None
    if not name:
        raise _contest_error("That file has no name.")
    return name, data


def _prepare_entry(contest: dict, payload: dict, existing, person, school) -> dict:
    """Validate an entry and, for a file, put it in Drive. Returns the columns."""
    fields = {
        "title": contests.check_title(contest, payload),
        "body_text": None, "translation": None, "link_url": None, "facets": None,
        "word_count": None, "word_count_source": None,
        "drive_file_id": None, "drive_folder_id": None, "original_name": None,
        "mime_type": None, "size_bytes": None, "uploaded": False,
    }
    kind = contest["entry_kind"]
    if kind == "text":
        fields["body_text"], fields["translation"] = \
            contests.check_text_entry(contest, payload)
        return fields
    if kind == "link":
        fields["link_url"], fields["facets"] = \
            contests.check_link_entry(contest, payload)
        return fields

    upload = _decode_upload(payload)
    counts_words = contest["min_words"] is not None or contest["max_words"] is not None

    if upload is None:
        # Changing the title, or a declared length, without sending the file
        # again. A first entry has nothing to keep.
        if existing is None or not existing["drive_file_id"]:
            raise _contest_error("Choose the file to upload.")
        for key in ("body_text", "word_count", "word_count_source", "drive_file_id",
                    "drive_folder_id", "original_name", "mime_type", "size_bytes"):
            fields[key] = existing[key]
        if counts_words and existing["word_count_source"] != "counted":
            fields["word_count"] = contests.declared_words(payload)
            fields["word_count_source"] = "declared"
        return fields

    name, data = upload
    extension, mime = contests.check_file(contest, name, data)
    text = contests.read_text(extension, data)
    if text is not None:
        fields["body_text"] = text[:contests.MAX_TEXT_KEPT]
    if counts_words:
        if text is not None:
            fields["word_count"] = contests.count_words(text)
            fields["word_count_source"] = "counted"
        else:
            fields["word_count"] = contests.declared_words(payload)
            fields["word_count_source"] = "declared"

    with database().read() as tx:
        configured = settings.get(tx, "drive.contests_root")
    store = drive.client()
    root = drive.root_folder(configured)
    contest_folder = store.mkdir(root, contest["name"])
    chapter_folder = store.mkdir(contest_folder, contests.chapter_folder_name(school))
    fields["drive_file_id"] = store.upload(
        chapter_folder, contests.drive_name(person, school, extension), mime, data)
    fields.update(drive_folder_id=chapter_folder, original_name=name,
                  mime_type=mime, size_bytes=len(data), uploaded=True)
    return fields


def _write_entry(request: Request, principal: auth.Principal, contest: dict,
                 school: dict, person: dict | None, division: str,
                 fields: dict) -> dict:
    """The row, and its audit entry. Returns the entry as its owner sees it."""
    now = clock.now_iso()
    person_id = person["id"] if person else None
    replaced_file = None
    who = principal.display_name
    subject = "their" if person and person["id"] == principal.person_id else (
        f"{school['name']}'s" if person is None else
        f"{person['first_name']} {person['last_name']}'s")
    try:
        with database().tx(request_id=request_id(request)) as tx:
            _contests_open(tx, contest)
            existing = (tx.one("contests.entry_for_person", (person_id, contest["item_id"]))
                        if person else
                        tx.one("contests.entry_for_chapter", (school["id"], contest["item_id"])))
            columns = (division, fields["title"], fields["body_text"],
                       fields["translation"], fields["link_url"], fields["facets"],
                       fields["word_count"], fields["word_count_source"],
                       fields["drive_file_id"], fields["drive_folder_id"],
                       fields["original_name"], fields["mime_type"],
                       fields["size_bytes"], principal.person_id)
            if existing is None:
                entry_id = tx.insert("contests.entry_create", (
                    contest["item_id"], school["id"], person_id, *columns, now, now))
                action, summary = "contest.enter", \
                    f"{who} entered {subject} {contest['name']}."
            else:
                entry_id = existing["id"]
                tx.run("contests.entry_replace", (*columns, now, entry_id))
                # Judges ranked the work that was there before.
                _unrank(tx, entry_id, now)
                if existing["drive_file_id"] and \
                        existing["drive_file_id"] != fields["drive_file_id"]:
                    replaced_file = existing["drive_file_id"]
                action, summary = "contest.replace", \
                    f"{who} replaced {subject} {contest['name']} entry."
            tx.audit(action, summary,
                     actor_person_id=principal.person_id,
                     impersonator_person_id=principal.impersonator_person_id,
                     school_id=school["id"], entity_type="contest_entry",
                     entity_id=entry_id,
                     changed_fields=[k for k in ("title", "body_text", "translation",
                                                 "link_url", "facets", "drive_file_id")
                                     if fields[k] is not None])
            row = tx.one("contests.entry_get", (entry_id,))
    except Exception as error:
        if fields["uploaded"]:
            _trash_quietly(fields["drive_file_id"])
        if "unique" in str(error).lower():
            raise _contest_error(
                "That entry was just submitted from somewhere else. Reload the "
                "page to see it.") from None
        raise

    if replaced_file:
        _trash_quietly(replaced_file)
    return _own_entry_view(row)


def _trash_quietly(file_id: str | None) -> None:
    """Best effort. A stray file in Drive's trash costs nothing; failing the
    request over it would tell somebody their entry failed when it did not."""
    if not file_id:
        return
    try:
        drive.client().trash(file_id)
    except Exception:
        pass


def _unrank(tx, entry_id: int, now: str) -> None:
    """Take an entry off every judge's ballot, and put those ballots back to
    draft so the judge sees the gap and hands the list in again."""
    tx.run("contests.ballots_reopen_for_entry", (now, entry_id))
    tx.run("contests.ballot_places_delete_for_entry", (entry_id,))


def _withdraw_entry(request: Request, principal: auth.Principal, contest: dict,
                    school: dict, person: dict | None) -> dict:
    with database().tx(request_id=request_id(request)) as tx:
        _contests_open(tx, contest)
        existing = (tx.one("contests.entry_for_person", (person["id"], contest["item_id"]))
                    if person else
                    tx.one("contests.entry_for_chapter", (school["id"], contest["item_id"])))
        if existing is None:
            raise _contest_error("There is no entry to withdraw.")
        _unrank(tx, existing["id"], clock.now_iso())
        tx.run("contests.entry_delete", (existing["id"],))
        tx.audit("contest.withdraw",
                 f"{principal.display_name} withdrew "
                 + ("their" if person and person["id"] == principal.person_id
                    else f"{school['name']}'s")
                 + f" {contest['name']} entry.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=school["id"], entity_type="contest_entry",
                 entity_id=existing["id"])
    _trash_quietly(existing["drive_file_id"])
    return {"ok": True}


def _file_response(row, filename: str) -> Response:
    if not row["drive_file_id"]:
        raise auth.ForbiddenError("that entry has no file")
    data = drive.client().fetch(row["drive_file_id"])
    return Response(content=data, media_type=row["mime_type"],
                    headers={
                        "Content-Disposition": f'inline; filename="{filename}"',
                        # A judge's laptop may be a shared one.
                        "Cache-Control": "private, no-store",
                    })


@app.exception_handler(drive.DriveUnavailable)
async def _drive_unavailable(request: Request, exc: drive.DriveUnavailable):
    return JSONResponse({"error": sentence(exc), "kind": "drive"}, status_code=503)


# -- a delegate's own entries ----------------------------------------------

@app.get("/me/contests")
def my_contests(principal: auth.Principal = guard("me.contests", "delegate",
                                                  school_rule="self")):
    with database().read() as tx:
        person = _self(tx, principal)
        school = dict(tx.one("schools.get", (person["school_id"],)))
        mine = {row["item_id"]: row
                for row in tx.all("contests.entries_for_person", (person["id"],))}
        listed = []
        for contest in contests.load(tx):
            if contest["entered_by"] != "delegate":
                continue
            view = contests.public_view(contest)
            try:
                view["division"] = contests.division_for(contest, school, person)
                view["division_problem"] = None
            except catalog.ValidationError as problem:
                view["division"] = None
                view["division_problem"] = problem.errors[0]
            view["entry"] = _own_entry_view(mine.get(contest["item_id"]))
            listed.append(view)
        return {
            **_deadline_view(tx),
            "can_enter": person["person_type"] == "delegate",
            "person": {"first_name": person["first_name"], "grade": person["grade"],
                       "school_name": school["name"], "school_level": school["level"]},
            "max_file_bytes": contests.MAX_FILE_BYTES,
            "contests": listed,
        }


def _my_contest(tx, principal: auth.Principal, item_id: int):
    person = _self(tx, principal)
    if person["person_type"] != "delegate":
        raise _contest_error(
            "Pre-convention contests are entered by delegates. Adults cannot enter.")
    contest = contests.by_item(tx, item_id)
    if contest["entered_by"] != "delegate":
        raise _contest_error(
            f"{contest['name']} is entered by the chapter, from the sponsor's "
            f"Contests page.")
    school = dict(tx.one("schools.get", (person["school_id"],)))
    return person, school, contest


@app.post("/me/contests/{item_id}")
def submit_my_entry(item_id: int, request: Request, payload: dict = Body(...),
                    principal: auth.Principal = guard("me.contests.submit", "delegate",
                                                      school_rule="self", writes=True)):
    with database().read() as tx:
        person, school, contest = _my_contest(tx, principal, item_id)
        _contests_open(tx, contest)
        division = contests.division_for(contest, school, person)
        existing = tx.one("contests.entry_for_person", (person["id"], item_id))
    fields = _prepare_entry(contest, payload, existing, person, school)
    return {"ok": True,
            "entry": _write_entry(request, principal, contest, school, person,
                                  division, fields)}


@app.delete("/me/contests/{item_id}")
def withdraw_my_entry(item_id: int, request: Request,
                      principal: auth.Principal = guard("me.contests.withdraw",
                                                        "delegate", school_rule="self",
                                                        writes=True)):
    with database().read() as tx:
        person, school, contest = _my_contest(tx, principal, item_id)
    return _withdraw_entry(request, principal, contest, school, person)


@app.get("/me/contests/{item_id}/file")
def my_entry_file(item_id: int,
                  principal: auth.Principal = guard("me.contests.file", "delegate",
                                                    school_rule="self")):
    with database().read() as tx:
        person, _, _ = _my_contest(tx, principal, item_id)
        row = tx.one("contests.entry_for_person", (person["id"], item_id))
    if row is None:
        raise auth.ForbiddenError("there is no entry")
    return _file_response(row, row["original_name"].replace('"', "'"))


# -- a chapter's entries -----------------------------------------------------

@app.get("/sponsor/contests")
def chapter_contests(school_id: int | None = Query(default=None),
                     principal: auth.Principal = guard("sponsor.contests", "chapter",
                                                       "registration", "academics")):
    """The chapter's Publicity portfolio, and -- for a sponsor or a chair --
    which of the chapter's delegates have entered what.

    A chapter leader is a delegate, and gets the portfolio without the list of
    their classmates' entries.
    """
    with database().read() as tx:
        school = _school_of(tx, principal, school_id)
        rows = [dict(r) for r in tx.all("contests.entries_for_school", (school["id"],))]
        catalog_ = contests.load(tx)
        names = {c["item_id"]: c["name"] for c in catalog_}
        chapter = []
        for contest in catalog_:
            if contest["entered_by"] != "chapter":
                continue
            view = contests.public_view(contest)
            try:
                view["division"] = contests.division_for(contest, school, None)
                view["division_problem"] = None
            except catalog.ValidationError as problem:
                view["division"] = None
                view["division_problem"] = problem.errors[0]
            mine = next((r for r in rows if r["item_id"] == contest["item_id"]
                         and r["person_id"] is None), None)
            view["entry"] = None if mine is None else {
                "id": mine["id"], "division": mine["division"],
                "link_url": mine["link_url"],
                "facets": contests.split_lines(mine["facets"]),
                "submitted_at": mine["submitted_at"], "updated_at": mine["updated_at"],
            }
            chapter.append(view)

        sees_students = principal.has_any("sponsor", "registration", "academics")
        students = [{
            "id": r["id"],
            "item_id": r["item_id"],
            "contest": names.get(r["item_id"], "—"),
            "person_id": r["person_id"],
            "first_name": r["first_name"], "last_name": r["last_name"],
            "school_seq": r["school_seq"], "status": r["status"],
            "division": r["division"], "title": r["title"],
            "text": r["body_text"] if r["original_name"] is None else None,
            "translation": r["translation"],
            "file": r["original_name"],
            "has_file": bool(r["has_file"]),
            "size_bytes": r["size_bytes"],
            "word_count": r["word_count"],
            "updated_at": r["updated_at"],
        } for r in rows if r["person_id"] is not None] if sees_students else None

        return {**_deadline_view(tx),
                "school": _school_public(school, principal),
                "contests": chapter,
                "students": students}


@app.get("/sponsor/contests/entries/{entry_id}/file")
def chapter_entry_file(entry_id: int,
                       principal: auth.Principal = guard("sponsor.contests.file",
                                                         "sponsor", "registration",
                                                         "academics")):
    """A delegate's file, for their sponsor. The entry's own chapter is what
    is checked: a sponsor naming another school's entry is refused."""
    with database().read() as tx:
        row = tx.one("contests.entry_get", (entry_id,))
        if row is None:
            raise auth.ForbiddenError("no such entry")
        _school_of(tx, principal, row["school_id"])
        person = (tx.one("people.get", (row["person_id"],))
                  if row["person_id"] is not None else None)
        contest = contests.by_item(tx, row["item_id"])
    extension = contests.extension_of(row["original_name"] or "")
    who = f"{person['last_name']}, {person['first_name']}" if person else "Chapter"
    name = f"{contest['name']} - {who}.{extension}".replace('"', "'")
    return _file_response(row, name)


def _chapter_contest(tx, principal: auth.Principal, school_id, item_id: int):
    school = _school_of(tx, principal, school_id)
    contest = contests.by_item(tx, item_id)
    if contest["entered_by"] != "chapter":
        raise _contest_error(
            f"{contest['name']} is entered by each delegate, from their own "
            f"Contests page.")
    return school, contest


@app.post("/sponsor/contests/{item_id}")
def submit_chapter_entry(item_id: int, request: Request, payload: dict = Body(...),
                         principal: auth.Principal = guard("sponsor.contests.submit",
                                                           "chapter", "registration",
                                                           writes=True)):
    with database().read() as tx:
        school, contest = _chapter_contest(tx, principal, payload.get("school_id"), item_id)
        _contests_open(tx, contest)
        division = contests.division_for(contest, school, None)
        existing = tx.one("contests.entry_for_chapter", (school["id"], item_id))
    fields = _prepare_entry(contest, payload, existing, None, school)
    return {"ok": True,
            "entry": _write_entry(request, principal, contest, school, None,
                                  division, fields)}


@app.delete("/sponsor/contests/{item_id}")
def withdraw_chapter_entry(item_id: int, request: Request,
                           school_id: int | None = Query(default=None),
                           principal: auth.Principal = guard("sponsor.contests.withdraw",
                                                             "chapter", "registration",
                                                             writes=True)):
    with database().read() as tx:
        school, contest = _chapter_contest(tx, principal, school_id, item_id)
    return _withdraw_entry(request, principal, contest, school, None)


# -- judging -----------------------------------------------------------------

def _judge_only(principal: auth.Principal) -> None:
    """An Academics chair does not judge, even holding the judge role as well.

    The chairs read the results with names attached; a chair who also scored
    would be judging entries they can identify. Checked against the scopes a
    person actually holds, so `*` alone -- which implies every scope -- is not
    what trips it.
    """
    if "academics" in principal.scopes:
        raise auth.ForbiddenError(
            "Academics chairs read the results and do not judge. Ask for the "
            "Contest Judge role to be given to somebody else.")


@app.get("/judge/contests")
def judge_contests(principal: auth.Principal = guard("judge.contests", "judge",
                                                     school_rule="any")):
    _judge_only(principal)
    with database().read() as tx:
        progress = {r["item_id"]: dict(r)
                    for r in tx.all("contests.judge_progress", (principal.person_id,))}
        listed = []
        for contest in contests.load(tx):
            counts = progress.get(contest["item_id"], {})
            groups = contests.groups_of(
                contest, tx.all("contests.entry_groups", (contest["item_id"],)))
            listed.append({"item_id": contest["item_id"], "name": contest["name"],
                           "entered_by": contest["entered_by"],
                           "division_label": contest["division_label"],
                           "facet_count": len(contest["facet_list"]),
                           "places": contest["places"],
                           "entries": counts.get("entries", 0),
                           "groups": len(groups),
                           "handed_in": counts.get("handed_in", 0)})
        return {**_deadline_view(tx), "contests": listed}


@app.get("/judge/contests/{item_id}")
def judge_contest(item_id: int,
                  principal: auth.Principal = guard("judge.contest", "judge",
                                                    school_rule="any")):
    _judge_only(principal)
    with database().read() as tx:
        contest = contests.by_item(tx, item_id)
        rows = tx.all("contests.entries_for_judging", (item_id,))
        ballots = tx.all("contests.ballots_for_judge", (item_id, principal.person_id))
        return {**_deadline_view(tx),
                "contest": contests.public_view(contest),
                **contests.judge_view(contest, rows, ballots)}


@app.put("/judge/contests/{item_id}/ballot")
def judge_ballot(item_id: int, request: Request, payload: dict = Body(...),
                 principal: auth.Principal = guard("judge.contests.ballot", "judge",
                                                   school_rule="any", writes=True)):
    """One judge's top N for one division (and Publicity category).

    `{division, facet, places: {entry_id: place}, comment, submit}`. Saving
    replaces the whole list, so a place left empty is cleared.
    """
    _judge_only(principal)
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        contest = contests.by_item(tx, item_id)
        rows = tx.all("contests.entries_for_judging", (item_id,))
        ballot = contests.check_ballot(contest, rows, payload)
        tx.run("contests.ballot_upsert", (
            item_id, ballot["division"], ballot["facet"], principal.person_id,
            ballot["comment"], ballot["status"], now, now))
        ballot_id = tx.value("contests.ballot_get", (
            item_id, principal.person_id, ballot["division"], ballot["facet"]))
        tx.run("contests.ballot_places_delete", (ballot_id,))
        for place, entry_id in ballot["places"]:
            tx.run("contests.ballot_place_create", (ballot_id, place, entry_id))
        where = ballot["division"] + (f", {ballot['facet']}" if ballot["facet"] else "")
        tx.audit("contest.rank",
                 f"{principal.display_name} "
                 + ("handed in" if ballot["status"] == "submitted" else "saved a draft of")
                 + f" a ranking for {contest['name']} ({where}).",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="contest", entity_id=item_id,
                 changed_fields=["places", "comment", "status"])
    return {"ok": True, "status": ballot["status"],
            "places": {str(e): p for p, e in ballot["places"]}}


@app.get("/judge/entries/{entry_id}/file")
def judge_entry_file(entry_id: int,
                     principal: auth.Principal = guard("judge.entries.file", "judge",
                                                       school_rule="any")):
    _judge_only(principal)
    with database().read() as tx:
        row = tx.one("contests.entry_get", (entry_id,))
    if row is None:
        raise auth.ForbiddenError("no such entry")
    extension = contests.extension_of(row["original_name"] or "")
    return _file_response(row, contests.anonymous_name(row, extension))


# -- the chairs --------------------------------------------------------------

@app.get("/admin/contests")
def contests_overview(principal: auth.Principal = guard("admin.contests.list",
                                                        "academics", "awards",
                                                        school_rule="any")):
    """Every contest, how many entries it has, and how far judging has got."""
    with database().read() as tx:
        counts = {r["item_id"]: dict(r) for r in tx.all("contests.results_overview")}
        listed = []
        for contest in contests.load(tx):
            row = counts.get(contest["item_id"], {})
            listed.append({"item_id": contest["item_id"], "name": contest["name"],
                           "entered_by": contest["entered_by"],
                           "division_label": contest["division_label"],
                           "facet_count": len(contest["facet_list"]),
                           "places": contest["places"],
                           "entries": row.get("entries", 0),
                           "ballots": row.get("ballots", 0),
                           "judges": row.get("judges", 0)})
        return {**_deadline_view(tx), "contests": listed,
                "can_edit": principal.has_scope("academics")}


@app.get("/admin/contests/entries/{entry_id}/file")
def contest_entry_file(entry_id: int,
                       principal: auth.Principal = guard("admin.contests.file",
                                                         "registration", "academics",
                                                         "awards", school_rule="any")):
    """A file entry for the chairs, who already see whose it is."""
    with database().read() as tx:
        row = tx.one("contests.entry_get", (entry_id,))
    if row is None:
        raise auth.ForbiddenError("no such entry")
    extension = contests.extension_of(row["original_name"] or "")
    return _file_response(row, contests.anonymous_name(row, extension))


@app.get("/admin/contests/submissions")
def contest_submissions(principal: auth.Principal = guard("admin.contests.submissions",
                                                          "registration", "academics",
                                                          "awards", school_rule="any")):
    """Every entry in every contest, with its delegate and chapter. No scores:
    this is who has sent what, for the chairs answering "did it arrive?"."""
    with database().read() as tx:
        listed, entries = [], []
        for contest in contests.load(tx):
            rows = tx.all("contests.submissions_for_item", (contest["item_id"],))
            listed.append({"item_id": contest["item_id"], "name": contest["name"],
                           "entered_by": contest["entered_by"],
                           "entry_kind": contest["entry_kind"],
                           "entries": len(rows)})
            for r in rows:
                entries.append({
                    "id": r["id"], "item_id": r["item_id"],
                    "contest": contest["name"], "division": r["division"],
                    "title": r["title"],
                    "text": r["body_text"] if r["original_name"] is None else None,
                    "translation": r["translation"],
                    "link_url": r["link_url"],
                    "facets": contests.split_lines(r["facets"]),
                    "word_count": r["word_count"],
                    "word_count_source": r["word_count_source"],
                    "file": r["original_name"], "has_file": bool(r["has_file"]),
                    "size_bytes": r["size_bytes"],
                    "submitted_at": r["submitted_at"], "updated_at": r["updated_at"],
                    "person_id": r["person_id"],
                    "first_name": r["first_name"], "last_name": r["last_name"],
                    "person_status": r["person_status"],
                    "school_seq": r["school_seq"],
                    "school_id": r["school_id"], "school_name": r["school_name"],
                    "school_number": r["school_number"],
                })
        return {**_deadline_view(tx), "contests": listed, "entries": entries}


@app.get("/admin/contests/{item_id}/results")
def contest_results(item_id: int,
                    principal: auth.Principal = guard("admin.contests.results",
                                                      "academics", "awards",
                                                      school_rule="any")):
    """Standings with names. For the Academics and Awards chairs only."""
    with database().read() as tx:
        contest = contests.by_item(tx, item_id)
        entries = [dict(r) for r in tx.all("contests.results_entries", (item_id,))]
        ballots = [dict(r) for r in tx.all("contests.results_ballots", (item_id,))]
        return {**_deadline_view(tx),
                "contest": contests.public_view(contest),
                "groups": contests.rank(contest, entries, ballots),
                "entry_count": len(entries),
                "can_edit": principal.has_scope("academics")}


@app.put("/admin/contests/{item_id}")
def update_contest(item_id: int, request: Request, payload: dict = Body(...),
                   principal: auth.Principal = guard("admin.contests.update",
                                                     "academics", school_rule="any",
                                                     writes=True)):
    """The rules text, and N: how many places the contest awards and so how
    many entries each judge ranks.

    N MAY CHANGE AFTER JUDGING. The results read it fresh: a ballot longer
    than N counts only its first N places, and one shorter is counted as it
    stands and shown to its judge as needing more.

    Divisions are NOT editable here. They are the Convention Book's rule, and
    each entry's division is worked out when it arrives -- see contests.divisions
    in migration 008.
    """
    changed = []
    with database().tx(request_id=request_id(request)) as tx:
        contest = contests.by_item(tx, item_id)

        if "rules_md" in payload:
            rules = str(payload.get("rules_md") or "").strip()[:20000]
            tx.run("contests.update_rules", (rules or None, item_id))
            changed.append("rules_md")

        if "deadline" in payload:
            # A California date and an optional "HH:MM" (blank = end of day);
            # an empty date returns the contest to the general deadline.
            date = str(payload.get("deadline") or "").strip()
            time_ = str(payload.get("deadline_time") or "").strip()
            if not date:
                deadline = None
            else:
                try:
                    deadline = (clock.local_to_utc(date, time_) if time_
                                else clock.end_of_day_utc(date))
                except ValueError:
                    raise _contest_error("Give the deadline as a date, and a time "
                                         "like 10:00 if it is not end of day.")
            if deadline != contest.get("own_deadline"):
                tx.run("contests.update_deadline", (deadline, item_id))
                changed.append("deadline")

        if "places" in payload:
            try:
                places = int(payload.get("places"))
            except (TypeError, ValueError):
                places = 0
            if not 1 <= places <= 20:
                raise _contest_error("Places must be a whole number from 1 to 20.")
            if places != contest["places"]:
                tx.run("contests.update_places", (places, item_id))
                changed.append("places")

        if changed:
            tx.audit("contest.update",
                     f"{principal.display_name} changed the {contest['name']} contest.",
                     actor_person_id=principal.person_id,
                     impersonator_person_id=principal.impersonator_person_id,
                     entity_type="contest", entity_id=item_id,
                     changed_fields=changed)
    return {"ok": True}


# ===========================================================================
# The photo contest
# ===========================================================================
#
# During convention, delegates upload a photo for each category the Activities
# chair has opened -- "Best flower photo", "Best stuffed animal photo" -- from
# their phones. The chair sees every photo, with whose it is, and runs the
# categories.
#
#   /me/photos      a delegate's own photos, one per category
#   /admin/photos   every photo, and the categories. Scope `activities` only.
#
# The same Drive connection and root as contest entries, under
# "Photo Contest/<category>", with a small thumbnail beside each photo so the
# chair's page does not pull a hundred full-size photos through Apps Script.
# As with a contest file, Drive first and the row second, never in one
# transaction; a row that fails to write puts its files in Drive's trash.

def _photo_error(message: str) -> catalog.ValidationError:
    return catalog.ValidationError([message])


def _photo_category(tx, category_id: int) -> dict:
    row = tx.one("photos.category_get", (category_id,))
    if row is None:
        raise _photo_error("There is no such photo category. It may have just "
                           "been deleted; reload the page.")
    return dict(row)


def _category_view(row) -> dict:
    return {"id": row["id"], "name": row["name"],
            "description": row["description"],
            "accepting": bool(row["accepting"]),
            "sort_order": row["sort_order"]}


def _own_photo_view(row) -> dict | None:
    if row is None:
        return None
    return {"id": row["id"], "caption": row["caption"],
            "original_name": row["original_name"],
            "size_bytes": row["size_bytes"],
            "has_thumb": bool(row["drive_thumb_id"]),
            "submitted_at": row["submitted_at"],
            "updated_at": row["updated_at"]}


def _photo_file_response(row, size: str) -> Response:
    """The photo, or its thumbnail when one was asked for and exists."""
    thumb = size == "thumb" and bool(row["drive_thumb_id"])
    data = drive.client().fetch(row["drive_thumb_id"] if thumb else row["drive_file_id"])
    mime = "image/jpeg" if thumb else row["mime_type"]
    extension = "png" if mime == "image/png" else "jpg"
    return Response(content=data, media_type=mime, headers={
        "Content-Disposition": f'inline; filename="Photo {row["id"]}.{extension}"',
        # A photo of somebody's child, on what may be a shared laptop.
        "Cache-Control": "private, no-store",
    })


def _my_photo_category(tx, principal: auth.Principal, category_id: int):
    person = _self(tx, principal)
    if person["person_type"] != "delegate":
        raise _photo_error("The photo contest is for delegates. Adults cannot enter.")
    category = _photo_category(tx, category_id)
    school = dict(tx.one("schools.get", (person["school_id"],)))
    return person, school, category


def _photo_folders(category: dict) -> tuple[str, str]:
    """The category's photo and thumbnail folders in Drive, found or made."""
    if category["drive_folder_id"] and category["drive_thumbs_id"]:
        return category["drive_folder_id"], category["drive_thumbs_id"]
    with database().read() as tx:
        configured = settings.get(tx, "drive.contests_root")
    store = drive.client()
    top = store.mkdir(drive.root_folder(configured), photos.ROOT_FOLDER)
    folder = store.mkdir(top, category["name"])
    return folder, store.mkdir(folder, photos.THUMBS_FOLDER)


@app.get("/me/photos")
def my_photos(principal: auth.Principal = guard("me.photos", "delegate",
                                                school_rule="self")):
    with database().read() as tx:
        person = _self(tx, principal)
        mine = {row["category_id"]: row
                for row in tx.all("photos.entries_for_person", (person["id"],))}
        listed = []
        for row in tx.all("photos.categories"):
            view = _category_view(row)
            view["entry"] = _own_photo_view(mine.get(row["id"]))
            listed.append(view)
    return {"can_enter": person["person_type"] == "delegate",
            "max_photo_bytes": photos.MAX_PHOTO_BYTES,
            "categories": listed}


@app.post("/me/photos/{category_id}")
def submit_my_photo(category_id: int, request: Request, payload: dict = Body(...),
                    principal: auth.Principal = guard("me.photos.submit", "delegate",
                                                      school_rule="self", writes=True)):
    """`{photo: {name, data}, thumbnail, caption}`, base64. Without a photo,
    an existing entry keeps its photo and takes the new caption."""
    with database().read() as tx:
        person, school, category = _my_photo_category(tx, principal, category_id)
        existing = tx.one("photos.entry_for_person", (person["id"], category_id))
    if not category["accepting"]:
        raise _photo_error(f"“{category['name']}” is not taking photos right now.")
    if person["status"] != "active":
        raise _photo_error("Your registration is cancelled, so you cannot enter.")
    caption = photos.check_caption(payload)

    upload = _decode_upload(payload, "photo")
    uploaded: list[str] = []
    if upload is None:
        if existing is None:
            raise _photo_error("Choose the photo to upload.")
        files = {k: existing[k] for k in ("drive_file_id", "drive_thumb_id",
                                          "original_name", "mime_type", "size_bytes")}
        folders = None
    else:
        name, data = upload
        extension, mime, data = photos.check_photo(name, data)
        thumbnail = None
        if payload.get("thumbnail"):
            try:
                thumbnail = base64.b64decode(str(payload["thumbnail"]), validate=True)
            except (binascii.Error, ValueError):
                raise _photo_error("That photo did not arrive intact. Try again.") from None
            thumbnail = photos.check_thumbnail(thumbnail)

        folders = _photo_folders(category)
        store = drive.client()
        file_name = photos.drive_name(person, school, extension)
        files = {"drive_file_id": store.upload(folders[0], file_name, mime, data),
                 "drive_thumb_id": None, "original_name": name[:200],
                 "mime_type": mime, "size_bytes": len(data)}
        uploaded.append(files["drive_file_id"])
        if thumbnail:
            try:
                files["drive_thumb_id"] = store.upload(
                    folders[1], photos.drive_name(person, school, "jpg", thumbnail=True),
                    "image/jpeg", thumbnail)
                uploaded.append(files["drive_thumb_id"])
            except drive.DriveUnavailable:
                pass    # the chair's page falls back to the photo itself

    now = clock.now_iso()
    replaced: list[str] = []
    try:
        with database().tx(request_id=request_id(request)) as tx:
            # Read again inside the write: the chair may have closed or deleted
            # the category while the photo was on its way to Drive.
            category = _photo_category(tx, category_id)
            if not category["accepting"]:
                raise _photo_error(f"“{category['name']}” stopped taking photos "
                                   "while yours was uploading.")
            if folders and not category["drive_folder_id"]:
                tx.run("photos.category_set_folders", (*folders, category_id))
            current = tx.one("photos.entry_for_person", (person["id"], category_id))
            columns = (caption, files["drive_file_id"], files["drive_thumb_id"],
                       files["original_name"], files["mime_type"], files["size_bytes"])
            if current is None:
                entry_id = tx.insert("photos.entry_create", (
                    category_id, person["id"], school["id"], *columns, now, now))
                action, verb = "photo.submit", "submitted"
            else:
                entry_id = current["id"]
                tx.run("photos.entry_replace", (*columns, now, entry_id))
                replaced = [f for f in (current["drive_file_id"], current["drive_thumb_id"])
                            if f and f not in (files["drive_file_id"], files["drive_thumb_id"])]
                action, verb = "photo.replace", "replaced"
            tx.audit(action,
                     f"{principal.display_name} {verb} "
                     + ("their" if person["id"] == principal.person_id
                        else f"{person['first_name']} {person['last_name']}'s")
                     + f" photo for {category['name']}.",
                     actor_person_id=principal.person_id,
                     impersonator_person_id=principal.impersonator_person_id,
                     school_id=school["id"], entity_type="photo_entry",
                     entity_id=entry_id,
                     changed_fields=["caption"] + (["photo"] if uploaded else []))
            row = tx.one("photos.entry_get", (entry_id,))
    except Exception as error:
        for file_id in uploaded:
            _trash_quietly(file_id)
        if "unique" in str(error).lower():
            raise _photo_error("That photo was just submitted from somewhere "
                               "else. Reload the page to see it.") from None
        raise
    for file_id in replaced:
        _trash_quietly(file_id)
    return {"ok": True, "entry": _own_photo_view(row)}


@app.delete("/me/photos/{category_id}")
def withdraw_my_photo(category_id: int, request: Request,
                      principal: auth.Principal = guard("me.photos.withdraw",
                                                        "delegate", school_rule="self",
                                                        writes=True)):
    """Allowed whether or not the category is still taking photos: it is the
    delegate's photo, and taking it back is always theirs to do."""
    with database().tx(request_id=request_id(request)) as tx:
        person, school, category = _my_photo_category(tx, principal, category_id)
        existing = tx.one("photos.entry_for_person", (person["id"], category_id))
        if existing is None:
            raise _photo_error("There is no photo to withdraw.")
        tx.run("photos.entry_delete", (existing["id"],))
        tx.audit("photo.withdraw",
                 f"{principal.display_name} withdrew "
                 + ("their" if person["id"] == principal.person_id
                    else f"{person['first_name']} {person['last_name']}'s")
                 + f" photo for {category['name']}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=school["id"], entity_type="photo_entry",
                 entity_id=existing["id"])
    _trash_quietly(existing["drive_file_id"])
    _trash_quietly(existing["drive_thumb_id"])
    return {"ok": True}


@app.get("/me/photos/{category_id}/file")
def my_photo_file(category_id: int, size: str = Query(default="full"),
                  principal: auth.Principal = guard("me.photos.file", "delegate",
                                                    school_rule="self")):
    with database().read() as tx:
        person, _, _ = _my_photo_category(tx, principal, category_id)
        row = tx.one("photos.entry_for_person", (person["id"], category_id))
    if row is None:
        raise auth.ForbiddenError("there is no photo")
    return _photo_file_response(row, size)


# -- the Activities chair ------------------------------------------------------

@app.get("/admin/photos")
def photo_overview(principal: auth.Principal = guard("admin.photos", "activities",
                                                     school_rule="any")):
    """Every category and every photo in it, with the delegate and chapter."""
    with database().read() as tx:
        categories, entries = [], []
        for category in tx.all("photos.categories"):
            rows = tx.all("photos.entries_for_category", (category["id"],))
            categories.append({**_category_view(category), "photos": len(rows)})
            for r in rows:
                entries.append({
                    "id": r["id"], "category_id": r["category_id"],
                    "category": category["name"], "caption": r["caption"],
                    "original_name": r["original_name"],
                    "size_bytes": r["size_bytes"], "has_thumb": bool(r["drive_thumb_id"]),
                    "submitted_at": r["submitted_at"], "updated_at": r["updated_at"],
                    "person_id": r["person_id"], "first_name": r["first_name"],
                    "last_name": r["last_name"], "school_seq": r["school_seq"],
                    "person_status": r["person_status"], "approval": r["approval"],
                    "school_id": r["school_id"], "school_name": r["school_name"],
                    "school_number": r["school_number"],
                })
    return {"categories": categories, "entries": entries,
            "max_name": photos.MAX_NAME, "max_description": photos.MAX_DESCRIPTION}


def _save_category(tx, fields: dict, category_id=None) -> int:
    now = clock.now_iso()
    columns = (fields["name"], fields["description"], fields["accepting"],
               fields["sort_order"])
    try:
        if category_id is None:
            category_id = tx.insert("photos.category_create", (*columns, now, now))
        else:
            tx.run("photos.category_update", (*columns, now, category_id))
    except Exception as error:
        if "unique" in str(error).lower():
            raise _photo_error(
                f"There is already a category called “{fields['name']}”.") from None
        raise
    return category_id


@app.post("/admin/photos/categories")
def create_photo_category(request: Request, payload: dict = Body(...),
                          principal: auth.Principal = guard(
                              "admin.photos.categories.create", "activities",
                              school_rule="any", writes=True)):
    fields = photos.check_category(payload)
    with database().tx(request_id=request_id(request)) as tx:
        if "sort_order" not in payload:
            # New categories go at the end.
            fields["sort_order"] = 10 + max(
                (r["sort_order"] for r in tx.all("photos.categories")), default=0)
        category_id = _save_category(tx, fields)
        tx.audit("photo_category.create",
                 f"{principal.display_name} added the photo category {fields['name']}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="photo_category", entity_id=category_id)
        row = tx.one("photos.category_get", (category_id,))
    return {"ok": True, "category": {**_category_view(row), "photos": 0}}


@app.patch("/admin/photos/categories/{category_id}")
def update_photo_category(category_id: int, request: Request, payload: dict = Body(...),
                          principal: auth.Principal = guard(
                              "admin.photos.categories.update", "activities",
                              school_rule="any", writes=True)):
    """Rename, reword, reorder, or open and close a category. Photos already
    in it stay where they are."""
    with database().tx(request_id=request_id(request)) as tx:
        current = _photo_category(tx, category_id)
        fields = photos.check_category(payload, current)
        changed = [k for k in fields if fields[k] != current[k]]
        if changed:
            _save_category(tx, fields, category_id)
            if changed == ["accepting"]:
                summary = (f"{principal.display_name} "
                           + ("opened" if fields["accepting"] else "closed")
                           + f" the photo category {fields['name']}.")
            else:
                summary = (f"{principal.display_name} changed the photo category "
                           f"{fields['name']}.")
            tx.audit("photo_category.update", summary,
                     actor_person_id=principal.person_id,
                     impersonator_person_id=principal.impersonator_person_id,
                     entity_type="photo_category", entity_id=category_id,
                     changed_fields=changed)
        row = tx.one("photos.category_get", (category_id,))
    return {"ok": True, "category": _category_view(row)}


@app.delete("/admin/photos/categories/{category_id}")
def delete_photo_category(category_id: int, request: Request,
                          principal: auth.Principal = guard(
                              "admin.photos.categories.delete", "activities",
                              school_rule="any", writes=True)):
    """The category and every photo in it. The files go to Drive's trash,
    where they can be recovered for thirty days."""
    with database().tx(request_id=request_id(request)) as tx:
        category = _photo_category(tx, category_id)
        rows = tx.all("photos.entries_for_category", (category_id,))
        tx.run("photos.entries_delete_for_category", (category_id,))
        tx.run("photos.category_delete", (category_id,))
        tx.audit("photo_category.delete",
                 f"{principal.display_name} deleted the photo category "
                 f"{category['name']}"
                 + (f" and the {len(rows)} photo{'' if len(rows) == 1 else 's'} in it."
                    if rows else "."),
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="photo_category", entity_id=category_id)
    for r in rows:
        _trash_quietly(r["drive_file_id"])
        _trash_quietly(r["drive_thumb_id"])
    return {"ok": True, "removed": len(rows)}


@app.get("/admin/photos/entries/{entry_id}/file")
def photo_entry_file(entry_id: int, size: str = Query(default="full"),
                     principal: auth.Principal = guard("admin.photos.file",
                                                       "activities", school_rule="any")):
    with database().read() as tx:
        row = tx.one("photos.entry_get", (entry_id,))
    if row is None:
        raise auth.ForbiddenError("no such photo")
    return _photo_file_response(row, size)


@app.delete("/admin/photos/entries/{entry_id}")
def remove_photo_entry(entry_id: int, request: Request,
                       principal: auth.Principal = guard("admin.photos.entries.delete",
                                                         "activities", school_rule="any",
                                                         writes=True)):
    """Take down one photo: one that breaks the rules, or one a delegate or
    their sponsor has asked to be removed."""
    with database().tx(request_id=request_id(request)) as tx:
        row = tx.one("photos.entry_get", (entry_id,))
        if row is None:
            raise _photo_error("That photo has already been removed.")
        category = _photo_category(tx, row["category_id"])
        tx.run("photos.entry_delete", (entry_id,))
        tx.audit("photo.remove",
                 f"{principal.display_name} removed a photo from {category['name']}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=row["school_id"], entity_type="photo_entry",
                 entity_id=entry_id)
    _trash_quietly(row["drive_file_id"])
    _trash_quietly(row["drive_thumb_id"])
    return {"ok": True}


# ===========================================================================
# The activities potluck
# ===========================================================================
#
# The Activities chair posts activities that need helpers. Attendees pick the
# ones they would help run, ON THEIR OWN SHEET (see forms.py: the sheets carry
# a `potluck` list), so there is no endpoint to pick one. What lives here:
#
#   /sponsor/people/{id}/potluck/{activity}/approve|decline
#   /sponsor/potluck/approve-all     a sponsor deciding a delegate's picks. The
#                                    waiting ones also come with the roster.
#   /admin/potluck[...]              the Activities chair: the activities, and
#                                    who is helping with each (approved only).
#
# An adult's pick is approved at once; a delegate's waits for their sponsor.
# An activity with a time is written onto the master schedule in the same
# transaction (potluck.sync_schedule).

def _potluck_error(message: str) -> catalog.ValidationError:
    return catalog.ValidationError([message])


def _potluck_activity(tx, activity_id: int) -> dict:
    row = tx.one("potluck.activity_get", (activity_id,))
    if row is None:
        raise _potluck_error("There is no such activity. It may have just been "
                             "deleted; reload the page.")
    return dict(row)


def _potluck_delegate(tx, principal: auth.Principal, person_id: int) -> dict:
    person = _person_of(tx, principal, person_id)
    if person["person_type"] != "delegate":
        raise auth.ForbiddenError("only a delegate's picks wait for a sponsor")
    return person


@app.post("/sponsor/people/{person_id}/potluck/{activity_id}/approve")
def approve_potluck(person_id: int, activity_id: int, request: Request,
                    principal: auth.Principal = guard("sponsor.potluck.approve",
                                                      "sponsor", "registration",
                                                      writes=True)):
    """Say yes to a delegate helping with an activity."""
    with database().tx(request_id=request_id(request)) as tx:
        person = _potluck_delegate(tx, principal, person_id)
        potluck.decide(tx, principal, person, activity_id, approve=True,
                       now=clock.now_iso())
    return {"ok": True}


@app.post("/sponsor/people/{person_id}/potluck/{activity_id}/decline")
def decline_potluck(person_id: int, activity_id: int, request: Request,
                    principal: auth.Principal = guard("sponsor.potluck.decline",
                                                      "sponsor", "registration",
                                                      writes=True)):
    """Say no. The delegate sees it on their sheet and may pick again."""
    with database().tx(request_id=request_id(request)) as tx:
        person = _potluck_delegate(tx, principal, person_id)
        potluck.decide(tx, principal, person, activity_id, approve=False,
                       now=clock.now_iso())
    return {"ok": True}


@app.post("/sponsor/potluck/approve-all")
def approve_all_potluck(request: Request, payload: dict = Body(default={}),
                        principal: auth.Principal = guard(
                            "sponsor.potluck.approve_all", "sponsor",
                            "registration", writes=True)):
    """Approve every pick the chapter is waiting on, in one transaction."""
    with database().tx(request_id=request_id(request)) as tx:
        school = _school_of(tx, principal, payload.get("school_id"))
        now = clock.now_iso()
        waiting = [dict(r) for r in tx.all("potluck.requests_for_school",
                                           (school["id"],))]
        for r in waiting:
            person = dict(tx.one("people.get", (r["person_id"],)))
            potluck.decide(tx, principal, person, r["activity_id"],
                           approve=True, now=now)
    return {"ok": True, "approved": len(waiting)}


def _potluck_request_view(r) -> dict:
    return {"person_id": r["person_id"], "activity_id": r["activity_id"],
            "first_name": r["first_name"], "last_name": r["last_name"],
            "grade": r["grade"], "school_seq": r["school_seq"],
            "activity_name": r["activity_name"], "location": r["location"],
            **schedule.when(r["starts_at"], r["ends_at"]),
            "requested_at": r["requested_at"]}


# -- the Activities chair --------------------------------------------------------

@app.get("/admin/potluck")
def potluck_overview(principal: auth.Principal = guard("admin.potluck", "activities",
                                                       school_rule="any")):
    """Every activity, with its approved helpers by name and chapter and a count
    of picks still waiting on a sponsor. Nothing else about anyone."""
    with database().read() as tx:
        activities = []
        for row in tx.all("potluck.activities"):
            helpers = [{"person_id": r["person_id"],
                        "name": f"{r['first_name']} {r['last_name']}".strip(),
                        "adult": r["person_type"] == "adult",
                        "school_id": r["school_id"], "school_name": r["school_name"]}
                       for r in tx.all("potluck.volunteers_for_activity", (row["id"],))]
            activities.append({
                **potluck.view(row), "sort_order": row["sort_order"],
                "approved": row["approved"],
                "waiting": row["taken"] - row["approved"],
                "volunteers": helpers})
    return {"activities": activities, "max_name": potluck.MAX_NAME,
            "max_description": potluck.MAX_DESCRIPTION,
            "max_location": potluck.MAX_LOCATION,
            "max_capacity": potluck.MAX_CAPACITY}


def _potluck_view_of(tx, activity_id: int) -> dict:
    row = next(r for r in tx.all("potluck.activities") if r["id"] == activity_id)
    return {**potluck.view(row), "sort_order": row["sort_order"],
            "approved": row["approved"], "waiting": row["taken"] - row["approved"]}


def _save_potluck_activity(tx, fields: dict, activity_id=None) -> int:
    now = clock.now_iso()
    columns = (fields["name"], fields["description"], fields["location"],
               fields["starts_at"], fields["ends_at"], fields["capacity"],
               fields["open"], fields["sort_order"])
    try:
        if activity_id is None:
            activity_id = tx.insert("potluck.activity_create", (*columns, now, now))
        else:
            tx.run("potluck.activity_update", (*columns, now, activity_id))
    except Exception as error:
        if "unique" in str(error).lower():
            raise _potluck_error(
                f"There is already an activity called “{fields['name']}”.") from None
        raise
    potluck.sync_schedule(tx, activity_id, now)
    return activity_id


@app.post("/admin/potluck")
def create_potluck_activity(request: Request, payload: dict = Body(...),
                            principal: auth.Principal = guard(
                                "admin.potluck.create", "activities",
                                school_rule="any", writes=True)):
    fields = potluck.check_activity(payload)
    with database().tx(request_id=request_id(request)) as tx:
        if "sort_order" not in payload:
            fields["sort_order"] = 10 + max(
                (r["sort_order"] for r in tx.all("potluck.activities")), default=0)
        activity_id = _save_potluck_activity(tx, fields)
        tx.audit("potluck.create",
                 f"{principal.display_name} added the potluck activity {fields['name']}.",
                 entity_type="potluck_activity", entity_id=activity_id,
                 **_actor(principal))
        view = _potluck_view_of(tx, activity_id)
    return {"ok": True, "activity": {**view, "volunteers": []}}


@app.patch("/admin/potluck/{activity_id}")
def update_potluck_activity(activity_id: int, request: Request,
                            payload: dict = Body(...),
                            principal: auth.Principal = guard(
                                "admin.potluck.update", "activities",
                                school_rule="any", writes=True)):
    """Rename, reword, move, resize, or open and close an activity. Picks
    already made stay."""
    with database().tx(request_id=request_id(request)) as tx:
        current = _potluck_activity(tx, activity_id)
        fields = potluck.check_activity(payload, current)
        changed = [k for k in fields if fields[k] != current[k]]
        if changed:
            _save_potluck_activity(tx, fields, activity_id)
            tx.audit("potluck.update_activity",
                     f"{principal.display_name} changed the potluck activity "
                     f"{fields['name']}.",
                     entity_type="potluck_activity", entity_id=activity_id,
                     changed_fields=changed, **_actor(principal))
        view = _potluck_view_of(tx, activity_id)
    return {"ok": True, "activity": view}


@app.delete("/admin/potluck/{activity_id}")
def delete_potluck_activity(activity_id: int, request: Request,
                            principal: auth.Principal = guard(
                                "admin.potluck.delete", "activities",
                                school_rule="any", writes=True)):
    """Remove an activity, every pick for it, and its row on the schedule."""
    with database().tx(request_id=request_id(request)) as tx:
        current = _potluck_activity(tx, activity_id)
        tx.run("schedule.delete_for_potluck", (activity_id,))
        tx.run("potluck.signups_delete_for_activity", (activity_id,))
        tx.run("potluck.activity_delete", (activity_id,))
        tx.audit("potluck.delete",
                 f"{principal.display_name} removed the potluck activity "
                 f"{current['name']}.",
                 entity_type="potluck_activity", entity_id=activity_id,
                 **_actor(principal))
    return {"ok": True}


# ===========================================================================
# Site pages -- long text written in Google Docs
# ===========================================================================
#
#   /public/pages             the published pages and where their HTML is.
#                             Read by the site build. No credential.
#   /admin/pages              the list, adding, editing and removing a page.
#   /admin/pages/{id}/convert re-read one Doc into Drive (one page per request).
#   /admin/pages/rebuild      ask GitHub to rebuild the site.
#
# The registration and academics chairs (and the admin, who holds every scope)
# keep these: registration owns the instructions, academics the academic
# resources. Anyone, signed in or not, may READ the pages (they are static
# files). See lib/pages.py for the whole flow.

PAGES_SCOPES = ("registration", "academics")


def _pages_error(message: str) -> catalog.ValidationError:
    return catalog.ValidationError([message])


def _site_page(tx, page_id: int) -> dict:
    row = tx.one("pages.get", (page_id,))
    if row is None:
        raise _pages_error("There is no such page. It may have just been "
                           "removed; reload the screen.")
    return dict(row)


def _page_list(tx) -> list[dict]:
    return [pages.view(r) for r in tx.all("pages.all")]


@app.get("/public/pages")
def public_pages():
    """Every page that has been converted at least once, with the address of its
    HTML in Drive. Titles and public links only: nothing here is private, which
    is why it needs no credential. The site build is its only caller."""
    with database().read() as tx:
        rows = tx.all("pages.published")
    return JSONResponse({"pages": [pages.public_view(r) for r in rows]},
                        headers={"Cache-Control": "public, max-age=10"})


@app.get("/admin/pages")
def admin_pages(principal: auth.Principal = guard("admin.pages", *PAGES_SCOPES,
                                                  school_rule="any")):
    with database().read() as tx:
        listing = _page_list(tx)
    return {"pages": listing, "actions_url": pages.actions_url(),
            "max_title": pages.MAX_TITLE, "max_name": pages.MAX_NAME}


def _save_page(tx, fields: dict, page_id=None) -> int:
    now = clock.now_iso()
    columns = (fields["slug"], fields["title"], fields["nav_label"],
               fields["show_in_nav"], fields["sort_order"],
               fields["doc_url"], fields["doc_id"])
    try:
        if page_id is None:
            page_id = tx.insert("pages.create", (*columns, now, now))
        else:
            tx.run("pages.update", (*columns, now, page_id))
    except Exception as error:
        if "unique" in str(error).lower():
            raise _pages_error(
                f"There is already a page at /p/{fields['slug']}.html. "
                "Choose a different address.") from None
        raise
    return page_id


@app.post("/admin/pages")
def create_site_page(request: Request, payload: dict = Body(...),
                     principal: auth.Principal = guard(
                         "admin.pages.create", *PAGES_SCOPES,
                         school_rule="any", writes=True)):
    fields = pages.check_page(payload)
    with database().tx(request_id=request_id(request)) as tx:
        if "sort_order" not in payload:
            fields["sort_order"] = 10 + max(
                (r["sort_order"] for r in tx.all("pages.all")), default=0)
        page_id = _save_page(tx, fields)
        tx.audit("site_page.create",
                 f"{principal.display_name} added the page {fields['title']} "
                 f"(/p/{fields['slug']}.html).",
                 entity_type="site_page", entity_id=page_id, **_actor(principal))
        row = tx.one("pages.get", (page_id,))
    return {"ok": True, "page": pages.view(row)}


@app.patch("/admin/pages/{page_id}")
def update_site_page(page_id: int, request: Request, payload: dict = Body(...),
                     principal: auth.Principal = guard(
                         "admin.pages.update", *PAGES_SCOPES,
                         school_rule="any", writes=True)):
    """Retitle, move, show or hide a page, or point it at a different Doc.
    Pointing it at a different Doc forgets the converted copy, so the old text
    cannot be published under the new Doc's name."""
    with database().tx(request_id=request_id(request)) as tx:
        current = _site_page(tx, page_id)
        fields = pages.check_page(payload, current)
        changed = [k for k in fields if fields[k] != current[k]]
        if changed:
            _save_page(tx, fields, page_id)
            if "doc_id" in changed:
                tx.run("pages.reset_conversion", (page_id,))
            tx.audit("site_page.update",
                     f"{principal.display_name} changed the page {fields['title']}.",
                     entity_type="site_page", entity_id=page_id,
                     changed_fields=changed, **_actor(principal))
        row = tx.one("pages.get", (page_id,))
    return {"ok": True, "page": pages.view(row)}


@app.delete("/admin/pages/{page_id}")
def delete_site_page(page_id: int, request: Request,
                     principal: auth.Principal = guard(
                         "admin.pages.delete", *PAGES_SCOPES,
                         school_rule="any", writes=True)):
    """Takes the page off the list. It leaves the live site at the next
    rebuild. The Google Doc itself is never touched; the converted copy goes to
    Drive's trash."""
    with database().tx(request_id=request_id(request)) as tx:
        page = _site_page(tx, page_id)
        tx.run("pages.delete", (page_id,))
        tx.audit("site_page.delete",
                 f"{principal.display_name} removed the page {page['title']}.",
                 entity_type="site_page", entity_id=page_id, **_actor(principal))
    _trash_quietly(page["html_file_id"])
    return {"ok": True}


@app.post("/admin/pages/{page_id}/convert")
def convert_site_page(page_id: int, request: Request,
                      principal: auth.Principal = guard(
                          "admin.pages.convert", *PAGES_SCOPES,
                          school_rule="any", writes=True)):
    """Read one Doc again and rewrite its Drive copy.

    ONE PAGE PER REQUEST. A Doc with pictures can take half a minute and the web
    function is allowed 60 seconds, so the screen walks the list itself and
    shows each row's result as it arrives. A Doc that cannot be converted keeps
    its previous copy and records why; that is a normal answer, not an error.
    """
    with database().read() as tx:
        page = _site_page(tx, page_id)
        configured = settings.get(tx, "drive.contests_root")
    try:
        store = drive.client("Page publishing")
        folder = pages.folder_for_pages(store, configured)
        result = pages.convert_one(page, folder)
    except drive.DriveUnavailable as error:
        result = {"ok": False, "file_id": "", "url": "", "error": str(error)}

    with database().tx(request_id=request_id(request)) as tx:
        if tx.one("pages.get", (page_id,)) is None:
            raise _pages_error("That page was removed while it was being converted.")
        if result["ok"]:
            tx.run("pages.synced", (result["file_id"], result["url"],
                                    clock.now_iso(), page_id))
        else:
            tx.run("pages.sync_failed", (result["error"][:500], page_id))
        tx.audit("site_page.convert",
                 f"{principal.display_name} re-read the Google Doc for the page "
                 f"{page['title']}"
                 + ("." if result["ok"] else f", which failed: {result['error'][:200]}"),
                 entity_type="site_page", entity_id=page_id, **_actor(principal))
        row = tx.one("pages.get", (page_id,))
    return {"ok": result["ok"], "error": result["error"], "page": pages.view(row)}


@app.post("/admin/pages/rebuild")
def rebuild_site_pages(request: Request,
                       principal: auth.Principal = guard(
                           "admin.pages.rebuild", *PAGES_SCOPES,
                           school_rule="any", writes=True)):
    """Ask GitHub to rebuild the site from what is in Drive now.

    Also needed with no pages converted at all: a retitled, hidden or removed
    page only reaches the site through a rebuild. Not being able to start one
    (no token, GitHub refusing) is reported in the answer, not as an error,
    because the conversions before it succeeded.
    """
    rebuild = {"ok": True, "url": "", "error": ""}
    try:
        rebuild["url"] = pages.request_rebuild()
    except pages.RebuildUnavailable as error:
        rebuild.update(ok=False, error=str(error), url=pages.actions_url())
    with database().tx(request_id=request_id(request)) as tx:
        tx.audit("site_page.publish",
                 f"{principal.display_name} "
                 + ("published" if rebuild["ok"] else "tried to publish")
                 + " the site pages.", **_actor(principal))
    return {"ok": True, "rebuild": rebuild}


# ===========================================================================
# The convention schedule, and Olympika
# ===========================================================================
#
# THE MASTER SCHEDULE is read by everybody and kept by the Logistics chair:
#
#   /public/schedule          every published entry. No credential.
#   /admin/schedule           the Logistics chair's list, drafts included, and
#                             adding, editing and deleting entries. `logistics`.
#
# OLYMPIKA is the athletics program, in two halves:
#
#   /me/olympika              a delegate's view: every event, their own entry
#                             in each, and where and when they play.
#   /admin/athletics          the Athletics Director: events, every sign-up,
#                             heats, brackets and results. `athletics`.
#
# WHAT THE DIRECTOR SCHEDULES REACHES THE MASTER SCHEDULE in the same
# transaction (olympika.sync_schedule), so the two cannot disagree. Those
# entries are the Director's: the Logistics chair sees them and cannot change
# them (see `_manual_item`).

def _olympika_error(message: str) -> catalog.ValidationError:
    return catalog.ValidationError([message])


def _actor(principal: auth.Principal) -> dict:
    return {"actor_person_id": principal.person_id,
            "impersonator_person_id": principal.impersonator_person_id}


@app.get("/public/schedule")
def public_schedule():
    """Every published entry in time order, and the convention's clock.

    One indexed range read of a couple of hundred rows at the very most, and
    cached for 20 seconds: a delegate checking whether their heat has moved
    should not wait long, and a hall of them refreshing should not matter.
    """
    with database().read() as tx:
        rows = tx.all("schedule.published")
    today, now = clock.local_now_parts()
    return JSONResponse(
        {"items": [schedule.view(r) for r in rows],
         "now": {"date": today, "time": now}},
        headers={"Cache-Control": "public, max-age=20"})


# -- The Logistics chair ----------------------------------------------------

def _schedule_item(tx, item_id: int) -> dict:
    row = tx.one("schedule.get", (item_id,))
    if row is None:
        raise _olympika_error("There is no such schedule entry. It may have "
                              "just been deleted; reload the page.")
    return dict(row)


def _manual_item(tx, item_id: int) -> dict:
    row = _schedule_item(tx, item_id)
    if row["source"] == "potluck":
        raise _olympika_error(
            "That entry is an activity from the activities potluck. The "
            "Activities chair changes it on the Potluck page and it follows "
            "here.")
    if row["source"] != "manual":
        raise _olympika_error(
            "That entry is kept up to date from the Athletics Director's "
            "heats and brackets. Change it on the Athletics page and it "
            "follows here.")
    return row


@app.get("/admin/schedule")
def admin_schedule(principal: auth.Principal = guard("admin.schedule", "logistics",
                                                     school_rule="any")):
    with database().read() as tx:
        rows = tx.all("schedule.all")
    today, now = clock.local_now_parts()
    return {"items": [schedule.view(r, admin=True) for r in rows],
            "now": {"date": today, "time": now},
            "max_title": schedule.MAX_TITLE,
            "max_description": schedule.MAX_DESCRIPTION,
            "max_location": schedule.MAX_LOCATION}


@app.post("/admin/schedule")
def create_schedule_item(request: Request, payload: dict = Body(...),
                         principal: auth.Principal = guard(
                             "admin.schedule.create", "logistics",
                             school_rule="any", writes=True)):
    fields = schedule.check_item(payload)
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        item_id = tx.insert("schedule.create", (
            fields["title"], fields["description"], fields["location"],
            fields["starts_at"], fields["ends_at"], fields["published"], now, now))
        tx.audit("schedule.create",
                 f"{principal.display_name} added “{fields['title']}” to the schedule.",
                 entity_type="schedule_item", entity_id=item_id, **_actor(principal))
        row = tx.one("schedule.get", (item_id,))
    return {"ok": True, "item": schedule.view(row, admin=True)}


@app.patch("/admin/schedule/{item_id}")
def update_schedule_item(item_id: int, request: Request, payload: dict = Body(...),
                         principal: auth.Principal = guard(
                             "admin.schedule.update", "logistics",
                             school_rule="any", writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        current = _manual_item(tx, item_id)
        fields = schedule.check_item(payload, current)
        changed = [k for k in fields if fields[k] != current[k]]
        if changed:
            tx.run("schedule.update", (
                fields["title"], fields["description"], fields["location"],
                fields["starts_at"], fields["ends_at"], fields["published"],
                clock.now_iso(), item_id))
            tx.audit("schedule.update",
                     f"{principal.display_name} changed “{fields['title']}” on the schedule.",
                     entity_type="schedule_item", entity_id=item_id,
                     changed_fields=changed, **_actor(principal))
        row = tx.one("schedule.get", (item_id,))
    return {"ok": True, "item": schedule.view(row, admin=True)}


@app.delete("/admin/schedule/{item_id}")
def delete_schedule_item(item_id: int, request: Request,
                         principal: auth.Principal = guard(
                             "admin.schedule.delete", "logistics",
                             school_rule="any", writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        current = _manual_item(tx, item_id)
        tx.run("schedule.delete", (item_id,))
        tx.audit("schedule.delete",
                 f"{principal.display_name} removed “{current['title']}” from the schedule.",
                 entity_type="schedule_item", entity_id=item_id, **_actor(principal))
    return {"ok": True}


# -- Olympika: shared pieces ------------------------------------------------

def _olympika_event(tx, event_id: int) -> dict:
    row = tx.one("olympika.event_get", (event_id,))
    if row is None:
        raise _olympika_error("There is no such event. It may have just been "
                              "deleted; reload the page.")
    return dict(row)


def _event_view(row) -> dict:
    return {"id": row["id"], "name": row["name"],
            "description": row["description"], "kind": row["kind"],
            "location": row["location"], "signup_open": bool(row["signup_open"]),
            "max_per_school": row["max_per_school"],
            "sort_order": row["sort_order"]}


def _heat_view(row, entrants: int | None = None) -> dict:
    view = {"id": row["id"], "number": row["number"], "label": row["label"],
            **schedule.when(row["starts_at"], row["ends_at"])}
    if entrants is not None:
        view["entrants"] = entrants
    return view


def _match_view(row, rounds: int) -> dict:
    return {"id": row["id"], "round": row["round"], "slot": row["slot"],
            "round_name": olympika.round_name(row["round"], rounds),
            "bye": olympika.is_bye(row),
            "team_a_id": row["team_a_id"], "team_a_name": row["team_a_name"],
            "team_b_id": row["team_b_id"], "team_b_name": row["team_b_name"],
            "winner_id": row["winner_id"],
            "score_a": row["score_a"], "score_b": row["score_b"],
            "field": row["field"],
            **schedule.when(row["starts_at"], row["ends_at"])}


def _save_event(tx, fields: dict, event_id=None) -> int:
    now = clock.now_iso()
    columns = (fields["name"], fields["description"], fields["kind"],
               fields["location"], fields["signup_open"],
               fields["max_per_school"], fields["sort_order"])
    try:
        if event_id is None:
            event_id = tx.insert("olympika.event_create", (*columns, now, now))
        else:
            tx.run("olympika.event_update", (*columns, now, event_id))
    except Exception as error:
        if "unique" in str(error).lower():
            raise _olympika_error(
                f"There is already an event called “{fields['name']}”.") from None
        raise
    return event_id


def _entry_count(tx, event: dict) -> int:
    if event["kind"] == "team":
        return tx.value("olympika.team_count_for_event", (event["id"],), default=0)
    return tx.value("olympika.signup_count_for_event", (event["id"],), default=0)


# -- A delegate's Olympika ---------------------------------------------------

def _can_enter_olympika(person: dict) -> str | None:
    """Why this person cannot enter, or None when they can."""
    if person["person_type"] != "delegate":
        return "Olympika is entered by delegates."
    if person["status"] != "active":
        return "Your registration is cancelled, so you cannot enter."
    if person["approval"] != "approved":
        return ("Your sponsor has to approve you before you can enter. Ask "
                "them to check the roster.")
    return None


def _my_team_games(tx, event: dict, team_id: int) -> list[dict]:
    matches = tx.all("olympika.matches_for_event", (event["id"],))
    rounds = max((m["round"] for m in matches), default=0)
    games = []
    for m in matches:
        if team_id not in (m["team_a_id"], m["team_b_id"]) or olympika.is_bye(m):
            continue
        mine_is_a = m["team_a_id"] == team_id
        opponent = m["team_b_name"] if mine_is_a else m["team_a_name"]
        games.append({
            "round_name": olympika.round_name(m["round"], rounds),
            "opponent": opponent, "field": m["field"],
            "result": (None if m["winner_id"] is None
                       else "won" if m["winner_id"] == team_id else "lost"),
            "score_for": m["score_a"] if mine_is_a else m["score_b"],
            "score_against": m["score_b"] if mine_is_a else m["score_a"],
            **schedule.when(m["starts_at"], m["ends_at"])})
    return games


@app.get("/me/olympika")
def my_olympika(principal: auth.Principal = guard("me.olympika", "delegate",
                                                  school_rule="self")):
    with database().read() as tx:
        person = _self(tx, principal)
        signups = {r["event_id"]: r
                   for r in tx.all("olympika.signups_for_person", (person["id"],))}
        teams = {r["event_id"]: r
                 for r in tx.all("olympika.teams_for_captain", (person["id"],))}
        listed = []
        for row in tx.all("olympika.events"):
            view = _event_view(row)
            view["entry"] = None
            if row["kind"] == "individual":
                view["heats"] = [_heat_view(h) for h in tx.all("olympika.heats", (row["id"],))
                                 if h["starts_at"]]
                mine = signups.get(row["id"])
                if mine:
                    view["entry"] = {
                        "heat_number": mine["heat_number"],
                        "heat_label": mine["heat_label"], "lane": mine["lane"],
                        **(schedule.when(mine["heat_starts_at"], mine["heat_ends_at"])
                           if mine["heat_id"] else {})}
            else:
                mine = teams.get(row["id"])
                if mine:
                    view["entry"] = {"team": mine["name"], "seed": mine["seed"],
                                     "games": _my_team_games(tx, dict(row), mine["id"])}
            listed.append(view)
    reason = _can_enter_olympika(person)
    return {"can_enter": reason is None, "reason": reason,
            "max_team_name": olympika.MAX_TEAM_NAME, "events": listed}


@app.post("/me/olympika/{event_id}")
def enter_olympika(event_id: int, request: Request, payload: dict = Body(default={}),
                   principal: auth.Principal = guard("me.olympika.enter", "delegate",
                                                     school_rule="self", writes=True)):
    """Sign up for an individual event, or sign up a team for a team event:
    `{team_name}` (optional). One delegate signs up per team."""
    name = olympika.check_team_name(payload.get("team_name"))
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        person = _self(tx, principal)
        reason = _can_enter_olympika(person)
        if reason:
            raise _olympika_error(reason)
        event = _olympika_event(tx, event_id)
        if not event["signup_open"]:
            raise _olympika_error(f"Sign-up for {event['name']} is not open right now.")
        limit = event["max_per_school"]

        if event["kind"] == "individual":
            if tx.one("olympika.signup_for_person", (event_id, person["id"])):
                raise _olympika_error(f"You are already signed up for {event['name']}.")
            if limit and tx.value("olympika.signup_count_for_school",
                                  (event_id, person["school_id"]), default=0) >= limit:
                raise _olympika_error(
                    f"Your chapter already has {limit} entered in {event['name']}, "
                    "which is the most it can.")
            tx.insert("olympika.signup_create",
                      (event_id, person["id"], person["school_id"], now))
            action, summary = "olympika.signup", (
                f"{principal.display_name} signed up for {event['name']}.")
        else:
            if tx.one("olympika.team_for_captain", (event_id, person["id"])):
                raise _olympika_error(
                    f"You have already signed up a team for {event['name']}.")
            if tx.value("olympika.match_count_for_event", (event_id,), default=0):
                raise _olympika_error(
                    f"The {event['name']} bracket has already been drawn. Ask the "
                    "Athletics Director to add your team.")
            if limit and tx.value("olympika.team_count_for_school",
                                  (event_id, person["school_id"]), default=0) >= limit:
                raise _olympika_error(
                    f"Your chapter already has {limit} team{'' if limit == 1 else 's'} in "
                    f"{event['name']}, which is the most it can.")
            if name is None:
                name = olympika.default_team_name(person["school_name"], [
                    r["name"] for r in tx.all("olympika.team_names_for_school",
                                              (event_id, person["school_id"]))])
            try:
                tx.insert("olympika.team_create", (
                    event_id, person["school_id"], person["id"], name, now, now))
            except Exception as error:
                if "unique" in str(error).lower():
                    raise _olympika_error(
                        f"There is already a team called “{name}” in {event['name']}. "
                        "Pick another name.") from None
                raise
            action, summary = "olympika.team_signup", (
                f"{principal.display_name} signed up a team for {event['name']}.")
        tx.audit(action, summary, school_id=person["school_id"],
                 entity_type="olympika_event", entity_id=event_id, **_actor(principal))
    return {"ok": True}


@app.patch("/me/olympika/{event_id}")
def rename_my_team(event_id: int, request: Request, payload: dict = Body(...),
                   principal: auth.Principal = guard("me.olympika.rename", "delegate",
                                                     school_rule="self", writes=True)):
    name = olympika.check_team_name(payload.get("team_name"))
    if name is None:
        raise _olympika_error("Give the team a name.")
    with database().tx(request_id=request_id(request)) as tx:
        person = _self(tx, principal)
        event = _olympika_event(tx, event_id)
        team = tx.one("olympika.team_for_captain", (event_id, person["id"]))
        if event["kind"] != "team" or team is None:
            raise _olympika_error("You have not signed up a team for that event.")
        try:
            tx.run("olympika.team_rename", (name, clock.now_iso(), team["id"]))
        except Exception as error:
            if "unique" in str(error).lower():
                raise _olympika_error(
                    f"There is already a team called “{name}” in {event['name']}.") from None
            raise
        tx.audit("olympika.team_rename",
                 f"{principal.display_name} renamed their {event['name']} team.",
                 school_id=person["school_id"], entity_type="olympika_team",
                 entity_id=team["id"], **_actor(principal))
        olympika.sync_schedule(tx, event_id, clock.now_iso())
    return {"ok": True}


@app.delete("/me/olympika/{event_id}")
def withdraw_from_olympika(event_id: int, request: Request,
                           principal: auth.Principal = guard(
                               "me.olympika.withdraw", "delegate",
                               school_rule="self", writes=True)):
    """Take yourself, or your team, out of an event. Allowed after sign-up
    closes, but not for a team once the bracket is drawn -- the Athletics
    Director has to take it out of the bracket."""
    with database().tx(request_id=request_id(request)) as tx:
        person = _self(tx, principal)
        event = _olympika_event(tx, event_id)
        if event["kind"] == "individual":
            signup = tx.one("olympika.signup_for_person", (event_id, person["id"]))
            if signup is None:
                raise _olympika_error(f"You are not signed up for {event['name']}.")
            tx.run("olympika.signup_delete", (signup["id"],))
            action, summary = "olympika.withdraw", (
                f"{principal.display_name} withdrew from {event['name']}.")
        else:
            team = tx.one("olympika.team_for_captain", (event_id, person["id"]))
            if team is None:
                raise _olympika_error(f"You have no team in {event['name']}.")
            if tx.value("olympika.match_count_for_event", (event_id,), default=0):
                raise _olympika_error(
                    f"The {event['name']} bracket has already been drawn, so a team "
                    "cannot leave it by itself. Tell the Athletics Director.")
            tx.run("olympika.team_delete", (team["id"],))
            action, summary = "olympika.team_withdraw", (
                f"{principal.display_name} withdrew their {event['name']} team.")
        tx.audit(action, summary, school_id=person["school_id"],
                 entity_type="olympika_event", entity_id=event_id, **_actor(principal))
    return {"ok": True}


# -- The Athletics Director --------------------------------------------------

@app.get("/admin/athletics")
def athletics_events(principal: auth.Principal = guard("admin.athletics", "athletics",
                                                       school_rule="any")):
    """Every event with how many have entered and what has been set up."""
    with database().read() as tx:
        events = []
        for row in tx.all("olympika.events"):
            view = _event_view(row)
            heats = tx.all("olympika.heats", (row["id"],))
            view.update({
                "entries": _entry_count(tx, row),
                "heats": len(heats),
                "heats_timed": sum(1 for h in heats if h["starts_at"]),
                "bracket": bool(tx.value("olympika.match_count_for_event",
                                         (row["id"],), default=0)),
            })
            events.append(view)
    return {"events": events, **_olympika_limits()}


def _olympika_limits() -> dict:
    return {"max_name": olympika.MAX_NAME, "max_description": olympika.MAX_DESCRIPTION,
            "max_location": olympika.MAX_LOCATION, "max_label": olympika.MAX_LABEL,
            "max_heats": olympika.MAX_HEATS, "max_team_name": olympika.MAX_TEAM_NAME}


def _athletics_detail(tx, event: dict) -> dict:
    heats = [dict(h) for h in tx.all("olympika.heats", (event["id"],))]
    body = {"event": _event_view(event), "heats": [], "signups": [], "teams": [],
            "matches": [], "rounds": 0, **_olympika_limits()}
    if event["kind"] == "individual":
        signups = [dict(r) for r in tx.all("olympika.signups_for_event", (event["id"],))]
        tally: dict[int, int] = {}
        for s in signups:
            if s["heat_id"]:
                tally[s["heat_id"]] = tally.get(s["heat_id"], 0) + 1
        body["heats"] = [_heat_view(h, tally.get(h["id"], 0)) for h in heats]
        body["signups"] = [{
            "id": s["id"], "person_id": s["person_id"], "first_name": s["first_name"],
            "last_name": s["last_name"], "school_seq": s["school_seq"],
            "grade": s["grade"], "latin_level": s["latin_level"],
            "school_id": s["school_id"], "school_name": s["school_name"],
            "school_number": s["school_number"], "heat_id": s["heat_id"],
            "heat_number": s["heat_number"], "lane": s["lane"],
            "signed_up_at": s["signed_up_at"]} for s in signups]
    else:
        matches = tx.all("olympika.matches_for_event", (event["id"],))
        rounds = max((m["round"] for m in matches), default=0)
        body["rounds"] = rounds
        body["matches"] = [_match_view(m, rounds) for m in matches]
        body["teams"] = [{
            "id": t["id"], "name": t["name"], "seed": t["seed"],
            "school_id": t["school_id"], "school_name": t["school_name"],
            "school_number": t["school_number"],
            "captain_id": t["captain_person_id"],
            "first_name": t["first_name"], "last_name": t["last_name"],
            "school_seq": t["school_seq"], "grade": t["grade"],
            "latin_level": t["latin_level"],
            "created_at": t["created_at"]}
            for t in tx.all("olympika.teams_for_event", (event["id"],))]
    return body


@app.get("/admin/athletics/events/{event_id}")
def athletics_event(event_id: int,
                    principal: auth.Principal = guard("admin.athletics.event",
                                                      "athletics", school_rule="any")):
    with database().read() as tx:
        return _athletics_detail(tx, _olympika_event(tx, event_id))


@app.post("/admin/athletics/events")
def create_olympika_event(request: Request, payload: dict = Body(...),
                          principal: auth.Principal = guard(
                              "admin.athletics.events.create", "athletics",
                              school_rule="any", writes=True)):
    fields = olympika.check_event(payload)
    with database().tx(request_id=request_id(request)) as tx:
        if "sort_order" not in payload:
            fields["sort_order"] = 10 + max(
                (r["sort_order"] for r in tx.all("olympika.events")), default=0)
        event_id = _save_event(tx, fields)
        tx.audit("olympika_event.create",
                 f"{principal.display_name} added the Olympika event {fields['name']}.",
                 entity_type="olympika_event", entity_id=event_id, **_actor(principal))
        row = tx.one("olympika.event_get", (event_id,))
    return {"ok": True, "event": _event_view(row)}


@app.patch("/admin/athletics/events/{event_id}")
def update_olympika_event(event_id: int, request: Request, payload: dict = Body(...),
                          principal: auth.Principal = guard(
                              "admin.athletics.events.update", "athletics",
                              school_rule="any", writes=True)):
    """Rename, reword, move, reorder, or open and close sign-up."""
    with database().tx(request_id=request_id(request)) as tx:
        current = _olympika_event(tx, event_id)
        fields = olympika.check_event(payload, current)
        if fields["kind"] != current["kind"] and _entry_count(tx, current):
            raise _olympika_error(
                "People have already entered this event, so it cannot change "
                "between individual and team. Add a new event instead.")
        changed = [k for k in fields if fields[k] != current[k]]
        if changed:
            _save_event(tx, fields, event_id)
            if changed == ["signup_open"]:
                summary = (f"{principal.display_name} "
                           + ("opened" if fields["signup_open"] else "closed")
                           + f" sign-up for {fields['name']}.")
            else:
                summary = (f"{principal.display_name} changed the Olympika event "
                           f"{fields['name']}.")
            tx.audit("olympika_event.update", summary, entity_type="olympika_event",
                     entity_id=event_id, changed_fields=changed, **_actor(principal))
            # Its name and place are on the master schedule.
            if {"name", "location"} & set(changed):
                olympika.sync_schedule(tx, event_id, clock.now_iso())
        row = tx.one("olympika.event_get", (event_id,))
    return {"ok": True, "event": _event_view(row)}


@app.delete("/admin/athletics/events/{event_id}")
def delete_olympika_event(event_id: int, request: Request,
                          principal: auth.Principal = guard(
                              "admin.athletics.events.delete", "athletics",
                              school_rule="any", writes=True)):
    """The event, its sign-ups, heats and bracket, and its master-schedule
    entries."""
    with database().tx(request_id=request_id(request)) as tx:
        event = _olympika_event(tx, event_id)
        entries = _entry_count(tx, event)
        olympika.delete_event(tx, event_id)
        tx.audit("olympika_event.delete",
                 f"{principal.display_name} deleted the Olympika event {event['name']}"
                 + (f" and the {entries} "
                    f"{'team' if event['kind'] == 'team' else 'sign-up'}"
                    f"{'' if entries == 1 else 's'} in it." if entries else "."),
                 entity_type="olympika_event", entity_id=event_id, **_actor(principal))
    return {"ok": True, "removed": entries}


def _individual_event(tx, event_id: int) -> dict:
    event = _olympika_event(tx, event_id)
    if event["kind"] != "individual":
        raise _olympika_error(f"{event['name']} is a team event. It has a bracket, "
                              "not heats.")
    return event


def _team_event(tx, event_id: int) -> dict:
    event = _olympika_event(tx, event_id)
    if event["kind"] != "team":
        raise _olympika_error(f"{event['name']} is run in heats. It has no bracket.")
    return event


@app.put("/admin/athletics/events/{event_id}/heats")
def set_olympika_heats(event_id: int, request: Request, payload: dict = Body(...),
                       principal: auth.Principal = guard(
                           "admin.athletics.heats", "athletics",
                           school_rule="any", writes=True)):
    """`{count}` heats, and optionally `{date, start, minutes_between,
    minutes_long}` to time them all: the first at `start`, the rest
    `minutes_between` apart. Without a start, existing times are kept."""
    try:
        count = int(payload.get("count"))
        if not 0 <= count <= olympika.MAX_HEATS:
            raise ValueError
    except (TypeError, ValueError):
        raise _olympika_error(
            f"Say how many heats there are, from 0 to {olympika.MAX_HEATS}.") from None
    plan = olympika.check_heat_plan(payload)
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        event = _individual_event(tx, event_id)
        olympika.set_heat_count(tx, event, count, plan, now)
        olympika.sync_schedule(tx, event_id, now)
        tx.audit("olympika_heat.set",
                 f"{principal.display_name} set {event['name']} to "
                 f"{count} heat{'' if count == 1 else 's'}"
                 + (" and timed them." if plan else "."),
                 entity_type="olympika_event", entity_id=event_id, **_actor(principal))
        return _athletics_detail(tx, event)


@app.patch("/admin/athletics/heats/{heat_id}")
def update_olympika_heat(heat_id: int, request: Request, payload: dict = Body(...),
                         principal: auth.Principal = guard(
                             "admin.athletics.heats.update", "athletics",
                             school_rule="any", writes=True)):
    """Rename a heat or change when it runs. Empty `date` and `start` takes
    it off the schedule."""
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        heat = tx.one("olympika.heat_get", (heat_id,))
        if heat is None:
            raise _olympika_error("There is no such heat. Reload the page.")
        event = _olympika_event(tx, heat["event_id"])
        label = (olympika.check_heat_label(payload["label"]) if "label" in payload
                 else heat["label"])
        starts_at, ends_at = schedule.parse_span(payload, dict(heat), require_start=False)
        tx.run("olympika.heat_update", (label, starts_at, ends_at, now, heat_id))
        olympika.sync_schedule(tx, event["id"], now)
        tx.audit("olympika_heat.update",
                 f"{principal.display_name} changed heat {heat['number']} of "
                 f"{event['name']}.",
                 entity_type="olympika_heat", entity_id=heat_id,
                 changed_fields=[k for k in ("label", "date", "start", "end") if k in payload],
                 **_actor(principal))
        return _athletics_detail(tx, event)


@app.post("/admin/athletics/events/{event_id}/assign")
def assign_olympika_heats(event_id: int, request: Request,
                          principal: auth.Principal = guard(
                              "admin.athletics.assign", "athletics",
                              school_rule="any", writes=True)):
    """Deal every entrant into the heats: sizes within one of each other, a
    chapter's entrants spread across heats, lanes shuffled. Replaces any
    earlier assignment, including moves made by hand."""
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        event = _individual_event(tx, event_id)
        result = olympika.assign_heats(tx, event, random.Random(), now)
        tx.audit("olympika_heat.assign",
                 f"{principal.display_name} assigned {result['entrants']} "
                 f"{'entrant' if result['entrants'] == 1 else 'entrants'} to "
                 f"{result['heats']} heat{'' if result['heats'] == 1 else 's'} of "
                 f"{event['name']}.",
                 entity_type="olympika_event", entity_id=event_id, **_actor(principal))
        return _athletics_detail(tx, event)


@app.patch("/admin/athletics/signups/{signup_id}")
def move_olympika_signup(signup_id: int, request: Request, payload: dict = Body(...),
                         principal: auth.Principal = guard(
                             "admin.athletics.signups.update", "athletics",
                             school_rule="any", writes=True)):
    """Put one entrant in a different heat (or none, with `heat_id` null),
    optionally with a lane."""
    with database().tx(request_id=request_id(request)) as tx:
        signup = tx.one("olympika.signup_get", (signup_id,))
        if signup is None:
            raise _olympika_error("That sign-up is gone. Reload the page.")
        event = _olympika_event(tx, signup["event_id"])
        heat_id = payload.get("heat_id", signup["heat_id"]) or None
        if heat_id is not None:
            heat = tx.one("olympika.heat_get", (heat_id,))
            if heat is None or heat["event_id"] != event["id"]:
                raise _olympika_error("That heat belongs to a different event.")
        lane = payload.get("lane", signup["lane"] if heat_id == signup["heat_id"] else None)
        if lane in ("", None) or heat_id is None:
            lane = None
        else:
            try:
                lane = int(lane)
                if not 1 <= lane <= 200:
                    raise ValueError
            except (TypeError, ValueError):
                raise _olympika_error("The lane must be a whole number.") from None
        tx.run("olympika.signup_set_heat", (heat_id, lane, signup_id))
        tx.audit("olympika_signup.move",
                 f"{principal.display_name} moved an entrant in {event['name']}.",
                 school_id=signup["school_id"], entity_type="olympika_signup",
                 entity_id=signup_id, **_actor(principal))
        return _athletics_detail(tx, event)


@app.delete("/admin/athletics/signups/{signup_id}")
def remove_olympika_signup(signup_id: int, request: Request,
                           principal: auth.Principal = guard(
                               "admin.athletics.signups.delete", "athletics",
                               school_rule="any", writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        signup = tx.one("olympika.signup_get", (signup_id,))
        if signup is None:
            raise _olympika_error("That sign-up is already gone.")
        event = _olympika_event(tx, signup["event_id"])
        tx.run("olympika.signup_delete", (signup_id,))
        tx.audit("olympika_signup.remove",
                 f"{principal.display_name} removed an entrant from {event['name']}.",
                 school_id=signup["school_id"], entity_type="olympika_signup",
                 entity_id=signup_id, **_actor(principal))
        return _athletics_detail(tx, event)


@app.post("/admin/athletics/events/{event_id}/bracket")
def form_olympika_bracket(event_id: int, request: Request,
                          payload: dict = Body(default={}),
                          principal: auth.Principal = guard(
                              "admin.athletics.bracket", "athletics",
                              school_rule="any", writes=True)):
    """Draw a single-elimination bracket of the event's teams, replacing any
    earlier one -- and its results. With `{date, start, minutes, fields}` the
    games are timed too: `minutes` each, as many at once as there are
    `fields` (a comma-separated list of names)."""
    plan = olympika.check_game_plan(payload)
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        event = _team_event(tx, event_id)
        result = olympika.form_bracket(tx, event, random.Random(), plan, now)
        olympika.sync_schedule(tx, event_id, now)
        tx.audit("olympika_bracket.form",
                 f"{principal.display_name} drew the {event['name']} bracket: "
                 f"{result['teams']} teams, {result['games']} games.",
                 entity_type="olympika_event", entity_id=event_id, **_actor(principal))
        return _athletics_detail(tx, event)


@app.post("/admin/athletics/events/{event_id}/bracket/times")
def time_olympika_bracket(event_id: int, request: Request, payload: dict = Body(...),
                          principal: auth.Principal = guard(
                              "admin.athletics.bracket.times", "athletics",
                              school_rule="any", writes=True)):
    """Re-time the games of the bracket as drawn, without redrawing it."""
    plan = olympika.check_game_plan(payload)
    if plan is None:
        raise _olympika_error("Give the date and the time the first game starts.")
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        event = _team_event(tx, event_id)
        games = [dict(m) for m in tx.all("olympika.matches_for_event", (event_id,))]
        if not games:
            raise _olympika_error("Draw the bracket first.")
        timed = olympika.apply_times(tx, games, plan, now)
        olympika.sync_schedule(tx, event_id, now)
        tx.audit("olympika_bracket.time",
                 f"{principal.display_name} timed {timed} {event['name']} games.",
                 entity_type="olympika_event", entity_id=event_id, **_actor(principal))
        return _athletics_detail(tx, event)


@app.delete("/admin/athletics/events/{event_id}/bracket")
def clear_olympika_bracket(event_id: int, request: Request,
                           principal: auth.Principal = guard(
                               "admin.athletics.bracket.delete", "athletics",
                               school_rule="any", writes=True)):
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        event = _team_event(tx, event_id)
        olympika.reset_bracket(tx, event_id, now)
        olympika.sync_schedule(tx, event_id, now)
        tx.audit("olympika_bracket.clear",
                 f"{principal.display_name} cleared the {event['name']} bracket.",
                 entity_type="olympika_event", entity_id=event_id, **_actor(principal))
        return _athletics_detail(tx, event)


@app.patch("/admin/athletics/matches/{match_id}")
def update_olympika_match(match_id: int, request: Request, payload: dict = Body(...),
                          principal: auth.Principal = guard(
                              "admin.athletics.matches.update", "athletics",
                              school_rule="any", writes=True)):
    """Record a result (`winner_id`, `score_a`, `score_b`) and/or change when
    and where the game is played (`date`, `start`, `end`, `field`)."""
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        match = tx.one("olympika.match_get", (match_id,))
        if match is None:
            raise _olympika_error("That game is gone. Reload the page.")
        event = _olympika_event(tx, match["event_id"])
        match = dict(match)
        changed = []

        if {"winner_id", "score_a", "score_b"} & set(payload):
            winner = payload.get("winner_id", match["winner_id"]) or None
            olympika.record_result(
                tx, match, winner,
                payload.get("score_a", match["score_a"]),
                payload.get("score_b", match["score_b"]), now)
            match = dict(tx.one("olympika.match_get", (match_id,)))
            changed.append("result")

        if {"date", "start", "end", "end_date", "field"} & set(payload):
            if olympika.is_bye(match):
                raise _olympika_error("That team has a bye. There is no game to time.")
            starts_at, ends_at = schedule.parse_span(payload, match, require_start=False)
            field = (" ".join(str(payload["field"] or "").split())
                     if "field" in payload else match["field"]) or None
            if field and len(field) > olympika.MAX_LOCATION:
                raise _olympika_error("Keep the field's name shorter.")
            tx.run("olympika.match_update", (
                match["team_a_id"], match["team_b_id"], match["winner_id"],
                match["score_a"], match["score_b"], starts_at, ends_at, field,
                now, match_id))
            olympika.sync_schedule(tx, event["id"], now)
            changed.append("time")

        tx.audit("olympika_match.update",
                 f"{principal.display_name} updated a {event['name']} game.",
                 entity_type="olympika_match", entity_id=match_id,
                 changed_fields=changed or None, **_actor(principal))
        return _athletics_detail(tx, event)


@app.patch("/admin/athletics/teams/{team_id}")
def rename_olympika_team(team_id: int, request: Request, payload: dict = Body(...),
                         principal: auth.Principal = guard(
                             "admin.athletics.teams.update", "athletics",
                             school_rule="any", writes=True)):
    name = olympika.check_team_name(payload.get("name"))
    if name is None:
        raise _olympika_error("Give the team a name.")
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        team = tx.one("olympika.team_get", (team_id,))
        if team is None:
            raise _olympika_error("That team is gone. Reload the page.")
        event = _olympika_event(tx, team["event_id"])
        try:
            tx.run("olympika.team_rename", (name, now, team_id))
        except Exception as error:
            if "unique" in str(error).lower():
                raise _olympika_error(
                    f"There is already a team called “{name}” in {event['name']}.") from None
            raise
        tx.audit("olympika_team.rename",
                 f"{principal.display_name} renamed a team in {event['name']}.",
                 school_id=team["school_id"], entity_type="olympika_team",
                 entity_id=team_id, **_actor(principal))
        return _athletics_detail(tx, event)


@app.delete("/admin/athletics/teams/{team_id}")
def remove_olympika_team(team_id: int, request: Request,
                         principal: auth.Principal = guard(
                             "admin.athletics.teams.delete", "athletics",
                             school_rule="any", writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        team = tx.one("olympika.team_get", (team_id,))
        if team is None:
            raise _olympika_error("That team is already gone.")
        event = _olympika_event(tx, team["event_id"])
        if tx.value("olympika.match_count_for_event", (event["id"],), default=0):
            raise _olympika_error(
                "The bracket has been drawn. Clear the bracket first, remove "
                "the team, then draw it again.")
        tx.run("olympika.team_delete", (team_id,))
        tx.audit("olympika_team.remove",
                 f"{principal.display_name} removed a team from {event['name']}.",
                 school_id=team["school_id"], entity_type="olympika_team",
                 entity_id=team_id, **_actor(principal))
        return _athletics_detail(tx, event)


# ===========================================================================
# Admin
# ===========================================================================

@app.get("/admin/schools")
def list_schools(principal: auth.Principal = guard("admin.schools.list",
                                                   "registration",
                                                   school_rule="any")):
    with database().read() as tx:
        rows = [_school_public(dict(r), principal) for r in tx.all("schools.list")]
    return {"schools": rows}


@app.post("/admin/schools")
def create_school(request: Request, payload: dict = Body(...),
                  principal: auth.Principal = guard("admin.schools.create",
                                                    "registration",
                                                    school_rule="any", writes=True)):
    """A chapter and its sponsors, in one go.

    The chair types what the CAJCL database gave them: the chapter's name and
    level, a city only if two chapters share a name, and each sponsor's name,
    email and (optionally) phone. Everything else the sponsor does themselves.

    Returns every sponsor's login token ONCE, the chapter's join code, and a
    draft of the welcome email for the chair to check and send by hand.
    """
    name, level, city = _school_basics(payload)
    sponsors_in = payload.get("sponsors") or []
    if not isinstance(sponsors_in, list) or len(sponsors_in) > MAX_SPONSORS:
        raise catalog.ValidationError([f"Add at most {MAX_SPONSORS} sponsors at once."])
    cleaned = [_sponsor_basics(row, index) for index, row in enumerate(sponsors_in)]

    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        if tx.one("schools.by_name_level", (name, level)):
            raise catalog.ValidationError([
                f"{name} ({level}) is already registered. Open it from the "
                "chapter list to add a sponsor."])
        school_id = tx.insert("schools.create", (
            name, level, "chapter", city, 0, 0, 0, None, None, now, now))
        tx.run("schools.stats_init", (school_id, now))
        # EVERY NEW CHAPTER STARTS WITH A JOIN CODE, open, so the chair can put
        # it in the welcome email the moment the chapter exists.
        joining.ensure_code(tx, {"id": school_id, "join_code": None})
        tx.audit("school.create",
                 f"{principal.display_name} added {name} to the convention.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=school_id, entity_type="school", entity_id=school_id)
        school = dict(tx.one("schools.get", (school_id,)))
        created = [_create_sponsor(tx, school, row, principal) for row in cleaned]
        stats.recompute(tx, school_id, settings=settings.fee_settings(tx))
    # The chapter's Drive folder for scanned forms, shared with its sponsors.
    # After the transaction: Drive is slow, and a failure here must not undo
    # the chapter. What failed is shown to the chair and named in the email.
    folder = formsfolder.sync(database(), school_id)
    with database().read() as tx:
        email = drafts.sponsor_welcome(tx, school, created, principal.display_name,
                                       folder=folder)
    return {"id": school_id, "name": name, "level": level, "city": city,
            "join_code": school["join_code"], "join_open": True,
            "sponsors": created, "email": email, "forms_folder": folder}


MAX_SPONSORS = 4


def _school_basics(payload: dict) -> tuple[str, str, str | None]:
    name = " ".join(str(payload.get("name") or "").split())
    level = payload.get("level")
    # Optional: only there to tell apart two chapters with the same name.
    city = " ".join(str(payload.get("city") or "").split()) or None
    problems = []
    if not name:
        problems.append("Give the chapter a name.")
    if level not in ("MS", "HS"):
        problems.append("Choose middle school or high school. A school with "
                        "both registers as two chapters.")
    if problems:
        raise catalog.ValidationError(problems)
    return name, level, city


def _sponsor_basics(row: dict, index: int) -> dict:
    label = f"Sponsor {index + 1}"
    first = " ".join(str(row.get("first_name") or "").split())
    last = " ".join(str(row.get("last_name") or "").split())
    email = twofactor.normalize_email(row.get("email"))
    phone = " ".join(str(row.get("phone") or "").split()) or None
    problems = []
    if not (first and last):
        problems.append(f"{label}: give a first and last name.")
    if not twofactor.valid_email(email):
        problems.append(f"{label}: give a working email address. Their sign-in "
                        "codes go there.")
    if phone and len(phone) > 40:
        problems.append(f"{label}: that phone number is too long.")
    if problems:
        raise catalog.ValidationError(problems)
    return {"first_name": first, "last_name": last, "email": email, "phone": phone}


def _create_sponsor(tx, school: dict, row: dict, principal: auth.Principal) -> dict:
    created = roster._insert_person(tx, school, {
        "person_type": "adult", "adult_type": "sponsor",
        "first_name": row["first_name"], "last_name": row["last_name"],
        "email": row["email"], "cell_phone": row["phone"],
    }, clock.now_iso())
    name = f"{created['first_name']} {created['last_name']}".strip()
    tx.audit("person.create",
             f"{principal.display_name} created a sponsor account for {name} "
             f"at {school['name']}.",
             actor_person_id=principal.person_id,
             impersonator_person_id=principal.impersonator_person_id,
             school_id=school["id"], entity_type="person", entity_id=created["id"])
    return {"id": created["id"], "first_name": created["first_name"],
            "last_name": created["last_name"], "email": row["email"],
            "phone": row["phone"], "code": created["code"]}


@app.patch("/admin/schools/{school_id}")
def update_school(school_id: int, request: Request, payload: dict = Body(...),
                  principal: auth.Principal = guard("admin.schools.update",
                                                    "registration",
                                                    school_rule="any", writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        school = dict(tx.one("schools.get", (school_id,)) or {})
        if not school:
            raise auth.ForbiddenError("no such school")
        if school["kind"] == "chapter":
            merged = {"name": payload.get("name", school["name"]),
                      "level": payload.get("level", school["level"]),
                      "city": payload.get("city", school["city"])}
            name, level, city = _school_basics(merged)
        else:
            name = " ".join(str(payload.get("name", school["name"]) or "").split())
            level, city = school["level"], payload.get("city", school["city"])
        try:
            percent = int(payload.get("discount_percent",
                                      school["discount_percent"]) or 0)
        except (TypeError, ValueError):
            percent = -1
        if not 0 <= percent <= 100:
            raise catalog.ValidationError(["A percentage discount is between 0 and 100."])

        tx.run("schools.update", (
            name, level, city,
            1 if payload.get("billing_exempt", school["billing_exempt"]) else 0,
            int(payload.get("discount_cents", school["discount_cents"]) or 0),
            percent,
            payload.get("discount_reason", school["discount_reason"]),
            payload.get("status", school["status"]),
            payload.get("notes", school["notes"]),
            clock.now_iso(), school_id))
        tx.audit("school.update",
                 f"{principal.display_name} updated {name}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=school_id, entity_type="school", entity_id=school_id,
                 changed_fields=sorted(payload.keys()))
        stats.recompute(tx, school_id, settings=settings.fee_settings(tx))
    return {"ok": True}


@app.post("/admin/schools/{school_id}/people")
def create_sponsor(school_id: int, request: Request, payload: dict = Body(...),
                   principal: auth.Principal = guard("admin.schools.people",
                                                     "registration",
                                                     school_rule="any", writes=True)):
    """Add one more sponsor to an existing chapter. Returns their login token
    ONCE, with a welcome email draft addressed to them alone."""
    row = _sponsor_basics(payload, 0)
    with database().tx(request_id=request_id(request)) as tx:
        school = dict(tx.one("schools.get", (school_id,)) or {})
        if not school:
            raise auth.ForbiddenError("no such school")
        joining.ensure_code(tx, school)
        school = dict(tx.one("schools.get", (school_id,)))
        created = _create_sponsor(tx, school, row, principal)
        stats.recompute(tx, school_id, settings=settings.fee_settings(tx))
    folder = formsfolder.sync(database(), school_id)
    with database().read() as tx:
        email = drafts.sponsor_welcome(tx, school, [created], principal.display_name,
                                       folder=folder)
    return {**created, "join_code": school["join_code"],
            "join_open": bool(school.get("join_open")), "email": email,
            "forms_folder": folder}


@app.get("/admin/schools/{school_id}/sponsors")
def school_sponsors(school_id: int,
                    principal: auth.Principal = guard("admin.schools.sponsors",
                                                      "registration",
                                                      school_rule="any")):
    """Who can act for this chapter besides its own people, and who could.

    `available` is every sponsor at another chapter, which is what the chair
    picks from. It is a list of adults who already hold the sponsor role --
    a grant to anybody else is refused, because a grant widens which chapters
    a scope reaches and cannot conjure the scope itself.
    """
    with database().read() as tx:
        if tx.one("schools.get", (school_id,)) is None:
            raise auth.ForbiddenError("no such school")
        return {
            "granted": [dict(r) for r in
                        tx.all("grants.list_for_school", (school_id,))],
            "available": [dict(r) for r in
                          tx.all("grants.sponsors_available", (school_id,))],
        }


@app.post("/admin/schools/{school_id}/sponsors")
def grant_school(school_id: int, request: Request, payload: dict = Body(...),
                 principal: auth.Principal = guard("admin.schools.sponsors.add",
                                                   "registration",
                                                   school_rule="any",
                                                   writes=True)):
    """Let a sponsor at another chapter act for this one as well.

    ONE PERSON, MORE THAN ONE CHAPTER. A teacher who moved schools mid-year, a
    district where one person covers the middle school and the high school, a
    sponsor covering for a colleague on leave.

    THE SPONSOR ROLE IS REQUIRED AND IS NOT GRANTED HERE. A grant says which
    chapters somebody's existing scopes reach. Handing this to a delegate would
    do nothing at all, which is a worse outcome than a refusal, so it refuses.
    """
    person_id = payload.get("person_id")
    try:
        person_id = int(person_id)
    except (TypeError, ValueError):
        raise catalog.ValidationError(["Choose a sponsor."])

    note = (payload.get("note") or "").strip() or None

    with database().tx(request_id=request_id(request)) as tx:
        school = tx.one("schools.get", (school_id,))
        if school is None:
            raise auth.ForbiddenError("no such school")

        person = tx.one("people.get", (person_id,))
        if person is None or person["status"] != "active":
            raise catalog.ValidationError(["That person is not on the roster."])
        if person["school_id"] == school_id:
            raise catalog.ValidationError([
                f"{person['first_name']} already belongs to {school['name']}."])

        roles = {r["key"] for r in tx.all("auth.roles_for_person", (person_id,))}
        if "sponsor" not in roles:
            raise catalog.ValidationError([
                f"{person['first_name']} {person['last_name']} is not a sponsor. "
                "Give them the sponsor role at their own chapter first — this "
                "only widens which chapters a sponsor covers."])

        if tx.one("grants.get", (person_id, school_id)):
            raise catalog.ValidationError([
                f"{person['first_name']} can already act for {school['name']}."])

        tx.insert("grants.create", (person_id, school_id, principal.person_id,
                                    clock.now_iso(), note))
        name = f"{person['first_name']} {person['last_name']}".strip()
        tx.audit("sponsor.grant",
                 f"{principal.display_name} gave {name} access to "
                 f"{school['name']} as well as their own chapter."
                 + (f" Note: {note}" if note else ""),
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=school_id, entity_type="person", entity_id=person_id)

    return {"ok": True}


@app.delete("/admin/schools/{school_id}/sponsors/{person_id}")
def revoke_school(school_id: int, person_id: int, request: Request,
                  principal: auth.Principal = guard("admin.schools.sponsors.remove",
                                                    "registration",
                                                    school_rule="any",
                                                    writes=True)):
    """Take back access to one chapter.

    Only the extra chapter. Somebody's own chapter is `people.school_id` and is
    not reachable from here -- removing that is "they have left", which is a
    different action with different consequences.
    """
    with database().tx(request_id=request_id(request)) as tx:
        school = tx.one("schools.get", (school_id,))
        person = tx.one("people.get", (person_id,))
        if school is None or person is None:
            raise auth.ForbiddenError("no such school")
        if not tx.one("grants.get", (person_id, school_id)):
            raise catalog.ValidationError([
                "That access has already been removed."])

        tx.run("grants.delete", (person_id, school_id))
        name = f"{person['first_name']} {person['last_name']}".strip()
        tx.audit("sponsor.revoke",
                 f"{principal.display_name} removed {name}'s access to "
                 f"{school['name']}. They keep their own chapter.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=school_id, entity_type="person", entity_id=person_id)

    return {"ok": True}


@app.get("/admin/registration")
def chair_dashboard(principal: auth.Principal = guard("admin.registration",
                                                      "registration",
                                                      school_rule="any")):
    """Fifty schools, ONE query, served from school_stats. No loop, no COUNT."""
    with database().read() as tx:
        rows = [dict(r) for r in tx.all("stats.dashboard")]
        fees = settings.fee_settings(tx)

    # Exempt chapters are excluded from the outstanding total so the number
    # stays meaningful -- a chair looking at "still owed" wants the figure they
    # can actually chase.
    outstanding = sum(
        max(0, (r["amount_owed_cents"] or 0) - (r["amount_paid_cents"] or 0))
        for r in rows if not r["billing_exempt"] and r["status"] == "active"
    )
    return {
        "schools": rows,
        "fees": fees,
        "totals": {
            "chapters": len(rows),
            "delegates": sum(r["delegates_active"] or 0 for r in rows),
            "adults": sum(r["adults_active"] or 0 for r in rows),
            "delegates_complete": sum(r["delegates_complete"] or 0 for r in rows),
            # Joined with a chapter code, not yet approved. Beside the figures
            # above, never inside them.
            "delegates_pending": sum(r["delegates_pending"] or 0 for r in rows),
            "outstanding_cents": outstanding,
            "collected_cents": sum(r["amount_paid_cents"] or 0 for r in rows),
        },
    }


@app.get("/admin/payments")
def list_payments(school_id: int = Query(...),
                  principal: auth.Principal = guard("admin.payments.list",
                                                    "registration",
                                                    school_rule="any")):
    with database().read() as tx:
        return {"payments": [dict(r) for r in tx.all("payments.for_school", (school_id,))]}


@app.post("/admin/payments")
def record_payment(request: Request, payload: dict = Body(...),
                   principal: auth.Principal = guard("admin.payments.record",
                                                     "registration",
                                                     school_rule="any", writes=True)):
    """Append-only. A correction is a NEW row, possibly negative, never an edit."""
    school_id = int(payload.get("school_id") or 0)
    amount = payload.get("amount_cents")
    if amount is None or not isinstance(amount, int):
        raise catalog.ValidationError(
            ["Enter the exact amount received, in cents, as a whole number."])

    with database().tx(request_id=request_id(request)) as tx:
        school = dict(tx.one("schools.get", (school_id,)) or {})
        if not school:
            raise auth.ForbiddenError("no such school")
        previous = tx.value("stats.paid_for_school", (school_id,), default=0) or 0
        payment_id = tx.insert("payments.create", (
            school_id, amount, payload.get("method") or "check",
            payload.get("reference"), payload.get("received_on"),
            payload.get("note"), principal.person_id, clock.now_iso()))
        tx.audit(
            "payment.record",
            f"{principal.display_name} recorded {_money(amount)} from "
            f"{school['name']}.",
            actor_person_id=principal.person_id,
            impersonator_person_id=principal.impersonator_person_id,
            school_id=school_id, entity_type="payment", entity_id=payment_id,
            # The ONE action that records values, not just field names. Money
            # disputes are exactly when you need them.
            value_detail={"amount_cents": amount,
                          "previous_total_cents": previous,
                          "new_total_cents": previous + amount,
                          "reference": payload.get("reference")},
        )
        numbers = stats.recompute(tx, school_id, settings=settings.fee_settings(tx))
        # A draft for the chair to send by hand: the site itself never emails
        # sponsors about money. Only for money coming IN.
        email = None
        if amount > 0:
            email = drafts.payment_received(
                tx, school, drafts.sponsors_of(tx, school_id),
                amount_cents=amount,
                received_on=payload.get("received_on") or clock.local_date_of(clock.now_iso()),
                balance_cents=numbers["amount_owed_cents"] - numbers["amount_paid_cents"],
                chair_name=principal.display_name)
    return {"ok": True, "id": payment_id, "email": email}


@app.get("/admin/phones")
def phone_lookup(q: str = "",
                 principal: auth.Principal = guard("admin.phones", "registration",
                                                   "logistics", school_rule="any")):
    """Emergency phone lookup: type a chapter, a person, or part of a number.

    Adults only (sponsors first). No contact details are kept for students.
    Every lookup is audited, because this is a list of phone numbers.
    """
    text = " ".join(q.split()).casefold()
    digits = "".join(ch for ch in q if ch.isdigit())
    if len(text) < 2:
        return {"results": []}

    # No letters and at least three digits: a reverse lookup on the number,
    # whatever punctuation either side used ("(949) 555-" finds "949-555-0101").
    by_number = len(digits) >= 3 and not any(ch.isalpha() for ch in text)

    def matches(row: dict) -> bool:
        if by_number:
            phone = "".join(ch for ch in (row["cell_phone"] or "") if ch.isdigit())
            return digits in phone
        haystack = " ".join(str(row[k] or "") for k in (
            "first_name", "last_name", "school_name", "school_city", "email")).casefold()
        return all(word in haystack for word in text.split())

    with database().read() as tx:
        rows = [dict(r) for r in tx.all("people.phone_directory")]
    found = [r for r in rows if matches(r)]
    order = {"sponsor": 0, "chaperone": 1, "scl": 2}
    found.sort(key=lambda r: (r["school_name"], order.get(r["adult_type"], 3),
                              r["last_name"], r["first_name"]))
    with database().tx() as tx:
        tx.audit("phones.lookup",
                 f"{principal.display_name} looked up phone numbers "
                 f"({len(found)} result{'' if len(found) == 1 else 's'}).",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id)
    return {"results": found[:50], "more": max(0, len(found) - 50)}


def _money(cents: int) -> str:
    return f"${cents / 100:,.2f}" if cents >= 0 else f"-${abs(cents) / 100:,.2f}"


@app.post("/admin/people/{person_id}/unlock-forms")
def unlock_forms(person_id: int, request: Request, payload: dict = Body(default={}),
                 principal: auth.Principal = guard("admin.people.unlock",
                                                   "registration",
                                                   school_rule="any", writes=True)):
    unlocked = bool(payload.get("unlocked", True))
    with database().tx(request_id=request_id(request)) as tx:
        person = dict(tx.one("people.get", (person_id,)) or {})
        if not person:
            raise auth.ForbiddenError("no such person")
        tx.run("people.set_forms_unlocked",
               (1 if unlocked else 0, clock.now_iso(), person_id))
        name = f"{person['first_name']} {person['last_name']}".strip()
        tx.audit("form.unlock",
                 f"{principal.display_name} "
                 f"{'reopened' if unlocked else 'closed'} forms for {name}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=person["school_id"], entity_type="person",
                 entity_id=person_id, changed_fields=["forms_unlocked"])
    return {"ok": True, "unlocked": unlocked}


@app.post("/admin/people/{person_id}/login-email")
def set_login_email(person_id: int, request: Request, background: BackgroundTasks, payload: dict = Body(...),
                    principal: auth.Principal = guard("admin.people.login_email",
                                                      "registration",
                                                      school_rule="any", writes=True)):
    """Where a sponsor's or chair's sign-in codes go. Only chairs set it: a
    chair can never change their own, and a sponsor only on first sign-in."""
    with database().tx(request_id=request_id(request)) as tx:
        person = dict(tx.one("people.get", (person_id,)) or {})
        if not person:
            raise auth.ForbiddenError("no such person")
        if person_id == principal.person_id:
            raise auth.ForbiddenError(
                "another Registration Chair has to change your sign-in email")
        twofactor.set_login_email(tx, person_id, payload.get("email"))
        name = f"{person['first_name']} {person['last_name']}".strip()
        tx.audit("person.login_email",
                 f"{principal.display_name} set {name}'s sign-in email.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=person["school_id"], entity_type="person",
                 entity_id=person_id, changed_fields=["login_email"])
    _refresh_forms_folder(background, person["school_id"])
    return {"ok": True}


@app.post("/admin/people/{person_id}/attending")
def set_attending(person_id: int, request: Request, payload: dict = Body(...),
                  principal: auth.Principal = guard("admin.people.attending", "*",
                                                    school_rule="any", writes=True)):
    """A board member who is not coming to the convention (migration 006).

    They keep their sign-in and every power their roles give, but leave every
    count, meal, invoice and event list, and have no Registration tab.
    """
    attending = 1 if payload.get("attending") else 0
    with database().tx(request_id=request_id(request)) as tx:
        person = dict(tx.one("people.get", (person_id,)) or {})
        if not person:
            raise auth.ForbiddenError("No such person.")
        tx.run("people.set_attending", (attending, clock.now_iso(), person_id))
        name = f"{person['first_name']} {person['last_name']}".strip()
        tx.audit("person.attending",
                 f"{principal.display_name} marked {name} as "
                 + ("attending." if attending else "not attending."),
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=person["school_id"], entity_type="person",
                 entity_id=person_id, changed_fields=["attending"])
        stats.recompute(tx, person["school_id"], settings=settings.fee_settings(tx))
        stats.recompute_public(tx)
    return {"ok": True, "attending": bool(attending)}


@app.get("/board/signups")
def board_signups(principal: auth.Principal = guard("board.signups", "board", "*",
                                                    "registration", "academics",
                                                    school_rule="any")):
    """How many chose each thing on the Student Activity Sheet. Counts only:
    no names and no chapters, so every board member may see it."""
    with database().read() as tx:
        rows = [dict(r) for r in tx.all("academics.item_counts")]
        deadline = forms.due_date(tx)
    items = [{"category": r["category"], "category_key": r["category_key"],
              "name": r["name"], "chosen": r["chosen"],
              "chosen_ms": r["chosen_ms"], "chosen_hs": r["chosen"] - r["chosen_ms"],
              "chapter_entries": r["chapter_entries"],
              "registration_scope": r["registration_scope"]} for r in rows]
    return {"items": items, "deadline": deadline}


@app.get("/admin/forms-folders")
def forms_folders(principal: auth.Principal = guard("admin.forms_folders", "registration",
                                                    school_rule="any")):
    """Every chapter's scanned-forms folder: how many files are in it, who it
    is shared with, and which shares failed and why."""
    return formsfolder.report(database())


@app.post("/admin/schools/{school_id}/forms-folder")
def sync_forms_folder(school_id: int, request: Request,
                      principal: auth.Principal = guard("admin.schools.forms_folder",
                                                        "registration",
                                                        school_rule="any", writes=True)):
    """Make (if needed) and share one chapter's folder. One chapter per request:
    the page walks the list, so no request comes near the 60 s limit."""
    return formsfolder.sync(database(), school_id)


@app.get("/admin/checkin")
def checkin_board(principal: auth.Principal = guard("admin.checkin", "registration",
                                                    school_rule="any")):
    """The Friday desk.

    Chapters arrive after school, fifty of them, in about ninety minutes.
    Everything here is per CHAPTER: they arrive together, in a bus, and ticking
    sixty individual boxes with a queue behind you is not a thing anybody does.

    Not-yet-arrived chapters sort first, because the desk works down a list of
    who is still outstanding.
    """
    with database().read() as tx:
        rows = [dict(r) for r in tx.all("stats.checkin_board")]

    arrived = sum(1 for r in rows if r["arrived_at"])
    return {
        "chapters": rows,
        "totals": {
            "chapters": len(rows),
            "arrived": arrived,
            "waiting": len(rows) - arrived,
            "people_arrived": sum(r["delegates_active"] + r["adults_active"]
                                  for r in rows if r["arrived_at"]),
        },
    }


@app.post("/admin/checkin/{school_id}")
def checkin_school(school_id: int, request: Request, payload: dict = Body(...),
                   principal: auth.Principal = guard("admin.checkin.mark",
                                                     "registration",
                                                     school_rule="any",
                                                     writes=True)):
    """Mark a chapter arrived, or un-mark it, and save its note.

    Un-marking has to be possible: the commonest mistake at a desk is ticking
    the row above the one you meant.

    The time is the server's, not the client's. A phone with the wrong clock
    would otherwise write a check-in time nobody can reconcile with anything.
    """
    with database().tx(request_id=request_id(request)) as tx:
        school = tx.one("schools.get", (school_id,))
        if school is None:
            raise auth.ForbiddenError("no such chapter")

        now = clock.now_iso()
        changed = []

        if "arrived" in payload:
            arrived_at = now if payload.get("arrived") else None
            tx.run("stats.set_arrived", (arrived_at, now, school_id))
            changed.append("arrived_at")

        if "note" in payload:
            note = (payload.get("note") or "").strip() or None
            tx.run("schools.set_checkin_note", (note, now, school_id))
            changed.append("checkin_note")

        if not changed:
            raise catalog.ValidationError(["Nothing to record."])

        summary = (f"{principal.display_name} "
                   + ("marked " + school["name"] + " arrived"
                      if payload.get("arrived")
                      else ("un-marked " + school["name"] + " as arrived"
                            if "arrived" in payload
                            else "noted something about " + school["name"]))
                   + ".")
        tx.audit("checkin.update", summary, school_id=school_id,
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="school", entity_id=school_id,
                 changed_fields=changed)

    with database().read() as tx:
        row = dict(tx.one("schools.get", (school_id,)))
        stats_row = dict(tx.one("stats.for_school", (school_id,)) or {})
    return {"ok": True, "arrived_at": stats_row.get("arrived_at"),
            "note": row.get("checkin_note")}


@app.post("/admin/people/{person_id}/waive-activity-sheet")
def waive_activity_sheet(person_id: int, request: Request,
                         payload: dict = Body(...),
                         principal: auth.Principal = guard(
                             "admin.people.waive", "registration",
                             school_rule="any", writes=True)):
    """A delegate added at the desk to replace somebody who could not come.

    Their waiver and medical are still required -- those are safety documents
    and nobody is exempt. Their activity sheet is waived, because the tests
    were printed and the food ordered weeks ago and there is nothing left for
    their answers to change.

    They are excluded from the academic counts entirely: they are entered in
    nothing, so a proctor's sheet must not carry their name.
    """
    waived = 1 if payload.get("waived", True) else 0
    with database().tx(request_id=request_id(request)) as tx:
        person = tx.one("people.get", (person_id,))
        if person is None:
            raise auth.ForbiddenError("no such person")

        tx.run("people.waive_activity_sheet", (waived, clock.now_iso(), person_id))
        name = f"{person['first_name']} {person['last_name']}"
        tx.audit("person.update",
                 f"{principal.display_name} "
                 + ("waived" if waived else "un-waived")
                 + f" {name}'s activity sheet.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 school_id=person["school_id"],
                 entity_type="person", entity_id=person_id,
                 changed_fields=["activity_sheet_waived"])
        stats.recompute(tx, person["school_id"],
                        settings=settings.fee_settings(tx))
    return {"ok": True, "waived": bool(waived)}


@app.get("/admin/overview")
def registration_overview(principal: auth.Principal = guard("admin.overview",
                                                            "registration",
                                                            school_rule="any")):
    """Everything a registration chair wants on one screen.

    Reads `school_stats` -- about fifty rows -- and never `people`. Every
    number here was counted inside the transaction that changed it; see
    migration 012.
    """
    with database().read() as tx:
        rows = [dict(r) for r in tx.all("stats.registration_overview")]

    totals = {
        "chapters": 0, "chapters_started": 0, "chapters_paid": 0,
        "delegates": 0, "delegates_ms": 0, "delegates_hs": 0,
        "delegates_pending": 0,
        "adults": 0, "sponsors": 0, "chaperones": 0,
        "other_adults": 0, "complete": 0, "people": 0,
        "meal_regular": 0, "meal_vegetarian": 0, "meal_gluten_free": 0,
        "meal_unanswered": 0, "meal_none": 0,
        "owed_cents": 0, "paid_cents": 0, "outstanding_cents": 0,
    }

    for row in rows:
        row["other_adults"] = max(0, row["adults_active"]
                                  - row["adults_sponsors"]
                                  - row["adults_chaperones"])
        row["people"] = row["delegates_active"] + row["adults_active"]
        row["complete"] = row["delegates_complete"] + row["adults_complete"]
        row["balance_cents"] = row["amount_owed_cents"] - row["amount_paid_cents"]
        row["has_sponsor"] = row["adults_sponsors"] > 0

        if row["status"] != "active":
            continue

        # CHAPTERS are counted; PEOPLE are counted wherever they come from.
        # SCL is not a chapter and must not inflate the chapter figure, but its
        # attendees are attending, and the meal totals below feed a caterer.
        is_chapter = row["kind"] == "chapter"
        if is_chapter:
            totals["chapters"] += 1
            if row["people"]:
                totals["chapters_started"] += 1
        # An exempt chapter owes nothing, so "paid" is not a useful thing to
        # say about it. Counting it as unpaid would make the figure read as a
        # problem that cannot be solved.
        if is_chapter and (row["billing_exempt"] or row["balance_cents"] <= 0):
            totals["chapters_paid"] += 1

        totals["delegates_pending"] += row["delegates_pending"] or 0

        for key in ("delegates_active", "adults_active", "adults_sponsors",
                    "adults_chaperones", "other_adults", "complete", "people",
                    "meal_regular", "meal_vegetarian", "meal_gluten_free",
                    "meal_unanswered", "meal_none"):
            target = {"delegates_active": "delegates", "adults_active": "adults",
                      "adults_sponsors": "sponsors",
                      "adults_chaperones": "chaperones"}.get(key, key)
            totals[target] += row[key]

        # Delegates by school level. Almost every question a chair is asked
        # about numbers is really about one level: how many papers at each
        # level, how many rooms, which Certamen bracket. A school is wholly
        # one or the other -- a school sending both registers as two chapters.
        if row["level"] == "MS":
            totals["delegates_ms"] += row["delegates_active"]
        else:
            totals["delegates_hs"] += row["delegates_active"]

        totals["owed_cents"] += row["amount_owed_cents"]
        totals["paid_cents"] += row["amount_paid_cents"]
        if not row["billing_exempt"]:
            totals["outstanding_cents"] += max(0, row["balance_cents"])

    return {"chapters": rows, "totals": totals}


@app.patch("/admin/academics/item/{item_id}/code")
def set_item_code(item_id: int, request: Request, payload: dict = Body(...),
                  principal: auth.Principal = guard("admin.academics.code",
                                                    "academics", "awards",
                                                    school_rule="any",
                                                    writes=True)):
    """The four-digit number printed on a test's answer sheet.

    A NARROW HOLE ON PURPOSE. The Academics chairs need this one field and hold
    `academics`, not `*` -- they have no business renaming a test, changing who
    may enter it, or touching the fee, and the catalog editor next door does
    all three. So this endpoint sets exactly one column and nothing else.

    The alternative was a scoped view of Settings, which would have meant
    deciding per setting who may see it and getting that right forever. One
    endpoint that can only write one column is a smaller thing to be sure of.
    """
    raw = (payload.get("item_code") or "").strip()
    code = raw or None
    if code is not None and (len(code) != 4 or not code.isdigit()):
        raise catalog.ValidationError([
            "A test number is four digits, like 0142."])

    with database().tx(request_id=request_id(request)) as tx:
        item = catalog.load(tx)["items_by_id"].get(item_id)
        if item is None:
            raise catalog.ValidationError(["There is no such test or activity."])

        if code is not None:
            holder = tx.one("catalog.item_by_code", (code,))
            if holder is not None and holder["id"] != item_id:
                raise catalog.ValidationError([
                    f"{code} is already {holder['name']}. Two tests cannot "
                    "share a number: the answer sheets would be unsortable."])

        tx.run("catalog.item_set_code", (code, item_id))
        tx.audit("catalog.update",
                 f"{principal.display_name} "
                 + (f"numbered {item['name']} {code}." if code
                    else f"cleared the number on {item['name']}."),
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="catalog_item", entity_id=item_id,
                 changed_fields=["item_code"])
        catalog.invalidate()
    return {"ok": True, "item_code": code}


@app.get("/admin/academics/counts")
def academics_counts(principal: auth.Principal = guard("admin.academics.counts",
                                                       "academics", "awards",
                                                       school_rule="any")):
    """How many delegates have registered for each test and activity.

    THIS IS REGISTRATION DATA, NOT GRADING. It answers "how many papers do we
    print, and how many rooms do we need", which is a question the Academics,
    Activities and Athletics chairs have to answer weeks before anybody sits
    anything. Scores, placings and Certamen are not built.

    One indexed seek per catalog item -- about fifty -- rather than a scan of
    every selection at the convention. See academics.sql.
    """
    with database().read() as tx:
        rows = [dict(r) for r in tx.all("academics.item_counts")]

    for row in rows:
        row["chosen_hs"] = row["chosen"] - row["chosen_ms"]
    with database().read() as tx2:
        deadline = forms.due_date(tx2)

    return {
        "items": rows,
        "deadline": deadline,
        "totals": {
            "items_offered": len(rows),
            "entries": sum(r["chosen"] for r in rows),
            "chapter_entries": sum(r["chapter_entries"] for r in rows),
        },
    }


@app.get("/admin/academics/item/{item_id}")
def academics_item(item_id: int,
                   principal: auth.Principal = guard("admin.academics.item",
                                                     "academics", "awards",
                                                     school_rule="any")):
    """One item: which chapters, and who.

    The names are what a proctor's sign-in sheet is made of, and they are
    bounded by the number of people who chose this item rather than by the size
    of the convention.
    """
    with database().read() as tx:
        item = tx.one("academics.item", (item_id,))
        if item is None:
            raise auth.ForbiddenError("no such item")
        chapters = [dict(r) for r in tx.all("academics.item_by_chapter", (item_id,))]
        people = [dict(r) for r in tx.all("academics.item_people", (item_id,))]

    return {
        "item": dict(item),
        "chapters": chapters,
        "people": people,
        "total": len(people),
    }


@app.get("/admin/schools/{school_id}/history")
def school_history(school_id: int, limit: int = Query(default=60, le=200),
                   principal: auth.Principal = guard("admin.school.history",
                                                     "registration",
                                                     school_rule="any")):
    """Why this chapter's balance is what it is.

    The payments list says what arrived. It does not say why the amount OWED
    moved -- a delegate added, somebody cancelled, a discount applied, or the
    eleventh delegate quietly making a second adult free. When a sponsor
    disputes a figure in March, that is the argument, and until now the only
    record of it was the full audit log behind scope `*`.

    A NARROWER READ THAN /admin/audit, not a widening of it. This is one
    school, capped, and only the actions that can move a number: it is not a
    way for a registration chair to read the whole log.
    """
    with database().read() as tx:
        school = tx.one("schools.get", (school_id,))
        if school is None:
            raise auth.ForbiddenError("no such school")
        rows = [dict(r) for r in
                tx.all("audit.recent_by_school", (school_id, 2 ** 62, limit))]

    kinds = ("person.create", "person.cancel", "person.restore",
             "roster.commit", "payment.record", "school.update")
    entries = [
        {
            "ts_utc": row["ts_utc"],
            "action": row["action"],
            "summary": row["summary"],
            "entity_id": row["entity_id"],
            "entity_type": row["entity_type"],
            "by": " ".join(filter(None, [row["actor_first_name"],
                                         row["actor_last_name"]])) or None,
        }
        for row in rows if row["action"] in kinds
    ]
    return {"school_id": school_id, "history": entries}


@app.get("/admin/logins")
def recent_logins(limit: int = Query(default=100, le=500),
                  principal: auth.Principal = guard("admin.logins", "*",
                                                    school_rule="any")):
    """Recent sign-in attempts, successful and not.

    What this answers is "is somebody grinding at this", and the shape of the
    answer is repetition: the same address failing over and over, or one prefix
    being tried across many addresses. Both are visible without knowing whose
    address it is.

    THE IP NEVER BECOMES AN ADDRESS AGAIN. It is a peppered HMAC in the
    database and it is returned as one, truncated to twelve characters -- long
    enough to tell two places apart by eye, short enough to be no use for
    anything else. The pepper is in Modal Secrets, so even this program cannot
    turn it back into an address.
    """
    with database().read() as tx:
        rows = [dict(r) for r in tx.all("audit.recent_logins", (limit,))]
    for row in rows:
        row["ip_hash"] = row["ip_hash"][:12]
        row["succeeded"] = bool(row["succeeded"])
    return {"logins": rows}


@app.get("/admin/audit")
def audit_log(cursor: int | None = Query(default=None),
              school_id: int | None = Query(default=None),
              limit: int = Query(default=50, le=200),
              principal: auth.Principal = guard("admin.audit", "*",
                                                school_rule="any")):
    """Keyset pagination, not OFFSET.

    OFFSET makes page 50 scan every row before it, which is how a log viewer
    quietly becomes the most expensive page on the site.
    """
    with database().read() as tx:
        start = cursor or (tx.value("audit.max_id", (), default=1) or 1)
        if school_id:
            rows = tx.all("audit.recent_by_school", (school_id, start, limit))
        else:
            rows = tx.all("audit.recent", (start, limit))
        rows = [dict(r) for r in rows]
    return {"entries": rows,
            "next_cursor": rows[-1]["id"] if len(rows) == limit else None}


@app.get("/admin/settings")
def get_settings(principal: auth.Principal = guard("admin.settings.get", "*",
                                                   school_rule="any")):
    with database().read() as tx:
        rows = []
        for row in settings.rows(tx):
            item = dict(row)
            # The dashboard renders from this, not from value_type. See
            # settings.render_hint for why the server is the one that decides.
            item["render_as"] = settings.render_hint(row)
            rows.append(item)
        return {"settings": rows,
                "documents": [dict(r) for r in tx.all("documents.all")]}


@app.put("/admin/settings")
def put_settings(request: Request, payload: dict = Body(...),
                 principal: auth.Principal = guard("admin.settings.put", "*",
                                                   school_rule="any", writes=True)):
    """Update settings by key.

    A deadline is given as a California DATE and converted here. Nobody
    hand-types a UTC string -- see backend/lib/clock.py for why.
    """
    updates = payload.get("settings") or {}
    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        for key, value in updates.items():
            row = tx.one("settings.get", (key,))
            if row is None:
                raise catalog.ValidationError([f"There is no setting called {key}."])
            hint = settings.render_hint(row)
            if hint == "deadline" and value and "T" not in str(value):
                value = clock.end_of_day_utc(str(value))
            elif hint == "date" and value:
                # A calendar date, not an instant. Stored exactly as typed, so
                # `convention.start_date` stays the string every other part of
                # the system already parses.
                value = str(value).strip()
            tx.run("settings.update", (str(value), now, principal.person_id, key))
        tx.audit("settings.update",
                 f"{principal.display_name} changed "
                 f"{len(updates)} setting{'' if len(updates) == 1 else 's'}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 changed_fields=sorted(updates.keys()))
        settings.invalidate()
        # A fee or discount change re-prices every chapter, so the counters have
        # to move with it rather than waiting for the next roster edit.
        if any(k.startswith("fee.") for k in updates):
            settings.load(tx, force=True)
            stats.recompute_all(tx, settings=settings.fee_settings(tx))
    return {"ok": True}


@app.get("/admin/site")
def get_site(principal: auth.Principal = guard("admin.site.get", "*",
                                               school_rule="any")):
    with database().read() as tx:
        return {**site.state(tx),
                "president_email": site.PRESIDENT_EMAIL,
                "actions_url": pages.actions_url()}


@app.put("/admin/site")
def put_site(request: Request, payload: dict = Body(...),
             principal: auth.Principal = guard("admin.site.put", "*",
                                               school_rule="any", writes=True)):
    """Save the public mode and the landing text, then rebuild the site.

    The rebuild is GitHub Actions (about two minutes). Not being able to start
    it is reported in the answer, not raised: what was saved stays saved, and
    the next daily rebuild picks it up anyway.
    """
    with database().tx(request_id=request_id(request)) as tx:
        try:
            changed = site.save(tx, payload, principal.person_id)
        except site.SiteError as error:
            raise catalog.ValidationError([str(error)])
        now_mode = site.mode(tx)
        tx.audit("site.update",
                 f"{principal.display_name} saved the public site "
                 f"(now: {now_mode.replace('_', ' ')}).",
                 changed_fields=changed, **_actor(principal))
    rebuild = {"ok": True, "url": "", "error": ""}
    if payload.get("publish", True):
        try:
            rebuild["url"] = pages.request_rebuild()
        except pages.RebuildUnavailable as error:
            rebuild.update(ok=False, error=str(error), url=pages.actions_url())
    return {"ok": True, "mode": now_mode, "changed": changed, "rebuild": rebuild}


@app.put("/admin/documents/{key}")
def put_document(key: str, request: Request, payload: dict = Body(...),
                 principal: auth.Principal = guard("admin.documents.put", "*",
                                                   school_rule="any", writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        existing = tx.one("documents.get", (key,))
        if existing is None:
            raise catalog.ValidationError([f"There is no document called {key}."])
        tx.run("documents.update", (
            payload.get("title", existing["title"]),
            payload.get("body_md", existing["body_md"]),
            clock.now_iso(), principal.person_id, key))
        tx.audit("settings.update",
                 f"{principal.display_name} reworded the "
                 f"{existing['title'].lower()}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="document", changed_fields=["body_md"])
    return {"ok": True}


@app.get("/admin/catalog")
def get_catalog(principal: auth.Principal = guard("admin.catalog.get", "*",
                                                  school_rule="any")):
    """The whole catalog, for the screen that edits it.

    Items and options as well as categories: the editor needs all three, the
    whole thing is about 150 rows, and it is already loaded into memory once
    per container. Sending it in three requests would be three round trips to
    assemble one page.
    """
    with database().read() as tx:
        data = catalog.load(tx)
        # `categories` already carries its items, and each item its active
        # options. `options` is the full list including retired ones, which is
        # the only way the editor can bring one back.
        return {"categories": data["categories"], "options": data["options"]}


@app.post("/admin/catalog/items")
def create_catalog_item(request: Request, payload: dict = Body(...),
                        principal: auth.Principal = guard("admin.catalog.create",
                                                          "*", school_rule="any",
                                                          writes=True)):
    """A new test or event, without a migration.

    docs/structure.md puts this in scope in as many words: "adding a new *ludus*
    for 2028 should require no code". Until now it required a migration, a
    deploy, and somebody who knew what a migration was -- which in a system
    handed to different students every year is the same as not being possible.

    The CATEGORY is not created here. Categories carry the rules a form is
    validated against -- how many you must pick, whether that is a block or a
    warning -- and inventing one from a text box is how a delegate ends up
    unable to submit for a reason nobody can find. Those stay in a migration.
    """
    name = (payload.get("name") or "").strip()
    category_id = int(payload.get("category_id") or 0)

    problems = []
    if not name:
        problems.append("Give it a name.")
    if not category_id:
        problems.append("Say which category it belongs to.")
    if problems:
        raise catalog.ValidationError(problems)

    with database().tx(request_id=request_id(request)) as tx:
        categories = {c["id"]: c for c in catalog.load(tx)["categories"]}
        if category_id not in categories:
            raise catalog.ValidationError(["There is no such category."])

        sort_order = payload.get("sort_order")
        if sort_order in (None, ""):
            sort_order = tx.value("catalog.next_sort_order", (category_id,),
                                  default=10)

        item_id = tx.insert("catalog.item_create", (
            category_id, name,
            (payload.get("description") or "").strip() or None,
            _csv(payload.get("eligible_latin_levels")),
            payload.get("registration_scope") or "individual",
            payload.get("max_sub_selections"),
            payload.get("min_latin_knowledge"),
            int(sort_order)))
        tx.audit("catalog.create",
                 f"{principal.display_name} added {name} to "
                 f"{categories[category_id]['name']}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="catalog_item", entity_id=item_id)
        catalog.invalidate()
    return {"ok": True, "id": item_id}


@app.post("/admin/catalog/items/{item_id}/options")
def create_catalog_option(item_id: int, request: Request, payload: dict = Body(...),
                          principal: auth.Principal = guard("admin.catalog.option",
                                                            "*", school_rule="any",
                                                            writes=True)):
    """A sub-choice under one item: a medium under Drawing/Painting.

    Adding one to an item whose `max_sub_selections` is unset would produce a
    list nobody may choose from, so that is refused rather than silently
    accepted -- it is the sort of thing found by a delegate at midnight.
    """
    name = (payload.get("name") or "").strip()
    if not name:
        raise catalog.ValidationError(["Give the option a name."])

    with database().tx(request_id=request_id(request)) as tx:
        loaded = catalog.load(tx)
        item = loaded["items_by_id"].get(item_id)
        if item is None:
            raise catalog.ValidationError(["There is no such catalog entry."])
        if not item.get("max_sub_selections"):
            raise catalog.ValidationError([
                f"{item['name']} does not take sub-choices. Set how many may be "
                "picked first, then add them."])

        existing = [o for o in loaded["options"] if o["item_id"] == item_id]
        order = max([o["sort_order"] for o in existing] or [0]) + 10
        option_id = tx.insert("catalog.option_create", (item_id, name, order))
        tx.audit("catalog.update",
                 f"{principal.display_name} added the option {name} to "
                 f"{item['name']}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="catalog_item", entity_id=item_id)
        catalog.invalidate()
    return {"ok": True, "id": option_id}


@app.put("/admin/catalog/options/{option_id}")
def put_catalog_option(option_id: int, request: Request, payload: dict = Body(...),
                       principal: auth.Principal = guard("admin.catalog.option.put",
                                                         "*", school_rule="any",
                                                         writes=True)):
    """Rename an option, reorder it, or switch it off.

    SWITCHED OFF, NEVER DELETED. A delegate may already have chosen it, and
    deleting the row would either fail on the foreign key or take their choice
    with it. Inactive means "not offered from now on", which is what retiring a
    medium actually means.
    """
    with database().tx(request_id=request_id(request)) as tx:
        loaded = catalog.load(tx)
        option = next((o for o in loaded["options"] if o["id"] == option_id), None)
        if option is None:
            raise catalog.ValidationError(["There is no such option."])

        tx.run("catalog.option_update", (
            (payload.get("name") or option["name"]).strip(),
            payload.get("sort_order", option["sort_order"]),
            1 if payload.get("active", option["active"]) else 0,
            option_id))
        tx.audit("catalog.update",
                 f"{principal.display_name} updated the option "
                 f"{payload.get('name', option['name'])}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="catalog_item", entity_id=option["item_id"],
                 changed_fields=sorted(payload.keys()))
        catalog.invalidate()
    return {"ok": True}


@app.put("/admin/catalog/items/{item_id}")
def put_catalog_item(item_id: int, request: Request, payload: dict = Body(...),
                     principal: auth.Principal = guard("admin.catalog.put", "*",
                                                       school_rule="any",
                                                       writes=True)):
    with database().tx(request_id=request_id(request)) as tx:
        item = catalog.load(tx)["items_by_id"].get(item_id)
        if item is None:
            raise catalog.ValidationError(["There is no such catalog entry."])
        tx.run("catalog.item_update", (
            payload.get("name", item["name"]),
            payload.get("description", item["description"]),
            _csv(payload.get("eligible_latin_levels", item["eligible_latin_levels"])),
            payload.get("registration_scope", item["registration_scope"]),
            payload.get("max_sub_selections", item["max_sub_selections"]),
            payload.get("min_latin_knowledge", item.get("min_latin_knowledge")),
            payload.get("sort_order", item["sort_order"]),
            1 if payload.get("active", item["active"]) else 0,
            item_id))
        tx.audit("catalog.update",
                 f"{principal.display_name} updated the catalog entry "
                 f"{payload.get('name', item['name'])}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="catalog_item", entity_id=item_id,
                 changed_fields=sorted(payload.keys()))
        catalog.invalidate()
    return {"ok": True}


def _csv(value) -> str | None:
    if value in (None, "", []):
        return None
    if isinstance(value, str):
        return value
    return ",".join(str(v) for v in value)


@app.get("/admin/announcements")
def list_announcements(principal: auth.Principal = guard("admin.announcements.list",
                                                         "*", "board", school_rule="any")):
    with database().read() as tx:
        return {"announcements": [dict(r) for r in tx.all("announcements.all")]}


@app.post("/admin/announcements")
def create_announcement(request: Request, payload: dict = Body(...),
                        principal: auth.Principal = guard("admin.announcements.create",
                                                          "*", "board", school_rule="any",
                                                          writes=True)):
    """A banner on every page, without touching code.

    `ends_at` arrives as a plain California date and becomes the end of that
    day, the same as every other deadline here -- nobody hand-types a UTC
    instant. See clock.py for why that matters.
    """
    body = (payload.get("body_md") or "").strip()
    if not body:
        raise catalog.ValidationError(["Write the announcement first."])

    ends_at = payload.get("ends_at") or None
    if ends_at:
        try:
            ends_at = clock.end_of_day_utc(ends_at)
        except Exception:
            raise catalog.ValidationError(
                ["That is not a date the announcement can end on."])

    with database().tx(request_id=request_id(request)) as tx:
        announcement_id = tx.insert("announcements.create", (
            body, payload.get("level") or "info",
            1 if payload.get("active", True) else 0,
            payload.get("starts_at"), ends_at,
            principal.person_id, clock.now_iso()))
        tx.audit("announcement.update",
                 f"{principal.display_name} published an announcement.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="announcement", entity_id=announcement_id)
    return {"ok": True, "id": announcement_id}


@app.post("/admin/announcements/{announcement_id}/active")
def set_announcement_active(announcement_id: int, request: Request,
                            payload: dict = Body(...),
                            principal: auth.Principal = guard(
                                "admin.announcements.set_active", "*", "board",
                                school_rule="any", writes=True)):
    """Take a banner down, or put one back up.

    Not a delete. An announcement is a thing that was shown to everybody at the
    convention, and the audit log refers to it by id; removing the row would
    leave entries pointing at nothing. Taking it down is the action people
    actually want, and it is reversible -- which matters at 8am on a Saturday
    when somebody pulls the wrong one.
    """
    active = 1 if payload.get("active") else 0
    with database().tx(request_id=request_id(request)) as tx:
        changed = tx.run("announcements.set_active", (active, announcement_id))
        if not changed:
            raise auth.ForbiddenError("no such announcement")
        tx.audit("announcement.update",
                 f"{principal.display_name} "
                 f"{'put an announcement back up' if active else 'took an announcement down'}.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="announcement", entity_id=announcement_id)
    return {"ok": True, "active": bool(active)}


@app.get("/admin/roles")
def list_roles(principal: auth.Principal = guard("admin.roles.list", "*",
                                                 school_rule="any")):
    with database().read() as tx:
        return {"roles": [dict(r) for r in tx.all("roles.all")]}


@app.post("/admin/roles")
def create_role(request: Request, payload: dict = Body(...),
                principal: auth.Principal = guard("admin.roles.create", "*",
                                                  school_rule="any", writes=True)):
    """Any combination of scopes, so a future chair is provisioned without a deploy."""
    key = (payload.get("key") or "").strip().lower().replace(" ", "_")
    name = (payload.get("name") or "").strip()
    scopes = payload.get("scopes") or []
    if not key or not name or not scopes or not set(scopes) <= auth.ALL_SCOPES:
        raise catalog.ValidationError(
            ["Give the role a key, a name, and at least one valid scope."])

    with database().tx(request_id=request_id(request)) as tx:
        role_id = tx.insert("roles.create", (key, name, payload.get("description"),
                                             clock.now_iso()))
        for scope in scopes:
            tx.run("roles.add_scope", (role_id, scope))
        tx.audit("role.create",
                 f"{principal.display_name} created the role {name} "
                 f"({', '.join(sorted(scopes))}).",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 entity_type="role", entity_id=role_id)
    return {"ok": True, "id": role_id}


@app.get("/admin/board")
def list_board(principal: auth.Principal = guard("admin.board.list", "*",
                                                 school_rule="any")):
    """Everyone who holds a role beyond delegate or chapter leader.

    This is the list a president needs when a chair changes in October: who has
    what, in one place, without knowing which chapter each person is filed
    under.
    """
    with database().read() as tx:
        return {"people": [dict(r) for r in tx.all("admin.board_members")]}


@app.post("/admin/board")
def add_board_member(request: Request, payload: dict = Body(...),
                     principal: auth.Principal = guard("admin.board.add", "*",
                                                       school_rule="any",
                                                       writes=True)):
    """A new board member who is not on any roster yet: the first job of a new
    convention year, from /_admin/ after the President sign-in.

    Usually a student at a host chapter. They get a login token (returned
    ONCE), their roles, a title, and the address their sign-in codes go to --
    which they cannot change themselves (chairs never can).
    """
    first = " ".join(str(payload.get("first_name") or "").split())
    last = " ".join(str(payload.get("last_name") or "").split())
    person_type = "adult" if payload.get("person_type") == "adult" else "delegate"
    role_keys = [k for k in (payload.get("roles") or []) if isinstance(k, str)]
    title = " ".join(str(payload.get("board_title") or "").split()) or None
    email = twofactor.normalize_email(payload.get("email"))
    problems = []
    if not (first and last):
        problems.append("Give a first and last name.")
    if not role_keys:
        problems.append("Choose at least one role.")
    if not twofactor.valid_email(email):
        problems.append("Give the email their sign-in codes go to.")
    if problems:
        raise catalog.ValidationError(problems)

    now = clock.now_iso()
    with database().tx(request_id=request_id(request)) as tx:
        school = dict(tx.one("schools.get", (int(payload.get("school_id") or 0),)) or {})
        if not school:
            raise catalog.ValidationError(["Choose their chapter."])
        roles = []
        for key in role_keys:
            role = tx.one("roles.by_key", (key,))
            if role is None:
                raise catalog.ValidationError([f"There is no role called {key}."])
            roles.append(role)
        created = roster._insert_person(tx, school, {
            "person_type": person_type,
            "adult_type": "other" if person_type == "adult" else None,
            "first_name": first, "last_name": last,
        }, now)
        for role in roles:
            tx.run("people.grant_role",
                   (created["id"], role["id"], principal.person_id, now))
        if title:
            tx.run("people.set_board_title", (title, now, created["id"]))
        try:
            twofactor.set_login_email(tx, created["id"], email)
        except catalog.ValidationError:
            raise catalog.ValidationError([
                "A student can have a sign-in email only with a convention "
                "role (registration, academics, awards, logistics, ...)."])
        tx.audit("person.create",
                 f"{principal.display_name} added {first} {last} to the board "
                 f"({', '.join(r['name'] for r in roles)}).",
                 school_id=school["id"], entity_type="person",
                 entity_id=created["id"], **_actor(principal))
        stats.recompute(tx, school["id"], settings=settings.fee_settings(tx))
    return {"id": created["id"], "first_name": first, "last_name": last,
            "code": created["code"], "email": email}


@app.patch("/admin/people/{person_id}/name")
def rename_person(person_id: int, request: Request, payload: dict = Body(...),
                  principal: auth.Principal = guard("admin.people.rename", "*",
                                                    school_rule="any",
                                                    writes=True)):
    """Correct a board member's name or title.

    A sponsor can already do this for their own chapter. This is the same
    action for the people who belong to no chapter -- and for the ones whose
    name was typed by somebody else at provisioning time.
    """
    first = (payload.get("first_name") or "").strip()
    last = (payload.get("last_name") or "").strip()
    if not first or not last:
        raise catalog.ValidationError(["A first and last name are both needed."])

    with database().tx(request_id=request_id(request)) as tx:
        person = tx.one("people.get", (person_id,))
        if person is None:
            raise auth.ForbiddenError("no such person")

        before = f"{person['first_name']} {person['last_name']}"
        # `board_title`, not `adult_type_other`: almost everybody on the board
        # is a delegate, and adult_type_other is an adult-only column that
        # means something else entirely. See migration 011.
        title = payload.get("board_title")
        title = title.strip() if isinstance(title, str) else person["board_title"]

        tx.run("people.rename", (
            first, (payload.get("middle_name") or "").strip() or None, last,
            title or None, clock.now_iso(), person_id))

        after = f"{first} {last}"
        tx.audit("person.update",
                 f"{principal.display_name} renamed {before} to {after}."
                 if before != after
                 else f"{principal.display_name} updated {after}'s title.",
                 school_id=person["school_id"],
                 entity_type="person", entity_id=person_id,
                 changed_fields=["first_name", "middle_name", "last_name",
                                 "board_title"])
    return {"ok": True, "name": after}


@app.post("/admin/people/{person_id}/roles")
def grant_role(person_id: int, request: Request, payload: dict = Body(...),
               principal: auth.Principal = guard("admin.people.roles", "*",
                                                 school_rule="any", writes=True)):
    role_key = payload.get("role_key")
    grant = bool(payload.get("granted", True))
    with database().tx(request_id=request_id(request)) as tx:
        person = dict(tx.one("people.get", (person_id,)) or {})
        role = tx.one("roles.by_key", (role_key,))
        if not person or role is None:
            raise catalog.ValidationError(["No such person or role."])
        name = f"{person['first_name']} {person['last_name']}".strip()
        if grant:
            tx.run("people.grant_role",
                   (person_id, role["id"], principal.person_id, clock.now_iso()))
            tx.audit("role.grant",
                     f"{principal.display_name} granted {name} the role {role['name']}.",
                     actor_person_id=principal.person_id,
                     impersonator_person_id=principal.impersonator_person_id,
                     school_id=person["school_id"], entity_type="person",
                     entity_id=person_id)
        else:
            tx.run("people.revoke_role", (person_id, role["id"]))
            tx.audit("role.revoke",
                     f"{principal.display_name} removed the role {role['name']} "
                     f"from {name}.",
                     actor_person_id=principal.person_id,
                     impersonator_person_id=principal.impersonator_person_id,
                     school_id=person["school_id"], entity_type="person",
                     entity_id=person_id)
        tx.run("auth.session_revoke_all_for_person", (clock.now_iso(), person_id))
    return {"ok": True}


@app.get("/admin/people")
def search_people(school_id: int = Query(...),
                  principal: auth.Principal = guard("admin.people.search", "*",
                                                    school_rule="any")):
    with database().read() as tx:
        return {"people": [dict(r) for r in tx.all("admin.people_search", (school_id,))]}


@app.get("/admin/warm")
def get_warm(principal: auth.Principal = guard("admin.warm.get", "*",
                                               school_rule="any")):
    with database().read() as tx:
        warm_until = settings.get_datetime(tx, "ops.warm_until")

    # THE CONNECTION COUNTERS RIDE ALONG HERE because this is the page an
    # operator already opens to ask "why is the site slow". They are this
    # container's, since the request was answered by one container: a number
    # that looks wrong is a reason to look at more than one, not a fault.
    return {"warm_until": warm_until, "warm_now": not clock.is_past(warm_until)
            if warm_until else False,
            "connections": database().stats()}


@app.put("/admin/warm")
def set_warm(request: Request, payload: dict = Body(...),
             principal: auth.Principal = guard("admin.warm.put", "*",
                                               school_rule="any", writes=True)):
    """Set how long containers stay warm.

    The DATABASE is the source of truth, not the Modal API: deploying resets the
    autoscaler to whatever is in code, so a one-shot button press would be
    silently undone by the first hotfix during convention. A cron reconciles
    reality to this value every five minutes.
    """
    hours = float(payload.get("hours") or 0)
    value = clock.plus_hours(hours) if hours > 0 else ""
    with database().tx(request_id=request_id(request)) as tx:
        tx.run("settings.update", (value, clock.now_iso(), principal.person_id,
                                   "ops.warm_until"))
        tx.audit("warm.set",
                 f"{principal.display_name} asked for warm containers for the "
                 f"next {hours:g} hours." if hours > 0 else
                 f"{principal.display_name} turned off warm containers.",
                 actor_person_id=principal.person_id,
                 impersonator_person_id=principal.impersonator_person_id,
                 changed_fields=["ops.warm_until"])
        settings.invalidate()
    return {"ok": True, "warm_until": value}


@app.post("/admin/export")
def export(payload: dict = Body(default={}),
           principal: auth.Principal = guard("admin.export", "*",
                                             school_rule="any")):
    """Export the database and hand the file straight back as a download.

    Runs INLINE rather than spawning the fat worker: the SQL writer needs
    nothing beyond the standard library and openpyxl is pure Python, so an
    export arrives immediately instead of waiting on a cold container. The same
    code is `backend/workers/export.py`, which also runs standalone in a Colab
    given a `.db` file -- that is the fallback every other fallback rests on.

    Writing exports to Drive is a separate concern that goes through the Apps
    Script puppet. This path deliberately does not need it: an admin who can
    reach this endpoint can always get a file out, even with Drive unavailable.
    """
    import tempfile

    from .workers import export as exporter

    fmt = (payload.get("format") or "sql").lower()
    if fmt not in ("sql", "xlsx"):
        raise catalog.ValidationError(["Choose either sql or xlsx."])
    anonymized = bool(payload.get("anonymized"))

    with tempfile.TemporaryDirectory() as work:
        source = _local_database_copy(work)
        conn = exporter.open_db(source)
        try:
            writer = exporter.export_sql if fmt == "sql" else exporter.export_xlsx
            path = writer(conn, __import__("pathlib").Path(work), anonymized)
            body = path.read_bytes()
            name = path.name
        finally:
            conn.close()

    with database().tx() as tx:
        tx.audit(
            "export.run",
            f"{principal.display_name} exported the database as "
            f"{'an anonymised' if anonymized else 'a full'} {fmt.upper()} file.",
            actor_person_id=principal.person_id,
            impersonator_person_id=principal.impersonator_person_id,
        )

    media = ("application/sql" if fmt == "sql"
             else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    from fastapi.responses import Response
    return Response(content=body, media_type=media, headers={
        "Content-Disposition": f'attachment; filename="{name}"',
        # A full export carries names and guardian phone numbers. Nothing
        # should keep a copy of it lying around.
        "Cache-Control": "no-store",
    })


def _local_database_copy(work: str) -> str:
    from .lib import backup
    return backup.local_database_copy(work)


# ---------------------------------------------------------------------------
# Backups (lib/backup.py) and the post-convention deletion (lib/retention.py)
# ---------------------------------------------------------------------------

@app.get("/admin/backups")
def list_backups(principal: auth.Principal = guard("admin.backups", "*",
                                                   school_rule="any")):
    """The backups in Drive, newest first, and when the last one was taken."""
    from .lib import backup
    with database().read() as tx:
        last = settings.get(tx, "backup.last_at")
        keep = settings.get_int(tx, "backup.keep_days", 10)
        root = settings.get(tx, "drive.contests_root")
    try:
        client = drive.client("Backups")
        rows = backup.listing(client, backup.folder_id(client, root))
        error = None
    except drive.DriveUnavailable as problem:
        rows, error = [], str(problem)
    return {"last_at": last or None, "keep_days": keep, "backups": rows,
            "error": error}


@app.post("/admin/backups")
def backup_now(principal: auth.Principal = guard("admin.backups.run", "*",
                                                 school_rule="any", writes=True)):
    from .lib import backup
    try:
        return backup.run(database(), actor_person_id=principal.person_id,
                          reason=f"by {principal.display_name}")
    except drive.DriveUnavailable as problem:
        raise catalog.ValidationError([str(problem)])


@app.get("/admin/retention")
def retention_status(principal: auth.Principal = guard("admin.retention", "*",
                                                       school_rule="any")):
    from .lib import retention
    with database().read() as tx:
        return retention.status(tx)


@app.post("/admin/retention")
def retention_run(payload: dict = Body(...),
                  principal: auth.Principal = guard("admin.retention.run", "*",
                                                    school_rule="any", writes=True)):
    """The deletion. Needs `confirm: "DELETE"`. On Modal it runs as its own
    job (it may take minutes); elsewhere, inline."""
    from .lib import retention
    if str(payload.get("confirm") or "").strip() != retention.CONFIRM:
        raise catalog.ValidationError([f"Type {retention.CONFIRM} to confirm."])
    with database().read() as tx:
        state = retention.status(tx)
    if not state["can_run"]:
        raise catalog.ValidationError([
            "Already done." if state["purged_at"] else
            "This opens the day after the convention ends."])
    if os.environ.get("MODAL_TASK_ID"):
        import modal
        modal.Function.from_name("cajcl-2027", "close_convention").spawn(
            principal.person_id)
        return {"started": True}
    try:
        return {"started": True, "report": retention.run(database(), principal.person_id)}
    except ValueError as problem:
        raise catalog.ValidationError([str(problem)])


@app.get("/admin/usage")
def usage(principal: auth.Principal = guard("admin.usage", "*",
                                            school_rule="any")):
    """Current Turso usage, so quota drift is visible before it is an outage.

    Exceeding a read quota returns BLOCKED and the database stops answering --
    a state no amount of money resolves during convention. This page is the
    early warning.

    Degrades honestly: without a platform token it says what is missing and
    where to look instead, rather than showing zeros that read as "plenty of
    room".
    """
    token = os.environ.get("TURSO_PLATFORM_TOKEN")
    org = os.environ.get("TURSO_ORG")
    db_name = os.environ.get("TURSO_DB_NAME")

    if not (token and org and db_name):
        return {
            "configured": False,
            "message": "Turso usage is not wired up. Set TURSO_PLATFORM_TOKEN, "
                       "TURSO_ORG and TURSO_DB_NAME in Modal Secrets, or read "
                       "the figures on the Turso dashboard.",
            "dashboard": "https://turso.tech/app",
            "free_tier": {"rows_read": 500_000_000, "rows_written": 10_000_000,
                          "storage_bytes": 5 * 1024 ** 3},
        }

    import urllib.error
    import urllib.request

    url = (f"https://api.turso.tech/v1/organizations/{org}"
           f"/databases/{db_name}/usage")
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        # Never let the usage page take the site down with it.
        return {"configured": True, "error": f"Could not reach Turso: {error}",
                "dashboard": "https://turso.tech/app"}

    used = (body.get("database", {}) or {}).get("usage", {}) or {}
    reads = used.get("rows_read", 0)
    writes = used.get("rows_written", 0)
    storage = used.get("storage_bytes", 0)
    return {
        "configured": True,
        "rows_read": reads,
        "rows_written": writes,
        "storage_bytes": storage,
        "percent": {
            "rows_read": round(reads / 500_000_000 * 100, 2),
            "rows_written": round(writes / 10_000_000 * 100, 2),
            "storage": round(storage / (5 * 1024 ** 3) * 100, 2),
        },
    }


@app.post("/admin/demo/reset")
def reset_demo(request: Request,
               principal: auth.Principal = guard("admin.demo.reset", "*",
                                                 school_rule="any", writes=True)):
    """Rebuild the demonstration data from scratch.

    Behind scope '*' so a presentation can be rerun cleanly if something goes
    wrong mid-demo. Refuses outright unless the database is already flagged as
    demonstration data -- this drops every table, and doing that to a live
    convention because someone clicked the wrong button is unrecoverable.
    """
    with database().read() as tx:
        if not settings.get_bool(tx, "ops.demo_mode"):
            raise auth.ForbiddenError(
                "This database is not marked as demonstration data, so the "
                "reset is disabled. Turn on ops.demo_mode first if you really "
                "mean to erase everything.")

    import scripts.seed as seed_script

    db = database()
    # The Drive side first, while the database still knows where it is: every
    # chapter's forms folder and every backup go to the Drive trash.
    cleared = {"forms_folders": 0, "backups": 0}
    try:
        cleared["forms_folders"] = formsfolder.trash_all(db)
    except Exception as error:                     # noqa: BLE001
        print(f"[demo reset] forms folders: {error!r}", file=sys.stderr)
    try:
        from .lib import backup
        with db.read() as tx:
            root = settings.get(tx, "drive.contests_root")
        client = drive.client("Backups")
        cleared["backups"] = backup.prune(client, backup.folder_id(client, root), 0,
                                          everything_before="9999")
    except Exception as error:                     # noqa: BLE001
        print(f"[demo reset] backups: {error!r}", file=sys.stderr)
    seed_script.wipe(db)
    seed_script.migrate(db)
    settings.invalidate()
    catalog.invalidate()
    codes_issued = seed_script.Seeder(db).run()
    return {"ok": True, "codes": codes_issued, "cleared": cleared}


# ===========================================================================
# Print -- one HTML template per document, served as a print view and fed to
# WeasyPrint for the PDF. One layout, two renderers.
# ===========================================================================

@app.post("/sponsor/packet.pdf")
def packet_pdf(request: Request, payload: dict = Body(...),
               principal: auth.Principal = guard("sponsor.packet.pdf",
                                                 "sponsor", "registration")):
    """The packet as a PDF, rendered from the same HTML the print view serves.

    SLOW ON PURPOSE, AND SAY SO. WeasyPrint needs Pango and Cairo, which live
    on a second, heavier Modal image that only cold-starts when somebody asks
    for a PDF -- thirty seconds or more the first time. Putting it on the web
    image would make every delegate on a phone pay for it.

    The print view is the fast path and produces the same document. This is for
    somebody who wants a file to keep or to email.

    Codes come in the body, as they do for the HTML version, because a stored
    code is an HMAC and cannot be read back. Without them every sheet prints
    blocks -- which is what this path did before it had a caller.
    """
    raw = payload.get("codes") or []
    if not isinstance(raw, list):
        raise catalog.ValidationError(["That is not a list of codes."])
    if len(raw) > 200:
        raise catalog.ValidationError(["That is too many sheets at once."])

    codes: dict[int, str] = {}
    for entry in raw:
        if not isinstance(entry, dict):
            raise catalog.ValidationError(["That is not a list of codes."])
        try:
            codes[int(entry.get("person_id"))] = str(entry.get("code") or "")
        except (TypeError, ValueError):
            raise catalog.ValidationError(["That is not a list of codes."])

    with database().read() as tx:
        school = _school_of(tx, principal, payload.get("school_id"))
        for person_id in codes:
            auth.require_person_in_scope(tx, principal, person_id)

    try:
        import modal

        renderer = modal.Function.from_name("cajcl-2027", "render_pdf")
        pdf = renderer.remote(document="packet", school_id=school["id"],
                              codes={str(k): v for k, v in codes.items()})
    except Exception as error:
        # Never take the page down for this. The print view is right there and
        # produces the same document.
        raise catalog.ValidationError([
            f"The PDF renderer did not answer ({error}). Use Print instead — "
            "it is the same document."])

    name = school["name"].replace(" ", "-").lower()
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition":
                             f'attachment; filename="packet-{name}.pdf"'})


@app.post("/sponsor/packet", response_class=HTMLResponse)
def packet_with_codes(request: Request, payload: dict = Body(...),
                      principal: auth.Principal = guard("sponsor.packet.print",
                                                        "sponsor", "registration")):
    """The packet, printed with codes that were minted seconds ago.

    THE ONLY WAY TO PRODUCE A SHEET SOMEBODY CAN USE. Codes are stored as an
    HMAC and cannot be read back, so the GET above prints blocks -- correct for
    a preview, useless for the packet a sponsor is about to hand out. Whoever
    just minted a code holds the only readable copy, and posts it back here to
    have it typeset.

    A POST, not a GET, for one reason: the codes are in the BODY. In a query
    string they would be in the browser's history, in the referrer of anything
    the printed page links to, and in every access log between here and Modal.

    Nothing is stored. The codes are read, rendered, and dropped; this endpoint
    does not open a write transaction and writes no audit entry, because
    printing is not a change to anything.
    """
    # A LIST, not a map keyed by id. The printed stack comes out in the order
    # given, which is the order the sponsor is holding on screen, and a JSON
    # object would not have preserved it.
    raw = payload.get("codes") or []
    if not isinstance(raw, list) or not raw:
        raise catalog.ValidationError(["There are no codes to print."])
    if len(raw) > 200:
        raise catalog.ValidationError(["That is too many sheets at once."])

    order: list[int] = []
    codes: dict[int, str] = {}
    for entry in raw:
        if not isinstance(entry, dict):
            raise catalog.ValidationError(["That is not a list of codes."])
        try:
            person_id = int(entry.get("person_id"))
        except (TypeError, ValueError):
            raise catalog.ValidationError(["That is not a list of codes."])
        order.append(person_id)
        codes[person_id] = str(entry.get("code") or "")

    with database().read() as tx:
        # The school first. A sponsor naming somebody else's chapter is refused
        # here, before any of the ids below are looked at.
        school = _school_of(tx, principal, payload.get("school_id"))
        for person_id in order:
            auth.require_person_in_scope(tx, principal, person_id)
        return HTMLResponse(printing.render_packet(
            tx, school, only_people=order, codes=codes))


@app.get("/sponsor/packet", response_class=HTMLResponse)
def packet(school_id: int | None = Query(default=None),
           person_id: int | None = Query(default=None),
           person_ids: str | None = Query(default=None),
           principal: auth.Principal = guard("sponsor.packet", "sponsor",
                                             "registration")):
    """The printable packet, one attendee's sheet, or a chosen few.

    `person_ids` is the reprint after a selective code reissue: exactly the
    sheets that just changed, and nothing else. Printing the whole packet to
    hand out three new sheets is how a sponsor ends up with two versions of the
    same page in circulation.
    """
    chosen: list[int] | None = None
    if person_ids:
        try:
            chosen = [int(part) for part in person_ids.split(",") if part.strip()]
        except ValueError:
            raise catalog.ValidationError(["That is not a list of people."])
        if not chosen or len(chosen) > 200:
            raise catalog.ValidationError(["Choose between one and 200 people."])

    with database().read() as tx:
        school = _school_of(tx, principal, school_id)
        for one in ([person_id] if person_id is not None else []) + (chosen or []):
            auth.require_person_in_scope(tx, principal, one)
        return HTMLResponse(printing.render_packet(
            tx, school, only_person=person_id, only_people=chosen))


@app.post("/sponsor/join-sheet.pdf")
def join_sheet_pdf(payload: dict = Body(default={}),
                   principal: auth.Principal = guard("sponsor.join_sheet.pdf",
                                                     "sponsor", "registration")):
    """The join sheet as a PDF, for a chair to attach to the welcome email.
    Same slow renderer as the packet PDF; the print view is the fast path."""
    with database().read() as tx:
        school = _school_of(tx, principal, payload.get("school_id"))
    try:
        import modal

        renderer = modal.Function.from_name("cajcl-2027", "render_pdf")
        pdf = renderer.remote(document="join_sheet", school_id=school["id"])
    except Exception as error:
        raise catalog.ValidationError([
            f"The PDF renderer did not answer ({error}). Use Print instead and "
            "choose Save as PDF — it is the same page."])
    name = school["name"].replace(" ", "-").lower()
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition":
                             f'attachment; filename="join-sheet-{name}.pdf"'})


@app.get("/sponsor/join-sheet", response_class=HTMLResponse)
def join_sheet(school_id: int | None = Query(default=None),
               principal: auth.Principal = guard("sponsor.join_sheet", "sponsor",
                                                 "registration")):
    """The one-page handout carrying the chapter's join code, to print in bulk.

    The same on every copy and personal to nobody, so unlike the access sheets
    it needs no codes passed in and is a plain GET.
    """
    with database().read() as tx:
        school = _school_of(tx, principal, school_id)
        return HTMLResponse(printing.render_join_sheet(tx, school))


@app.get("/admin/academics/item/{item_id}/sheet", response_class=HTMLResponse)
def academics_sheet(item_id: int,
                    principal: auth.Principal = guard("admin.academics.sheet",
                                                      "academics", "awards",
                                                      school_rule="any")):
    """A proctor's sign-in sheet for one item. Printed and carried into a room."""
    with database().read() as tx:
        item = tx.one("academics.item", (item_id,))
        if item is None:
            raise auth.ForbiddenError("no such item")
        people = [dict(r) for r in tx.all("academics.item_people", (item_id,))]
        return HTMLResponse(printing.render_signin_sheet(tx, dict(item), people))


@app.get("/sponsor/invoice.html", response_class=HTMLResponse)
def invoice_html(school_id: int | None = Query(default=None),
                 principal: auth.Principal = guard("sponsor.invoice.html", "sponsor",
                                                   "registration")):
    with database().read() as tx:
        school = _school_of(tx, principal, school_id)
        return HTMLResponse(printing.render_invoice(tx, school))


@app.get("/health")
def health():
    """Cheap liveness check. Touches no table."""
    return {"ok": True, "service": "cajcl-2027",
            "env": os.environ.get("CAJCL_ENV", "development")}


# ===========================================================================
# Certamen practice arena (certamen/, the React app in certamen-bot/)
# ===========================================================================
#
# A page of the site, behind the site's own sign-in. Open to APPROVED delegates
# whose activity sheet is in -- a small reward for finishing it. Every correct
# tossup is one point for the delegate's chapter, once per question per
# person; the leaderboard ranks chapters. The questions live in their own
# database (lib/certamen_db.py); answers are checked HERE, so the browser is
# never sent an answer before it has answered.

def _arena_player(tx, principal: auth.Principal) -> dict:
    person = dict(tx.one("people.get", (principal.person_id,)) or {})
    if person.get("person_type") != "delegate":
        raise auth.ForbiddenError("The Certamen arena is for delegates.")
    if person.get("approval") != "approved" or person.get("status") != "active":
        raise catalog.ValidationError([
            "The arena opens once your sponsor has approved you."])
    own = tx.one("forms.own_completeness", (principal.person_id,))
    if not (own and own["form_done"]):
        raise catalog.ValidationError([
            "Finish your Student Activity Sheet first; the arena opens when it "
            "is submitted."])
    return person


@app.get("/me/certamen")
def arena_home(principal: auth.Principal = guard("me.certamen", "delegate")):
    """Can I play, my score, and the chapter standings."""
    from backend.lib import certamen_db
    with database().read() as tx:
        try:
            person = _arena_player(tx, principal)
            reason = None
        except (auth.ForbiddenError, catalog.ValidationError) as error:
            person = dict(tx.one("people.get", (principal.person_id,)) or {})
            reason = (error.errors[0] if isinstance(error, catalog.ValidationError)
                      and error.errors else str(error))
        names = {r["id"]: r["name"] for r in tx.all("schools.list")}
    totals = certamen_db.chapter_totals()
    board = sorted(
        ({"school_id": r["school_id"], "chapter": names.get(r["school_id"]),
          "correct": r["correct"] or 0, "players": r["players"] or 0,
          "per_player": round((r["correct"] or 0) / r["players"], 1) if r["players"] else 0}
         for r in totals if r["school_id"] in names),
        key=lambda row: (-row["correct"], row["chapter"] or ""))
    for rank, row in enumerate(board, 1):
        row["rank"] = rank
    return {"can_play": reason is None, "reason": reason,
            "person_id": principal.person_id,
            "first_name": person.get("first_name"),
            "chapter": names.get(person.get("school_id")),
            "me": certamen_db.my_score(principal.person_id),
            "my_school_id": person.get("school_id"),
            "leaderboard": board}


@app.get("/me/certamen/question")
def arena_question(principal: auth.Principal = guard("me.certamen.question", "delegate")):
    """A random tossup from the whole bank: every subject and level, mixed."""
    from backend.lib import certamen_db
    with database().read() as tx:
        _arena_player(tx, principal)
    found = certamen_db.next_question()
    if found is None:
        raise catalog.ValidationError(["There are no questions like that yet."])
    return found


@app.post("/me/certamen/answer")
def arena_answer(payload: dict = Body(...),
                 principal: auth.Principal = guard("me.certamen.answer", "delegate",
                                                   writes=True)):
    """Check an answer. A blank answer is a pass. Returns the accepted answers."""
    from backend.lib import certamen_db
    with database().read() as tx:
        person = _arena_player(tx, principal)
    item = certamen_db.question(str(payload.get("question_id") or ""))
    if item is None:
        raise catalog.ValidationError(["That question no longer exists."])
    given = str(payload.get("answer") or "")[:200]
    correct = certamen_db.check_answer(given, item["answers"]) if given.strip() else False
    earned = certamen_db.record(principal.person_id, person["school_id"], item["id"],
                                correct, clock.now_iso())
    return {"correct": correct, "earned": earned, "answers": item["answers"],
            "explanation": item.get("explanation"),
            "me": certamen_db.my_score(principal.person_id)}
