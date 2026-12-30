# hbnb

A demo of a booking site for short stays: **https://worof-hbnb.vercel.app**

It began as a school exercise with a command interpreter and a few static
pages. This is a student project and has nothing to do with Airbnb. The stays
are made up, no real money is taken, and reviews that were written for the demo
are labelled "Sample review".

## What it does

- **Search** by date, guests, price, area, kind of place and amenities. Only
  places that are free on the dates show up.
- **Book and cancel.** The database refuses two bookings for the same night,
  even if two people confirm in the same moment. Unpaid nights are held for
  half an hour.
- **Pay** with a pretend card, or on Stripe in test mode.
- **Host.** Add listings with photos, see what they earn, and let an agent
  suggest a price. An admin approves listings before guests see them.
- **Messages** between guests and hosts, with drafts by AI for the host.
- **Review** a stay once it's over, and save places for later.
- **Assistant.** A chat that searches the listings, looks things up online and
  prepares bookings, cancellations and changes. They only happen when the
  person presses Confirm.
- **Maps** of the stays and of each trip.
- **English and Arabic**, with a right-to-left layout.
- **Trip planner.** Five agents work on one schedule, which can then be changed
  by hand or with a sentence, and shared with a private link:

| Agent | Its job | How |
| --- | --- | --- |
| Calendar agent | Finds what's free, and moves the dates if it must | Reads the bookings |
| Stay scout | Picks the places that suit the wishes | Language model |
| Local guide | Picks things to do from Wikivoyage, at the same time as the others | Language model |
| Budget agent | Adds everything up | Arithmetic |
| Coordinator | Turns it into a daily schedule | Language model, checked by code |

- **Demo accounts** open with one press, and are deleted after 24 hours.

## Where things are

| Part | Where |
| --- | --- |
| Website (Flask) | `app.py`, `web/` |
| Styles, scripts, drawings, fonts | `public/` |
| Database changes, run in order | `database/migrations/`, `setup_db.py` |
| Command interpreter and its models | `console.py`, `models/` |
| The original static page exercises | `web_static/` |

## Run it on your computer

Needs Python 3.10 or newer and Docker.

```shell
pip install -r requirements.txt
docker run -d --name hbnb -p 5432:5432 -e POSTGRES_PASSWORD=dev postgres:17
export DATABASE_URL=postgresql://postgres:dev@localhost:5432/postgres
python3 setup_db.py
python3 app.py    # http://127.0.0.1:5000
```

The assistant needs a free Gemini key from https://aistudio.google.com/apikey
in `GEMINI_API_KEY`, or one from Vercel's AI Gateway in `AI_GATEWAY_API_KEY`.
Everything else works without it. The planner then chooses by simple rules.

The console also works alone, without a database or packages: `./console.py`
then keeps its data in `file.json`.

## Console commands

| Command | Same as | What it does |
| --- | --- | --- |
| `create User` | `User.create()` | Creates an object and prints its id |
| `show User <id>` | `User.show("<id>")` | Prints an object |
| `all [User]` | `User.all()` | Prints all objects, or those of a class |
| `count User` | `User.count()` | Counts the objects of a class |
| `update User <id> email "a@b.c"` | `User.update("<id>", "email", "a@b.c")` | Changes an attribute |
| | `User.update("<id>", {"email": "a@b.c"})` | Changes several attributes |
| `destroy User <id>` | `User.destroy("<id>")` | Deletes an object |
| `quit`, `EOF` | | Leaves the console |

More in [console.md](console.md).

## Production

Vercel deploys every push to `main`. `setup_db.py` runs first and applies the
new files in `database/migrations/`. Preview deployments share the live
database, so they skip that step.

- The database is Neon Postgres, connected under **Storage**. Vercel passes
  its address as `DATABASE_URL`.
- The AI models are Google's Gemini, with the key in `GEMINI_API_KEY`. If
  they don't answer, Vercel's AI Gateway is next, which needs a card on the
  Vercel account. `GEMINI_MODELS` and `AI_MODELS` can name other models.
- The weather, the travel guide and the encyclopedia are Open-Meteo,
  Wikivoyage and Wikipedia. They need no key.
- Daily limits in `web/assistant.py` and `web/planner.py` keep the AI use
  small.
- Map tiles come from OpenStreetMap, whose free servers are for light use.

These settings are optional:

| Setting | What it switches on |
| --- | --- |
| `STRIPE_SECRET_KEY` | Stripe's payment page. Only test keys (`sk_test_`) are accepted. |
| `SMTP_USER`, `SMTP_PASSWORD` | Mail about bookings, messages and forgotten passwords. For Gmail: the address and an [app password](https://myaccount.google.com/apppasswords). |
| `SMTP_HOST`, `MAIL_FROM` | Another mail server, or another sender. |

### Manage the live data

In Vercel, open **Storage**, then the database, then **Open in Neon**, and copy
its connection string. It holds the password, so never commit or share it.

```shell
export DATABASE_URL="postgresql://..."
./console.py
```

To become an admin, create an account on the site, find its id with
`all User`, and run `update User <id> role admin`. The Admin page then shows
the listings that wait for approval.

## Security

- Passwords are salted scrypt hashes, and only hashes of session tokens are
  stored.
- Every form is checked to come from this site, and a strict content security
  policy blocks scripts from anywhere else.
- Sign-ins, sign-ups, uploads and AI requests are limited.
- Uploaded photos are decoded and saved again, which removes hidden data such
  as the location.
- The AI can only prepare a booking or a change. The code describes it on a
  card, and checks everything again when the person confirms.
- A shared trip shows the plan, but not the budget, the wishes or a name.

## Languages

The English texts in the code are the keys, and `web/arabic.py` holds the
Arabic ones. A test fails when one is missing.

## Is the AI any good?

`web/checks.py` asks the assistant 20 questions and marks the answers with
fixed rules: every price, link and place has to come from the data. Admins run
it under **Admin**. GitHub runs it every Monday if the repository has the
secret `GEMINI_API_KEY`.

## Tests

```shell
python3 -m unittest discover tests
```

The tests of the website and the database need an empty, disposable database.
**They delete everything in it.** Without one, they are skipped:

```shell
export TEST_DATABASE_URL=postgresql://postgres:dev@localhost:5432/postgres
```

## Credits

Made by Worof Ahmed. The photos are from Unsplash, credited on the site's
[credits page](https://worof-hbnb.vercel.app/credits). The fonts, Gabarito and
Atkinson Hyperlegible Next, use the SIL Open Font License.
