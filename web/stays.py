"""Booking, cancelling, reviewing and saving places."""
from datetime import date, timedelta
import psycopg
from flask import (Blueprint, Response, abort, redirect, render_template,
                   request, url_for)
from web import catalog, db, security
from web.accounts import current_user, signed_in
from web.forms import Form, as_date, as_ids, as_number

bp = Blueprint("stays", __name__)
LONGEST = 30


def quote(place, check_in, check_out):
    """Works out the price of a stay."""
    nights = (check_out - check_in).days
    return {"nights": nights, "price": place["price_by_night"],
            "stay": nights * place["price_by_night"],
            "cleaning": place["cleaning_fee"],
            "total": nights * place["price_by_night"] +
            place["cleaning_fee"]}


def problem(place, check_in, check_out, guests):
    """Says what is wrong with a stay, or returns None."""
    if not check_in or not check_out:
        return "Choose a check-in and a check-out date."
    if check_in < date.today():
        return "Check-in can't be in the past."
    if check_out <= check_in:
        return "Check-out has to be after check-in."
    if (check_out - check_in).days > LONGEST:
        return "Stays can be up to {} nights.".format(LONGEST)
    if check_in > date.today() + timedelta(days=365):
        return "Choose dates within the next year."
    if not guests or guests > place["max_guest"]:
        return "This place takes up to {} {}.".format(
            place["max_guest"],
            "guest" if place["max_guest"] == 1 else "guests")
    if catalog.booked_nights(place["id"], check_in, check_out):
        return "Some of these nights are already booked. Choose other dates."
    return None


@bp.route("/places/<place_id>/book", methods=["GET", "POST"])
@signed_in
def book(place_id):
    """Shows the price of a stay, then books it."""
    place, me = catalog.find(place_id), current_user()
    if not place or place["status"] != "published":
        abort(404)
    check_in, check_out = as_date(request.values.get("check_in")), \
        as_date(request.values.get("check_out"))
    guests = as_number(request.values.get("guests"), 1, 50)
    error = problem(place, check_in, check_out, guests)
    if place["user_id"] == me["id"]:
        error = "This is your own place, so you can't book it."
    price = None
    if not error:
        price = quote(place, check_in, check_out)
        if request.method == "POST":
            security.limit("book", me["id"], 20, 60)
            if as_number(request.form.get("total"), 0, 10 ** 9) != \
                    price["total"]:
                error = "The price has changed. Check it, then confirm again."
            else:
                error = save_booking(place, me, check_in, check_out, guests)
                if not error:
                    return redirect("/bookings?done=booked", 303)
    return render_template(
        "book.html", place=place, check_in=check_in, check_out=check_out,
        guests=guests, price=price, error=error), 422 if error else 200


def save_booking(place, me, check_in, check_out, guests):
    """Stores a booking. Returns the problem, if there is one."""
    try:
        db.run("insert into bookings (place_id, user_id, check_in, "
               "check_out, guests, price_by_night, cleaning_fee) "
               "values (%s, %s, %s, %s, %s, %s, %s)",
               (place["id"], me["id"], check_in, check_out, guests,
                place["price_by_night"], place["cleaning_fee"]))
    except psycopg.errors.ExclusionViolation:
        # Someone else confirmed while this person was reading.
        return "Someone just booked some of these nights. " \
            "Choose other dates."
    return None


BOOKING = """
    select b.*, p.name, p.id as place_id, p.user_id as host_id,
           c.name as city, r.id as review_id,
           (b.check_out - b.check_in) * b.price_by_night + b.cleaning_fee
               as total,
           trim(u.first_name || ' ' || u.last_name) as guest,
           (select row_to_json(x) from (select id, url, alt from photos
            where place_id = p.id order by created_at, id limit 1) x)
               as cover
    from bookings b join places p on p.id = b.place_id
    left join cities c on c.id = p.city_id
    left join reviews r on r.booking_id = b.id
    join users u on u.id = b.user_id
"""


@bp.get("/bookings")
@signed_in
def bookings():
    """Lists this person's bookings."""
    mine = db.rows(BOOKING + "where b.user_id = %s order by b.check_in desc "
                   "limit 200", (current_user()["id"],))
    today = date.today()
    return render_template("bookings.html", groups=[
        ("Coming up", sorted((b for b in mine if b["status"] == "confirmed"
                              and b["check_out"] > today),
                             key=lambda b: b["check_in"])),
        ("Past stays", [b for b in mine if b["status"] == "confirmed"
                        and b["check_out"] <= today]),
        ("Cancelled", [b for b in mine if b["status"] == "cancelled"]),
    ], any=bool(mine))


def find_booking(booking_id):
    """Returns a booking that this person made or hosts."""
    ids, me = as_ids([booking_id]), current_user()
    booking = ids and db.one(BOOKING + "where b.id = %s", (ids[0],))
    if not booking or me["id"] not in (booking["user_id"],
                                       booking["host_id"]):
        abort(404)
    return booking


@bp.post("/bookings/<booking_id>/cancel")
@signed_in
def cancel(booking_id):
    """Cancels a booking, before it starts."""
    booking = find_booking(booking_id)
    db.run("update bookings set status = 'cancelled', updated_at = now() "
           "where id = %s and status = 'confirmed' and "
           "check_in > current_date", (booking["id"],))
    page = "/bookings" if booking["user_id"] == current_user()["id"] \
        else "/hosting"
    return redirect(page + "?done=cancelled", 303)


@bp.get("/bookings/<booking_id>.ics")
@signed_in
def calendar_file(booking_id):
    """A booking as a file for calendar apps."""
    booking = find_booking(booking_id)
    return ics([(booking["check_in"], booking["check_out"],
                 "Stay: " + booking["name"], booking["city"] or "",
                 str(booking["id"]))], "stay.ics")


def ics(events, name):
    """Builds a calendar file from (start, end, title, place, id) tuples."""
    def escape(text):
        for sign, code in (("\\", "\\\\"), (";", "\\;"), (",", "\\,"),
                           ("\r", ""), ("\n", "\\n")):
            text = text.replace(sign, code)
        return text

    def fold(line):
        """Lines hold at most 75 bytes; longer ones go on after a space."""
        parts, current = [], ""
        for char in line:
            if len((current + char).encode()) > 73:
                parts.append(current)
                current = ""
            current += char
        return "\r\n ".join(parts + [current])

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//hbnb//EN"]
    for start, end, title, place, uid in events:
        lines += ["BEGIN:VEVENT", "UID:{}@hbnb".format(uid),
                  "DTSTAMP:{:%Y%m%d}T000000Z".format(date.today()),
                  "DTSTART;VALUE=DATE:{:%Y%m%d}".format(start),
                  "DTEND;VALUE=DATE:{:%Y%m%d}".format(end),
                  "SUMMARY:" + escape(title), "LOCATION:" + escape(place),
                  "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return Response("\r\n".join(map(fold, lines)) + "\r\n",
                    mimetype="text/calendar", headers={
        "Content-Disposition": "attachment; filename=" + name})


@bp.route("/bookings/<booking_id>/review", methods=["GET", "POST"])
@signed_in
def review(booking_id):
    """Takes a review of a finished stay, once."""
    booking, me = find_booking(booking_id), current_user()
    if booking["user_id"] != me["id"] or booking["status"] != "confirmed" \
            or booking["check_out"] > date.today() or booking["review_id"]:
        abort(404)
    form = Form(request.form)
    if request.method == "POST":
        rating = form.number("rating", 1, 5)
        text = form.text("text", "a few words about the stay", 1500)
        if not form.errors:
            db.run("insert into reviews (id, place_id, user_id, booking_id, "
                   "rating, text) values (gen_random_uuid(), %s, %s, %s, "
                   "%s, %s) on conflict (booking_id) do nothing",
                   (booking["place_id"], me["id"], booking["id"], rating,
                    text))
            return redirect("/places/{}?done=reviewed#reviews".format(
                booking["place_id"]), 303)
    return render_template("review.html", booking=booking, form=form), \
        422 if form.errors else 200


@bp.post("/places/<place_id>/save")
@signed_in
def save(place_id):
    """Saves a place, or takes it off the list."""
    place, me = catalog.find(place_id), current_user()
    if not place:
        abort(404)
    if place["saved"]:
        db.run("delete from favourites where user_id = %s and place_id = %s",
               (me["id"], place["id"]))
    else:
        db.run("insert into favourites (user_id, place_id) values (%s, %s) "
               "on conflict do nothing", (me["id"], place["id"]))
    if request.headers.get("Accept") == "application/json":
        return {"saved": not place["saved"]}
    return redirect(url_for("catalog.place", place_id=place["id"]), 303)


@bp.get("/saved")
@signed_in
def saved():
    """Lists the saved places."""
    places = db.rows(
        "select" + catalog.FIELDS + catalog.SOURCE + "join favourites fv on "
        "fv.place_id = p.id and fv.user_id = %(me)s where p.status = "
        "'published' order by fv.created_at desc limit 200",
        {"me": current_user()["id"]})
    return render_template("saved.html", places=places)
