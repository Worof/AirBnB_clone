"""Simulations for the README. Each one calls the site's own functions and
draws what really happened, and none of the results are typed in by hand.

- race: guests confirm the same night at the same moment, with and without
  the rule in the database.
- hold: a second guest keeps trying while the first one doesn't pay.
- models: web/ai.py asks pretend models that are well, slow, busy or down.
- planner: web/planner.py runs its agents with pretend waiting times.
"""
import json
import threading
import time
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
import psycopg
import os

SEASIDE = "50000000-0000-4000-8000-000000000007"
INK, SOFT, LAGOON, MANGO = "#1C2B33", "#52646D", "#0B5D57", "#F6A821"
SKY, LINE, RED = "#DDEFEF", "#C7D3D5", "#B2331A"
STYLE = """<style>*{box-sizing:border-box}body{margin:0;background:#fff;
color:#1C2B33;font:19px/1.35 Atkinson,sans-serif;display:block}
#v{width:1000px;padding:26px 30px;position:relative}
h1{font:700 30px/1.15 Gabarito;margin:0 0 6px;letter-spacing:-.01em}
.s{color:#52646D;margin:0 0 18px;max-width:none}
b{font-family:Gabarito;font-weight:700}
.n{font:700 46px/1 Gabarito;font-variant-numeric:tabular-nums}
.abs{position:absolute;white-space:nowrap}</style>"""


def database(query, *values):
    """Runs a query in the disposable database."""
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as db:
        done = db.execute(query, values)
        return done.fetchall() if done.description else None


def canvas(browser, height):
    """Opens a white page with the fonts of the site."""
    from readme_media import URL
    page = browser.new_page(viewport={"width": 1000, "height": height},
                            bypass_csp=True)
    page.goto(URL + "/credits")
    page.evaluate("html => { document.body.innerHTML = html }",
                  STYLE + "<div id=v></div>")
    page.evaluate("Promise.all(['400 19px Atkinson', '600 19px Atkinson', "
                  "'700 30px Gabarito'].map(f => document.fonts.load(f)))")
    return page


def draw(film, html, ms):
    """Shows one moment and takes its picture."""
    film.page.evaluate("html => { document.querySelector('#v').innerHTML "
                       "= html }", html)
    film.snap(ms)


def guests(app, count):
    """Opens demo accounts, each in a browser of its own."""
    people = []
    for _ in range(count):
        person = app.test_client()
        person.post("/demo")
        people.append(person)
    return people


def try_to_book(person, start, nights=1):
    """Presses Confirm. Returns whether the nights are held."""
    answer = person.post("/places/{}/book".format(SEASIDE), data={
        "check_in": start.isoformat(), "guests": 1,
        "check_out": (start + timedelta(days=nights)).isoformat(),
        "total": nights * 95 + 20})
    return answer.status_code == 303


# -- Everybody wants the same night -----------------------------------------


def race(browser, app, film_class, out):
    """Six guests press Confirm together, night after night."""
    people, rounds = guests(app, 6), 60

    def play():
        """Returns how many bookings each night ended up with."""
        database("delete from bookings where place_id = %s", SEASIDE)
        results = []
        for number in range(rounds):
            night = date.today() + timedelta(days=40 + number)
            gate = threading.Barrier(len(people))

            def press(person, night=night, gate=gate):
                gate.wait()
                try_to_book(person, night)
            crowd = [threading.Thread(target=press, args=(p,))
                     for p in people]
            for one in crowd:
                one.start()
            for one in crowd:
                one.join()
            results.append(database(
                "select count(*) from bookings where place_id = %s and "
                "check_in = %s and status = 'confirmed'", SEASIDE,
                night)[0][0])
        database("delete from bookings where place_id = %s", SEASIDE)
        return results
    rule = database("select pg_get_constraintdef(oid) from pg_constraint "
                    "where conname = 'bookings_no_overlap'")[0][0]
    with_rule = play()
    database("alter table bookings drop constraint bookings_no_overlap")
    try:
        without = play()
    finally:
        database("delete from bookings where place_id = %s", SEASIDE)
        database("alter table bookings add constraint bookings_no_overlap "
                 + rule)
    print("race: double bookings", sum(n > 1 for n in with_rule), "with,",
          sum(n > 1 for n in without), "without, of", rounds)
    (out / "sim-race.json").write_text(json.dumps({
        "guests": len(people), "nights": rounds, "bookings_with_rule":
        with_rule, "bookings_without_rule": without}) + "\n")
    page = canvas(browser, 480)
    film = film_class(page, 820)

    def side(title, results, shown):
        cells = "".join(
            '<div style="width:34px;height:34px;border-radius:4px;'
            'font:700 17px/34px Gabarito;text-align:center;color:#fff;'
            'background:{}">{}</div>'.format(
                SKY if n >= shown else LAGOON if results[n] == 1 else RED,
                "" if n >= shown else results[n]) for n in range(rounds))
        bad = sum(n > 1 for n in results[:shown])
        return ('<div style="width:455px"><b style="font-size:22px">{}</b>'
                '<div style="display:flex;flex-wrap:wrap;gap:5px;width:390px;'
                'margin:12px 0 14px">{}</div><span class=n style="color:{}">'
                '{}</span> <span style="font-size:20px">{} booked twice or '
                'more</span></div>').format(
                    title, cells, RED if bad else LAGOON, bad,
                    "night" if bad == 1 else "nights")

    for shown in range(0, rounds + 1, 2):
        draw(film, "<h1>{} guests confirm the same night at the same "
             "moment</h1><p class=s>Each square is one night. The number is "
             "how many bookings it ended up with.</p><div style='display:"
             "flex;gap:30px'>{}{}</div>".format(
                 len(people), side("Checked by the code only", without,
                                   shown),
                 side("Refused by the database too", with_rule, shown)),
             700 if not shown else 4200 if shown == rounds else 110)
    film.save("sim-race", 48)


# -- Nights that nobody pays for --------------------------------------------


def hold(browser, app, film_class, out):
    """One guest holds two nights and never pays. Another keeps trying."""
    slow, eager = guests(app, 2)
    database("delete from bookings where place_id = %s", SEASIDE)
    start = date.today() + timedelta(days=50)
    assert try_to_book(slow, start, 2)
    tries = []
    for minute in range(0, 41):
        # Time passes by moving the end of the hold closer.
        database("update bookings set hold_until = now() + interval '35 "
                 "minutes' - make_interval(mins => %s) - interval '1 second'"
                 " where place_id = %s and payment = 'pending'", minute,
                 SEASIDE)
        got_it = try_to_book(eager, start, 2)
        tries.append(got_it)
        if got_it:
            break
    database("delete from bookings where place_id = %s", SEASIDE)
    end = len(tries) - 1
    print("hold: free again in minute", end)
    page = canvas(browser, 350)
    film = film_class(page, 820)

    def place(minute):
        return 30 + minute * 23.4

    for minute in range(end + 1):
        free = tries[minute]
        ticks = "".join(
            '<div class=abs style="left:{}px;top:300px;font-size:16px;color:'
            '{}">{}</div>'.format(place(m) - 5, SOFT, "{} min".format(m) if
                                  not m else m) for m in range(0, 41, 5))
        marks = "".join(
            '<div class=abs style="left:{}px;top:222px;width:17px;height:'
            '17px;border-radius:50%;background:{}"></div>'.format(
                place(m), LAGOON if tries[m] else RED)
            for m in range(minute + 1))
        said = "The nights are free again, so the second guest gets them." \
            if free else "Refused: some of these nights are already booked."
        draw(film, '<h1>Unpaid nights are held, then let go</h1>'
             '<p class=s>A guest confirms two nights and never pays. Another '
             'one tries every minute.</p>'
             '<div class=abs style="left:30px;top:122px;height:44px;width:'
             '{}px;background:{};border-radius:4px;color:{};line-height:44px;'
             'padding-left:14px"><b>{}</b></div>'
             '<div class=abs style="left:30px;top:188px;color:{}">{}</div>{}'
             '<div class=abs style="left:30px;top:290px;width:940px;height:'
             '2px;background:{}"></div>{}'.format(
                 max(250, place(minute) - 13), MANGO if not free else LAGOON,
                 INK if not free else "#fff",
                 "Held for the first guest" if not free else
                 "The hold has ended", LAGOON if free else RED, said, marks,
                 LINE, ticks),
             900 if not minute else 3600 if free else 130)
    film.save("sim-hold", 48)


# -- Which model answers ----------------------------------------------------


class Models(BaseHTTPRequestHandler):
    """Pretend models. Each has a mood for each question."""

    moods, asked = {}, []

    def log_message(self, *_):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(
            self.headers["Content-Length"])))
        wait, code = self.moods[body["model"]]
        self.asked.append((body["model"], time.monotonic()))
        time.sleep(wait)
        if code != 200:
            self.send_error(code)
            return
        try:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(("data: " + json.dumps({"choices": [{"delta": {
                "content": body["model"]}}]}) + "\n\ndata: [DONE]\n\n"
            ).encode())
        except OSError:
            pass  # Another model was first and nobody listens anymore.


def models(browser, app, film_class, out):
    """Five questions, and who answers them."""
    from web import ai
    server = ThreadingHTTPServer(("127.0.0.1", 8832), Models)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    names = ["First choice", "Second", "Third"]
    services = [("http://127.0.0.1:8832", "x", names)]
    well, fine = (1.2, 200), (1.3, 200)
    stories = [
        ("All is well", [well, fine, fine]),
        ("The first is slow", [(7, 200), fine, fine]),
        ("The first is busy", [(.3, 429), fine, fine]),
        ("Next question: it rests", [well, fine, fine]),
        ("Everything is down", [(.3, 500), (.3, 500), (.3, 500)])]
    ai._resting.clear()
    result = []
    for number, (title, moods) in enumerate(stories):
        Models.moods, Models.asked = dict(zip(names, moods)), []
        if title == "Everything is down" or title == "The first is busy":
            ai._resting.clear()
        began, winner = time.monotonic(), None
        try:
            for piece in ai.stream(services, [{"role": "user",
                                               "content": "?"}]):
                winner = piece["content"] if isinstance(piece, dict) \
                    else winner
        except ai.AIError:
            pass
        ended = time.monotonic() - began
        lanes = []
        for name, at in Models.asked:
            at -= began
            wait, code = Models.moods[name]
            lanes.append((name, at, min(ended, at + wait), "win" if name ==
                          winner else "fail" if code != 200 else "late"))
        print("models:", title, winner, round(ended, 1), "s")
        result.append((title, lanes, winner, ended))
    server.shutdown()
    page = canvas(browser, 700)
    film = film_class(page, 820)
    left, scale, longest = 290, 132, 4.3
    now = 0
    while now <= longest + .01:
        html = '<h1>Who answers when a model is slow, busy or down</h1><p ' \
            'class=s>The next one starts after 2.5 silent seconds, or at ' \
            'once after an error. The first answer wins.</p>'
        for number, (title, lanes, winner, ended) in enumerate(result):
            top = 112 + number * 112
            done = now >= ended
            html += '<div class=abs style="left:30px;right:30px;top:{}px;' \
                'height:1px;background:{}"></div><div class=abs style="left' \
                ':30px;top:{}px;font-size:21px"><b>{}</b></div>'.format(
                    top, LINE, top + 14, title)
            if done:
                html += '<div class=abs style="left:30px;top:{}px;color:{}' \
                    '">{}</div>'.format(
                        top + 44, LAGOON if winner else RED,
                        "Answer after {:.1f} s".format(ended) if winner else
                        "The site's own rules<br>take over")
            for lane, (name, start, end, how) in enumerate(lanes):
                if now < start:
                    continue
                color = MANGO if now < end or how == "late" and not done \
                    else {"win": LAGOON, "fail": RED, "late": LINE}[how]
                words = name + {"win": "", "fail": ": error",
                                "late": ": too late"}[how] \
                    if color != MANGO else name
                html += '<div class=abs style="left:{}px;top:{}px;width:{}' \
                    'px;height:25px;border-radius:4px;background:{}"></div>' \
                    '<div class=abs style="left:{}px;top:{}px;font-size:16px' \
                    '">{}</div>'.format(
                        left + start * scale, top + 14 + lane * 31,
                        max(6, (min(now, end) - start) * scale), color,
                        left + min(now, end) * scale + 10,
                        top + 15 + lane * 31, words)
        draw(film, html, 90 if now < longest - .05 else 4200)
        now += .1
    film.save("sim-models", 48)


# -- The agents side by side ------------------------------------------------


def planner(browser, app, film_class, out):
    """Runs the planner with pretend waits and draws who worked when."""
    from web import ai
    from web import planner as agents
    waits = {"You choose places": 2.0, "You are a local guide": 3.6,
             "You turn ideas": 2.6}

    def slow_model(_, prompt, *rest, **more):
        time.sleep(next(w for k, w in waits.items() if k in prompt))
        raise ai.AIError("pretend")
    person = database("insert into users (id, first_name, expires_at) values"
                      " (gen_random_uuid(), 'Sim', now() + interval '1 day')"
                      " returning id")[0][0]
    trip = {"town": "Alexandria", "check_in": date.today() +
            timedelta(days=30), "nights": 3, "guests": 2, "budget": 600,
            "wishes": "the sea"}
    seen, began = {}, time.monotonic()
    with app.test_request_context(), patch.object(
            ai, "ask_json", slow_model):
        for line in agents.run_agents(trip, person, []):
            event = json.loads(line)
            if "agent" in event:
                seen.setdefault(event["agent"], []).append(
                    (time.monotonic() - began, event["note"]))
    total = max(v[1][0] for v in seen.values())
    alone = sum(v[1][0] - v[0][0] for v in seen.values())
    print("planner: {:.1f} s side by side, {:.1f} s in a row".format(
        total, alone))
    page = canvas(browser, 480)
    film = film_class(page, 820)
    names = [("calendar", "Calendar agent"), ("scout", "Stay scout"),
             ("budget", "Budget agent"), ("guide", "Local guide"),
             ("coordinator", "Coordinator")]
    left, scale = 270, 84
    now = 0
    while now <= total + .15:
        html = '<h1>Five agents, one schedule</h1><p class=s>Three of them ' \
            'wait for each other. The guide doesn\'t have to, so it works ' \
            'at the same time.</p>'
        for number, (key, name) in enumerate(names):
            (start, first), (end, last) = seen[key][0], seen[key][1]
            top = 122 + number * 60
            active, done = now >= start, now >= end
            html += '<img class=abs src="/art/agent-{}.svg" style="left:30p' \
                'x;top:{}px;width:46px;height:46px;opacity:{}"><div class=ab' \
                's style="left:90px;top:{}px"><b>{}</b></div>'.format(
                    key, top, 1 if active else .35, top + 11, name)
            if active:
                width = max(7, (min(now, end) - start) * scale)
                html += '<div class=abs style="left:{}px;top:{}px;width:{}p' \
                    'x;height:46px;border-radius:4px;background:{}"></div>' \
                    '<div class=abs style="left:{}px;top:{}px;font-size:17px' \
                    '">{}</div>'.format(
                        left + start * scale, top, width,
                        LAGOON if done else MANGO,
                        left + start * scale + (
                            width + 10 if width < 330 else 12), top + 12,
                        '<span style="color:{}">{}</span>'.format(
                            INK if width < 330 or not done else "#fff",
                            last if done else first))
        if now >= total:
            html += '<div class=abs style="left:30px;top:434px">Ready after' \
                ' <b>{:.1f} s</b>. One after another it would take <b>{:.1f}' \
                ' s</b>.</div>'.format(total, alone)
        draw(film, html, 90 if now + .1 <= total + .15 else 4200)
        now += .1
    film.save("sim-planner", 64)


SIMS = {"race": race, "hold": hold, "models": models, "sim-planner": planner}
