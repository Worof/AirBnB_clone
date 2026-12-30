#!/usr/bin/python3
"""Tests for bugs that the console, models and storage used to have."""
import tests  # noqa: F401  (must come first)
import json
import os
import subprocess
import sys
import unittest
from io import StringIO
from unittest.mock import patch
from console import HBNBCommand
from models import storage
from models.engine.file_storage import FileStorage
from models.base_model import BaseModel
from models.place import Place
from models.user import User


def run(line):
    """Runs a console line the way the prompt does, returning its output."""
    console = HBNBCommand()
    with patch('sys.stdout', new=StringIO()) as output:
        console.onecmd(console.precmd(line))
    return output.getvalue().strip()


class Clean(unittest.TestCase):
    """Empties the storage after each test."""

    def tearDown(self):
        FileStorage._FileStorage__objects = {}
        FileStorage._FileStorage__unreadable = {}
        path = FileStorage._FileStorage__file_path
        for name in (path, path + ".corrupt"):
            if os.path.exists(name):
                os.remove(name)


class TestUpdate(Clean):
    """The `update` command."""

    def setUp(self):
        self.user = User()
        self.place = Place()

    def check(self, value, text):
        """Updates the first name in both syntaxes and compares it."""
        for line in ('update User {} first_name {}',
                     'User.update("{}", "first_name", {})'):
            self.user.first_name = ""
            self.assertEqual(run(line.format(self.user.id, text)), "")
            self.assertEqual(self.user.first_name, value)

    def test_comma_in_value(self):
        self.check("John, Jr", '"John, Jr"')

    def test_apostrophe_in_value(self):
        self.check("it's ok", '"it\'s ok"')

    def test_braces_in_value(self):
        self.check("I like {braces}", '"I like {braces}"')

    def test_escaped_quote_in_value(self):
        self.check('a "b" c', r'"a \"b\" c"')

    def test_empty_value(self):
        self.check("", '""')

    def test_dict_with_apostrophe(self):
        for text in ('{\'first_name\': "O\'Brien"}',
                     '{"first_name": "O\'Brien"}'):
            self.user.first_name = ""
            run(f'User.update("{self.user.id}", {text})')
            self.assertEqual(self.user.first_name, "O'Brien")

    def test_refreshes_updated_at(self):
        for line in ('update User {} first_name "A"',
                     'User.update({}, {{"first_name": "B"}})'):
            before = self.user.updated_at
            run(line.format(self.user.id))
            self.assertGreater(self.user.updated_at, before)

    def test_protected_attributes(self):
        before = dict(self.user.__dict__)
        for name in ("id", "created_at", "updated_at"):
            message = f"** {name} can't be updated **"
            self.assertEqual(
                run(f'update User {self.user.id} {name} "x"'), message)
            self.assertEqual(run(
                f'User.update({self.user.id}, '
                f'{{"first_name": "x", "{name}": "x"}})'), message)
        self.assertEqual(self.user.__dict__, before)

    def test_methods_are_not_overwritten(self):
        run(f'update User {self.user.id} save "x"')
        self.assertTrue(callable(self.user.save))

    def test_unusual_numbers(self):
        for text, value in (("inf", "inf"), ("nan", "nan"), ("1e3", 1000.0),
                            ("25.0", 25.0), ("1e999", "1e999")):
            self.assertEqual(run(f'update User {self.user.id} n {text}'), "")
            self.assertEqual(self.user.n, value)

    def test_declared_types(self):
        run(f'update User {self.user.id} first_name 007')
        self.assertEqual(self.user.first_name, "007")
        run(f'update Place {self.place.id} price_by_night "100"')
        self.assertEqual(self.place.price_by_night, 100)
        run(f'update Place {self.place.id} latitude 6')
        self.assertIsInstance(self.place.latitude, float)
        run(f'update Place {self.place.id} amenity_ids ["a", "b"]')
        self.assertEqual(self.place.amenity_ids, ["a", "b"])

    def test_invalid_types(self):
        for name, text in (("price_by_night", "cheap"),
                           ("price_by_night", "1.5"),
                           ("amenity_ids", '"wifi"')):
            self.assertEqual(
                run(f'update Place {self.place.id} {name} {text}'),
                f"** invalid value for {name} **")
        self.assertEqual(self.place.price_by_night, 0)

    def test_quoted_number_stays_text(self):
        run(f'update User {self.user.id} code "42"')
        self.assertEqual(self.user.code, "42")


class TestCount(Clean):
    """The `count` command."""

    def test_count(self):
        User()
        self.assertEqual(run("count User"), "1")
        self.assertEqual(run("User.count()"), "1")
        self.assertEqual(run("Nope.count()"), "** class doesn't exist **")
        self.assertEqual(run("count"), "** class name missing **")


class TestModels(Clean):
    """The models."""

    def test_new_object_dates_match(self):
        model = BaseModel()
        self.assertEqual(model.created_at, model.updated_at)

    def test_amenities_are_not_shared(self):
        first, second = Place(), Place()
        first.amenity_ids.append("x")
        self.assertEqual(second.amenity_ids, [])
        self.assertEqual(Place.amenity_ids, [])

    def test_amenities_are_saved(self):
        place = Place()
        place.amenity_ids.append("x")
        self.assertEqual(place.to_dict()["amenity_ids"], ["x"])

    def test_passwords_are_hashed(self):
        user = User()
        user.password = "hunter2"
        self.assertNotIn("hunter2", user.password)
        self.assertTrue(user.check_password("hunter2"))
        self.assertFalse(user.check_password("hunter3"))
        copy = User(**user.to_dict())
        self.assertEqual(copy.password, user.password)
        self.assertFalse(User().check_password(""))


class TestFiles(Clean):
    """How the JSON file is handled."""

    def write(self, text):
        with open(FileStorage._FileStorage__file_path, "w") as f:
            f.write(text)

    def reload(self):
        with patch('sys.stderr', new=StringIO()):
            storage.reload()

    def test_damaged_file_is_kept(self):
        self.write('{"User.1": {"id"')
        self.reload()
        User().save()
        with open(FileStorage._FileStorage__file_path + ".corrupt") as f:
            self.assertEqual(f.read(), '{"User.1": {"id"')

    def test_unknown_class_is_kept(self):
        record = {"id": "1"}
        self.write(json.dumps({"Ghost.1": record}))
        self.reload()
        self.assertEqual(storage.all(), {})
        User().save()
        with open(FileStorage._FileStorage__file_path) as f:
            self.assertEqual(json.load(f)["Ghost.1"], record)

    def test_non_ascii_text(self):
        user = User()
        user.first_name = "وروف"
        user.save()
        storage.reload()
        self.assertEqual(
            storage.all()["User." + user.id].first_name, "وروف")


class TestRepository(unittest.TestCase):
    """The repository itself."""

    def test_console_is_executable(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assertTrue(os.access(os.path.join(root, "console.py"), os.X_OK))

    def test_console_starts(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        folder = os.path.dirname(FileStorage._FileStorage__file_path)
        result = subprocess.run(
            [sys.executable, os.path.join(root, "console.py")],
            input="quit\n", capture_output=True, text=True, cwd=folder)
        self.assertEqual((result.returncode, result.stderr), (0, ""))


if __name__ == "__main__":
    unittest.main()
