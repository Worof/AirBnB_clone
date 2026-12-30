#!/usr/bin/python3
"""Tests for the online lookups, with stand-ins for the services."""
import tests  # noqa: F401  (must come first)
import unittest
from datetime import date, timedelta
from unittest.mock import patch
from web import lookup

PAGE = """== See ==
* {{see | name=Citadel of [[Qaitbay|Qaitbay]] | address=Ras el-Tin
| lat=31.213 | long=29.8852
| price=Citadel {{EGP|150}} for foreigners | hours=Daily 9AM-8PM
| content=Built in '''1477''' from the stone of the [[lighthouse]].<ref>x
</ref> There&nbsp;are two entrances. }}
* {{see | name=Old Museum | content=A lovely house. Closed as of 02/2024. }}
* {{listing | type=do | name=Bus ride | content=A red double decker bus
along the whole of the seaside road. }}
* {{sleep | name=Hotel | content=A hotel with a view of the harbour. }}
* {{eat | name=No text | content= }}
* {{see | name=Never ends | content=The braces of this one are not closed
"""


class TestLookup(unittest.TestCase):
    """Reading the guide, the weather and the encyclopedia."""

    def setUp(self):
        lookup._kept.clear()

    def test_listings(self):
        found = lookup.listings("Alexandria", PAGE)
        self.assertEqual([i["name"] for i in found], [
            "Citadel of Qaitbay", "Bus ride", "Never ends"])
        self.assertEqual(found[0], {
            "kind": "see", "name": "Citadel of Qaitbay",
            "area": "Ras el-Tin", "hours": "Daily 9AM-8PM",
            "price": "Citadel EGP 150 for foreigners",
            "about": "Built in 1477 from the stone of the lighthouse. "
                     "There are two entrances.",
            "url": "https://en.wikivoyage.org/wiki/Alexandria",
            "at": [31.213, 29.8852]})
        self.assertIsNone(found[1]["at"])

    def test_districts(self):
        """The guide sends Lagos on to Lagos City."""
        old, island = "Lagos City/Old Town", "Lagos City/Island"
        pages = {"Lagos": "[[{0}|Old]] [[{0}]] [[{1}]]".format(old, island),
                 old: PAGE, island: "{{see | name=Beach | content=A long "
                 "beach with palm trees and food. }}"}

        def fetch(address, **wanted):
            title = wanted["titles"]
            return {"query": {"pages": [{
                "title": "Lagos City" if title == "Lagos" else title,
                "revisions": [{"slots": {"main": {
                    "content": pages[title]}}}]}]}}

        with patch.object(lookup, "fetch", fetch):
            found = lookup.things_to_do("Lagos")
        self.assertEqual([i["name"] for i in found], [
            "Citadel of Qaitbay", "Beach", "Bus ride", "Never ends"])
        self.assertEqual(found[0]["area"], "Old Town")
        self.assertTrue(found[0]["url"].endswith("/Lagos_City/Old_Town"))

    def weather(self, start, end):
        """Asks for the weather and returns it with the last request."""
        asked = []

        def fetch(address, **wanted):
            asked.append((address, wanted))
            if "geocoding" in address:
                return {"results": [{"name": "Cairo", "latitude": 30,
                                     "longitude": 31}]}
            return {"daily": {
                "time": ["2026-01-01"], "temperature_2m_max": [19],
                "temperature_2m_min": [9], "precipitation_sum": [0]}}

        with patch.object(lookup, "fetch", fetch):
            return lookup.weather("Cairo", start, end), asked[-1]

    def test_weather(self):
        today = date.today()
        found, (address, _) = self.weather(today, today)
        self.assertEqual(found["kind"], "forecast")
        self.assertIn("api.open-meteo.com/v1/forecast", address)
        later = today + timedelta(days=200)
        found, (address, wanted) = self.weather(later, later)
        self.assertIn("too early", found["kind"])
        self.assertIn("archive", address)
        self.assertLess(wanted["end_date"], today.isoformat())

    def test_failures(self):
        with patch.object(lookup, "fetch", return_value=None):
            self.assertIn("error", lookup.weather("Cairo"))
            self.assertIn("error", lookup.look_up("Cairo"))
            self.assertEqual(lookup.things_to_do("Cairo"), [])
        with patch("urllib.request.urlopen", side_effect=OSError), \
                patch.object(lookup.log, "disabled", True):
            self.assertIsNone(lookup.fetch("https://example.com"))


if __name__ == "__main__":
    unittest.main()
