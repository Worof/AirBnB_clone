"""The host's numbers, and the agent that suggests a price."""
import json
import statistics
from datetime import date, timedelta
from web import ai, db
from web.words import ai_rule, month, t

PAID = "b.status = 'confirmed' and b.payment in ('none', 'paid')"


def first_of(day, months=0):
    """Returns the first day of a month, some months away."""
    number = day.year * 12 + day.month - 1 + months
    return date(number // 12, number % 12 + 1, 1)


def of_host(user_id):
    """Adds up a host's bookings. Returns None without any."""
    today = date.today()
    start, end = first_of(today, -4), first_of(today, 3)
    rows = db.rows(
        "select to_char(b.check_in, 'YYYY-MM') as month, count(*) as stays, "
        "sum((b.check_out - b.check_in) * b.price_by_night + "
        "b.cleaning_fee) as money from bookings b join places p on "
        "p.id = b.place_id where p.user_id = %s and " + PAID +
        " and b.check_in >= %s and b.check_in < %s group by 1",
        (user_id, start, end))
    if not rows:
        return None
    by_month = {row["month"]: int(row["money"]) for row in rows}
    months = []
    for offset in range(-4, 3):
        first = first_of(today, offset)
        months.append({"name": month(first).rsplit(" ", 1)[0],
                       "money": by_month.get(first.strftime("%Y-%m"), 0),
                       "now": offset == 0})
    most = max(m["money"] for m in months) or 1
    for item in months:
        item["height"] = round(item["money"] / most * 120)
    listings = db.one("select count(*) as n from places where user_id = %s "
                      "and status <> 'rejected'", (user_id,))["n"]
    return {"months": months, "this_month": months[4]["money"],
            "next": sum(m["money"] for m in months[5:]),
            "full": full(user_id=user_id, rooms=listings)}


def full(rooms, user_id=None, place_id=None, days=30):
    """Returns the share of the coming nights that are booked, in %."""
    today = date.today()
    row = db.one(
        "select coalesce(sum(least(b.check_out, %(end)s) - "
        "greatest(b.check_in, %(start)s)), 0) as nights from bookings b "
        "join places p on p.id = b.place_id where " + PAID + " and "
        "b.check_out > %(start)s and b.check_in < %(end)s and "
        "(p.user_id = %(user)s::uuid or p.id = %(place)s::uuid)",
        {"start": today, "end": today + timedelta(days=days),
         "user": user_id, "place": place_id})
    return round(100 * int(row["nights"]) / (days * max(1, rooms)))


def suggest(services, place):
    """Suggests a price from similar places and the next two months.

    The code collects the facts and sets the limits. The language model
    only weighs them, and simple rules take over if it doesn't answer.
    """
    others = db.rows(
        "select p.price_by_night as price, p.kind, p.max_guest as guests, "
        "p.number_rooms as bedrooms, c.name as area from places p join "
        "cities c on c.id = p.city_id where p.status = 'published' and "
        "p.id <> %s and c.state_id = (select state_id from cities where "
        "id = %s) order by abs(p.max_guest - %s) limit 8",
        (place["id"], place["city_id"], place["max_guest"]))
    booked = full(1, place_id=place["id"], days=60)
    # Compared by guest, since a house for eight costs more than a room.
    per_guest = [o["price"] / max(1, o["guests"]) for o in others]
    middle = statistics.median(per_guest) * place["max_guest"] \
        if others else place["price_by_night"]
    # One step at a time: at most a quarter up or down from the price now.
    lowest = max(1, round(place["price_by_night"] * .75))
    highest = round(place["price_by_night"] * 1.25) + 1
    price = round((middle + place["price_by_night"]) / 2 * (
        1.08 if booked >= 60 else .94 if booked < 20 else 1))
    reason = t("Similar places nearby come to about ${} a night for this "
               "many guests, and {}% of your next 60 nights are booked.",
               round(middle), booked)
    try:
        answer = ai.ask_json(
            services, "You advise hosts on prices. Suggest a price a night "
            "between lowest and highest, from the facts only. Many free "
            "nights argue for less, few for more. reason is two plain "
            "sentences to the host that name the facts you used." +
            ai_rule() + ' Format: {"price": 0, "reason": "..."}',
            json.dumps({
                "price_now": place["price_by_night"], "kind": place["kind"],
                "guests": place["max_guest"], "area": place["city"],
                "bedrooms": place["number_rooms"],
                "percent_of_next_60_nights_booked": booked,
                "similar_places_nearby": others, "lowest": lowest,
                "highest": highest}, ensure_ascii=False), longest=500)
        asked = int(answer["price"])
        if lowest <= asked <= highest and answer.get("reason"):
            price, reason = asked, str(answer["reason"])[:400]
    except (ai.AIError, KeyError, TypeError, ValueError):
        pass
    price = min(highest, max(lowest, price))
    return {"price": price, "now": place["price_by_night"],
            "reason": reason}
