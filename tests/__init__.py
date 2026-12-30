#!/usr/bin/python3
"""Keeps the tests away from real data.

Importing this package before `models` makes the tests use a throwaway
JSON file. Without it, they would wipe the console's own file.json, or
write to Supabase when its settings are in the environment.
"""
import os
import tempfile

for name in ("SUPABASE_URL", "SUPABASE_KEY", "VERCEL"):
    os.environ.pop(name, None)

from models.engine.file_storage import FileStorage  # noqa: E402

_folder = tempfile.TemporaryDirectory()
FileStorage._FileStorage__file_path = os.path.join(_folder.name, "file.json")
FileStorage._FileStorage__objects = {}
FileStorage._FileStorage__unreadable = {}
