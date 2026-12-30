#!/usr/bin/env python3
"""Makes the pictures of the README from the real site.

- app-*.gif are screen recordings of the site, run on this computer.
- sim-*.gif are simulations that call the site's own functions
  (readme_sims.py), and the drawings come from readme_drawings.py.

    pip install -r requirements.txt playwright pillow
    playwright install chromium
    export README_DATABASE_URL=postgresql://...   # empty and disposable!
    python3 scripts/readme_media.py [name ...]

THE DATABASE IS EMPTIED FIRST. No AI key is needed: a small stand-in on this
computer plays the language model. It only says what is written below, and
everything around it (tools, cards, checks, bookings) is the site itself.
"""
import io
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT, OUT = HERE.parent, HERE.parent / "docs" / "readme"
PORT, MODEL_PORT = 8830, 8831
URL = "http://localhost:{}".format(PORT)
sys.path[:0] = [str(ROOT), str(HERE)]
for name in ("GEMINI_API_KEY", "STRIPE_SECRET_KEY", "SMTP_USER"):
    os.environ.pop(name, None)
os.environ["DATABASE_URL"] = os.environ.get("README_DATABASE_URL", "")
os.environ["AI_GATEWAY_URL"] = "http://127.0.0.1:{}".format(MODEL_PORT)
os.environ["AI_GATEWAY_API_KEY"] = "stand-in"
os.environ["AI_MODELS"] = "stand-in"

import psycopg  # noqa: E402
from PIL import Image  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

DOT = """(() => {
const s = document.createElement('style');
s.textContent = `#tap{position:fixed;z-index:99999;width:44px;height:44px;
margin:-22px;border-radius:50%;background:rgba(246,168,33,.6);
border:3px solid #1C2B33;pointer-events:none;opacity:0}#tap.on{opacity:1}
html{scrollbar-width:none;scroll-behavior:auto!important}
::-webkit-scrollbar{display:none}*{caret-color:transparent!important}`;
document.head.append(s);
const d = document.createElement('div'); d.id = 'tap';
document.documentElement.append(d);
window.__tap = (x, y, on) => { d.style.left = x + 'px';
d.style.top = y + 'px'; d.className = on ? 'on' : ''; };})()"""


# -- The stand-in for the language model ------------------------------------


class StandIn(BaseHTTPRequestHandler):
    """Speaks like the models' services, but only knows two lines."""

    def log_message(self, *_):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(
            self.headers["Content-Length"])))
        text = json.dumps(body["messages"])
        if "assistant of hbnb" not in text:
            # The planner's agents and the price agent get no answer here,
            # so the recording shows the site's own rules at work.
            time.sleep(1.4)
            self.send_error(500)
            return
        time.sleep(.7)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        tools = [m for m in body["messages"] if m["role"] == "tool"]
        if not tools:
            self.call("search_stays", {"text": "Cairo", "sort": "price"})
        elif len(tools) == 1:
            from datetime import date, timedelta
            start = date.today() + timedelta(days=24)
            self.call("propose_booking", {
                "id": json.loads(tools[0]["content"])["places"][0]["id"],
                "check_in": start.isoformat(),
                "check_out": (start + timedelta(days=2)).isoformat(),
                "guests": 2})
        else:
            for word in ("The cheapest place in Cairo is the Room above "
                         "the bakery. Press the button to hold it.").split(
                             " "):
                self.say({"content": word + " "})
                time.sleep(.07)
        self.wfile.write(b"data: [DONE]\n\n")

    def call(self, tool, arguments):
        """Asks for one of the site's tools."""
        self.say({"tool_calls": [{"index": 0, "id": "call_" + tool,
                                  "function": {
                                      "name": tool, "arguments":
                                      json.dumps(arguments)}}]})

    def say(self, delta):
        """Sends one piece of the answer."""
        self.wfile.write("data: {}\n\n".format(json.dumps(
            {"choices": [{"delta": delta}]})).encode())
        self.wfile.flush()


# -- Filming ----------------------------------------------------------------


class Film:
    """Collects screenshots and saves them as one GIF."""

    def __init__(self, page, width=800, crop=None):
        self.page, self.width, self.crop = page, width, crop
        self.frames = []

    def add(self, image, ms):
        """Adds a picture. The same picture again only lasts longer."""
        image = image.convert("RGB")
        if image.width != self.width:
            image = image.resize((self.width, round(
                image.height * self.width / image.width)), Image.LANCZOS)
        if self.frames and \
                self.frames[-1][0].tobytes() == image.tobytes():
            self.frames[-1][1] += ms
        else:
            self.frames.append([image, ms])

    def snap(self, ms=100):
        """Takes a screenshot."""
        clip = {"clip": dict(zip(("x", "y", "width", "height"), self.crop))
                } if self.crop else {}
        self.add(Image.open(io.BytesIO(self.page.screenshot(**clip))), ms)

    def play(self, times=6, ms=110):
        """Films for a moment."""
        for _ in range(times):
            self.page.wait_for_timeout(60)
            self.snap(ms)

    def tap(self, target, hold=900, times=3, load=False):
        """Presses something, with a dot where the finger is."""
        item = self.page.locator(target).first
        box = item.bounding_box()
        if box["y"] < 60 or box["y"] + box["height"] > 780:
            item.evaluate("e => e.scrollIntoView({block: 'center'})")
            self.page.wait_for_timeout(80)
            self.snap(500)
            box = item.bounding_box()
        self.page.evaluate("([x, y]) => __tap(x, y, 1)", [
            box["x"] + box["width"] / 2, box["y"] + box["height"] / 2])
        self.snap(320)
        if load:
            with self.page.expect_navigation():
                item.click()
            self.ready()
        else:
            item.click()
            self.page.evaluate("__tap(0, 0, 0)")
        self.play(times)
        self.snap(hold)

    def ready(self):
        """Waits until a new page has its pictures."""
        self.page.wait_for_load_state("networkidle")
        self.page.evaluate(DOT)

    def type(self, target, text, step=3):
        """Types a text."""
        self.page.click(target)
        for end in range(step, len(text) + step, step):
            self.page.fill(target, text[:end])
            self.snap(70)
        self.snap(400)

    def scroll(self, target, hold=1300, steps=8, above=90):
        """Scrolls softly to something."""
        start = self.page.evaluate("scrollY")
        end = self.page.evaluate(
            "([q, above]) => Math.min(document.documentElement.scrollHeight "
            "- innerHeight, document.querySelector(q)"
            ".getBoundingClientRect().top + scrollY - above)",
            [target, above])
        for step in range(1, steps + 1):
            part = step / steps
            part = part * part * (3 - 2 * part)
            self.page.evaluate("scrollTo(0, {})".format(
                start + (end - start) * part))
            self.snap(60)
        self.page.wait_for_timeout(150)
        self.snap(hold)

    def save(self, name, colors=112):
        """Writes the GIF, with one palette for all its frames."""
        some = [f[0] for f in self.frames[::max(
            1, len(self.frames) // 9)]][:9] + [self.frames[-1][0]]
        width, height = some[0].size
        sheet = Image.new("RGB", (width, height * len(some)))
        for number, image in enumerate(some):
            sheet.paste(image, (0, number * height))
        palette = sheet.quantize(colors, method=Image.Quantize.MEDIANCUT)
        done = [image.quantize(palette=palette, dither=Image.Dither.NONE)
                for image, _ in self.frames]
        path = OUT / (name + ".gif")
        done[0].save(path, save_all=True, append_images=done[1:], loop=0,
                     duration=[max(20, ms) for _, ms in self.frames],
                     disposal=1, optimize=False)
        print(name, len(done), "frames,", round(sum(
            ms for _, ms in self.frames) / 1000, 1), "s,",
            path.stat().st_size // 1024, "KB")


def visit(browser, path="/", demo=False, **options):
    """Opens the site in a new window."""
    context = browser.new_context(**dict({
        "viewport": {"width": 1280, "height": 800}, "locale": "en-US",
        "timezone_id": "Africa/Cairo", "reduced_motion": "reduce",
        "bypass_csp": True},
        **options))
    prepare(context)
    page = context.new_page()
    if demo:
        context.request.post(URL + "/demo", headers={"Origin": URL})
    page.goto(URL + path)
    page.wait_for_load_state("networkidle")
    page.evaluate(DOT)
    return page


def prepare(context):
    """Without internet, photos can come from a folder (README_PHOTOS).

    The maps are left out then, because they would be empty.
    """
    folder = os.environ.get("README_PHOTOS")
    if not folder:
        return

    def photo(route):
        name = route.request.url.split("?")[0].rsplit("/", 1)[1]
        path = Path(folder) / (name + ".jpg")
        if path.exists():
            route.fulfill(path=str(path), content_type="image/jpeg")
        else:
            route.abort()
    context.route("https://images.unsplash.com/**", photo)
    context.route("https://tile.openstreetmap.org/**",
                  lambda route: route.abort())
    context.add_init_script("""addEventListener('DOMContentLoaded', () => {
        const s = document.createElement('style');
        s.textContent = '.map, .map + .hint { display: none !important }';
        document.head.append(s); })""")


# -- The recordings ---------------------------------------------------------


def days(ahead):
    """Returns a date some days from now."""
    from datetime import date, timedelta
    return (date.today() + timedelta(days=ahead)).isoformat()


def booking(browser):
    """From a place to a paid booking, with a declined card on the way."""
    page = visit(browser, "/places/50000000-0000-4000-8000-000000000007",
                 demo=True)
    film = Film(page)
    film.snap(1300)
    film.scroll(".reserve", 500)
    first, last = days(17), days(20)
    for day in (first, last):
        film.tap("[data-day='{}']".format(day), 600, 1)
    film.tap(".reserve button:not([type=button])", 1300, 1, load=True)
    film.tap("main form button:not(.plain)", 1100, 1, load=True)
    film.tap("input[value=bad]", 500, 1)
    film.tap("main form button:not(.plain)", 1600, 1, load=True)
    film.tap("input[value=good]", 400, 1)
    film.tap("main form button:not(.plain)", 2600, 1, load=True)
    film.save("app-booking")


def confirm(browser):
    """The assistant prepares a booking, the person confirms it."""
    page = visit(browser, "/", demo=True)
    film = Film(page)
    film.snap(900)
    film.tap(".ask", 700)
    film.type("#question", "Book the cheapest place in Cairo for two")
    page.keyboard.press("Enter")
    for _ in range(60):
        film.play(1, 90)
        if page.query_selector(".offer"):
            break
    film.play(3)
    film.snap(2200)
    film.tap(".offer button", 2600, 4)
    film.save("app-confirm")


def planner(browser):
    """Five agents make a plan, and it can be changed by hand."""
    page = visit(browser, "/plan", demo=True)
    page.select_option("#town", "Alexandria")
    page.fill("#check_in", days(30))
    film = Film(page)
    film.snap(700)
    film.type("#wishes", "The sea, old stones, a long walk")
    film.tap("[data-planner] button", 100, 1)
    while "/trips/" not in page.url:
        film.play(1, 100)
    film.ready()
    film.snap(1600)
    film.scroll("main h2", 1200)
    page.evaluate("document.querySelector('.day, .days').id = 'days'")
    film.scroll("#days", 2600)
    film.save("app-planner")


def hosting(browser):
    """The host's numbers, and a price that explains itself."""
    page = visit(browser, "/hosting", demo=True)
    film = Film(page)
    film.snap(2000)
    film.tap("[data-price]", 200, 14)
    page.wait_for_selector(".advice:not([hidden])")
    film.play(2)
    film.snap(3200)
    film.save("app-hosting", 64)


def arabic(browser):
    """The same page in Arabic, from right to left."""
    page = visit(browser, "/")
    film = Film(page)
    film.snap(1500)
    film.tap(".switch button", 2000, 1, load=True)
    page.goto(URL + "/places/50000000-0000-4000-8000-000000000007")
    film.ready()
    film.snap(2600)
    film.save("app-arabic")


def console(browser):
    """The 2024 console, still working."""
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    folder = Path(os.environ.get("TMPDIR", "/tmp")) / "readme-console"
    folder.mkdir(exist_ok=True)
    (folder / "file.json").unlink(missing_ok=True)

    def run(typed):
        done = subprocess.run(
            [sys.executable, str(ROOT / "console.py")], cwd=folder, env=env,
            input=typed + "\n", capture_output=True, text=True)
        return done.stdout.replace("(hbnb)", "").strip()
    shown, number = [], None
    page = browser.new_page(viewport={"width": 880, "height": 372})
    page.set_content("""<style>body{margin:0;background:#1C2B33;color:#DDEFEF;
        font:17px/1.6 "DejaVu Sans Mono",monospace;padding:22px 26px}
        i{color:#F6A821;font-style:normal}pre{margin:0;white-space:pre-wrap;
        font:inherit}</style><pre></pre>""")
    film = Film(page, 760)

    def show(text, cursor=True):
        page.evaluate(
            "([past, now, c]) => { const p = document.querySelector('pre');"
            "p.innerHTML = past + '<i>(hbnb)</i> ' + now + (c ? '▋' : '') }",
            ["".join(shown), text, cursor])
    show("")
    film.snap(600)
    for template in ("create User", 'User.update("{}", "first_name", '
                     '"Worof")', "show User {}", "count User", "quit"):
        line = template.format(number)
        for end in range(1, len(line) + 1, 3):
            show(line[:end])
            film.snap(45)
        show(line)
        film.snap(350)
        out = run(line)
        number = number or out.split()[0]
        shown.append("<i>(hbnb)</i> {}\n{}".format(
            line, out + "\n" if out else ""))
        show("")
        film.snap(900)
    film.snap(1500)
    film.save("app-console", 32)


FILMS = {"booking": booking, "confirm": confirm, "planner": planner,
         "hosting": hosting, "arabic": arabic, "console": console}


def main():
    """Empties the database, starts the site and films it."""
    if not os.environ["DATABASE_URL"]:
        sys.exit("Set README_DATABASE_URL to an empty, disposable database.")
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as db:
        db.execute("drop schema public cascade")
        db.execute("create schema public")
    subprocess.run([sys.executable, "setup_db.py"], cwd=ROOT, check=True)
    import readme_drawings
    import readme_guide
    import readme_sims
    from web import create_app, lookup, security
    security.limit = lambda *_: None
    lookup._guide_page = readme_guide.page
    app = create_app()
    OUT.mkdir(parents=True, exist_ok=True)
    for server in (ThreadingHTTPServer(("127.0.0.1", MODEL_PORT), StandIn),
                   make_server("localhost", PORT, app, threaded=True)):
        threading.Thread(target=server.serve_forever, daemon=True).start()
    FILMS.update({k: lambda b, f=f: f(b, app, Film, OUT)
                  for k, f in {**readme_sims.SIMS,
                               **readme_drawings.DRAWINGS}.items()})
    wanted = sys.argv[1:] or list(FILMS)
    with sync_playwright() as play:
        browser = play.chromium.launch(
            executable_path=os.environ.get("README_CHROME") or None)
        for name in wanted:
            FILMS[name](browser)
        browser.close()


if __name__ == "__main__":
    main()
