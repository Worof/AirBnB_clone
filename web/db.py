"""One database connection per request, opened when it's first needed."""
import os
import psycopg
from flask import g
from psycopg.rows import dict_row


def connect():
    """Opens a connection. Statements commit at once outside `transaction`.
    """
    # Prepared statements don't mix with Neon's pooled connections.
    return psycopg.connect(
        os.environ["DATABASE_URL"], connect_timeout=10, autocommit=True,
        row_factory=dict_row, prepare_threshold=None)


def connection():
    """Returns this request's connection."""
    if "db" not in g:
        g.db = connect()
    return g.db


def close(_=None):
    """Closes this request's connection, if it opened one."""
    opened = g.pop("db", None)
    if opened is not None:
        opened.close()


def run(query, values=()):
    """Runs a statement and returns the cursor."""
    return connection().execute(query, values)


def rows(query, values=()):
    """Returns all rows."""
    return run(query, values).fetchall()


def one(query, values=()):
    """Returns the first row, or None."""
    return run(query, values).fetchone()


def transaction():
    """Groups statements: either all of them count, or none."""
    return connection().transaction()
