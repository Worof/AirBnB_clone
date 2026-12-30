#!/usr/bin/python3
"""The `file_storage` module.

It defines one class, `FileStorage`, which keeps objects in a JSON file.
"""
import json
import os
import sys
from models.engine.registry import get_classes


class FileStorage():
    """Serializes objects to a JSON file and deserializes them back."""

    __file_path = "file.json"
    __objects = {}
    __unreadable = {}

    def all(self):
        """Returns the dictionary of stored objects."""
        return FileStorage.__objects

    def new(self, obj):
        """Registers `obj` under the key <class name>.<id>."""
        key = "{}.{}".format(type(obj).__name__, obj.id)
        FileStorage.__objects[key] = obj

    def delete(self, obj):
        """Removes `obj` and saves the change."""
        key = "{}.{}".format(type(obj).__name__, obj.id)
        if FileStorage.__objects.pop(key, None) is not None:
            self.save()

    def save(self):
        """Writes all objects to the JSON file.

        The data goes to a temporary file first, so a crash half way
        through can't leave a truncated file behind.
        """
        data = {k: v.to_dict() for k, v in FileStorage.__objects.items()}
        data.update(FileStorage.__unreadable)
        temp_path = FileStorage.__file_path + ".tmp"
        with open(temp_path, 'w', encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(temp_path, FileStorage.__file_path)

    def reload(self):
        """Loads the objects from the JSON file, if it exists.

        A damaged file is set aside rather than overwritten by the next
        save. Records of an unknown class are kept as they are.
        """
        if not os.path.exists(FileStorage.__file_path):
            return

        try:
            with open(FileStorage.__file_path, 'r', encoding="utf-8") as f:
                records = json.load(f)
            if not isinstance(records, dict):
                raise ValueError("not a JSON object")
        except ValueError:
            backup = FileStorage.__file_path + ".corrupt"
            os.replace(FileStorage.__file_path, backup)
            print("** {} is damaged, moved to {} **".format(
                FileStorage.__file_path, backup), file=sys.stderr)
            return

        classes = get_classes()
        objects, unreadable = {}, {}
        for key, record in records.items():
            try:
                objects[key] = classes[key.split('.')[0]](**record)
            except (KeyError, TypeError, ValueError):
                unreadable[key] = record
                print("** skipped unreadable record {} **".format(key),
                      file=sys.stderr)
        FileStorage.__objects = objects
        FileStorage.__unreadable = unreadable

    def fetch(self):
        """Returns the stored objects as last loaded or saved."""
        return dict(FileStorage.__objects)
