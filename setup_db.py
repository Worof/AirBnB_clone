#!/usr/bin/python3
"""Creates the tables, and adds the demo listings to a new database.

Vercel runs this before each deployment. It never changes existing data.
"""
import os
import sys
from pathlib import Path
import psycopg

FOLDER = Path(__file__).resolve().parent / "database"


def setup(url):
    """Sets up the database at `url`. Tells whether it was new."""
    with psycopg.connect(url, connect_timeout=15) as connection:
        # One deployment at a time.
        connection.execute("select pg_advisory_xact_lock(20261230)")
        is_new = connection.execute(
            "select to_regclass('places') is null").fetchone()[0]
        connection.execute((FOLDER / "schema.sql").read_text("utf-8"))
        if is_new:
            connection.execute((FOLDER / "seed.sql").read_text("utf-8"))
    return is_new


if __name__ == "__main__":
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        sys.exit("DATABASE_URL is not set: connect a database first.")
    print("Created the tables and demo listings." if setup(database_url)
          else "The database was already set up.")
