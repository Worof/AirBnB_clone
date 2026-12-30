#!/usr/bin/python3
"""The `supabase_storage` module.

It defines one class, `SupabaseStorage`, which keeps objects in a Supabase
database. It offers the same methods as `FileStorage`, so the console and
the models work with either one, and it needs only the standard library.
"""
import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from models.engine.registry import StorageError, get_classes

PAGE_SIZE = 1000
TIMEOUT = 10

# In foreign-key order: a row's parents are always written before it.
TABLES = {
    "User": ("airbnb_users",
             ("email", "password", "first_name", "last_name")),
    "State": ("airbnb_states", ("name",)),
    "City": ("airbnb_cities", ("name", "state_id")),
    "Amenity": ("airbnb_amenities", ("name",)),
    "Place": ("airbnb_places",
              ("name", "user_id", "city_id", "description",
               "number_rooms", "number_bathrooms", "max_guest",
               "price_by_night", "latitude", "longitude", "amenity_ids")),
    "Review": ("airbnb_reviews", ("text", "user_id", "place_id")),
}
REFERENCES = ("state_id", "city_id", "user_id", "place_id")
COMMON = ("id", "created_at", "updated_at")

# What the public key may read. Emails and passwords are not in it.
PUBLIC_USER_COLUMNS = ("id", "created_at", "updated_at",
                       "first_name", "last_name")


def is_secret_key(key):
    """Tells a secret (read and write) key from a public (read) one."""
    if key.startswith("sb_"):
        return key.startswith("sb_secret_")
    try:
        payload = key.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        role = json.loads(base64.urlsafe_b64decode(payload)).get("role")
    except (IndexError, ValueError, AttributeError):
        return False
    return role == "service_role"


def to_row(obj):
    """Converts an object to a database row."""
    _, columns = TABLES[type(obj).__name__]
    row = {
        "id": obj.id,
        # The models use local time without a zone; the database uses UTC.
        "created_at": obj.created_at.astimezone(timezone.utc).isoformat(),
        "updated_at": obj.updated_at.astimezone(timezone.utc).isoformat(),
    }
    for column in columns:
        value = getattr(obj, column)
        if column in REFERENCES and not value:
            value = None
        row[column] = value
    row["extra"] = {k: v for k, v in obj.__dict__.items()
                    if k not in COMMON and k not in columns}
    return row


def from_row(cls, row):
    """Converts a database row to an object."""
    row = dict(row)
    attributes = row.pop("extra", None) or {}
    attributes.update((k, v) for k, v in row.items() if v is not None)
    for name in ("created_at", "updated_at"):
        moment = datetime.fromisoformat(attributes[name])
        attributes[name] = moment.astimezone().replace(tzinfo=None)
    return cls(**attributes)


class SupabaseStorage():
    """Stores objects in Supabase through its REST API."""

    def __init__(self, url, key):
        """Prepares the storage. Nothing is requested yet."""
        self.__url = url.rstrip("/") + "/rest/v1/"
        self.__key = key
        self.__loaded = False
        self.__objects = {}
        self.__saved = {}
        self.read_only = not is_secret_key(key)

    def all(self):
        """Returns the dictionary of objects, loading it on first use."""
        if not self.__loaded:
            self.reload()
        return self.__objects

    def new(self, obj):
        """Registers `obj` under the key <class name>.<id>."""
        self.all()["{}.{}".format(type(obj).__name__, obj.id)] = obj

    def save(self):
        """Writes the objects that are new or changed since the last save."""
        pending = {name: {} for name in TABLES}
        for key, obj in self.all().items():
            name = type(obj).__name__
            if name not in TABLES:
                raise StorageError("{} can't be stored in Supabase".format(
                    name))
            row = to_row(obj)
            if self.__saved.get(key) != row:
                pending[name][key] = row
        for name, rows in pending.items():
            if not rows:
                continue
            self.__request(
                "POST", TABLES[name][0], {"on_conflict": "id"},
                list(rows.values()),
                "resolution=merge-duplicates,return=minimal")
            self.__saved.update(rows)

    def delete(self, obj):
        """Removes `obj` from the database."""
        name = type(obj).__name__
        key = "{}.{}".format(name, obj.id)
        if key in self.__saved:
            self.__request("DELETE", TABLES[name][0],
                           {"id": "eq." + obj.id})
        self.all().pop(key, None)
        self.__saved.pop(key, None)

    def reload(self):
        """Replaces the objects with what is in the database now."""
        objects = self.fetch()
        self.__objects = objects
        self.__saved = {k: to_row(v) for k, v in objects.items()}
        self.__loaded = True

    def fetch(self):
        """Returns what is in the database now, leaving `all()` alone."""
        classes = get_classes()
        objects = {}
        for name, (table, _) in TABLES.items():
            columns = "*"
            if name == "User" and self.read_only:
                columns = ",".join(PUBLIC_USER_COLUMNS)
            offset = 0
            while True:
                rows = self.__request("GET", table, {
                    "select": columns, "order": "created_at,id",
                    "limit": PAGE_SIZE, "offset": offset})
                for row in rows:
                    objects["{}.{}".format(name, row["id"])] = from_row(
                        classes[name], row)
                if len(rows) < PAGE_SIZE:
                    break
                offset += PAGE_SIZE
        return objects

    def __request(self, method, table, query, body=None, prefer=None):
        """Sends one request and returns the decoded answer."""
        if method != "GET" and self.read_only:
            raise StorageError(
                "this Supabase key is read-only; set SUPABASE_KEY to the "
                "project's secret key to make changes")
        headers = {"apikey": self.__key, "Content-Type": "application/json"}
        if not self.__key.startswith("sb_"):
            headers["Authorization"] = "Bearer " + self.__key
        if prefer:
            headers["Prefer"] = prefer
        request = urllib.request.Request(
            self.__url + table + "?" + urllib.parse.urlencode(query),
            data=None if body is None else json.dumps(body).encode("utf-8"),
            headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
                content = answer.read()
        except urllib.error.HTTPError as error:
            try:
                message = json.loads(error.read())["message"]
            except (ValueError, KeyError, TypeError):
                message = error.reason
            raise StorageError("Supabase refused the request ({}): {}".format(
                error.code, message)) from error
        except OSError as error:
            raise StorageError("can't reach Supabase: {}".format(
                getattr(error, "reason", error))) from error
        return json.loads(content) if content else None
