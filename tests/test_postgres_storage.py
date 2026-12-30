#!/usr/bin/python3
"""Tests for the Postgres storage engine.

They need TEST_DATABASE_URL to point to an empty, disposable database, and
are skipped without it.
"""
import tests  # noqa: F401  (must come first)
import os
import unittest
from unittest.mock import patch
import psycopg
import models
import setup_db
from models.base_model import BaseModel
from models.city import City
from models.engine.postgres_storage import PostgresStorage
from models.engine.registry import StorageError
from models.place import Place
from models.state import State
from models.user import User

URL = os.environ.get("TEST_DATABASE_URL")


@unittest.skipUnless(URL, "TEST_DATABASE_URL is not set")
class TestPostgresStorage(unittest.TestCase):
    """Test cases for `PostgresStorage` and `setup_db`."""

    def setUp(self):
        with psycopg.connect(URL) as connection:
            connection.execute(
                "drop table if exists reviews, places, amenities, cities, "
                "states, users")
        self.assertTrue(setup_db.setup(URL))
        self.storage = PostgresStorage(URL)
        change = patch.object(models, "storage", self.storage)
        change.start()
        self.addCleanup(change.stop)

    def stored(self):
        return PostgresStorage(URL).all()

    def test_setup_keeps_existing_data(self):
        for key, obj in list(self.storage.all().items()):
            if key.startswith("Place."):
                self.storage.delete(obj)
        self.assertFalse(setup_db.setup(URL))
        self.assertFalse(any(k.startswith("Place.") for k in self.stored()))

    def test_round_trip(self):
        user, place = User(), Place()
        user.first_name = "O'Brien وروف"
        user.nickname = {"extra": [1, None]}
        user.password = "secret"
        place.user_id = user.id
        place.latitude = 31.13
        place.amenity_ids.append("40000000-0000-4000-8000-000000000001")
        place.save()
        for obj in (user, place):
            copy = self.stored()[f"{type(obj).__name__}.{obj.id}"]
            for name, value in obj.__dict__.items():
                self.assertEqual(getattr(copy, name), value)
        self.assertTrue(copy.created_at.tzinfo is None)

    def test_list_change_is_noticed(self):
        place = Place()
        place.save()
        place.amenity_ids.append("40000000-0000-4000-8000-000000000001")
        self.storage.save()
        self.assertEqual(self.stored()["Place." + place.id].amenity_ids,
                         place.amenity_ids)

    def test_parents_are_written_first(self):
        city, state = City(), State()
        city.state_id = state.id
        city.save()
        self.assertEqual(self.stored()["City." + city.id].state_id, state.id)

    def test_failed_save_writes_nothing(self):
        state, place = State(), Place()
        place.price_by_night = -1
        with self.assertRaisesRegex(StorageError, "price_by_night"):
            place.save()
        self.assertNotIn("State." + state.id, self.stored())

    def test_delete(self):
        state = State()
        state.save()
        self.storage.delete(state)
        self.assertNotIn("State." + state.id, self.stored())

    def test_used_object_is_not_deleted(self):
        key = "User.10000000-0000-4000-8000-000000000001"
        with self.assertRaisesRegex(StorageError, "foreign key"):
            self.storage.delete(self.storage.all()[key])
        self.assertIn(key, self.storage.all())

    def test_base_model_is_refused(self):
        with self.assertRaises(StorageError):
            BaseModel().save()

    def test_fetch_leaves_out_private_data(self):
        user = User()
        user.email, user.password, user.note = "a@b.c", "secret", "x"
        user.save()
        shown = self.storage.fetch()["User." + user.id]
        self.assertEqual((shown.email, shown.password), ("", ""))
        self.assertFalse(hasattr(shown, "note"))


class TestStorageChoice(unittest.TestCase):
    """Test cases for picking the engine."""

    def pick(self, **settings):
        with patch.dict("os.environ", settings):
            return models.create_storage()

    def test_choice(self):
        self.assertEqual(type(self.pick()).__name__, "FileStorage")
        self.assertIsInstance(self.pick(DATABASE_URL="postgresql://x"),
                              PostgresStorage)
        with self.assertRaises(RuntimeError):
            self.pick(VERCEL="1")

    def test_unreachable(self):
        storage = PostgresStorage("postgresql://u:secret@127.0.0.1:1/d")
        with self.assertRaises(StorageError) as caught:
            storage.all()
        self.assertEqual(str(caught.exception), "can't reach the database")


if __name__ == "__main__":
    unittest.main()
