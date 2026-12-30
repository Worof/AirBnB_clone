"""Saved plans: looking at them, changing them and sharing them."""
import copy
import json
import secrets
from datetime import date, timedelta
from flask import Blueprint, abort, redirect, render_template, request
from psycopg.types.json import Jsonb
from web import ai, catalog, db, lookup, security
from web.accounts import current_user, signed_in
from web.forms import as_date, as_ids, as_number
from web.planner import (RULES, TIMES, allowed_times, build_schedule, idea,
                         left_over, trip_title)
from web.stays import ics
from web.words import ai_rule, t

bp = Blueprint("trips", __name__)


def find_trip(trip_id):
    """Returns one of this person's plans, up to date."""
    ids = as_ids([trip_id])
    trip = ids and db.one("select * from trips where id = %s and "
                          "user_id = %s", (ids[0], current_user()["id"]))
    if not trip:
        abort(404)
    if "spare" not in trip["plan"]:
        complete(trip)
    return trip


def complete(trip):
    """Adds spare ideas and map positions to a plan from before those."""
    plan = trip["plan"]
    listed = {i["name"]: i for i in lookup.things_to_do(plan["town"])}
    if not listed:
        return
    used = set()
    for day in plan["days"]:
        for part in day["parts"]:
            used.add(part["name"])
            part["at"] = listed.get(part["name"], {}).get("at")
    for option in plan["options"]:
        place = catalog.find(option["id"])
        option["at"] = catalog.point(place) if place else None
    plan["spare"] = [idea(i, "", "Afternoon", 0) for n, i in listed.items()
                     if n not in used][:24]
    store(trip["id"], plan)


def store(trip_id, plan):
    """Saves a changed plan."""
    plan["spending"] = plan["guests"] * sum(
        part["cost"] for day in plan["days"] for part in day["parts"])
    db.run("update trips set plan = %s where id = %s",
           (Jsonb(plan), trip_id))


def show(trip, mine):
    """Shows a plan. Whether the places are still free is checked again."""
    plan = copy.deepcopy(trip["plan"])
    start, end = as_date(plan["check_in"]), as_date(plan["check_out"])
    for option in plan["options"]:
        place = catalog.find(option["id"])
        option["free"] = bool(
            place and place["status"] == "published" and
            start >= date.today() and
            not catalog.booked_nights(place["id"], start, end))
        if place:
            option["name"] = place["name"]
    best, trip["title"] = plan["options"][0], trip_title(plan)
    for number, day in enumerate(plan["days"]):
        day["day"] = as_date(day["date"])
        filled = {part["time"]: part for part in day["parts"]}
        day["slots"] = [(time, filled.get(time)) for time in
                        allowed_times(number, len(plan["days"]))
                        if mine or time in filled]
    route = {"stay": {"name": best["name"], "at": best.get("at")}, "days": [
        [{"name": p["name"], "at": p["at"]} for p in day["parts"]
         if p.get("at")] for day in plan["days"]]}
    return render_template(
        "trip.html", trip=trip, plan=plan, start=start, end=end, mine=mine,
        times=TIMES, route=route if best.get("at") or any(route["days"])
        else None)


@bp.get("/trips/<trip_id>")
@signed_in
def trip_page(trip_id):
    """One of this person's plans."""
    return show(find_trip(trip_id), True)


@bp.get("/t/<token>")
def shared(token):
    """A plan that someone shared."""
    trip = len(token) > 20 and db.one(
        "select * from trips where share_token = %s", (token,))
    if not trip:
        abort(404)
    return show(trip, False)


@bp.post("/trips/<trip_id>/share")
@signed_in
def share(trip_id):
    """Makes a private link, or takes it back."""
    trip = find_trip(trip_id)
    token = None if request.form.get("stop") else \
        trip["share_token"] or secrets.token_urlsafe(18)
    db.run("update trips set share_token = %s where id = %s",
           (token, trip["id"]))
    return redirect("/trips/{}?done={}#share".format(
        trip["id"], "shared" if token else "unshared"), 303)


@bp.get("/trips/<trip_id>.ics")
@signed_in
def trip_file(trip_id):
    """A plan as a file for calendar apps."""
    trip = find_trip(trip_id)
    events = []
    for day in trip["plan"]["days"]:
        start = as_date(day["date"])
        for part in day["parts"]:
            events.append((start, start + timedelta(days=1),
                           "{}: {}".format(t(part["time"]), part["name"]),
                           part["area"] or t(trip["plan"]["town"]),
                           "{}-{}-{}".format(trip["id"], day["date"],
                                             part["time"].lower())))
    return ics(events, "trip.ics")


@bp.post("/trips/<trip_id>/delete")
@signed_in
def delete_trip(trip_id):
    """Deletes a plan."""
    db.run("delete from trips where id = %s", (find_trip(trip_id)["id"],))
    return redirect("/plan?done=trip-deleted", 303)


# -- Changing a plan --------------------------------------------------------


def slot(plan, text):
    """Reads a part of a day, like 2027-01-31|Morning.

    Returns the day and the time, or None if the plan doesn't have it.
    """
    wanted, _, time = (text or "").partition("|")
    for number, day in enumerate(plan["days"]):
        if day["date"] == wanted and \
                time in allowed_times(number, len(plan["days"])):
            return day, time
    return None


def take(day, time):
    """Takes what is planned out of a part of a day."""
    for part in day["parts"]:
        if part["time"] == time:
            day["parts"].remove(part)
            return part
    return None


def put(day, time, part):
    """Plans something for a part of a day."""
    if part:
        day["parts"].append(dict(part, time=time))
        day["parts"].sort(key=lambda p: TIMES.index(p["time"]))


def as_spare(part):
    """Returns an idea without its place in the schedule."""
    return {k: v for k, v in part.items() if k not in ("time", "tip")}


def change(plan, action, where, to=None, number=None):
    """Moves, removes or swaps one thing. Returns whether it worked."""
    here = slot(plan, where)
    if not here:
        return False
    if action == "move":
        there = slot(plan, to)
        if not there or not any(p["time"] == here[1]
                                for p in here[0]["parts"]):
            return False
        # Two things change places.
        part, other = take(*here), take(*there)
        put(*there, part)
        put(*here, other)
        return True
    if action == "remove":
        part = take(*here)
        if part:
            plan["spare"].insert(0, as_spare(part))
        return bool(part)
    if action == "pick":
        if number is None or not 0 <= number < len(plan["spare"]):
            return False
        new, old = plan["spare"].pop(number), take(*here)
        put(*here, dict(new, tip=""))
        if old:
            plan["spare"].insert(0, as_spare(old))
        return True
    return False


@bp.post("/trips/<trip_id>/change")
@signed_in
def change_trip(trip_id):
    """Changes one thing in a plan."""
    trip, form = find_trip(trip_id), request.form
    plan = trip["plan"]
    plan.setdefault("spare", [])
    if change(plan, form.get("action"), form.get("slot"), form.get("to"),
              as_number(form.get("idea"), 0, 1000)):
        store(trip["id"], plan)
    return redirect("/trips/{}#d{}".format(
        trip["id"], (form.get("to") or form.get("slot") or "")[:10]), 303)


def rearrange(services, plan, wish):
    """Lets the coordinator change a plan the way the person asked.

    It may only use the ideas of the plan and the spare ones, and the code
    checks the result like that of a new plan. Returns a sentence about
    what changed, or None if nothing came of it.
    """
    ideas = [as_spare(part) for day in plan["days"] for part in day["parts"]]
    ideas += plan.get("spare", [])
    names = [i["name"] for i in ideas]
    days = [as_date(day["date"]) for day in plan["days"]]
    try:
        answer = ai.ask_json(
            services, "You change a travel schedule the way the traveller "
            "asks. Keep everything they didn't mention as it is. Refer to "
            "ideas by number, use each at most once, at most one per part "
            "of a day, and only the parts listed for that day. Return the "
            "whole schedule with every day. tip is one short practical "
            "sentence, or empty. note is one plain sentence that says what "
            "you changed, or why it wasn't possible. " + RULES + ai_rule() +
            ' Format: {"note": "...", "days": [{"date": "YYYY-MM-DD", '
            '"title": "a few words", "parts": [{"time": "Morning", "idea": '
            '0, "tip": "..."}]}]}',
            json.dumps({
                "request": wish, "guests": plan["guests"], "schedule": [{
                    "date": day["date"], "title": day["title"],
                    "parts_of_this_day": allowed_times(n, len(days)),
                    "parts": [{"time": p["time"], "tip": p.get("tip", ""),
                               "idea": names.index(p["name"])}
                              for p in day["parts"]]}
                    for n, day in enumerate(plan["days"])],
                "ideas": [dict(number=n, **{k: i[k] for k in (
                    "name", "area", "about", "cost", "price")})
                    for n, i in enumerate(ideas)]}, ensure_ascii=False),
            longest=3000)
    except ai.AIError:
        return None
    # What is planned already may stay, even over the budget.
    money = max(plan["budget"] - plan["options"][0]["price"]["total"],
                plan["spending"]) // plan["guests"]
    schedule = build_schedule(answer, ideas, days, money, fill=False)
    if not any(day["parts"] for day in schedule):
        return None
    plan["days"] = schedule
    plan["spare"] = left_over(ideas, schedule)
    return str(answer.get("note") or "")[:300] or t("The plan was changed.")


@bp.post("/api/trips/<trip_id>/ask")
@signed_in
def ask(trip_id):
    """Changes a plan from a sentence, like "make day 2 cheaper"."""
    trip = find_trip(trip_id)
    wish = str((request.get_json(silent=True) or {}).get("text") or "")
    note = change_by_wish(trip, wish)
    if not note:
        return {"error": t("The agents couldn't do that this time. Try "
                           "again, or change it by hand.")}, 503
    return {"note": note}


def change_by_wish(trip, wish):
    """Runs `rearrange` within the daily limit, and saves the result."""
    if not wish.strip():
        return None
    security.limit("trip-change", current_user()["id"], 20, 24 * 60)
    note = rearrange(ai.key(), trip["plan"], wish.strip()[:300])
    if note:
        store(trip["id"], trip["plan"])
    return note
