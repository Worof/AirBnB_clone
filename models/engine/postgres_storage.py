#!/usr/bin/python3
"""The `postgres_storage` module.

It defines one class, `PostgresStorage`, which keeps objects in a Postgres
database. It offers the same methods as `FileStorage`, so the console and
the models work with either one.
"""
from datetime import timezone
import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from models.engine.registry import StorageError, get_classes

# In foreign-key order: a row's parents are always written before it.
TABLES = {
    "User": ("users", ("email", "password", "first_name", "last_name")),
    "State": ("states", ("name",)),
    "City": ("cities", ("name", "state_id")),
    "Amenity": ("amenities", ("name",)),
    "Place": ("places",
              ("name", "user_id", "city_id", "description",
               "number_rooms", "number_bathrooms", "max_guest",
               "price_by_night", "latitude", "longitude", "amenity_ids")),
    "Review": ("reviews", ("text", "user_id", "place_id")),
}
REFERENCES = ("state_id", "city_id", "user_id", "place_id")
COMMON = ("id", "created_at", "updated_at")
PRIVATE = ("email", "password", "extra")


def to_row(obj):
    """Converts an object to a database row."""
    _, columns = TABLES[type(obj).__name__]
    row = {
        "id": obj.id,
        # The models use local time without a zone; the database uses UTC.
        "created_at": obj.created_at.astimezone(timezone.utc),
        "updated_at": obj.updated_at.astimezone(timezone.utc),
    }
    for column in columns:
        value = getattr(obj, column)
        if column in REFERENCES and not value:
            value = None
        # Copied, so that a later change to the list is noticed.
        row[column] = list(value) if isinstance(value, list) else value
    row["extra"] = {k: v for k, v in obj.__dict__.items()
                    if k not in COMMON and k not in columns}
    return row


def from_row(cls, row):
    """Converts a database row to an object."""
    attributes = row.pop("extra", None) or {}
    attributes.update((k, v) for k, v in row.items() if v is not None)
    for name in ("id",) + REFERENCES:
        if name in attributes:
            attributes[name] = str(attributes[name])
    if "amenity_ids" in attributes:
        attributes["amenity_ids"] = [
            str(i) for i in attributes["amenity_ids"]]
    for name in ("created_at", "updated_at"):
        attributes[name] = attributes[name].astimezone().replace(tzinfo=None)
    return cls(**attributes)


def upsert(name):
    """Builds the statement that adds or replaces a row of a class."""
    table, columns = TABLES[name]
    columns = COMMON + columns + ("extra",)
    return sql.SQL(
        "insert into {} ({}) values ({}) "
        "on conflict (id) do update set {}").format(
            sql.Identifier(table),
            sql.SQL(", ").join(map(sql.Identifier, columns)),
            sql.SQL(", ").join(
                sql.SQL("%({})s::uuid[]" if c == "amenity_ids"
                        else "%({})s").format(sql.SQL(c)) for c in columns),
            sql.SQL(", ").join(
                sql.SQL("{0} = excluded.{0}").format(sql.Identifier(c))
                for c in columns if c != "id"))


class PostgresStorage():
    """Stores objects in a Postgres database."""

    def __init__(self, url):
        """Prepares the storage. It connects on first use."""
        self.__url = url
        self.__loaded = False
        self.__objects = {}
        self.__saved = {}

    def all(self):
        """Returns the dictionary of objects, loading it on first use."""
        if not self.__loaded:
            self.reload()
        return self.__objects

    def new(self, obj):
        """Registers `obj` under the key <class name>.<id>."""
        self.all()["{}.{}".format(type(obj).__name__, obj.id)] = obj

    def save(self):
        """Writes the objects that are new or changed since the last save.

        Either all of them are written or none.
        """
        pending = {name: {} for name in TABLES}
        for key, obj in self.all().items():
            name = type(obj).__name__
            if name not in TABLES:
                raise StorageError(
                    "{} can't be stored in the database".format(name))
            row = to_row(obj)
            if self.__saved.get(key) != row:
                pending[name][key] = row

        def write(connection):
            for name, rows in pending.items():
                for row in rows.values():
                    connection.execute(
                        upsert(name), {**row, "extra": Jsonb(row["extra"])})

        if any(pending.values()):
            self.__run(write)
            for rows in pending.values():
                self.__saved.update(rows)

    def delete(self, obj):
        """Removes `obj` from the database."""
        name = type(obj).__name__
        key = "{}.{}".format(name, obj.id)
        if key in self.__saved:
            statement = sql.SQL("delete from {} where id = %s").format(
                sql.Identifier(TABLES[name][0]))
            self.__run(lambda c: c.execute(statement, (obj.id,)))
        self.all().pop(key, None)
        self.__saved.pop(key, None)

    def reload(self):
        """Replaces the objects with what is in the database now."""
        objects = self.__read(private=True)
        self.__objects = objects
        self.__saved = {k: to_row(v) for k, v in objects.items()}
        self.__loaded = True

    def fetch(self):
        """Returns what is in the database now, for the website.

        Emails, passwords and undeclared attributes are not even read.
        """
        return self.__read(private=False)

    def __read(self, private):
        """Reads every object from the database."""
        classes = get_classes()

        def read(connection):
            objects = {}
            for name, (table, columns) in TABLES.items():
                columns = [c for c in COMMON + columns + ("extra",)
                           if private or c not in PRIVATE]
                rows = connection.execute(sql.SQL(
                    "select {} from {} order by created_at, id").format(
                        sql.SQL(", ").join(map(sql.Identifier, columns)),
                        sql.Identifier(table)))
                for row in rows:
                    obj = from_row(classes[name], row)
                    objects["{}.{}".format(name, obj.id)] = obj
            return objects

        return self.__run(read)

    def __run(self, work):
        """Runs `work` in one transaction and returns its result."""
        try:
            # Prepared statements don't mix with a pooled connection.
            with psycopg.connect(self.__url, connect_timeout=10,
                                 row_factory=dict_row,
                                 prepare_threshold=None) as connection:
                return work(connection)
        except psycopg.Error as error:
            message = error.diag.message_primary
            if not message:
                # These messages can hold the address, so keep them short.
                message = "can't reach the database"
            raise StorageError(message) from error
