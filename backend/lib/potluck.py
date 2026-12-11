"""The activities potluck: activities that need help, and which chapters
signed up to give it.

The endpoints in api.py do the authorization; this module holds the rules, so
the tests can reach them without HTTP:

    what an activity may be                 check_activity
    an activity as the pages receive it     view
    a chapter's sign-ups                    chapter_view
    saving a chapter's sign-ups             save_chapter
    writing the activity onto the schedule  sync_schedule
    erasing a person                        forget_person

A CHAPTER SIGN-UP (migration 008). The Convention Book lists "event potluck
sign-ups" among the chapter details a sponsor enters. A sponsor or chapter
leader ticks the activities their chapter will help with; there is nothing to
approve. The Activities Chair sees the chapters and their sponsors.

THE CAP COUNTS CHAPTERS. A full activity takes no new chapters; one already
signed up stays. `open = 0` also stops new sign-ups.

OVERLAPS ARE WARNINGS. Two picks that run at the same time come back as
warnings; they never block a save.

THE SCHEDULE FOLLOWS. An activity with a time is written onto the master
schedule by `sync_schedule`, in the same transaction as every change to it, as
a row marked source = 'potluck'. That is the activity itself, not who helps.
"""

from __future__ import annotations

import datetime as _dt

from . import clock, schedule
from .catalog import ValidationError

MAX_NAME = 80
MAX_DESCRIPTION = 1000
MAX_LOCATION = 120
MAX_CAPACITY = 500


def _clean(value) -> str:
    return " ".join(str(value or "").split())


# ---------------------------------------------------------------------------
# What an activity may be
# ---------------------------------------------------------------------------

def check_activity(payload: dict, current: dict | None = None) -> dict:
    """The columns for a new or edited activity. A field left out of an edit
    keeps its current value. The time is optional: an activity the chair has
    not scheduled yet has none, and is not on the master schedule."""
    current = current or {}
    errors: list[str] = []

    def given(key):
        return key in payload or key not in current

    name = _clean(payload.get("name", current.get("name")))
    if not name:
        errors.append("Give the activity a name, like “Face painting”.")
    elif len(name) > MAX_NAME:
        errors.append(f"Keep the name under {MAX_NAME} characters.")

    description = (str(payload.get("description") or "").strip()
                   if given("description") else current.get("description") or "")
    if len(description) > MAX_DESCRIPTION:
        errors.append(f"Keep the description under {MAX_DESCRIPTION} characters.")

    location = (_clean(payload.get("location"))
                if given("location") else current.get("location") or "")
    if len(location) > MAX_LOCATION:
        errors.append(f"Keep the location under {MAX_LOCATION} characters.")

    capacity = current.get("capacity")
    if "capacity" in payload:
        raw = payload.get("capacity")
        if raw in (None, ""):
            capacity = None
        else:
            try:
                capacity = int(raw)
                if isinstance(raw, bool) or str(raw).strip() != str(capacity):
                    raise ValueError
            except (ValueError, TypeError):
                capacity = None
                errors.append("Give the number of chapters as a whole number, "
                              "or leave it empty for no limit.")
            else:
                if not 1 <= capacity <= MAX_CAPACITY:
                    errors.append(f"Chapters wanted must be between 1 and {MAX_CAPACITY}.")

    is_open = (bool(payload.get("open")) if "open" in payload
               else bool(current.get("open", True)))

    sort_order = current.get("sort_order", 0)
    if "sort_order" in payload:
        try:
            sort_order = int(payload["sort_order"])
        except (ValueError, TypeError):
            errors.append("The order has to be a number.")

    starts_at = ends_at = None
    try:
        starts_at, ends_at = schedule.parse_span(payload, current, require_start=False)
    except ValidationError as error:
        errors.extend(error.errors)

    if errors:
        raise ValidationError(errors)
    return {"name": name, "description": description or None,
            "location": location or None, "starts_at": starts_at,
            "ends_at": ends_at, "capacity": capacity,
            "open": 1 if is_open else 0, "sort_order": sort_order}


def view(row, *, status: str | None = None) -> dict:
    """An activity as the pages receive it. `status` is "signed_up" when the
    viewer's chapter is, else None."""
    capacity = row["capacity"]
    taken = row["taken"] if "taken" in row.keys() else 0
    return {
        "id": row["id"], "name": row["name"],
        "description": row["description"], "location": row["location"],
        **schedule.when(row["starts_at"], row["ends_at"]),
        "capacity": capacity, "taken": taken,
        "spots_left": None if capacity is None else max(capacity - taken, 0),
        "open": bool(row["open"]), "status": status,
    }


# ---------------------------------------------------------------------------
# A chapter's sign-ups
# ---------------------------------------------------------------------------

def chapter_view(tx, school_id: int) -> dict:
    """Every open activity, plus any closed one the chapter already signed up
    for, each saying whether the chapter is signed up."""
    mine = {r["activity_id"] for r in tx.all("potluck.signups_for_school", (school_id,))}
    activities = [view(r, status="signed_up" if r["id"] in mine else None)
                  for r in tx.all("potluck.activities")
                  if r["open"] or r["id"] in mine]
    return {"activities": activities,
            "selected": [a["id"] for a in activities if a["id"] in mine]}


# ---------------------------------------------------------------------------
# Saving
# ---------------------------------------------------------------------------

def _span(row) -> tuple[_dt.datetime, _dt.datetime] | None:
    if not row["starts_at"]:
        return None
    start = clock.parse_iso(row["starts_at"])
    end = clock.parse_iso(row["ends_at"]) if row["ends_at"] else None
    # An activity with no end is a moment; give it a minute so two that start
    # together are seen to overlap.
    return start, end or start + _dt.timedelta(minutes=1)


def overlap_warnings(activities: list) -> list[str]:
    """One sentence for each pair of these that run at the same time.
    Back-to-back is not overlapping."""
    spans = [(a, _span(a)) for a in activities]
    spans = [(a, s) for a, s in spans if s]
    warnings = []
    for i, (first, (s1, e1)) in enumerate(spans):
        for second, (s2, e2) in spans[i + 1:]:
            if s1 < e2 and s2 < e1:
                warnings.append(f"“{first['name']}” and “{second['name']}” "
                                f"are at the same time.")
    return warnings


def save_chapter(tx, actor, school: dict, activity_ids, now: str) -> list[str]:
    """Make the chapter's sign-ups what was ticked. Returns warnings.

    Raises ValidationError for a sign-up that cannot be made: an activity that
    does not exist, has stopped taking chapters, or is full.
    """
    wanted = {int(i) for i in activity_ids}
    activities = {r["id"]: r for r in tx.all("potluck.activities")}
    current = {r["activity_id"]
               for r in tx.all("potluck.signups_for_school", (school["id"],))}

    for activity_id in wanted:
        if activity_id not in activities:
            raise ValidationError(["One of the activities you chose does not "
                                   "exist any more. Reload the page."])

    errors = []
    to_add = sorted(wanted - current)
    for activity_id in to_add:
        activity = activities[activity_id]
        if not activity["open"]:
            errors.append(f"“{activity['name']}” is not taking more chapters.")
        elif activity["capacity"] is not None and                 tx.one("potluck.taken", (activity_id, school["id"]))["n"] >= activity["capacity"]:
            errors.append(f"“{activity['name']}” already has all the chapters "
                          f"it needs.")
    if errors:
        raise ValidationError(errors)

    to_remove = sorted(current - wanted)
    for activity_id in to_add:
        tx.run("potluck.signup_add", (activity_id, school["id"], actor.person_id, now))
    for activity_id in to_remove:
        tx.run("potluck.signup_delete", (activity_id, school["id"]))

    if to_add or to_remove:
        names = ", ".join(activities[a]["name"] for a in sorted(wanted)) or "none"
        tx.audit(
            "potluck.update",
            f"{actor.display_name} saved {school['name']}'s activities potluck "
            f"sign-ups ({names}).",
            actor_person_id=actor.person_id,
            impersonator_person_id=actor.impersonator_person_id,
            school_id=school["id"], entity_type="school", entity_id=school["id"],
            changed_fields=["potluck"])

    return overlap_warnings([activities[a] for a in sorted(wanted)])


def forget_person(tx, person_id: int) -> None:
    """Redaction: their chapter's sign-ups stay, without their name on them."""
    tx.run("potluck.forget_signer", (person_id,))


# ---------------------------------------------------------------------------
# The master schedule
# ---------------------------------------------------------------------------

def sync_schedule(tx, activity_id: int, now: str) -> None:
    """Make the master schedule's row for this activity match it: add it when
    it gains a time, change it when it moves, remove it when it loses the time
    or is deleted. Idempotent, and quiet when nothing changed."""
    activity = tx.one("potluck.activity_get", (activity_id,))
    existing = tx.one("schedule.for_potluck", (activity_id,))

    if activity is None or not activity["starts_at"]:
        if existing is not None:
            tx.run("schedule.delete_for_potluck", (activity_id,))
        return

    wanted = (activity["name"], activity["description"], activity["location"],
              activity["starts_at"], activity["ends_at"])
    if existing is None:
        tx.run("schedule.sync_insert_potluck",
               (*wanted, f"potluck:{activity_id}", activity_id, now, now))
    elif (existing["title"], existing["description"], existing["location"],
          existing["starts_at"], existing["ends_at"]) != wanted:
        tx.run("schedule.sync_update_potluck", (*wanted, now, existing["id"]))
