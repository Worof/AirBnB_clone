#!/usr/bin/python3
"""Tests for the Supabase storage engine, against a stand-in REST API."""
import tests  # noqa: F401  (must come first)
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse
import models
from models.base_model import BaseModel
from models.city import City
from models.engine import public_config, supabase_storage
from models.engine.registry import StorageError
from models.engine.supabase_storage import SupabaseStorage, is_secret_key
from models.state import State
from models.user import User


class FakeApi(BaseHTTPRequestHandler):
    """Keeps rows in memory and answers like Supabase's REST API."""

    tables = {}
    calls = []

    def reply(self, status, body):
        content = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def handle_call(self):
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        table = url.path.rsplit("/", 1)[1]
        rows = self.tables.setdefault(table, {})
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length)) if length else None
        self.calls.append((self.command, table, query, body))
        if self.command == "GET":
            start = int(query["offset"])
            self.reply(200, list(rows.values())[
                start:start + int(query["limit"])])
        elif self.command == "POST":
            if any(row.get("name") == "bad" for row in body):
                self.reply(400, {"message": "bad name"})
                return
            rows.update((row["id"], row) for row in body)
            self.reply(201, None)
        else:
            rows.pop(query["id"][3:], None)
            self.reply(200, None)

    do_GET = do_POST = do_DELETE = handle_call

    def log_message(self, *args):
        pass


class TestSupabaseStorage(unittest.TestCase):
    """Test cases for the `SupabaseStorage` class."""

    def setUp(self):
        FakeApi.tables, FakeApi.calls = {}, []
        server = HTTPServer(("127.0.0.1", 0), FakeApi)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.url = "http://127.0.0.1:{}".format(server.server_port)
        self.storage = SupabaseStorage(self.url, "sb_secret_test")
        for change in (patch.object(models, "storage", self.storage),
                       patch.dict("os.environ", no_proxy="127.0.0.1")):
            change.start()
            self.addCleanup(change.stop)

    def writes(self):
        return [call for call in FakeApi.calls if call[0] != "GET"]

    def test_round_trip(self):
        state = State()
        state.name = "Lagos"
        state.motto = "extra attribute"
        state.save()
        self.storage.reload()
        copy = self.storage.all()["State." + state.id]
        self.assertIsNot(copy, state)
        self.assertEqual(copy.to_dict(), state.to_dict())
        self.assertIsNone(copy.created_at.tzinfo)

    def test_only_changes_are_written(self):
        first, second = State(), State()
        first.save()
        FakeApi.calls.clear()
        second.name = "Kampala"
        second.save()
        (_, _, _, body), = self.writes()
        self.assertEqual([row["id"] for row in body], [second.id])

    def test_parents_are_written_first(self):
        city, state = City(), State()
        city.state_id = state.id
        city.save()
        self.assertEqual([call[1] for call in self.writes()],
                         ["airbnb_states", "airbnb_cities"])

    def test_empty_reference_becomes_null(self):
        City().save()
        self.assertIsNone(self.writes()[0][3][0]["state_id"])

    def test_delete(self):
        state = State()
        state.save()
        self.storage.delete(state)
        self.assertEqual(self.storage.all(), {})
        self.assertEqual(FakeApi.tables["airbnb_states"], {})

    def test_reads_every_page(self):
        with patch.object(supabase_storage, "PAGE_SIZE", 2):
            for _ in range(5):
                State()
            self.storage.save()
            self.assertEqual(len(self.storage.fetch()), 5)

    def test_errors(self):
        state = State()
        state.name = "bad"
        with self.assertRaisesRegex(StorageError, "bad name"):
            state.save()
        self.storage.reload()
        BaseModel()
        with self.assertRaises(StorageError):
            self.storage.save()

    def test_public_key_only_reads(self):
        storage = SupabaseStorage(self.url, "sb_publishable_test")
        with patch.object(models, "storage", storage):
            with self.assertRaisesRegex(StorageError, "read-only"):
                User().save()
        self.assertEqual(self.writes(), [])
        columns = [c[2]["select"] for c in FakeApi.calls
                   if c[1] == "airbnb_users"][0]
        self.assertNotIn("email", columns)
        self.assertNotIn("password", columns)

    def test_key_kinds(self):
        # The middle parts say {"role": "service_role"} and {"role": "anon"}.
        self.assertTrue(is_secret_key("x.eyJyb2xlIjoic2VydmljZV9yb2xlIn0.x"))
        self.assertFalse(is_secret_key("x.eyJyb2xlIjoiYW5vbiJ9.x"))
        self.assertFalse(is_secret_key("nonsense"))

    def test_unreachable(self):
        storage = SupabaseStorage("http://127.0.0.1:1", "sb_secret_test")
        with self.assertRaisesRegex(StorageError, "can't reach"):
            storage.all()


class TestStorageChoice(unittest.TestCase):
    """Test cases for picking the engine."""

    def pick(self, **settings):
        with patch.dict("os.environ", settings):
            return models.create_storage()

    def test_choice(self):
        self.assertEqual(type(self.pick()).__name__, "FileStorage")
        self.assertFalse(self.pick(
            SUPABASE_URL="http://x", SUPABASE_KEY="sb_secret_x").read_only)
        with patch.multiple(public_config, SUPABASE_URL="http://x",
                            SUPABASE_KEY="sb_publishable_x"):
            self.assertTrue(self.pick(VERCEL="1").read_only)
        with patch.multiple(public_config, SUPABASE_URL="",
                            SUPABASE_KEY=""):
            with self.assertRaises(RuntimeError):
                self.pick(VERCEL="1")
        with self.assertRaises(RuntimeError):
            self.pick(SUPABASE_URL="http://x")


if __name__ == "__main__":
    unittest.main()
