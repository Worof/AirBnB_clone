#!/usr/bin/python3
"""Creates the application's single `storage` object.

With DATABASE_URL set, objects live in that Postgres database. Without it,
they live in a local JSON file.
"""
import os
from models.engine.file_storage import FileStorage


def create_storage():
    """Picks the storage engine from the environment."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        from models.engine.postgres_storage import PostgresStorage
        return PostgresStorage(url)
    if os.environ.get("VERCEL"):
        raise RuntimeError(
            "DATABASE_URL is not set: connect a database to the project.")
    return FileStorage()


storage = create_storage()
if isinstance(storage, FileStorage):
    storage.reload()
