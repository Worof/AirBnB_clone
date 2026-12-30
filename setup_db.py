#!/usr/bin/python3
"""Brings the database up to date.

Runs the files in database/migrations that haven't run yet, in order. If one
fails, nothing changes. Vercel does this before every production deployment.
"""
import os
import sys
from pathlib import Path
import psycopg

FOLDER = Path(__file__).resolve().parent / "database" / "migrations"


def migrate(url):
    """Runs the outstanding migrations and returns their names."""
    done = []
    with psycopg.connect(url, connect_timeout=15,
                         autocommit=True) as connection:
        with connection.transaction():
            # One deployment at a time.
            connection.execute("select pg_advisory_xact_lock(20261230)")
            connection.execute(
                "create table if not exists migrations (name text primary "
                "key, applied_at timestamptz not null default now())")
            applied = {row[0] for row in connection.execute(
                "select name from migrations")}
            for path in sorted(FOLDER.glob("*.sql")):
                if path.stem in applied:
                    continue
                with connection.transaction():
                    connection.execute(path.read_text("utf-8"))
                    connection.execute(
                        "insert into migrations (name) values (%s)",
                        (path.stem,))
                done.append(path.stem)
    return done


def main():
    """Runs from the command line and from Vercel's build."""
    if os.environ.get("VERCEL_ENV") == "preview":
        # Previews share the live database, so they must not change it.
        print("Preview deployment: the database is left alone.")
        return
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        sys.exit("DATABASE_URL is not set: connect a database first.")
    done = migrate(url)
    print("Applied: " + ", ".join(done) if done
          else "The database is up to date.")


if __name__ == "__main__":
    main()
