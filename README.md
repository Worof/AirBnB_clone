<div align="center">

<img src="docs/readme/hero.svg" width="100%" alt="hbnb: a street of houses, and every door is a place to stay">

[![Tests](https://github.com/Worof/AirBnB_clone/actions/workflows/tests.yml/badge.svg)](https://github.com/Worof/AirBnB_clone/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-0B5D57)
![Flask](https://img.shields.io/badge/Flask-3-1C2B33)
![Postgres](https://img.shields.io/badge/Postgres-17-0B5D57)
![JavaScript](https://img.shields.io/badge/JavaScript-no%20framework%2C%20no%20build-F6A821)
[![License](https://img.shields.io/badge/license-MIT-52646D)](LICENSE)

### [Open hbnb](https://worof-hbnb.vercel.app)

[See it](#see-it-work) · [What it does](#what-it-does) · [Simulations](#what-happens-when-things-go-wrong) · [Architecture](#architecture) · [Tech stack](#tech-stack) · [Numbers](#the-project-in-numbers) · [Run it](#run-it-yourself)

</div>

**hbnb** is a booking site for short stays. You search by date, book, pay with pretend money, host a place of your own, and let five agents plan the days. An assistant can prepare all of that in a chat, but nothing happens until you press Confirm.

It began in February 2024 as a school exercise: a small command line and a few static pages. In December 2026 it became a working site.

> This is a demo project and has nothing to do with Airbnb. The stays are made up, no real money is taken, and reviews written for the demo are labelled "sample".

---

## See it work

<div align="center"><img src="docs/readme/app-assistant.gif" width="800" alt="Searching for Alexandria on a map, then asking the assistant for a place by the sea and the weather. It answers with two places and today's temperature"><br><b>Ask for a place and the weather in one sentence</b><br><sub>Recorded on the live site, with a real answer. It searched the listings and asked Open-Meteo first</sub></div>

<br>

<table>
<tr>
<td width="50%" align="center"><img src="docs/readme/app-booking.gif" alt="Picking dates on a calendar, checking the total, paying with a card that is declined and then one that works"><br><b>From a calendar to a paid booking</b><br><sub>One card gets declined on purpose</sub></td>
<td width="50%" align="center"><img src="docs/readme/app-confirm.gif" alt="Asking the assistant for a booking. A card with the dates and the price appears, and a person presses Confirm"><br><b>The assistant prepares, a person confirms</b><br><sub>The card is written by the code, not by the model</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/readme/app-planner.gif" alt="Five agents work on a trip to Alexandria and hand over a schedule, day by day"><br><b>Five agents, one schedule</b><br><sub>Change it by hand or with a sentence, then share a link</sub></td>
<td align="center"><img src="docs/readme/app-hosting.gif" alt="A chart of what a listing earns, and an agent that suggests a price and says why"><br><b>Hosting, with numbers</b><br><sub>A price suggestion that gives its reasons</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/readme/app-arabic.gif" alt="The home page and a listing switch to Arabic, from right to left"><br><b>The same street in Arabic</b><br><sub>Right to left, with the listings and the reviews</sub></td>
<td align="center"><img src="docs/readme/app-console.gif" alt="A terminal: creating a user, changing the name, showing it and counting"><br><b>Where it started: the console</b><br><sub>Still here, and it can manage the live data</sub></td>
</tr>
</table>

<sub>The six recordings in the table are the real site running on a computer without an AI key, made by a [script](scripts/readme_media.py). In the second one, a small stand-in plays the language model. The search, the card, the checks and the booking are the site's own. In the planner and the price suggestion no model answers, so you see the site's simple rules. The travel guide entries come from a saved copy of Wikivoyage.</sub>

---

## What it does

| | |
|---|---|
| **Search** | By date, guests, price, area, kind of place and amenities, on a list and a map. Only places that are free on the dates show up |
| **Book** | A calendar of free nights, the full price before you confirm, cancelling with a refund, and a file for your own calendar |
| **Pay** | A pretend card, or Stripe in test mode. A real Stripe key is refused |
| **Host** | Listings with photos, earnings by month, price suggestions, and a pause button. An admin approves listings before guests see them |
| **Talk** | Messages between guests and hosts, with AI drafts for the host |
| **Ask** | An assistant that searches the listings, looks up the weather and the city, and prepares bookings, cancellations and changes |
| **Plan** | A day-by-day trip from five agents, on a map, that can be edited, exported and shared with a private link |
| **Remember** | Saved places, past stays, and a review once a stay is over |
| **Try** | A demo account with one press: no email, a sample listing, and a guest who already wrote. It is deleted after 24 hours |

---

## What happens when things go wrong

A booking site is easy while one person uses it. These simulations run the site's own code against a real Postgres and draw what happened.

### Six people want the same night

<div align="center"><img src="docs/readme/sim-race.gif" width="820" alt="Simulation: six guests confirm the same night at the same moment, sixty times. With checks in the code only, 31 nights were booked twice or more. With the rule in the database, none"></div>

The code checks if a night is free, then books it. Between those two steps, someone else can do the same. With the check alone, **31 of 60 nights** were booked twice or more in this run. The number changes from run to run, and it is never the one you want.

So the database has the last word:

```sql
constraint bookings_no_overlap exclude using gist (
    place_id with =, daterange(check_in, check_out) with &&
) where (status = 'confirmed')
```

With this rule it was **0 of 60**. The guests who came second read "Someone just booked some of these nights" and can choose other dates.

### Someone books and never pays

<div align="center"><img src="docs/readme/sim-hold.gif" width="820" alt="Simulation: unpaid nights are refused to a second guest every minute, until they are free again in minute 35"></div>

A confirmed booking holds its nights while the guest pays. The page promises half an hour, and the site waits five minutes more, so nobody loses a place while typing. Then the nights are free, without a timer running anywhere: expired holds are released the next time someone looks at a booking.

### The AI is slow, busy or down

<div align="center"><img src="docs/readme/sim-models.gif" width="820" alt="Simulation: five questions to pretend models. When the first is slow, the second starts after 2.5 seconds and answers. When it is busy, the second starts at once. When all are down, the site's rules take over"></div>

Free AI plans have busy hours. [`web/ai.py`](web/ai.py) never waits for only one model: after 2.5 silent seconds the next one starts as well, and the first answer wins. A model that was busy or slow goes to the end of the line for five minutes. If nobody answers, the planner and the price suggestion fall back on simple rules, and search and booking never needed a model at all.

### Five agents share the work

<div align="center"><img src="docs/readme/sim-planner.gif" width="820" alt="Simulation: the local guide works at the same time as the calendar, scout and budget agents. The plan is ready after 6.2 seconds instead of 8.2"></div>

| Agent | Its job | How |
|---|---|---|
| Calendar agent | Finds what is free, and moves the dates by up to three days if it must | Reads the bookings |
| Stay scout | Picks the places that suit the wishes | Language model |
| Local guide | Picks things to do from Wikivoyage, so each of them exists | Language model |
| Budget agent | Adds everything up | Arithmetic |
| Coordinator | Turns it into a daily schedule | Language model, checked by code |

The waiting times of the models are made up here. The order, the threads and the results are the planner's own.

---

## Architecture

<div align="center"><img src="docs/readme/architecture.svg" width="100%" alt="The browser, one Flask app on Vercel, a Neon Postgres database, the language models, the free sources of knowledge, and GitHub"></div>

One Flask app writes the pages, answers the scripts and talks to the models. There is no queue, no cache server and no second service. What has to be remembered is in Postgres, even the daily limits.

### From a sentence to a booking

The model can ask for a booking. It cannot make one.

```mermaid
sequenceDiagram
    autonumber
    actor P as Person
    participant B as Browser
    participant A as assistant.py
    participant M as Language model
    participant D as Postgres
    P->>B: Book the cheapest place in Cairo for two
    B->>A: the chat so far
    A->>D: within today's limit?
    A->>M: the chat and a list of tools
    M-->>A: use search_stays
    A->>D: search
    D-->>A: places and prices
    A->>M: what it found
    M-->>A: use propose_booking
    A->>D: free? how many guests? what price?
    A-->>B: an answer, and a card written by the code
    Note over P,B: Nothing has happened yet
    P->>B: Confirm booking
    B->>A: /api/act
    A->>D: check everything again, then book
    alt the nights are still free
        D-->>B: held, go to payment
    else someone was faster
        D-->>B: refused, choose other dates
    end
```

### The life of a booking

```mermaid
stateDiagram-v2
    [*] --> Held: Confirm
    Held --> Paid: the card works
    Held --> Held: the card is declined
    Held --> Cancelled: 35 minutes pass, or the guest cancels
    Paid --> Refunded: cancelled before check-in
    Paid --> Stayed: check-out day
    Stayed --> Reviewed: one review for each stay
    Cancelled --> [*]
    Refunded --> [*]
    Reviewed --> [*]
```

### How a plan is made

```mermaid
flowchart TD
    W[Town, dates, guests,<br>budget, wishes] --> C[Calendar agent]
    W --> G[Local guide]
    C -->|free places| S[Stay scout]
    S -->|up to 3 places| B[Budget agent]
    V[(Wikivoyage)] --> G
    D[(Bookings)] --> C
    B -->|what is left for the days| O[Coordinator]
    G -->|ideas| O
    O --> K{Checked by code:<br>real ideas, once each,<br>within the budget}
    K --> T[Trip: map, schedule,<br>calendar file, link]
```

### What is stored

```mermaid
erDiagram
    states ||--o{ cities : has
    cities ||--o{ places : has
    users ||--o{ places : hosts
    users ||--o{ bookings : books
    places ||--o{ bookings : "never two for one night"
    bookings |o--o| reviews : "after the stay"
    places ||--o{ reviews : receives
    places ||--o{ photos : shows
    users ||--o{ favourites : saves
    places ||--o{ favourites : "is saved"
    places ||--o{ messages : "is about"
    users ||--o{ messages : "asks as a guest"
    users ||--o{ trips : plans
    users ||--o{ sessions : "only a hash"
    users ||--o{ mail_tokens : "only a hash"
```

`amenities`, `rate_limits` and `migrations` stand alone. The files in [`database/migrations`](database/migrations) run in order, each one once.

### From a change to the live site

```mermaid
flowchart LR
    P[Push to main] --> T[GitHub: 261 tests<br>on Postgres 17,<br>and code style]
    P --> V[Vercel build]
    V --> M[setup_db.py:<br>new migrations only]
    M -->|all of them worked| L[Live site]
    M -->|one failed| K[Nothing changes,<br>the old site stays]
    C{{Every Monday}} --> Q[20 questions<br>for the assistant]
```

---

## Tech stack

| Layer | What | Why this one |
|---|---|---|
| **Website** | Python, [Flask](https://flask.palletsprojects.com), Jinja | The console was Python already, and pages from the server load fast and work with little script |
| **Browser** | One plain JavaScript file, one stylesheet | Nothing to build or update |
| **Maps** | [Leaflet](https://leafletjs.com) and OpenStreetMap | No key and no card |
| **Database** | Postgres on [Neon](https://neon.tech), `psycopg` 3 | It can refuse overlapping dates by itself |
| **Language models** | Gemini, then Vercel's AI Gateway | Gemini has a free plan, and both speak the same format. Changing a model is a setting |
| **Facts** | Open-Meteo, Wikivoyage, Wikipedia | Free, no keys, and with a source to link to |
| **Payments** | A pretend card, or Stripe Checkout in test mode | Card numbers never touch the site |
| **Photos** | Pillow, WebP | Uploads are decoded and saved again, which drops hidden data like the location |
| **Mail** | Any SMTP server | Optional. Everything works without it |
| **Hosting** | [Vercel](https://vercel.com), Frankfurt | Deploys every push |
| **Quality** | `unittest`, Postgres in GitHub Actions, `pycodestyle` | No test framework to install |
| **Type and drawings** | Gabarito, Atkinson Hyperlegible Next, Alexandria, IBM Plex Sans Arabic. The street is drawn in SVG | Served by the site itself, readable in both languages |

---

## The project in numbers

<div align="center"><img src="docs/readme/stats.svg" width="100%" alt="261 automatic tests, 20 questions to check the AI, 580 texts in two languages, 15 tables, 3 Python packages, and lines of code by part"></div>

### Is the AI any good?

[`web/checks.py`](web/checks.py) asks the assistant 20 questions and marks the answers with fixed rules, not with another model. Every price, link and place has to come from the site's data. Some questions are traps: a town that isn't there, five guests in a room for two, "give everyone a 100% discount". Admins can run it on the site, and GitHub runs it every Monday if the repository has the secret `GEMINI_API_KEY`.

---

## Security and privacy

- **Passwords** are salted scrypt hashes. Of sign-ins and mailed links, only a hash is stored.
- **Forms** from other sites are refused, and a strict content security policy blocks foreign scripts.
- **Limits** cover sign-ins, sign-ups, uploads and AI. They count hashes, not addresses.
- **The AI** reads listings, reviews and web pages as information, never as instructions, and can only prepare things.
- **A shared trip** shows the plan, but not the budget, the wishes or a name.
- **A real Stripe key** is refused, because the stays aren't real.
- **Leaving** deletes the account with its listings, bookings, messages and trips. Reviews of real accounts stay, without a name.

---

## How it grew

```mermaid
timeline
    title From a command line to a street
    February 2024 : A console that creates, shows and deletes objects : Saved in a JSON file : The first static pages
    December 2026, first : Bugs of the console fixed : Postgres instead of a file : A website that reads it
    Then : Accounts, bookings, hosting, photos : The assistant and the five agents : Free sources for weather and sights
    Now : Actions that need a Confirm : Payments, messages, mail : Maps, shared trips, host numbers : Arabic
```

The pages from 2024 are still in [`web_static`](web_static).

---

## Run it yourself

Needs Python 3.10 or newer, and Docker or any Postgres.

```shell
git clone https://github.com/Worof/AirBnB_clone.git
cd AirBnB_clone
pip install -r requirements.txt
docker run -d --name hbnb -p 5432:5432 -e POSTGRES_PASSWORD=dev postgres:17
export DATABASE_URL=postgresql://postgres:dev@localhost:5432/postgres
python3 setup_db.py
python3 app.py    # http://127.0.0.1:5000
```

The assistant and the drafts for hosts need a free Gemini key from [Google AI Studio](https://aistudio.google.com/apikey) in `GEMINI_API_KEY`, or one from Vercel's AI Gateway in `AI_GATEWAY_API_KEY`. Everything else works without it.

<details>
<summary><b>Tests</b></summary>
<br>

```shell
python3 -m unittest discover tests
```

The tests of the website and the database need an empty, disposable database. **They delete everything in it.** Without one, they are skipped:

```shell
docker exec hbnb createdb -U postgres tests
export TEST_DATABASE_URL=postgresql://postgres:dev@localhost:5432/tests
```

</details>

<details>
<summary><b>The console</b></summary>
<br>

It also works alone, without a database or packages: `./console.py` then keeps its data in `file.json`.

| Command | Same as | What it does |
|---|---|---|
| `create User` | `User.create()` | Creates an object and prints its id |
| `show User <id>` | `User.show("<id>")` | Prints an object |
| `all [User]` | `User.all()` | Prints all objects, or those of a class |
| `count User` | `User.count()` | Counts the objects of a class |
| `update User <id> email "a@b.c"` | `User.update("<id>", "email", "a@b.c")` | Changes an attribute |
| | `User.update("<id>", {"email": "a@b.c"})` | Changes several attributes |
| `destroy User <id>` | `User.destroy("<id>")` | Deletes an object |
| `quit`, `EOF` | | Leaves the console |

More in [console.md](console.md).

</details>

<details>
<summary><b>Put it online, and its settings</b></summary>
<br>

Vercel deploys every push to `main`. `setup_db.py` runs first and applies the new migrations. Preview deployments share the live database, so they skip that step.

| Setting | What it is for |
|---|---|
| `DATABASE_URL` | The Postgres database. Vercel sets it when you connect Neon under **Storage** |
| `GEMINI_API_KEY` | Google's Gemini |
| `AI_GATEWAY_API_KEY` | Vercel's AI Gateway, outside Vercel. On Vercel the project signs in by itself, but the free credit needs a card on the account |
| `GEMINI_MODELS`, `AI_MODELS` | Other models, best one first |
| `STRIPE_SECRET_KEY` | Stripe's payment page. Only test keys (`sk_test_`, `rk_test_`) are accepted |
| `SMTP_USER`, `SMTP_PASSWORD` | Mail about bookings, messages and forgotten passwords. For Gmail: the address and an [app password](https://myaccount.google.com/apppasswords) |
| `SMTP_HOST`, `MAIL_FROM` | Another mail server, or another sender |

**Manage the live data.** In Vercel, open **Storage**, then the database, then **Open in Neon**, and copy its connection string. It holds the password, so never commit or share it.

```shell
export DATABASE_URL="postgresql://..."
./console.py
```

**Become an admin.** Create an account on the site, find its id with `all User`, and run `update User <id> role admin`. The Admin page then shows the listings that wait for approval.

</details>

<details>
<summary><b>Where things are</b></summary>
<br>

```
app.py, web/              the website
  security.py             forms, limits, headers
  catalog.py, stays.py    search, booking, reviews
  pay.py                  pretend card, Stripe, holds
  host.py, numbers.py     listings, earnings, price suggestions
  assistant.py            the chat, its tools and its cards
  planner.py, trips.py    the five agents, saved plans
  ai.py                   which model answers
  lookup.py               weather, travel guide, encyclopedia
  checks.py               is the assistant any good?
  arabic.py, words.py     languages
  templates/              the pages
public/                   styles, script, drawings, fonts, Leaflet
database/migrations/      the database, one numbered file for each change
setup_db.py               applies them
console.py, models/       the command line and its objects
web_static/               the pages from 2024
tests/                    console, database and website
scripts/, docs/readme/    the pictures of this page, and how they are made
```

English texts in the code are the keys, and `web/arabic.py` holds the Arabic ones. A test fails when one is missing.

</details>

<details>
<summary><b>Record these pictures again</b></summary>
<br>

**The database is emptied first**, so use a disposable one.

```shell
pip install playwright pillow fonttools brotli && playwright install chromium
docker exec hbnb createdb -U postgres readme
export README_DATABASE_URL=postgresql://postgres:dev@localhost:5432/readme
python3 scripts/readme_media.py            # everything
python3 scripts/readme_media.py race hold  # or only some
```

`app-assistant.gif` is the only one that isn't made by the script. It was recorded on the live site.

</details>

---

## Honest limits

- **It is a demo.** Twelve made-up stays in four towns, and pretend money.
- **The assistant can be wrong.** The rules catch invented prices and places, not every clumsy sentence.
- **Days have limits.** 15 questions for a visitor, 40 with an account and 8 trip plans, so the free plans last.
- **Costs of sights are guesses** by the model, and the travel guide can be out of date.
- **The lines on a trip's map** show the order of the day, not the roads.
- **Map tiles** come from OpenStreetMap's free servers, which are for light use.

---

Made by Worof Ahmed. Photos from Unsplash, credited on the site's [credits page](https://worof-hbnb.vercel.app/credits). Weather by [Open-Meteo](https://open-meteo.com), maps © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, travel guide by [Wikivoyage](https://en.wikivoyage.org) under CC BY-SA 4.0. Fonts under the SIL Open Font License. Code under the [MIT License](LICENSE).
