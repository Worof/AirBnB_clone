#!/usr/bin/python3
"""The `base_model` module.

It defines one class, `BaseModel`, the parent of every other model.
"""
import uuid
from datetime import datetime
import models


class BaseModel():
    """Defines the attributes and methods common to all models.

    Attributes:
        id
        created_at
        updated_at
    """

    def __init__(self, *args, **kwargs):
        """Creates a new object, or rebuilds one from `to_dict()` output."""
        if kwargs:
            for key, value in kwargs.items():
                if key == '__class__':
                    continue
                if key in ("created_at", "updated_at") and \
                        isinstance(value, str):
                    value = datetime.fromisoformat(value)
                setattr(self, key, value)
            return

        self.id = str(uuid.uuid4())
        self.created_at = datetime.now()
        self.updated_at = self.created_at
        models.storage.new(self)

    def __str__(self):
        """Returns the string representation of the instance."""
        return "[{}] ({}) {}".format(
            type(self).__name__, self.id, self.__dict__)

    def save(self):
        """Refreshes `updated_at` and persists the instance."""
        self.updated_at = datetime.now()
        models.storage.save()

    def to_dict(self):
        """Returns a JSON-serializable dictionary of the instance."""
        result = {**self.__dict__}
        result['__class__'] = type(self).__name__
        result['created_at'] = self.__dict__['created_at'].isoformat()
        result['updated_at'] = self.__dict__['updated_at'].isoformat()
        return result
