"""Hosting: adding and changing listings, with their photos."""
import io
import uuid
import warnings
from flask import Blueprint, abort, redirect, render_template, request
from PIL import Image, ImageOps, UnidentifiedImageError
from web import ai, catalog, db, numbers, security
from web.accounts import current_user, signed_in
from web.forms import Form, as_ids, as_number
from web.stays import booking_query
from web.words import t

bp = Blueprint("host", __name__)
MOST_LISTINGS = 10
MOST_PHOTOS = 6


@bp.get("/hosting")
@signed_in
def hosting():
    """The host's listings and the bookings they got."""
    me = current_user()["id"]
    listings = db.rows("select" + catalog.fields() + catalog.SOURCE +
                       "where p.user_id = %(me)s order by p.created_at",
                       {"me": me})
    guests = db.rows(booking_query() + "where p.user_id = %s and b.status = "
                     "'confirmed' and b.check_out >= current_date "
                     "order by b.check_in limit 100", (me,))
    return render_template("hosting.html", listings=listings, guests=guests,
                           numbers=numbers.of_host(me))


def mine(place_id):
    """Returns one of this person's own listings."""
    place = catalog.find(place_id)
    if not place or place["user_id"] != current_user()["id"]:
        abort(404)
    return place


def read_listing(form):
    """Reads the listing form."""
    cities = {str(row["id"]) for row in db.rows("select id from cities")}
    known = {str(row["id"]) for row in db.rows("select id from amenities")}
    return {
        "name": form.text("name", t("a name"), 80, least=5),
        "kind": form.choice("kind", catalog.KINDS),
        "city_id": form.choice("city_id", cities),
        "description": form.text("description", t("a description"), 3000,
                                 least=40),
        "number_rooms": form.number("number_rooms", 0, 50),
        "number_bathrooms": form.number("number_bathrooms", 0, 50),
        "max_guest": form.number("max_guest", 1, 50),
        "price_by_night": form.number("price_by_night", 1, 100000),
        "cleaning_fee": form.number("cleaning_fee", 0, 10000),
        "amenity_ids": [i for i in as_ids(form.data.getlist("amenity"))
                        if i in known],
    }


def listing_page(form, values, place=None):
    """Shows the listing form."""
    return render_template(
        "listing.html", form=form, values=values, place=place,
        kinds=catalog.KINDS,
        photos=catalog.photos_of(place["id"]) if place else [],
        most_photos=MOST_PHOTOS,
        cities=db.rows("select c.id, c.name, s.name as state from cities c "
                       "join states s on s.id = c.state_id "
                       "order by s.name, c.name"),
        amenities=db.rows("select id, name from amenities order by name")), \
        422 if form.errors else 200


@bp.route("/hosting/new", methods=["GET", "POST"])
@signed_in
def new():
    """Adds a listing. It waits for approval before guests see it."""
    me, form = current_user(), Form(request.form)
    if request.method == "GET":
        return listing_page(form, {"number_rooms": 1, "number_bathrooms": 1,
                                   "max_guest": 2, "cleaning_fee": 0})
    security.limit("listing", me["id"], 10, 60)
    values = read_listing(form)
    count = db.one("select count(*) as n from places where user_id = %s",
                   (me["id"],))["n"]
    if count >= MOST_LISTINGS:
        form.errors["name"] = t("You can have up to {} listings.",
                                MOST_LISTINGS)
    if form.errors:
        return listing_page(form, values)
    values.update(id=uuid.uuid4(), user_id=me["id"],
                  status="published" if me["role"] == "admin" else "pending")
    db.run("insert into places (id, user_id, status, name, kind, city_id, "
           "description, number_rooms, number_bathrooms, max_guest, "
           "price_by_night, cleaning_fee, amenity_ids) values (%(id)s, "
           "%(user_id)s, %(status)s, %(name)s, %(kind)s, %(city_id)s, "
           "%(description)s, %(number_rooms)s, %(number_bathrooms)s, "
           "%(max_guest)s, %(price_by_night)s, %(cleaning_fee)s, "
           "%(amenity_ids)s::uuid[])", values)
    return redirect("/hosting/{}?done=sent#photos".format(values["id"]), 303)


@bp.route("/hosting/<place_id>", methods=["GET", "POST"])
@signed_in
def edit(place_id):
    """Changes a listing. New words are approved again; new prices aren't."""
    place, form = mine(place_id), Form(request.form)
    if request.method == "GET":
        values = dict(place, city_id=str(place["city_id"] or ""),
                      amenity_ids=[str(i) for i in place["amenity_ids"]])
        return listing_page(form, values, place)
    values = read_listing(form)
    if form.errors:
        return listing_page(form, values, place)
    changed = any(values[k] != place[k]
                  for k in ("name", "description", "kind")) or \
        values["city_id"] != str(place["city_id"])
    values.update(id=place["id"], status=place["status"])
    if changed or place["status"] == "rejected":
        values["status"] = after_change()
    db.run("update places set name = %(name)s, kind = %(kind)s, "
           "city_id = %(city_id)s, description = %(description)s, "
           "number_rooms = %(number_rooms)s, "
           "number_bathrooms = %(number_bathrooms)s, "
           "max_guest = %(max_guest)s, price_by_night = %(price_by_night)s, "
           "cleaning_fee = %(cleaning_fee)s, "
           "amenity_ids = %(amenity_ids)s::uuid[], status = %(status)s, "
           "name_ar = case when name = %(name)s then name_ar end, "
           "description_ar = case when description = %(description)s then "
           "description_ar end, "
           "updated_at = now() where id = %(id)s", values)
    done = "sent" if values["status"] == "pending" else "saved"
    return redirect("/hosting/{}?done={}".format(place["id"], done), 303)


def after_change():
    """Returns the status of a listing whose content has changed."""
    return "published" if current_user()["role"] == "admin" else "pending"


@bp.post("/hosting/<place_id>/pause")
@signed_in
def pause(place_id):
    """Takes a listing off the site, or puts it back."""
    place = mine(place_id)
    new_status = {"published": "paused", "paused": "published"}.get(
        place["status"])
    if not new_status:
        abort(404)
    db.run("update places set status = %s, updated_at = now() "
           "where id = %s and status = %s",
           (new_status, place["id"], place["status"]))
    return redirect("/hosting?done=" + (
        "paused" if new_status == "paused" else "resumed"), 303)


@bp.post("/hosting/<place_id>/delete")
@signed_in
def delete(place_id):
    """Deletes a listing, unless guests are still coming."""
    place = mine(place_id)
    if db.one("select 1 as x from bookings where place_id = %s and status = "
              "'confirmed' and check_out > current_date", (place["id"],)):
        return render_template(
            "message.html", title=t("Guests are still coming"),
            text=t("Cancel the bookings first, or pause the listing so that "
                   "nobody else can book it.")), 409
    db.run("delete from places where id = %s", (place["id"],))
    return redirect("/hosting?done=removed", 303)


def read_photo(file):
    """Turns an upload into a clean WebP picture, or returns None.

    Saving it again drops everything else in the file, such as the place
    where the photo was taken.
    """
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(file, formats=("JPEG", "PNG", "WEBP")) as image:
                if image.width * image.height > 50_000_000:
                    return None
                image.draft("RGB", (1600, 1600))
                image = ImageOps.exif_transpose(image).convert("RGB")
                image.thumbnail((1600, 1600))
                output = io.BytesIO()
                image.save(output, "WEBP", quality=78)
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError,
            Image.DecompressionBombWarning, Image.DecompressionBombError):
        return None
    return output.getvalue()


@bp.post("/hosting/<place_id>/photos")
@signed_in
def add_photo(place_id):
    """Adds a photo. The listing is approved again afterwards."""
    place = mine(place_id)
    security.limit("photo", current_user()["id"], 40, 60)
    file = request.files.get("photo")
    data = read_photo(file.stream) if file and file.filename else None
    if len(catalog.photos_of(place["id"])) >= MOST_PHOTOS:
        data, text = None, t("A listing can have {} photos. Remove one "
                             "first.", MOST_PHOTOS)
    else:
        text = t("Choose a JPEG, PNG or WebP photo.")
    if data is None:
        return render_template("message.html", title=t("Photo not added"),
                               text=text,
                               back="/hosting/{}".format(place["id"])), 422
    with db.transaction():
        db.run("insert into photos (place_id, data, alt) values "
               "(%s, %s, %s)", (place["id"], data, place["name"]))
        db.run("update places set status = %s where id = %s",
               (after_change(), place["id"]))
    return redirect("/hosting/{}?done=photo#photos".format(place["id"]), 303)


@bp.post("/hosting/<place_id>/photos/<photo_id>/delete")
@signed_in
def delete_photo(place_id, photo_id):
    """Removes a photo."""
    place = mine(place_id)
    for found in as_ids([photo_id]):
        db.run("delete from photos where id = %s and place_id = %s",
               (found, place["id"]))
    return redirect("/hosting/{}?done=photo-removed#photos".format(
        place["id"]), 303)


@bp.post("/api/hosting/<place_id>/price")
@signed_in
def suggest_price(place_id):
    """Lets the price agent look at a listing."""
    place = mine(place_id)
    security.limit("price", current_user()["id"], 15, 24 * 60)
    return numbers.suggest(ai.key(), place)


@bp.post("/hosting/<place_id>/price")
@signed_in
def set_price(place_id):
    """Changes only the price a night."""
    place = mine(place_id)
    price = as_number(request.form.get("price"), 1, 100000)
    if price:
        db.run("update places set price_by_night = %s, updated_at = now() "
               "where id = %s", (price, place["id"]))
    return redirect("/hosting?done=saved", 303)
