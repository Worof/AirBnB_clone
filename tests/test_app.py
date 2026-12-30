#!/usr/bin/python3
"""Tests for the website.

They need TEST_DATABASE_URL to point to an empty, disposable database, and
are skipped without it.
"""
import tests  # noqa: F401  (must come first)
import io
import json
import os
import re
import threading
import time
import unittest
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
import psycopg
from PIL import Image
import setup_db
from web import ai, create_app, lookup, planner

URL = os.environ.get("TEST_DATABASE_URL")
PLACE = "/places/50000000-0000-4000-8000-0000000000"
GABLE = PLACE + "01"
PASSWORD = "correct horse battery"


def day(offset):
    """Returns a date from today, as text."""
    return (date.today() + timedelta(days=offset)).isoformat()


GUIDE = [{"kind": kind, "name": name, "area": area, "price": price,
          "about": "Known for its {}. More text.".format(name.lower()),
          "hours": "", "url": "https://en.wikivoyage.org/wiki/Cairo"}
         for kind, name, area, price in (
             ("see", "Museum", "Centre", "EGP 200"),
             ("do", "Walk", "Old town", ""), ("see", "Balloon", "Sky", ""),
             ("eat", "Koshary", "Centre", "EGP 50"),
             ("eat", "Falafel", "Old town", ""))]


class FakeModel(BaseHTTPRequestHandler):
    """Speaks like the AI Gateway. `script` decides what it says."""

    script, calls = None, []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(
            self.headers["Content-Length"])))
        self.calls.append(body)
        status, parts = type(self).script(body)
        self.send_response(status)
        self.end_headers()
        for part in parts:
            self.wfile.write(b"data: " + json.dumps(
                {"choices": [{"delta": part}]}).encode() + b"\n\n")
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, *args):
        pass


@unittest.skipUnless(URL, "TEST_DATABASE_URL is not set")
class Site(unittest.TestCase):
    """Starts each test with a fresh copy of the demo database."""

    def setUp(self):
        self.sql("drop schema public cascade; create schema public")
        setup_db.migrate(URL)
        change = patch.dict("os.environ", DATABASE_URL=URL)
        change.start()
        self.addCleanup(change.stop)
        self.app = create_app()
        self.app.logger.disabled = True
        self.client = self.app.test_client()

    def sql(self, query, values=()):
        with psycopg.connect(URL) as connection:
            cursor = connection.execute(query, values)
            return cursor.fetchall() if cursor.description else None

    def member(self, email="ada@example.com"):
        """Returns a browser with a new account."""
        client = self.app.test_client()
        response = client.post("/signup", data={
            "first_name": "Ada", "email": email, "password": PASSWORD})
        self.assertEqual(response.status_code, 303, response.text)
        return client

    def book(self, client, start=10, end=12, place=GABLE, **changes):
        """Books a place and returns the response."""
        data = {"check_in": day(start), "check_out": day(end), "guests": 1}
        page = client.get(place + "/book", query_string=data).text
        total = re.search(r'name="total" value="(\d+)"', page)
        data["total"] = total.group(1) if total else 0
        return client.post(place + "/book", data={**data, **changes})


class TestPages(Site):
    """What everyone can see."""

    def test_pages_open(self):
        for path in ("/", "/stays", GABLE, "/plan", "/login", "/signup",
                     "/credits", "/robots.txt", "/sitemap.xml",
                     "/api/places", "/api/status", "/css/app.css"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertIn("default-src 'none'",
                          response.headers["Content-Security-Policy"])
            response.close()

    def test_unknown_pages(self):
        for path in ("/nope", "/places/nope", PLACE + "99", "/photos/x.webp",
                     "/admin"):
            self.assertEqual(self.client.get(path).status_code, 404, path)

    def test_private_pages_ask_to_sign_in(self):
        for path in ("/bookings", "/saved", "/account", "/hosting"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 303)
            self.assertIn("/login?next=", response.location)

    def names(self, **filters):
        return [p["name"] for p in self.client.get(
            "/api/places", query_string=filters).json["places"]]

    def test_search(self):
        self.assertEqual(len(self.names()), 12)
        self.assertEqual(len(self.names(q="cairo")), 3)
        self.assertEqual(self.names(guests=8),
                         ["Garden house with a veranda"])
        self.assertEqual(self.names(max_price=60),
                         ["Room above the bakery"])
        self.assertEqual(self.names(q="100%"), [])
        self.assertEqual(len(self.names(
            guests="x", max_price="-1", check_in="soon", city="1",
            page="0", sort="drop")), 12)
        self.assertEqual(self.client.get("/stays?q=%00").status_code, 200)

    def test_search_by_date_leaves_out_booked_places(self):
        self.assertEqual(self.book(self.member()).status_code, 303)
        self.assertNotIn("The yellow gable", self.names(
            check_in=day(11), check_out=day(14)))
        self.assertIn("The yellow gable", self.names(
            check_in=day(12), check_out=day(14)))

    def test_samples_are_labelled(self):
        page = self.client.get(GABLE).text
        self.assertEqual(page.count("Sample review</span>"), 2)
        self.assertTrue(self.client.get("/api/places").json["places"][0][
            "rating_from_samples"])

    def test_database_failure(self):
        with patch("web.db.connect", side_effect=psycopg.OperationalError):
            response = self.client.get("/")
            self.assertEqual(response.status_code, 503)
            self.assertIn("isn't answering",
                          response.text.replace("&#39;", "'"))
            self.assertEqual(
                self.client.get("/api/status").status_code, 503)

    def test_unexpected_errors_hide_details(self):
        with patch("web.catalog.search", side_effect=KeyError("secret")):
            response = self.client.get("/")
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("secret", response.text)


class TestAccounts(Site):
    """Signing up, in and out."""

    def login(self, email="ada@example.com", password=PASSWORD, **more):
        client = self.app.test_client()
        return client, client.post("/login", data={
            "email": email, "password": password, **more})

    def test_sign_in(self):
        self.member()
        client, response = self.login(" ADA@example.com ", next="/saved")
        self.assertEqual(response.location, "/saved")
        cookie = response.headers["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertEqual(client.get("/account").status_code, 200)
        client.post("/logout")
        self.assertEqual(client.get("/account").status_code, 303)

    def test_wrong_passwords(self):
        self.member()
        for email, password in (("ada@example.com", "nope"),
                                ("bob@example.com", PASSWORD), ("", "")):
            _, response = self.login(email, password)
            self.assertEqual(response.status_code, 422)
            self.assertIn("The email or the password is wrong",
                          response.text)

    def test_guessing_is_limited(self):
        self.member()
        for _ in range(8):
            self.login(password="nope")
        self.assertEqual(self.login()[1].status_code, 429)

    def test_no_redirect_to_other_sites(self):
        self.member()
        for target in ("https://evil.example", "//evil.example",
                       "/\\evil.example", "/\n/evil.example"):
            self.assertEqual(self.login(next=target)[1].location, "/")

    def test_signup_checks(self):
        self.member()
        for change in ({"email": "ADA@example.com"}, {"email": "ada"},
                       {"password": "short"}, {"first_name": " "}):
            data = {"first_name": "A", "email": "new@example.com",
                    "password": PASSWORD, **change}
            self.assertEqual(self.client.post(
                "/signup", data=data).status_code, 422, change)

    def test_nothing_readable_is_stored(self):
        self.member()
        (password, token), = self.sql(
            "select password, encode(token_hash, 'hex') from users "
            "join sessions on user_id = id")
        self.assertTrue(password.startswith("scrypt$"))
        self.assertEqual(len(token), 64)

    def test_change_password(self):
        client = self.member()
        other, _ = self.login()
        wrong = client.post("/account/password", data={
            "current": "nope", "password": "a brand new one"})
        self.assertEqual(wrong.status_code, 422)
        client.post("/account/password", data={
            "current": PASSWORD, "password": "a brand new one"})
        self.assertEqual(client.get("/account").status_code, 200)
        self.assertEqual(other.get("/account").status_code, 303)
        self.assertEqual(self.login()[1].status_code, 422)

    def test_delete_account(self):
        client = self.member()
        self.book(client)
        client.post("/account/delete", data={"current": "nope"})
        self.assertEqual(client.get("/account").status_code, 200)
        client.post("/account/delete", data={"current": PASSWORD})
        self.assertEqual(client.get("/account").status_code, 303)
        self.assertEqual(self.sql("select count(*) from bookings"), [(0,)])

    def test_forms_from_other_sites_are_refused(self):
        client = self.member()
        for headers in ({"Sec-Fetch-Site": "cross-site"},
                        {"Sec-Fetch-Site": "same-site"},
                        {"Origin": "https://evil.example"}):
            self.assertEqual(client.post(
                "/logout", headers=headers).status_code, 403)
        self.assertEqual(client.get("/account").status_code, 200)

    def test_demo_accounts_expire(self):
        client = self.app.test_client()
        client.post("/demo")
        self.assertIn("Write a review", client.get("/bookings").text)
        self.sql("update users set expires_at = now() - interval '1 minute' "
                 "where expires_at is not null")
        self.assertEqual(client.get("/bookings").status_code, 303)
        self.app.test_client().post("/demo")
        self.assertEqual(self.sql("select count(*) from users where "
                                  "expires_at < now()"), [(0,)])


class TestBooking(Site):
    """Booking, cancelling and reviewing."""

    def test_book_and_cancel(self):
        client = self.member()
        client.post(self.book(client).location, data={"card": "good"})
        page = client.get("/bookings").text
        self.assertIn("$180 in total", page)
        booking = re.search(r"/bookings/([0-9a-f-]{36})\.ics", page).group(1)
        calendar = client.get("/bookings/{}.ics".format(booking)).text
        self.assertIn("SUMMARY:Stay: The yellow gable", calendar)
        client.post("/bookings/{}/cancel".format(booking))
        self.assertEqual(self.book(self.member("b@example.com")).status_code,
                         303)

    def test_no_double_booking(self):
        self.book(self.member(), 10, 13)
        other = self.member("b@example.com")
        for start, end in ((10, 13), (9, 11), (12, 15), (11, 12), (8, 20)):
            self.assertEqual(self.book(other, start, end).status_code, 422)
        self.assertEqual(self.book(other, 13, 14).status_code, 303)
        self.assertEqual(self.book(other, 9, 10).status_code, 303)

    def test_the_database_settles_a_race(self):
        client = self.member()
        self.book(self.member("b@example.com"))
        with patch("web.catalog.booked_nights", return_value=set()):
            response = self.book(client)
        self.assertEqual(response.status_code, 422)
        self.assertIn("Someone just booked", response.text)

    def test_bad_stays(self):
        client = self.member()
        for start, end, guests in ((-1, 2, 1), (5, 5, 1), (5, 4, 1),
                                   (5, 40, 1), (400, 402, 1), (5, 7, 3)):
            data = {"check_in": day(start), "check_out": day(end),
                    "guests": guests}
            self.assertEqual(client.post(
                GABLE + "/book", data=data).status_code, 422, data)

    def test_price_is_not_taken_from_the_form(self):
        self.assertEqual(self.book(self.member(), total=1).status_code, 422)
        self.assertEqual(self.sql("select count(*) from bookings"), [(0,)])

    def test_strangers_cannot_touch_a_booking(self):
        self.book(self.member())
        (booking,), = self.sql("select id from bookings")
        other = self.member("b@example.com")
        self.assertEqual(other.get(
            "/bookings/{}.ics".format(booking)).status_code, 404)
        self.assertEqual(other.post(
            "/bookings/{}/cancel".format(booking)).status_code, 404)

    def test_reviews(self):
        client = self.member()
        self.book(client)
        (booking,), = self.sql("select id from bookings")
        address = "/bookings/{}/review".format(booking)
        self.assertEqual(client.get(address).status_code, 404)
        self.sql("update bookings set check_in = current_date - 3, "
                 "check_out = current_date - 1")
        self.assertEqual(client.post(address, data={
            "rating": 6, "text": "x"}).status_code, 422)
        self.assertEqual(client.post(address, data={
            "rating": 2, "text": "<script>hi"}).status_code, 303)
        self.assertEqual(client.get(address).status_code, 404)
        page = self.client.get(GABLE).text
        self.assertIn("&lt;script&gt;hi", page)

    def test_demo_reviews_stay_private(self):
        client = self.app.test_client()
        client.post("/demo")
        (booking, place), = self.sql(
            "select id, place_id from bookings where payment = 'none'")
        client.post("/bookings/{}/review".format(booking), data={
            "rating": 1, "text": "Only for me"})
        path = "/places/{}".format(place)
        self.assertIn("Only for me", client.get(path).text)
        self.assertNotIn("Only for me", self.client.get(path).text)

    def test_saving(self):
        client = self.member()
        for expected in (True, False):
            self.assertEqual(client.post(
                GABLE + "/save", headers={"Accept": "application/json"}
            ).json, {"saved": expected})


class TestHosting(Site):
    """Listings, photos and approval."""

    LISTING = {"name": "A quiet room", "kind": "Room", "number_rooms": 1,
               "description": "A quiet room with a window onto the garden.",
               "city_id": "30000000-0000-4000-8000-000000000001",
               "number_bathrooms": 1, "max_guest": 2, "price_by_night": 40,
               "cleaning_fee": 5}

    def listing(self, client):
        response = client.post("/hosting/new", data=self.LISTING)
        self.assertEqual(response.status_code, 303, response.text)
        return response.location.split("?")[0]

    def test_approval(self):
        host, admin = self.member(), self.member("admin@example.com")
        address = self.listing(host)
        public = address.replace("/hosting/", "/places/")
        self.assertEqual(host.get(public).status_code, 200)
        self.assertEqual(self.client.get(public).status_code, 404)
        decide = address.replace("/hosting/", "/admin/places/") + "/approve"
        self.assertEqual(host.post(decide).status_code, 404)
        self.sql("update users set role = 'admin' "
                 "where email = 'admin@example.com'")
        self.assertIn("A quiet room", admin.get("/admin").text)
        admin.post(decide)
        self.assertEqual(self.client.get(public).status_code, 200)
        host.post(address, data={**self.LISTING, "price_by_night": 50})
        self.assertEqual(self.client.get(public).status_code, 200)
        host.post(address, data={**self.LISTING, "name": "Something else"})
        self.assertEqual(self.client.get(public).status_code, 404)

    def test_only_the_host_can_change_a_listing(self):
        address, other = self.listing(self.member()), \
            self.member("b@example.com")
        self.assertEqual(other.get(address).status_code, 404)
        for path in ("", "/delete", "/pause", "/photos"):
            self.assertEqual(other.post(
                address + path, data=self.LISTING).status_code, 404)

    def test_bad_listing(self):
        client = self.member()
        for change in ({"kind": "Castle"}, {"price_by_night": 0},
                       {"city_id": "x"}, {"description": "short"}):
            self.assertEqual(client.post("/hosting/new", data={
                **self.LISTING, **change}).status_code, 422)

    def upload(self, client, address, data):
        return client.post(address + "/photos", data={
            "photo": (io.BytesIO(data), "x.jpg")})

    def test_photos(self):
        client = self.member()
        address = self.listing(client)
        picture, exif = io.BytesIO(), Image.Exif()
        exif[0x010E] = "a secret in the file"
        Image.new("RGB", (2400, 1200), "red").save(picture, "JPEG",
                                                   exif=exif)
        self.assertEqual(self.upload(
            client, address, picture.getvalue()).status_code, 303)
        (photo, data), = self.sql(
            "select id, data from photos where data is not null")
        self.assertEqual(Image.open(io.BytesIO(data)).size, (1600, 800))
        self.assertNotIn(b"secret", data)
        path = "/photos/{}.webp".format(photo)
        self.assertEqual(client.get(path).mimetype, "image/webp")
        self.assertEqual(self.client.get(path).status_code, 404)
        for bad in (b"", b"<svg onload=alert(1)>", b"\xff\xd8\xff\xe0junk"):
            self.assertEqual(self.upload(
                client, address, bad).status_code, 422)
        self.assertEqual(self.upload(
            client, address, b"x" * 5_000_000).status_code, 413)

    def test_listing_with_guests_is_not_deleted(self):
        host = self.member()
        address = self.listing(host)
        self.sql("update places set status = 'published'")
        place = address.replace("/hosting/", "/places/")
        self.assertEqual(self.book(host, place=place).status_code, 422)
        self.assertEqual(self.book(
            self.member("b@example.com"), place=place).status_code, 303)
        self.assertEqual(host.post(address + "/delete").status_code, 409)


class TestAI(Site):
    """The assistant and the trip planner, with a stand-in model."""

    def setUp(self):
        super().setUp()
        FakeModel.calls = []
        ai._resting.clear()
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeModel)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        for change in (
                patch.object(ai, "URL", "http://127.0.0.1:{}/".format(
                    server.server_port)),
                patch.object(ai, "MODELS", ["first", "second"]),
                patch.object(ai.log, "disabled", True),
                patch.object(lookup, "things_to_do",
                             lambda town: [dict(i) for i in GUIDE]),
                patch.dict("os.environ", AI_GATEWAY_API_KEY="x",
                           no_proxy="127.0.0.1")):
            change.start()
            self.addCleanup(change.stop)

    def chat(self, text="Hello", client=None, **more):
        response = (client or self.client).post("/api/assistant", json={
            "messages": [{"role": "user", "text": text}], **more})
        if response.status_code != 200:
            return response
        return [json.loads(line) for line in response.text.splitlines()]

    def test_tools(self):
        def script(body):
            last = body["messages"][-1]
            if last["role"] == "tool":
                place = json.loads(last["content"])["places"][0]
                return 200, [{"content": "Try [{}](/places/{})".format(
                    place["name"], place["id"])}]
            return 200, [{"tool_calls": [{
                "index": 0, "id": "1", "function": {
                    "name": "search_stays", "arguments": '{"max_pr'}}]},
                {"tool_calls": [{"index": 0, "function": {
                    "arguments": 'ice": 60}'}}]}]

        FakeModel.script = script
        events = self.chat(page=GABLE)
        self.assertEqual(events[-1], {"done": True})
        self.assertIn({"status": "Searching the listings"}, events)
        self.assertEqual(events[-2]["places"][0]["name"],
                         "Room above the bakery")
        self.assertIn("The yellow gable",
                      FakeModel.calls[0]["messages"][0]["content"])

    def test_a_confused_model_is_stopped(self):
        FakeModel.script = lambda body: (200, [{"tool_calls": [{
            "index": 0, "id": "1", "function": {
                "name": "drop_tables", "arguments": "[]"}}]}])
        self.chat()
        self.assertEqual(len(FakeModel.calls), 6)
        self.assertNotIn("tools", FakeModel.calls[-1])

    def test_second_model_and_failure(self):
        FakeModel.script = lambda body: (
            (429, []) if body["model"] == "second"
            else (200, [{"content": "Hi"}]))
        self.assertIn({"text": "Hi"}, self.chat())
        FakeModel.script = lambda body: (500, [])
        self.assertIn("can't answer", self.chat()[-1]["error"])
        with patch.object(ai, "key", return_value=None):
            self.assertIn("error", self.chat()[-1])

    def test_a_slow_model_is_overtaken(self):
        def script(body):
            if body["model"] == "second":
                time.sleep(1.5)
                return 200, [{"content": "Late"}]
            return 200, [{"content": "Quick"}]

        FakeModel.script = script
        with patch.object(ai, "WAIT", 0.2):
            began = time.monotonic()
            self.assertIn({"text": "Quick"}, self.chat())
            self.assertLess(time.monotonic() - began, 1.2)
            # It isn't asked again straight away.
            FakeModel.calls.clear()
            self.chat()
        self.assertEqual([c["model"] for c in FakeModel.calls], ["first"])

    def test_limits(self):
        FakeModel.script = lambda body: (200, [{"content": "Hi"}])
        with patch("web.assistant.PER_VISITOR", 1):
            self.chat()
            self.assertEqual(self.chat().status_code, 429)
        for bad in ({}, {"messages": 5}, {"messages": [{"role": "system",
                                                        "text": "x"}]}):
            self.assertEqual(self.client.post(
                "/api/assistant", json=bad).status_code, 400)

    WISHES = {"town": "Cairo", "check_in": day(20), "nights": 2,
              "guests": 2, "budget": 500, "wishes": "old streets"}

    def plan(self, client, **changes):
        response = client.post("/api/plan", data={**self.WISHES, **changes})
        if response.status_code != 200:
            return response
        return [json.loads(line) for line in response.text.splitlines()]

    @staticmethod
    def agents(body):
        """Plays all the agents, with some mistakes."""
        system = body["messages"][0]["content"]
        question = body["messages"][1]["content"]
        if "choose places" in system:
            places = json.loads(question)["places"]
            answer = {"picks": [{"id": "invented", "reason": "x"},
                                {"id": places[-1]["id"], "reason": "Nice"}]}
        elif "local guide" in system:
            answer = {"ideas": [
                {"number": {i["name"]: i["number"] for i in json.loads(
                    question)["list"]}[name], "cost": cost, "url": "x"}
                for name, cost in (("Museum", 10), ("Walk", 0),
                                   ("Balloon", 900))] + [
                    "nonsense", {"number": 99}, {"number": 0}]}
        else:
            first = json.loads(question)["dates"][0]
            answer = {"days": [{"date": first, "title": "Day", "parts": [
                {"time": "Morning", "idea": 0},
                {"time": "Afternoon", "idea": 1},
                {"time": "Afternoon", "idea": 0},
                {"time": "Evening", "idea": 2}, {"time": "Evening",
                                                 "idea": 42}]}]}
        return 200, [{"content": "Sure! " + json.dumps(answer)}]

    def test_planner_without_a_model(self):
        FakeModel.script = lambda body: (500, [])
        client = self.member()
        address = self.plan(client)[-1]["trip"]
        (plan,), = self.sql("select plan from trips")
        names = [p["name"] for d in plan["days"] for p in d["parts"]]
        self.assertEqual(sorted(names), sorted(i["name"] for i in GUIDE))
        self.assertEqual(plan["days"][0]["parts"][-1]["time"], "Evening")
        self.assertIn("Listed price: EGP 50", client.get(address).text)

    def test_gemini_comes_first(self):
        FakeModel.script = lambda body: (200, [{"content": "Hi"}])
        with patch.object(ai, "GEMINI_URL", ai.URL + "gemini"), \
                patch.object(ai, "GEMINI_MODELS", ["gemini"]), \
                patch.dict("os.environ", GEMINI_API_KEY="k"):
            self.assertIn({"text": "Hi"}, self.chat())
        self.assertEqual(FakeModel.calls[0]["model"], "gemini")
        self.assertNotIn(ai.WEB_SEARCH, FakeModel.calls[0]["tools"])

    def test_signed_calls_without_numbers(self):
        """Gemini leaves out the index and wants its signature back."""
        signed = {"google": {"thought_signature": "abc"}}

        def script(body):
            if body["messages"][-1]["role"] == "tool":
                return 200, [{"content": "Sunny"}]
            return 200, [{"tool_calls": [
                {"id": "a", "extra_content": signed, "function": {
                    "name": "weather", "arguments": '{"town": "Cairo"}'}},
                {"id": "b", "function": {
                    "name": "things_to_do", "arguments":
                        '{"town": "Cairo", "kind": "eat"}'}}]}]

        FakeModel.script = script
        with patch.object(lookup, "weather", return_value={"days": []}):
            self.assertIn({"text": "Sunny"}, self.chat())
        sent = FakeModel.calls[1]["messages"]
        self.assertEqual(sent[-3]["tool_calls"][0]["extra_content"], signed)
        self.assertEqual([m["tool_call_id"] for m in sent[-2:]], ["a", "b"])
        self.assertEqual([p["name"] for p in json.loads(
            sent[-1]["content"])["places"]], ["Koshary", "Falafel"])

    def test_planner(self):
        FakeModel.script = self.agents
        client = self.member()
        events = self.plan(client)
        done = {e["agent"] for e in events if e.get("state") == "done"}
        self.assertEqual(done, {"calendar", "scout", "guide", "budget",
                                "coordinator"})
        address = events[-1]["trip"]
        (plan,), = self.sql("select plan from trips")
        self.assertEqual([o["reason"] for o in plan["options"]], ["Nice"])
        self.assertEqual(len(plan["days"]), 3)
        # The arrival day starts in the afternoon, and the balloon costs
        # more than the budget allows.
        self.assertEqual([p["name"] for p in plan["days"][0]["parts"]],
                         ["Walk"])
        page = client.get(address)
        self.assertEqual(page.status_code, 200)
        self.assertIn("en.wikivoyage.org/wiki/Cairo", page.text)
        self.assertIn("BEGIN:VEVENT", client.get(address + ".ics").text)
        self.assertEqual(self.member("b@example.com").get(
            address).status_code, 404)

    def test_planner_moves_the_dates(self):
        FakeModel.script = self.agents
        other = self.member("b@example.com")
        for place in ("05", "06", "09"):
            self.book(other, 20, 21, PLACE + place)
        self.plan(self.member())
        (plan,), = self.sql("select plan from trips")
        self.assertTrue(plan["moved"])
        self.assertEqual(plan["check_in"], day(21))

    def test_planner_without_a_model(self):
        FakeModel.script = lambda body: (500, [])
        client = self.member()
        events = self.plan(client)
        self.assertEqual(client.get(events[-1]["trip"]).status_code, 200)

    def test_planner_problems(self):
        self.assertEqual(self.plan(self.client).status_code, 401)
        client = self.member()
        self.assertEqual(self.plan(client, nights=99).status_code, 422)
        FakeModel.script = self.agents
        self.assertIn("No place in Cairo",
                      self.plan(client, guests=20)[-1]["error"])

    def test_schedule_without_a_coordinator(self):
        ideas = [{"name": n, "best_time": "Afternoon", "cost": c}
                 for n, c in (("a", 5), ("b", 50), ("c", 5))]
        days = [date(2027, 1, 1) + timedelta(days=n) for n in range(3)]
        schedule = planner.build_schedule({}, ideas, days, 10)
        self.assertEqual([[p["name"] for p in d["parts"]]
                          for d in schedule], [["a"], ["c"], []])


if __name__ == "__main__":
    unittest.main()
