#!/usr/bin/python3
"""Creates the application's single `storage` object.

- SUPABASE_URL and SUPABASE_KEY set: objects live in Supabase.
- Running on Vercel without them: the public, read-only Supabase config.
- Otherwise: objects live in a local JSON file.
"""
import os
from models.engine.file_storage import FileStorage


def create_storage():
    """Picks the storage engine from the environment."""
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_KEY", "").strip()
    if bool(url) != bool(key):
        raise RuntimeError(
            "Set both SUPABASE_URL and SUPABASE_KEY, or neither.")
    if not url and os.environ.get("VERCEL"):
        from models.engine.public_config import SUPABASE_URL, SUPABASE_KEY
        url, key = SUPABASE_URL, SUPABASE_KEY
        if not url:
            raise RuntimeError(
                "No database: fill in models/engine/public_config.py.")
    if url:
        from models.engine.supabase_storage import SupabaseStorage
        return SupabaseStorage(url, key)
    return FileStorage()


storage = create_storage()
if isinstance(storage, FileStorage):
    storage.reload()
