#!/usr/bin/python3
"""Tests for payments, messages, mail, trips, hosting and languages.

Like test_app.py, they need TEST_DATABASE_URL and wipe that database.
"""
import tests  # noqa: F401  (must come first)
import json
import re
import unittest
from datetime import date, timedelta
from unittest.mock import patch
from psycopg.types.json import Jsonb
from tests import test_app
from web import ai, checks, mail, numbers, pay, planner, trips
from web.accounts import SAMPLE_GUEST

day, PLACE, GABLE = test_app.day, test_app.PLACE, test_app.GABLE
SEASIDE = PLACE + "07"
SEASIDE_ID = SEASIDE.rsplit("/", 1)[1]


class Site(test_app.Site):
    """Adds shortcuts to the shared setup."""

    def me(self, client):
        """Returns the id of the person using a browser."""
        page = client.get("/messages/start/" + SEASIDE_ID)
        return page.location.rsplit("/", 1)[1]

    def hold(self, client, **changes):
        """Books without paying, and returns the address to pay at."""
        response = self.book(client, **changes)
        self.assertEqual(response.status_code, 303, response.text)
        return response.location

    def one(self, query, *values):
        """Returns the first value of the first row."""
        return self.sql(query, values)[0][0]

    def admin(self):
        """Returns an admin's browser."""
        client = self.member("boss@example.com")
        self.sql("update users set role = 'admin' where email = "
                 "'boss@example.com'")
        return client


class TestPayments(Site):
    """Pretend money, but the rules are real."""

    def test_pretend_card(self):
        client = self.member()
        address = self.hold(client)
        self.assertRegex(address, r"^/bookings/[0-9a-f-]+/pay$")
        self.assertIn("4242", client.get(address).text)
        self.assertEqual(client.post(address, data={
            "card": "bad"}).status_code, 422)
        self.assertEqual(self.one("select payment from bookings"), "pending")
        self.assertEqual(client.post(address, data={
            "card": "good"}).location, "/bookings?done=booked")
        self.assertEqual(self.one("select payment from bookings"), "paid")
        self.assertEqual(client.get(address).status_code, 303)
        booking = address.split("/")[2]
        client.post("/bookings/{}/cancel".format(booking))
        self.assertEqual(self.sql("select status, payment from bookings"),
                         [("cancelled", "refunded")])

    def test_only_the_guest_can_pay(self):
        address = self.hold(self.member())
        other = self.member("b@example.com")
        self.assertEqual(other.get(address).status_code, 404)
        self.assertEqual(other.post(address, data={
            "card": "good"}).status_code, 404)
        self.assertEqual(self.client.post(address).status_code, 303)
        self.assertEqual(self.one("select payment from bookings"), "pending")

    def test_unpaid_nights_become_free_again(self):
        self.hold(self.member())
        other = self.member("b@example.com")
        self.assertEqual(self.book(other).status_code, 422)
        self.sql("update bookings set hold_until = now() - interval "
                 "'1 minute'")
        self.assertEqual(self.book(other).status_code, 303)
        self.assertEqual(sorted(r[0] for r in self.sql(
            "select status from bookings")), ["cancelled", "confirmed"])

    def stripe(self, **answers):
        """Plays Stripe, and notes what it was asked."""
        self.asked = []

        def fake(path, once=None, **fields):
            self.asked.append((path, fields))
            answer = answers[path.split("/")[0]]
            if isinstance(answer, Exception):
                raise answer
            return answer

        for change in (patch.object(pay, "stripe", fake),
                       patch.dict("os.environ",
                                  STRIPE_SECRET_KEY="sk_test_x")):
            change.start()
            self.addCleanup(change.stop)

    def test_stripe(self):
        page = {"id": "cs_1", "url": "https://checkout.stripe.com/c/1",
                "payment_status": "unpaid", "payment_intent": "pi_1"}
        self.stripe(checkout=page, refunds={})
        client = self.member()
        address = self.hold(client)
        self.assertEqual(client.post(address).location, page["url"])
        self.assertEqual(self.asked[0][1][
            "line_items[0][price_data][unit_amount]"], 18000)
        back = address.replace("/pay", "/paid")
        # Opening the address to come back to isn't a payment.
        self.assertEqual(client.get(back).location, address)
        self.assertEqual(self.one("select payment from bookings"), "pending")
        page["payment_status"] = "paid"
        self.assertEqual(client.get(back).location, "/bookings?done=booked")
        client.post(address.replace("/pay", "/cancel"))
        self.assertEqual(self.asked[-1], ("refunds", {
            "payment_intent": "pi_1"}))
        self.assertEqual(self.one("select payment from bookings"),
                         "refunded")

    def test_paid_but_never_came_back(self):
        """Closing the tab after paying doesn't lose the booking."""
        self.stripe(checkout={"id": "cs_1", "url": "https://x",
                              "payment_status": "paid",
                              "payment_intent": "pi_1"})
        client = self.member()
        client.post(self.hold(client))
        self.sql("update bookings set hold_until = now() - interval "
                 "'1 minute'")
        client.get("/bookings")
        self.assertEqual(self.sql("select status, payment from bookings"),
                         [("confirmed", "paid")])

    def test_failed_refund_keeps_the_booking(self):
        self.stripe(refunds=pay.PaymentError())
        client = self.member()
        booking = self.hold(client).split("/")[2]
        self.sql("update bookings set payment = 'paid', payment_ref = "
                 "'pi_1', hold_until = null")
        self.assertEqual(client.post("/bookings/{}/cancel".format(
            booking)).status_code, 503)
        self.assertEqual(self.sql("select status, payment from bookings"),
                         [("confirmed", "paid")])

    def test_live_keys_are_refused(self):
        with patch.dict("os.environ", STRIPE_SECRET_KEY="sk_live_x"), \
                patch.object(pay.log, "disabled", True):
            self.assertIsNone(pay.key())


class TestMessages(Site):
    """Conversations stay between two people."""

    def listing(self):
        """Publishes a member's listing, and returns its id."""
        host = self.member("host@example.com")
        host.post("/hosting/new", data={
            "name": "Quiet corner flat", "kind": "House",
            "city_id": "30000000-0000-4000-8000-000000000007",
            "description": "A calm flat with a long balcony and good light.",
            "number_rooms": 1, "number_bathrooms": 1, "max_guest": 2,
            "price_by_night": 70, "cleaning_fee": 5})
        self.sql("update places set status = 'published'")
        return host, str(self.one("select id from places where name = "
                                  "'Quiet corner flat'"))

    def test_conversation(self):
        host, place = self.listing()
        guest = self.member("guest@example.com")
        address = guest.get("/messages/start/" + place).location
        # A host can't write to somebody who never wrote or booked.
        self.assertEqual(host.post(address, data={
            "text": "Buy this"}).status_code, 404)
        self.assertEqual(guest.post(address, data={
            "text": "Is there <b>parking</b>?"}).status_code, 303)
        self.assertIn('class="dot"', host.get("/").text)
        page = host.get(address).text
        self.assertIn("&lt;b&gt;parking", page)
        self.assertIn("data-draft", page)
        self.assertNotIn('class="dot"', host.get("/").text)
        host.post(address, data={"text": "Yes, for one car."})
        self.assertIn("for one car", guest.get("/messages").text)
        for stranger in (self.member("c@example.com"), self.admin()):
            self.assertEqual(stranger.get(address).status_code, 404)
            self.assertEqual(stranger.post(address, data={
                "text": "Hi"}).status_code, 404)
            self.assertNotIn("for one car", stranger.get("/messages").text)
        self.assertEqual(guest.post(address, data={
            "text": " "}).status_code, 422)
        self.assertEqual(guest.post("/api" + address + "/draft").status_code,
                         404)

    def test_the_sample_host_answers_once(self):
        guest = self.member()
        address = guest.get("/messages/start/" + SEASIDE_ID).location
        self.assertEqual(guest.post("/api" + address + "/answer").status_code,
                         404)
        guest.post(address, data={"text": "Is the sea close?"})
        self.assertIn("data-answer", guest.get(address).text)
        with patch.object(ai, "ask", return_value="Across the road."):
            self.assertEqual(guest.post("/api" + address + "/answer").json,
                             {"text": "Across the road."})
            self.assertEqual(guest.post(
                "/api" + address + "/answer").status_code, 404)
        page = guest.get(address).text
        self.assertIn("Written by AI", page)
        self.assertNotIn("data-answer", page)


class TestMail(Site):
    """Mail is off without a mailbox, and careful with one."""

    def setUp(self):
        super().setUp()
        self.sent = []
        self.changes = [
            patch.dict("os.environ", SMTP_USER="a@b.c", SMTP_PASSWORD="x"),
            patch.object(mail, "deliver", self.sent.append),
            patch("web.accounts.time.sleep")]

    def switch_on(self):
        for change in self.changes:
            change.start()
            self.addCleanup(change.stop)

    def link(self, kind):
        """Returns the newest mailed link of a kind."""
        text = self.sent[-1].get_body(("plain",)).get_content()
        return re.search(r"http://localhost(/{}/\S+)".format(kind),
                         text).group(1)

    def test_off(self):
        self.member()
        self.assertEqual(self.sent, [])
        self.assertEqual(self.client.get("/forgot").status_code, 404)
        self.assertNotIn("/forgot", self.client.get("/login").text)

    def test_verify_then_book(self):
        self.switch_on()
        client = self.member()
        address = self.link("verify")
        client.post(self.hold(client), data={"card": "good"})
        self.assertEqual(len(self.sent), 1)  # Not confirmed yet.
        client.get(address)
        self.assertIsNone(self.one("select verified_at from users where "
                                   "email = 'ada@example.com'"))
        client.post(address)
        self.assertEqual(client.post(address).status_code, 404)
        client.post(self.hold(client, start=20, end=22),
                    data={"card": "good"})
        self.assertEqual(self.sent[-1]["Subject"],
                         "Booked: The yellow gable")

    def test_reset(self):
        self.switch_on()
        client = self.member()
        self.sent.clear()
        unknown = self.client.post("/forgot", data={"email": "no@one.com"})
        self.assertEqual(self.sent, [])
        known = self.client.post("/forgot", data={
            "email": "ADA@example.com"})
        self.assertEqual(known.text, unknown.text)
        address, new = self.link("reset"), "a different long one"
        self.assertEqual(self.client.post(address, data={
            "password": "short"}).status_code, 422)
        fresh = self.app.test_client()
        self.assertEqual(fresh.post(address, data={
            "password": new}).status_code, 303)
        self.assertEqual(fresh.get("/account").status_code, 200)
        self.assertEqual(client.get("/account").status_code, 303)
        self.assertEqual(self.client.post(address, data={
            "password": new}).status_code, 404)
        stored = self.one("select count(*) from mail_tokens")
        self.assertEqual(stored, 0)


def part(name, time="Morning", cost=0, at=None):
    """Returns something in a schedule."""
    return {"name": name, "area": "Old town", "about": "Nice.", "url": "",
            "price": "", "cost": cost, "time": time, "tip": "", "at": at}


class TestTrips(Site):
    """Changing and sharing plans."""

    def setUp(self):
        super().setUp()
        self.owner = self.member()
        start = date.today() + timedelta(days=30)
        days = [(start + timedelta(days=n)).isoformat() for n in range(3)]
        self.days = days
        self.plan = {
            "town": "Cairo", "guests": 2, "budget": 500,
            "wishes": "secret wish", "check_in": days[0],
            "check_out": days[2], "moved": False, "spending": 20,
            "options": [{"id": SEASIDE_ID, "name": "Sea", "area": "Stanley",
                         "reason": "", "photo": None, "left": 290,
                         "per_day": 90, "at": [31.2, 29.9],
                         "price": {"total": 210}}],
            "days": [
                {"date": days[0], "title": "", "parts": [
                    part("Museum", "Afternoon", 10, [30, 31])]},
                {"date": days[1], "title": "", "parts": [part("Walk")]},
                {"date": days[2], "title": "", "parts": []}],
            "spare": [{k: v for k, v in part("Koshary", cost=5).items()
                       if k not in ("time", "tip")}]}
        self.id = self.one(
            "insert into trips (user_id, title, plan) values ((select id "
            "from users where email = 'ada@example.com'), 'Cairo trip', %s) "
            "returning id", Jsonb(self.plan))
        self.address = "/trips/{}".format(self.id)

    def names(self):
        """Returns the schedule as names by day and time."""
        plan = self.one("select plan from trips")
        self.assertEqual(plan["spending"], 2 * sum(
            p["cost"] for d in plan["days"] for p in d["parts"]))
        return [{p["time"]: p["name"] for p in d["parts"]}
                for d in plan["days"]], [i["name"] for i in plan["spare"]]

    def change(self, action, day_number, time, **more):
        """Sends one of the small forms."""
        return self.owner.post(self.address + "/change", data={
            "action": action, "slot": "{}|{}".format(
                self.days[day_number], time), **more})

    def test_page(self):
        page = self.owner.get(self.address).text
        self.assertIn('"at": [30, 31]', page.replace("[30,31]", "[30, 31]"))
        self.assertIn("Koshary", page)

    def test_changes_by_hand(self):
        self.change("move", 0, "Afternoon", to=self.days[1] + "|Morning")
        self.assertEqual(self.names()[0], [
            {"Afternoon": "Walk"}, {"Morning": "Museum"}, {}])
        self.change("pick", 2, "Morning", idea=0)
        self.assertEqual(self.names(), ([
            {"Afternoon": "Walk"}, {"Morning": "Museum"},
            {"Morning": "Koshary"}], []))
        self.change("remove", 1, "Morning")
        self.assertEqual(self.names()[1], ["Museum"])
        before = self.names()
        # Not before arriving, not after leaving, not on other days.
        self.change("move", 0, "Afternoon", to=self.days[0] + "|Morning")
        self.change("pick", 2, "Evening", idea=0)
        self.change("move", 0, "Afternoon", to="2020-01-01|Morning")
        self.change("pick", 0, "Afternoon", idea=9)
        self.change("explode", 0, "Afternoon")
        self.assertEqual(self.names(), before)

    def ask(self, answer):
        """Asks the agents, who give this answer."""
        fake = {"side_effect": answer} if isinstance(answer, Exception) \
            else {"return_value": answer}
        with patch.object(ai, "ask_json", **fake):
            return self.owner.post("/api{}/ask".format(self.address), json={
                "text": "More food"})

    def test_changes_by_the_agents(self):
        answer = {"note": "Added food.", "days": [
            {"date": self.days[1], "title": "Food", "parts": [
                {"time": "Evening", "idea": 2}, {"time": "Morning",
                                                 "idea": 77}]}]}
        self.assertEqual(self.ask(answer).json, {"note": "Added food."})
        self.assertEqual(self.names(), (
            [{}, {"Evening": "Koshary"}, {}], ["Museum", "Walk"]))
        before = self.names()
        self.assertEqual(self.ask(ai.AIError()).status_code, 503)
        self.assertEqual(self.ask({"days": []}).status_code, 503)
        self.assertEqual(self.names(), before)

    def test_sharing(self):
        self.owner.post(self.address + "/share")
        token = self.one("select share_token from trips")
        page = self.client.get("/t/" + token)
        self.assertEqual(page.status_code, 200)
        self.assertIn("Museum", page.text)
        for private in ("secret wish", "Ada", str(self.id), "/change",
                        "$500", "Koshary"):
            self.assertNotIn(private, page.text)
        self.assertIn("noindex", page.text)
        self.owner.post(self.address + "/share", data={"stop": "1"})
        self.assertEqual(self.client.get("/t/" + token).status_code, 404)
        self.assertEqual(self.client.get("/t/None").status_code, 404)

    def test_other_people(self):
        other = self.member("b@example.com")
        for path in ("/change", "/share", "/delete"):
            self.assertEqual(other.post(self.address + path).status_code,
                             404)
        self.assertEqual(other.post("/api{}/ask".format(
            self.address), json={"text": "x"}).status_code, 404)

    def test_older_plans_are_completed(self):
        del self.plan["spare"]
        self.sql("update trips set plan = %s", (Jsonb(self.plan),))
        listed = [dict(i, at=[1, 2]) for i in test_app.GUIDE]
        with patch.object(trips.lookup, "things_to_do",
                          return_value=listed):
            self.owner.get(self.address)
        plan = self.one("select plan from trips")
        self.assertEqual(plan["days"][0]["parts"][0]["at"], [1, 2])
        self.assertIn("Balloon", [i["name"] for i in plan["spare"]])


class TestHostNumbers(Site):
    """The dashboard, and the demo account that fills it."""

    def test_demo_host(self):
        demo = self.app.test_client()
        demo.post("/demo")
        page = demo.get("/hosting").text
        self.assertIn("this month", page)
        self.assertIn("<svg", page)
        self.assertIn("Your sample flat", page)
        self.assertIn("land at 7", demo.get("/messages").text)
        self.assertNotIn("sample flat", self.client.get("/stays").text)
        self.assertNotIn("sample flat", self.admin().get("/admin").text)
        place = self.one("select id from places where name like "
                         "'Your sample%%'")
        self.assertEqual(self.client.get(
            "/places/{}".format(place)).status_code, 404)
        self.sql("update users set expires_at = now() - interval '1 hour' "
                 "where expires_at is not null")
        self.app.test_client().post("/demo")
        self.assertEqual(self.one("select count(*) from places where name "
                                  "like 'Your sample%%'"), 1)
        self.assertEqual(self.one("select count(*) from users where id = "
                                  "%s", SAMPLE_GUEST), 1)

    def test_price_agent_stays_within_limits(self):
        demo = self.app.test_client()
        demo.post("/demo")
        place = self.one("select id from places where name like "
                         "'Your sample%%'")
        address = "/api/hosting/{}/price".format(place)
        with patch.object(ai, "ask_json", side_effect=ai.AIError):
            plain = demo.post(address).json
        self.assertGreater(plain["price"], 40)
        self.assertIn("60 nights", plain["reason"])
        for wild in (99999, -5, "a lot"):
            with patch.object(ai, "ask_json", return_value={
                    "price": wild, "reason": "x"}):
                self.assertEqual(demo.post(address).json, plain)
        with patch.object(ai, "ask_json", return_value={
                "price": 70, "reason": "Fair."}):
            self.assertEqual(demo.post(address).json, {
                "price": 70, "now": 64, "reason": "Fair."})
        demo.post("/hosting/{}/price".format(place), data={"price": 70})
        self.assertEqual(self.one("select price_by_night from places where "
                                  "id = %s", place), 70)
        self.assertEqual(self.member().post(address).status_code, 404)

    def test_months(self):
        self.assertEqual(numbers.first_of(date(2027, 1, 31), -2),
                         date(2026, 11, 1))
        self.assertEqual(numbers.first_of(date(2026, 12, 5), 1),
                         date(2027, 1, 1))


class TestActions(Site):
    """What the assistant prepares, and what Confirm does."""

    def propose(self, client, kind, **wanted):
        """Lets the model use a propose tool. Returns the card."""
        def model(services, messages, tools=None, quick=False):
            self.told = messages[-1]
            if messages[-1]["role"] == "tool":
                yield {"content": "Done", "tool_calls": []}
            else:
                yield {"content": "", "tool_calls": [{
                    "id": "1", "name": "propose_" + kind,
                    "arguments": json.dumps(wanted)}]}

        with patch.object(ai, "stream", model):
            lines = client.post("/api/assistant", json={"messages": [
                {"role": "user", "text": "Please"}]}).text.splitlines()
        for line in map(json.loads, lines):
            if "proposals" in line:
                return line["proposals"][0]
        return None

    STAY = {"id": SEASIDE_ID, "check_in": day(10), "check_out": day(13),
            "guests": 2}

    def test_booking(self):
        client = self.member()
        card = self.propose(client, "booking", **self.STAY)
        self.assertEqual(card["data"]["total"], 305)
        self.assertEqual(self.one("select count(*) from bookings"), 0)
        done = client.post("/api/act", json=card["data"]).json
        self.assertRegex(done["go"], "^/bookings/.*/pay$")
        self.assertEqual(self.one("select payment from bookings"), "pending")
        # Pressing twice doesn't book twice.
        self.assertEqual(client.post("/api/act", json=card[
            "data"]).status_code, 409)
        self.assertEqual(self.one("select count(*) from bookings"), 1)

    def test_a_card_cannot_change_the_price(self):
        client = self.member()
        card = self.propose(client, "booking", **self.STAY)
        self.assertEqual(client.post("/api/act", json=dict(
            card["data"], total=1)).status_code, 409)
        self.assertEqual(self.one("select count(*) from bookings"), 0)

    def test_impossible_stays_get_no_card(self):
        client = self.member()
        self.assertIsNone(self.propose(client, "booking", **dict(
            self.STAY, guests=9)))
        self.assertIn("up to 4 guests", self.told["content"])
        self.assertIsNone(self.propose(client, "booking", id="x"))
        self.assertIsNone(self.propose(client, "everything"))
        self.assertIsNone(self.propose(self.client, "booking", **self.STAY))
        self.assertIn("Nobody is signed in", self.told["content"])

    def test_cancelling_and_saving(self):
        client, other = self.member(), self.member("b@example.com")
        booking = self.hold(client).split("/")[2]
        self.assertIsNone(self.propose(other, "cancellation", id=booking))
        card = self.propose(client, "cancellation", id=booking)
        self.assertEqual(other.post("/api/act", json=card[
            "data"]).status_code, 409)
        self.assertEqual(client.post("/api/act", json=card[
            "data"]).json["go"], "/bookings")
        self.assertEqual(self.one("select status from bookings"),
                         "cancelled")
        card = self.propose(client, "saving", id=SEASIDE_ID)
        client.post("/api/act", json=card["data"])
        self.assertIn("Curved balcony", client.get("/saved").text)

    def test_bad_requests(self):
        self.assertEqual(self.client.post("/api/act", json={
            "kind": "booking"}).status_code, 401)
        client = self.member()
        for data in ({}, [], {"kind": "drop"}, {"kind": "booking"},
                     {"kind": "cancellation", "id": 5},
                     {"kind": "trip_change", "id": None}):
            self.assertIn(client.post("/api/act", json=data).status_code,
                          (400, 409), data)


class TestArabic(Site):
    """The Arabic version of the site."""

    def setUp(self):
        super().setUp()
        self.client.post("/language/ar")

    def test_pages(self):
        member = self.member()
        member.post("/language/ar")
        member.post(self.hold(member), data={"card": "good"})
        for client, paths in ((self.client, (
                "/", "/stays", GABLE, "/plan", "/login", "/signup",
                "/credits", "/nope")), (member, (
                    "/bookings", "/saved", "/account", "/hosting",
                    "/messages", "/hosting/new", GABLE + "/book"))):
            for path in paths:
                page = client.get(path).text
                self.assertIn('lang="ar" dir="rtl"', page, path)
        self.assertIn("بيت الجملون الأصفر", member.get("/bookings").text)

    def test_search(self):
        page = self.client.get("/stays?q=القاهرة").text
        self.assertIn("غرفة فوق المخبز", page)
        self.assertNotIn("Room above", page)
        self.assertIn("شرفة مستديرة", self.client.get(
            "/stays?q=الكورنيش").text)

    def test_home_example(self):
        """The example on the home page follows the language each time."""
        self.assertIn("ليلتان", self.client.get("/").text)
        english = self.app.test_client().get("/").text
        self.assertIn("2 nights, 2 guests", english)
        self.assertIn("Book the room above", english)
        self.assertIn("demo project", english)
        page = self.client.get("/").text
        self.assertIn("ليلتان", page)
        self.assertNotIn("2 nights", page)

    def test_choosing(self):
        fresh = self.app.test_client()
        self.assertIn('lang="en"', fresh.get("/").text)
        self.assertIn('lang="ar"', fresh.get("/", headers={
            "Accept-Language": "ar-EG,ar;q=0.9,en;q=0.5"}).text)
        self.assertEqual(self.client.post("/language/xx").status_code, 404)
        self.assertEqual(self.client.post("/language/en", data={
            "next": "//evil.example"}).location, "/")

    def test_a_host_sees_new_words_after_a_change(self):
        """An Arabic name goes away when the English one changes."""
        client = self.member()
        self.sql("update places set user_id = (select id from users where "
                 "email = 'ada@example.com') where name = 'The yellow "
                 "gable'")
        client.post(GABLE.replace("/places", "/hosting"), data={
            "name": "The green gable", "kind": "House",
            "city_id": "30000000-0000-4000-8000-000000000001",
            "description": "A whole house that was painted green last year.",
            "number_rooms": 1, "number_bathrooms": 1, "max_guest": 2,
            "price_by_night": 80, "cleaning_fee": 20})
        self.assertEqual(self.sql(
            "select name_ar, description_ar from places where name = "
            "'The green gable'"), [(None, None)])


class TestMap(Site):
    """Where the pins go."""

    def test_pins(self):
        page = self.client.get("/stays?q=cairo").text
        spots = json.loads(re.search(
            r'application/json">(\[.*?\])</script>', page).group(1))
        self.assertEqual(len(spots), 3)
        for spot in spots:
            self.assertAlmostEqual(spot["at"][0], 30, delta=.3)
            self.assertAlmostEqual(spot["at"][1], 31.2, delta=.3)
        self.assertIn("tile.openstreetmap.org", self.client.get(
            "/").headers["Content-Security-Policy"])


class TestChecks(Site):
    """The marks of the quality check."""

    def test_marks(self):
        told = {"text": "The [Sea](/places/{}) costs $95.".format(
            SEASIDE_ID), "cards": [], "tools": [], "known": '"price": 95'}
        with self.app.test_request_context():
            self.assertEqual(checks.mark(told, []), [])
            for text, problem in (
                    ("It costs $94.", "price"),
                    ("[X](/places/{})".format(SEASIDE_ID[:-2] + "99"),
                     "doesn't exist"),
                    ("[X](https://made.up/page)", "didn't look up"),
                    ("", "no answer")):
                self.assertIn(problem, checks.mark(
                    dict(told, text=text), [])[0])
            self.assertEqual(len(checks.questions()), 20)

    def test_admins_only(self):
        self.assertEqual(self.member().post(
            "/api/checks/0").status_code, 404)
        boss = self.admin()
        self.assertEqual(boss.get("/admin/checks").status_code, 200)
        with patch.object(ai, "stream", side_effect=ai.AIError):
            self.assertTrue(boss.post("/api/checks/0").json["busy"])
        self.assertEqual(boss.post("/api/checks/99").status_code, 404)


class TestPlannerLanguage(unittest.TestCase):
    """Small rules of the planner."""

    def test_times(self):
        self.assertEqual(planner.allowed_times(0, 3),
                         ("Afternoon", "Evening"))
        self.assertEqual(planner.allowed_times(2, 3),
                         ("Morning", "Afternoon"))

    def test_names_in_two_languages(self):
        item = dict(test_app.GUIDE[0])
        self.assertEqual(planner.idea(item, "", "Morning", 0, "متحف")[
            "name"], "متحف (Museum)")


if __name__ == "__main__":
    unittest.main()
