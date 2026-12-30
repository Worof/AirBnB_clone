# AirBnB clone (HBNB)

A student project that rebuilds the basics of a booking site: a command
interpreter to manage the data, and a website that shows it. Not affiliated
with Airbnb.

| Part | Where |
| --- | --- |
| Command interpreter | `console.py` |
| Models: User, State, City, Amenity, Place, Review | `models/` |
| Storage: a JSON file or Postgres | `models/engine/` |
| Website (Flask, runs on Vercel) | `app.py`, `templates/`, `public/` |
| Database tables and demo data | `database/`, `setup_db.py` |
| The original static page exercises | `web_static/` |

## Run it locally

Needs Python 3.10 or newer.

```shell
pip install -r requirements.txt
./console.py      # the command interpreter
python3 app.py    # the website, on http://127.0.0.1:5000
```

Both use `file.json` in the current folder, unless `DATABASE_URL` is set. With
the file, the console needs no packages.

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

Everything runs on Vercel, which deploys every push to `main`:

- `app.py` serves the site.
- A Neon Postgres database, connected to the project under **Storage**, holds
  the data. Vercel passes its address to the app as `DATABASE_URL`.
- `setup_db.py` runs before each deployment. It creates the tables, and adds
  the demo listings if the database is new.

The site only reads. To manage the live data, use the console on your computer.
In Vercel, open **Storage**, then the database, then **Open in Neon**, and copy
its connection string. Then run:

```shell
pip install -r requirements.txt
export DATABASE_URL="postgresql://..."
./console.py
```

The connection string holds the database password, so never commit or share it.
Changes show on the site within about a minute.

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

They use a temporary file, never your `file.json` or the live database.

## Author

Worof Ahmed
