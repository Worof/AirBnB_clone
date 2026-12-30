#!/usr/bin/python3
"""Tests for the website."""
import tests  # noqa: F401  (must come first)
import unittest
from unittest.mock import patch
import app as website
from models import storage
from models.amenity import Amenity
from models.city import City
from models.engine.file_storage import FileStorage
from models.engine.registry import StorageError
from models.place import Place
from models.review import Review
from models.state import State
from models.user import User


def make(cls, **attributes):
    """Creates an object with the given attributes."""
    obj = cls()
    for name, value in attributes.items():
        setattr(obj, name, value)
    return obj


class TestApp(unittest.TestCase):
    """Test cases for the pages and the API."""

    def setUp(self):
        FileStorage._FileStorage__objects = {}
        website._cache.update(time=None, data=None)
        website.app.logger.disabled = True
        self.client = website.app.test_client()
        user = make(User, first_name="Ada", email="ada@example.com",
                    password="secret")
        state = make(State, name="Lagos")
        self.city = make(City, name="Yaba", state_id=state.id)
        self.wifi = make(Amenity, name="Internet")
        self.flat = make(Place, name="<b>Flat</b>", user_id=user.id,
                         city_id=self.city.id, price_by_night=80,
                         max_guest=1, amenity_ids=[self.wifi.id, "gone"])
        self.tent = make(Place, name="Tent")
        make(Review, text="Lovely", user_id=user.id, place_id=self.flat.id)

    def tearDown(self):
        FileStorage._FileStorage__objects = {}
        website._cache.update(time=None, data=None)

    def names(self, query=""):
        return [p["name"] for p in
                self.client.get("/api/places" + query).json]

    def test_home(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("&lt;b&gt;Flat&lt;/b&gt;", page.text)
        self.assertIn("Yaba, Lagos", page.text)
        self.assertIn("1 Guest<", page.text)
        self.assertIn("Content-Security-Policy", page.headers)

    def test_filters(self):
        self.assertEqual(self.names(), ["<b>Flat</b>", "Tent"])
        self.assertEqual(self.names("?city=" + self.city.id),
                         ["<b>Flat</b>"])
        self.assertEqual(self.names("?amenity=" + self.wifi.id),
                         ["<b>Flat</b>"])
        page = self.client.get("/?city=" + self.city.id)
        self.assertNotIn("Tent", page.text)
        self.assertIn(" checked", page.text)

    def test_place(self):
        page = self.client.get("/places/" + self.flat.id)
        self.assertIn("Lovely", page.text)
        self.assertIn("Ada", page.text)
        self.assertIn("No reviews yet",
                      self.client.get("/places/" + self.tent.id).text)
        self.assertEqual(self.client.get("/places/nope").status_code, 404)

    def test_private_data_is_not_shown(self):
        for path in ("/", "/places/" + self.flat.id, "/api/places"):
            text = self.client.get(path).text
            self.assertNotIn("ada@example.com", text)
            self.assertNotIn("scrypt", text)

    def test_empty(self):
        FileStorage._FileStorage__objects = {}
        self.assertIn("No places have been added", self.client.get("/").text)

    def test_storage_failure(self):
        broken = patch.object(storage, "fetch", side_effect=StorageError)
        with broken:
            page = self.client.get("/")
            self.assertEqual(page.status_code, 503)
            self.assertEqual(page.headers["Cache-Control"], "no-store")
            self.assertEqual(
                self.client.get("/api/status").status_code, 503)
        self.assertEqual(self.client.get("/").status_code, 200)
        website._cache["time"] = -website.CACHE_SECONDS - 1
        with broken:
            self.assertEqual(self.client.get("/").status_code, 200)

    def test_status(self):
        self.assertEqual(self.client.get("/api/status").json,
                         {"status": "ok", "storage": "FileStorage"})


if __name__ == "__main__":
    unittest.main()
