# AirBnB clone (HBNB)

A student project that rebuilds the basics of a booking site: a command
interpreter to manage the data, and a website that shows it. Not affiliated
with Airbnb.

| Part | Where |
| --- | --- |
| Command interpreter | `console.py` |
| Models: User, State, City, Amenity, Place, Review | `models/` |
| Storage: a JSON file or Supabase | `models/engine/` |
| Website (Flask, runs on Vercel) | `app.py`, `templates/`, `public/` |
| Database schema and demo data | `supabase/` |
| The original static page exercises | `web_static/` |

## Run it locally

Needs Python 3.10 or newer.

```shell
pip install -r requirements.txt
./console.py      # the command interpreter
python3 app.py    # the website, on http://127.0.0.1:5000
```

Both use `file.json` in the current folder. The console alone needs no
packages.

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

- **Vercel** serves `app.py` and deploys every push to `main`.
- **Supabase** holds the data, in tables that start with `airbnb_`.

To set up the database, run the files in `supabase/migrations/` in a Supabase
project, then `supabase/seed.sql` if you want the demo listings. Put the
project's URL and publishable key in `models/engine/public_config.py`.

The site reads with the public key in `models/engine/public_config.py`. The
database only lets that key read listings: it can't change anything, or see
emails and passwords.

To manage the live data from the console, take the **secret key** from the
Supabase dashboard (Project Settings, API Keys) and run:

```shell
export SUPABASE_URL=https://your-project.supabase.co
export SUPABASE_KEY=sb_secret_...
./console.py
```

Never commit the secret key. Changes show on the site within about a minute.

| Address | Shows |
| --- | --- |
| `/` | Places, filtered by city and amenity |
| `/places/<id>` | One place and its reviews |
| `/api/places` | The places as JSON |
| `/api/status` | Whether the database answers |

## Tests

```shell
python3 -m unittest discover tests
```

They use a temporary file, never your `file.json` or Supabase.

## Author

Worof Ahmed
