"""Looks things up online in free sources that need no key.

- The weather comes from Open-Meteo: the forecast for the next two weeks,
  and what it was like a year earlier for later dates.
- Sights, activities and restaurants come from Wikivoyage.
- Everything else comes from Wikipedia.
"""
import html
import json
import logging
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from itertools import zip_longest

AGENT = "hbnb-demo/1.0 (https://github.com/Worof/AirBnB_clone)"
GUIDE = "https://en.wikivoyage.org/"
WIKIPEDIA = "https://en.wikipedia.org/"
KINDS = ("see", "do", "eat", "drink")
CLOSED = re.compile(
    r"\bclosed (as of|for|until|since|down|permanently)|permanently closed|"
    r"not open to (the public|visitors)|(is|has been|was) (now )?closed\b|"
    r"members (and guests )?only|demolished", re.I)
KEEP = 6 * 60 * 60
log = logging.getLogger(__name__)
_kept = {}


def fetch(address, **wanted):
    """Reads an address that answers in JSON. Returns None if it fails."""
    address += "?" + urllib.parse.urlencode(wanted)
    kept = _kept.get(address)
    if kept and kept[0] > time.monotonic():
        return kept[1]
    call = urllib.request.Request(address, headers={"User-Agent": AGENT})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(call, timeout=8) as answer:
                found = json.loads(answer.read(6_000_000))
            break
        except (OSError, ValueError) as error:
            log.warning("Lookup failed: %s: %s", address[:200], error)
    else:
        return None
    if len(_kept) > 60:
        _kept.clear()
    _kept[address] = (time.monotonic() + KEEP, found)
    return found


# -- The weather ------------------------------------------------------------


def weather(town, start=None, end=None):
    """Returns the weather in a town, day by day."""
    found = (fetch("https://geocoding-api.open-meteo.com/v1/search",
                   name=town, count=1, language="en") or {}).get("results")
    if not found:
        return {"error": "The weather for that town wasn't found."}
    spot, today = found[0], date.today()
    start = max(start or today, today)
    end = min(max(end or start + timedelta(days=2), start),
              start + timedelta(days=9))
    where = {"latitude": spot["latitude"], "longitude": spot["longitude"],
             "timezone": "auto"}
    daily = "temperature_2m_max,temperature_2m_min,precipitation_sum"
    answer = {"town": "{}, {}".format(spot["name"], spot.get("country", "")),
              "source": "https://open-meteo.com/"}
    if end <= today + timedelta(days=14):
        data = fetch("https://api.open-meteo.com/v1/forecast", **where,
                     current="temperature_2m,precipitation,wind_speed_10m",
                     daily=daily, start_date=start.isoformat(),
                     end_date=end.isoformat())
        answer["kind"] = "forecast"
    else:
        back = 364 * ((end - today).days // 364 + 1)
        data = fetch("https://archive-api.open-meteo.com/v1/archive",
                     **where, daily=daily,
                     start_date=(start - timedelta(days=back)).isoformat(),
                     end_date=(end - timedelta(days=back)).isoformat())
        answer["kind"] = "It is too early for a forecast. This is how it " \
            "was on these days in {}, one year only and not an average. " \
            "Say so.".format((start - timedelta(days=back)).year)
    if not data or not data.get("daily"):
        return {"error": "The weather service didn't answer."}
    if start == today and data.get("current"):
        now = data["current"]
        answer["now"] = {"celsius": now.get("temperature_2m"),
                         "rain_mm": now.get("precipitation"),
                         "wind_km_h": now.get("wind_speed_10m")}
    days = data["daily"]
    answer["days"] = [
        {"date": day, "high_celsius": high, "low_celsius": low,
         "rain_mm": rain} for day, high, low, rain in zip(
            days["time"], days["temperature_2m_max"],
            days["temperature_2m_min"], days["precipitation_sum"])]
    return answer


# -- The travel guide -------------------------------------------------------


def things_to_do(town):
    """Returns the places that Wikivoyage lists for a town."""
    page = _guide_page(town)
    if not page:
        return []
    title, text = page
    groups = [listings(title, text)]
    # Big cities have a page for each district. The guide may know the town
    # by another name, so its own title counts.
    parts = list(dict.fromkeys(re.findall(
        r"\[\[(" + re.escape(title) + r"/[^\]|#]+)", text)))[:10]
    if parts and len([i for i in groups[0] if i["kind"] == "see"]) < 12:
        with ThreadPoolExecutor(5) as pool:
            groups += [listings(*found) for found in
                       pool.map(_guide_page, parts) if found]
    # One from each district in turn, so that none crowds out the others.
    unique = {}
    for turn in zip_longest(*groups):
        for item in turn:
            if item:
                unique.setdefault(item["name"].lower(), item)
    return list(unique.values())


def _guide_page(title):
    """Returns the title and the source of a page in the guide."""
    data = fetch(GUIDE + "w/api.php", action="query", prop="revisions",
                 rvprop="content", rvslots="main", redirects=1,
                 titles=title, format="json", formatversion=2)
    for page in ((data or {}).get("query") or {}).get("pages", []):
        if page.get("revisions"):
            return page["title"], page["revisions"][0]["slots"]["main"][
                "content"]
    return None


def listings(title, text):
    """Reads the listings out of a page's source."""
    found = []
    address = GUIDE + "wiki/" + urllib.parse.quote(title.replace(" ", "_"))
    for match in re.finditer(r"\{\{\s*(see|do|eat|drink|listing)\s*\|",
                             text, re.I):
        fields = _fields(text, match.end())
        kind = match.group(1).lower()
        if kind == "listing":
            kind = fields.get("type", "").lower()
        about = plain(fields.get("content", ""))
        name = plain(fields.get("name", ""))
        if kind not in KINDS or not name or len(about) < 30 or \
                CLOSED.search(about):
            continue
        area = plain(fields.get("address", ""))
        if "/" in title:
            area = title.split("/", 1)[1]
        found.append({
            "kind": kind, "name": name[:100], "area": area[:80],
            "about": about[:400], "price": plain(
                fields.get("price", ""))[:120],
            "hours": plain(fields.get("hours", ""))[:120], "url": address,
            "at": position(fields)})
    return found


def position(fields):
    """Returns the latitude and longitude of a listing, if it has them."""
    try:
        spot = [round(float(fields["lat"]), 5),
                round(float(fields["long"]), 5)]
    except (KeyError, ValueError):
        return None
    return spot if abs(spot[0]) <= 90 and abs(spot[1]) <= 180 else None


def _fields(text, start):
    """Splits a template into its fields, minding what is nested in it."""
    depth, piece, pieces, i = 0, start, [], start
    while i < len(text):
        two = text[i:i + 2]
        if two in ("{{", "[["):
            depth += 1
            i += 2
            continue
        if two in ("}}", "]]"):
            if depth == 0:
                break
            depth -= 1
            i += 2
            continue
        if text[i] == "|" and depth == 0:
            pieces.append(text[piece:i])
            piece = i + 1
        i += 1
    pieces.append(text[piece:i])
    fields = {}
    for item in pieces:
        name, equals, value = item.partition("=")
        if equals:
            fields[name.strip().lower()] = value.strip()
    return fields


def plain(text):
    """Turns wiki source into plain text."""
    text = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", text,
                  flags=re.S)
    text = re.sub(r"\{\{\s*([A-Z]{3})\s*\|([^{}|]*)[^{}]*\}\}", r"\1 \2",
                  text)
    for _ in range(3):
        text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    text = re.sub(r"\[\[(?:File|Image):[^\]]*\]\]", "", text, flags=re.I)
    text = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", text)
    text = re.sub(r"<[^>]*>|'{2,}", "", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


# -- Anything else ----------------------------------------------------------


def look_up(question):
    """Searches Wikipedia and returns the start of the best articles."""
    data = fetch(WIKIPEDIA + "w/api.php", action="query",
                 generator="search", gsrsearch=question[:200], gsrlimit=3,
                 prop="extracts|info", exintro=1, explaintext=1,
                 exlimit="max", inprop="url", format="json",
                 formatversion=2)
    if data is None:
        return {"error": "The search didn't answer."}
    pages = sorted((data.get("query") or {}).get("pages", []),
                   key=lambda p: p.get("index", 9))
    return {"results": [{
        "title": p["title"], "url": p.get("fullurl"),
        "text": (p.get("extract") or "")[:1200]} for p in pages]}
