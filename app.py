#!/usr/bin/python3
"""The `app` module: the website, which shows the stored places.

Run it locally with `python3 app.py`. Vercel serves the `app` object.
"""
import threading
import time
from flask import Flask, abort, jsonify, render_template, request
from models import storage
from models.engine.registry import StorageError

CACHE_SECONDS = 30

app = Flask(__name__, static_folder="public", static_url_path="")
app.json.sort_keys = False
_cache = {"time": None, "data": None}
_lock = threading.Lock()


class Catalog():
    """The stored objects, sorted and linked for the pages."""

    def __init__(self, objects):
        """Groups the objects by class and id."""
        by_class = {}
        for obj in objects.values():
            by_class.setdefault(type(obj).__name__, {})[obj.id] = obj
        self.users = by_class.get("User", {})
        self.states = by_class.get("State", {})
        self.cities = by_class.get("City", {})
        self.amenities = by_class.get("Amenity", {})
        self.places = by_class.get("Place", {})
        self.reviews = by_class.get("Review", {})

    def locations(self):
        """Returns (state, its cities) pairs, by name."""
        return [(state, by_name(c for c in self.cities.values()
                                if c.state_id == state.id))
                for state in by_name(self.states.values())]

    def search(self, cities, amenities):
        """Returns the places in any of `cities` with all `amenities`."""
        return by_name(
            place for place in self.places.values()
            if (not cities or place.city_id in cities)
            and set(amenities) <= set(place.amenity_ids))

    def describe(self, place):
        """Returns what the pages and the API show about a place."""
        city = self.cities.get(place.city_id)
        state = self.states.get(city.state_id) if city else None
        return {
            "id": place.id,
            "name": place.name or "Unnamed place",
            "description": place.description,
            "location": ", ".join(p.name for p in (city, state)
                                  if p and p.name),
            "owner": self.full_name(place.user_id),
            "price_by_night": place.price_by_night,
            "max_guest": place.max_guest,
            "number_rooms": place.number_rooms,
            "number_bathrooms": place.number_bathrooms,
            "amenities": [a.name for a in by_name(
                self.amenities[i] for i in set(place.amenity_ids)
                if i in self.amenities)],
        }

    def reviews_of(self, place):
        """Returns the reviews of a place, newest first."""
        reviews = sorted(
            (r for r in self.reviews.values() if r.place_id == place.id),
            key=lambda r: r.created_at, reverse=True)
        return [{"text": r.text, "author": self.full_name(r.user_id),
                 "date": "{0:%B} {0.day}, {0:%Y}".format(r.created_at)}
                for r in reviews]

    def full_name(self, user_id):
        """Returns a user's name, or an empty string."""
        user = self.users.get(user_id)
        if not user:
            return ""
        return "{} {}".format(user.first_name, user.last_name).strip()


def by_name(objects):
    """Sorts objects by name, ignoring case."""
    return sorted(objects, key=lambda o: (o.name.casefold(), o.id))


def get_catalog():
    """Returns the current objects, fetched at most every 30 seconds.

    If storage can't be reached, the last copy is better than an error.
    """
    with _lock:
        now = time.monotonic()
        if _cache["time"] is None or now - _cache["time"] > CACHE_SECONDS:
            try:
                _cache["data"] = Catalog(storage.fetch())
            except StorageError:
                if _cache["data"] is None:
                    raise
                app.logger.exception("Showing the last loaded places")
            _cache["time"] = now
        return _cache["data"]


@app.template_filter("count")
def count_filter(number, noun):
    """Formats a number with its noun: 1 Guest, 2 Guests."""
    return "{} {}{}".format(number, noun, "" if number == 1 else "s")


@app.get("/")
def home():
    """Shows the places, filtered by city and amenity."""
    catalog = get_catalog()
    cities = [i for i in request.args.getlist("city")
              if i in catalog.cities]
    amenities = [i for i in request.args.getlist("amenity")
                 if i in catalog.amenities]
    return render_template(
        "home.html", locations=catalog.locations(),
        amenities=by_name(catalog.amenities.values()),
        places=[catalog.describe(p)
                for p in catalog.search(cities, amenities)],
        chosen_cities=cities, chosen_amenities=amenities,
        chosen_names=(", ".join(catalog.cities[i].name for i in cities),
                      ", ".join(catalog.amenities[i].name
                                for i in amenities)))


@app.get("/places/<place_id>")
def place_page(place_id):
    """Shows one place and its reviews."""
    catalog = get_catalog()
    place = catalog.places.get(place_id)
    if place is None:
        abort(404)
    return render_template("place.html", place=catalog.describe(place),
                           reviews=catalog.reviews_of(place))


@app.get("/api/places")
def places_api():
    """Lists the places as JSON, with the same filters as the home page."""
    catalog = get_catalog()
    return jsonify([catalog.describe(p) for p in catalog.search(
        request.args.getlist("city"), request.args.getlist("amenity"))])


@app.get("/api/status")
def status_api():
    """Tells whether storage answers right now."""
    try:
        storage.fetch()
    except StorageError:
        app.logger.exception("Storage check failed")
        return jsonify(status="error"), 503
    return jsonify(status="ok", storage=type(storage).__name__)


@app.errorhandler(404)
def not_found(_):
    """Shows the page for unknown addresses."""
    return render_template(
        "message.html", title="Page not found",
        text="This page doesn't exist, or the place was removed."), 404


@app.errorhandler(StorageError)
def storage_down(_):
    """Shows the page for when the places can't be loaded."""
    app.logger.exception("Storage is unavailable")
    return render_template(
        "message.html", title="Places can't be loaded",
        text="The database isn't answering. Try again in a minute."), 503


@app.after_request
def add_headers(response):
    """Adds security headers, and lets Vercel cache successful pages."""
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'self'; img-src 'self'; "
        "form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if response.status_code != 200 or request.path == "/api/status":
        response.headers["Cache-Control"] = "no-store"
    elif request.endpoint != "static":
        response.headers["Cache-Control"] = (
            "public, max-age=0, s-maxage=30, stale-while-revalidate=300")
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
