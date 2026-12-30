"""Finding places: the home page, search, place pages and the JSON API."""
from datetime import date, timedelta
from flask import (Blueprint, Response, abort, jsonify, render_template,
                   request, url_for)
from web import db, pay
from web.accounts import current_user
from web.forms import as_date, as_ids, as_number
from web.words import english, lang, month

bp = Blueprint("catalog", __name__)
PAGE = 12
KINDS = ("Apartment", "House", "Suite", "Loft", "Rooftop", "Cabin",
         "Tiny house", "Room")
SORTS = {
    "recommended": "rating desc nulls last, p.name",
    "price": "p.price_by_night, p.name",
    "price-high": "p.price_by_night desc, p.name",
    "newest": "p.created_at desc, p.name",
}

# Reviews from demo accounts are seen only by the person who wrote them.
VISIBLE = ("(ru.expires_at is null or r.user_id = "
           "%(me)s::uuid)")
FIELDS = """
    p.id, p.name, p.kind, p.description, p.number_rooms, p.number_bathrooms,
    p.max_guest, p.price_by_night, p.cleaning_fee, p.status, p.art,
    p.amenity_ids, p.user_id, p.updated_at, p.latitude, p.longitude,
    c.latitude as city_latitude, c.longitude as city_longitude,
    c.id as city_id, c.name as city, s.name as state,
    trim(u.first_name || ' ' || u.last_name) as host,
    v.rating, v.reviews, v.only_samples,
    (select row_to_json(x) from (select id, url, alt from photos
     where place_id = p.id order by created_at, id limit 1) x) as cover,
    exists (select 1 from favourites f where f.place_id = p.id
            and f.user_id = %(me)s::uuid) as saved
"""
SOURCE = """
    from places p
    left join cities c on c.id = p.city_id
    left join states s on s.id = c.state_id
    left join users u on u.id = p.user_id
    left join lateral (
        select round(avg(r.rating), 1)::float as rating,
               count(r.rating) as reviews,
               bool_and(r.is_sample) as only_samples
        from reviews r left join users ru on ru.id = r.user_id
        where r.place_id = p.id and """ + VISIBLE + """
    ) v on true
"""


def fields():
    """Returns the columns of a place, in Arabic where there is some."""
    if lang() != "ar":
        return FIELDS
    return FIELDS.replace(
        "p.name, ", "coalesce(p.name_ar, p.name) as name, ", 1).replace(
        "p.description, ",
        "coalesce(p.description_ar, p.description) as description, ", 1)


def point(place):
    """Returns roughly where a place is.

    Without its own position, that is a spot in its area, always the same.
    """
    if place["latitude"] or place["longitude"]:
        return [place["latitude"], place["longitude"]]
    if not place["city_latitude"] and not place["city_longitude"]:
        return None
    number = place["id"].int
    return [round(place["city_latitude"] + (number % 97 - 48) / 12000, 5),
            round(place["city_longitude"] + (number % 89 - 44) / 11000, 5)]


def on_map(places):
    """Returns what the map needs to know about places."""
    return [{"id": str(p["id"]), "name": p["name"], "at": point(p),
             "price": "${:,}".format(p["price_by_night"])}
            for p in places if point(p)]


def card_photo(place):
    """Returns the address of a small photo, or None."""
    cover = place["cover"]
    if not cover:
        return None
    if cover["url"]:
        return cover["url"] + "?auto=format&fit=crop&q=70&w=160&h=120"
    return "/photos/{}.webp".format(cover["id"])


def my_id():
    """Returns the id of the person who is signed in, or None."""
    me = current_user()
    return me["id"] if me else None


def read_filters(args):
    """Reads the search filters, leaving out what makes no sense."""
    check_in, check_out = as_date(args.get("check_in")), \
        as_date(args.get("check_out"))
    if not check_in or not check_out or check_in < date.today() or \
            not 0 < (check_out - check_in).days <= 30:
        check_in = check_out = None
    return {
        "q": args.get("q", "").replace("\x00", "").strip()[:80],
        "city": as_ids(args.getlist("city")),
        "amenity": as_ids(args.getlist("amenity")),
        "kind": [k for k in args.getlist("kind") if k in KINDS],
        "check_in": check_in, "check_out": check_out,
        "guests": as_number(args.get("guests"), 1, 50),
        "max_price": as_number(args.get("max_price"), 1, 100000),
        "sort": args.get("sort") if args.get("sort") in SORTS
        else "recommended",
    }


def search(filters, page=1, size=PAGE):
    """Returns the matching places on one page, and how many there are."""
    where = ["p.status = 'published'"]
    values = {"me": my_id(), "size": size, "skip": (page - 1) * size}
    if filters.get("q"):
        text = english(filters["q"])
        for sign in "\\%_":
            text = text.replace(sign, "\\" + sign)
        values["q"] = "%" + text + "%"
        where.append("concat_ws(' ', p.name, p.kind, p.description, "
                     "p.name_ar, p.description_ar, c.name, s.name) "
                     "ilike %(q)s")
    if filters.get("city"):
        values["city"] = filters["city"]
        where.append("p.city_id = any(%(city)s::uuid[])")
    if filters.get("amenity"):
        values["amenity"] = filters["amenity"]
        where.append("p.amenity_ids @> %(amenity)s::uuid[]")
    if filters.get("kind"):
        values["kind"] = filters["kind"]
        where.append("p.kind = any(%(kind)s)")
    if filters.get("guests"):
        values["guests"] = filters["guests"]
        where.append("p.max_guest >= %(guests)s")
    if filters.get("max_price"):
        values["max_price"] = filters["max_price"]
        where.append("p.price_by_night <= %(max_price)s")
    if filters.get("check_in"):
        values["check_in"] = filters["check_in"]
        values["check_out"] = filters["check_out"]
        where.append("not exists (select 1 from bookings b where "
                     "b.place_id = p.id and b.status = 'confirmed' and "
                     "daterange(b.check_in, b.check_out) && "
                     "daterange(%(check_in)s, %(check_out)s))")
    found = db.rows(
        "select" + fields() + ", count(*) over () as total" + SOURCE +
        "where " + " and ".join(where) + " order by " +
        SORTS[filters.get("sort", "recommended")] +
        " limit %(size)s offset %(skip)s", values)
    return found, found[0]["total"] if found else 0


def find(place_id):
    """Returns a place that this visitor may see, or None."""
    ids = as_ids([place_id])
    if not ids:
        return None
    place = db.one("select" + fields() + SOURCE + "where p.id = %(id)s",
                   {"id": ids[0], "me": my_id()})
    if not place:
        return None
    me = current_user()
    if place["status"] != "published" and not (
            me and (me["id"] == place["user_id"] or me["role"] == "admin")):
        return None
    return place


def photos_of(place_id):
    """Returns the photos of a place, without the picture data."""
    return db.rows("select id, url, alt, credit, credit_url from photos "
                   "where place_id = %s order by created_at, id",
                   (place_id,))


def amenities_of(place):
    """Returns the names of a place's amenities."""
    return [row["name"] for row in db.rows(
        "select name from amenities where id = any(%s) order by name",
        (place["amenity_ids"],))]


def booked_nights(place_id, start, end):
    """Returns the set of nights in the range that are taken."""
    taken = set()
    for row in db.rows(
            "select check_in, check_out from bookings where place_id = %s "
            "and status = 'confirmed' and check_out > %s and check_in < %s",
            (place_id, start, end)):
        day = max(row["check_in"], start)
        while day < min(row["check_out"], end):
            taken.add(day)
            day += timedelta(days=1)
    return taken


def months(place_id, how_many=3):
    """Builds the calendar: weeks of days, from the current month on."""
    today = date.today()
    first = today.replace(day=1)
    end = first
    for _ in range(how_many):
        end = (end + timedelta(days=32)).replace(day=1)
    pay.release_holds()
    taken = booked_nights(place_id, first, end)
    result = []
    while first < end:
        following = (first + timedelta(days=32)).replace(day=1)
        days = [None] * first.weekday()
        day = first
        while day < following:
            days.append({"date": day,
                         "free": day >= today and day not in taken})
            day += timedelta(days=1)
        result.append({"title": month(first), "days": days})
        first = following
    return result


@bp.get("/")
def home():
    """The front page: the street, the search and a few places."""
    everything, _ = search({"sort": "recommended"}, size=24)
    street = [p for p in everything if p["art"]]
    towns = db.rows(
        "select s.name, count(*) as places, min(p.price_by_night) as price, "
        "array_agg(distinct c.id) as cities, (array_agg(ph.url order by "
        "p.price_by_night desc) filter (where ph.url is not null))[1] as url "
        "from places p join cities c on c.id = p.city_id "
        "join states s on s.id = c.state_id left join lateral (select url "
        "from photos where place_id = p.id order by created_at limit 1) ph "
        "on true where p.status = 'published' group by s.name "
        "order by count(*) desc, s.name limit 4")
    return render_template("home.html", street=street, towns=towns,
                           example=next((p for p in street if p["art"] ==
                                         "bakery"), None),
                           places=everything[:6],
                           filters=read_filters(request.args))


@bp.get("/stays")
def stays():
    """Search results."""
    filters = read_filters(request.args)
    page = as_number(request.args.get("page"), 1, 1000) or 1
    places, total = search(filters, page)
    pages = max(1, -(-total // PAGE))
    arguments = request.args.to_dict(flat=False)
    arguments.pop("page", None)
    arguments.pop("done", None)
    return render_template(
        "stays.html", places=places, total=total, page=page, pages=pages,
        filters=filters, kinds=KINDS, spots=on_map(places),
        cities=db.rows("select c.id, c.name, s.name as state from cities c "
                       "join states s on s.id = c.state_id "
                       "order by s.name, c.name"),
        amenities=db.rows("select id, name from amenities order by name"),
        link=lambda number: url_for("catalog.stays", **arguments,
                                    page=number))


@bp.get("/places/<place_id>")
def place(place_id):
    """One place."""
    found = find(place_id)
    if not found:
        abort(404)
    reviews = db.rows(
        "select r.id, " + ("coalesce(r.text_ar, r.text)" if lang() == "ar"
                           else "r.text") + " as text, r.rating, r.is_sample, "
        "r.created_at, "
        "ru.first_name as author from reviews r "
        "left join users ru on ru.id = r.user_id where r.place_id = %(id)s "
        "and " + VISIBLE + " order by r.is_sample, r.created_at desc, r.id "
        "limit 50", {"id": found["id"], "me": my_id()})
    return render_template(
        "place.html", place=found, photos=photos_of(found["id"]),
        amenities=amenities_of(found), reviews=reviews,
        spots=on_map([found]),
        months=months(found["id"]), filters=read_filters(request.args))


@bp.get("/photos/<photo_id>.webp")
def photo(photo_id):
    """An uploaded photo."""
    ids = as_ids([photo_id])
    row = ids and db.one(
        "select ph.data, p.status, p.user_id from photos ph join places p "
        "on p.id = ph.place_id where ph.id = %s and ph.data is not null",
        (ids[0],))
    if not row:
        abort(404)
    public = row["status"] == "published"
    if not public:
        me = current_user()
        if not me or (me["id"] != row["user_id"] and me["role"] != "admin"):
            abort(404)
    return Response(row["data"], mimetype="image/webp", headers={
        "Cache-Control": "public, max-age=3600, s-maxage=86400" if public
        else "private, no-store"})


@bp.get("/credits")
def credits_page():
    """Credits the photographers."""
    return render_template("credits.html", photos=db.rows(
        "select ph.id, ph.url, ph.alt, ph.credit, ph.credit_url from "
        "photos ph join places p on p.id = ph.place_id where "
        "ph.credit is not null and p.status = 'published' "
        "order by ph.credit, ph.created_at"))


def as_json(item):
    """Returns what the API tells about a place."""
    result = {key: item[key] for key in (
        "name", "kind", "description", "city", "state", "number_rooms",
        "number_bathrooms", "max_guest", "price_by_night", "cleaning_fee",
        "rating", "reviews")}
    return {"id": str(item["id"]), **result,
            "rating_from_samples": bool(item["only_samples"]),
            "url": url_for("catalog.place", place_id=item["id"],
                           _external=True)}


@bp.get("/api/places")
def places_api():
    """Search as JSON, with the filters of the search page."""
    page = as_number(request.args.get("page"), 1, 1000) or 1
    found, total = search(read_filters(request.args), page)
    return jsonify(total=total, page=page, per_page=PAGE,
                   places=[as_json(p) for p in found])


@bp.get("/api/status")
def status_api():
    """Tells whether the database answers."""
    db.one("select 1 as ok")
    return jsonify(status="ok")


@bp.get("/robots.txt")
def robots():
    """Tells search engines what to leave out."""
    return Response(
        "User-agent: *\nDisallow: /account\nDisallow: /admin\n"
        "Disallow: /bookings\nDisallow: /hosting\n"
        "Disallow: /messages\nDisallow: /t/\nDisallow: /api/\n"
        "Sitemap: {}\n".format(url_for("catalog.sitemap", _external=True)),
        mimetype="text/plain")


@bp.get("/sitemap.xml")
def sitemap():
    """Lists the public pages for search engines."""
    places = db.rows("select id from places where status = 'published' "
                     "order by created_at desc limit 5000")
    addresses = [url_for("catalog.home", _external=True),
                 url_for("catalog.stays", _external=True)] + [
        url_for("catalog.place", place_id=p["id"], _external=True)
        for p in places]
    return Response(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns='
        '"http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(
            "<url><loc>{}</loc></url>".format(a) for a in addresses) +
        "</urlset>", mimetype="application/xml")
