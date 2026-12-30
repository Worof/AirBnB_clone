#!/usr/bin/python3
"""The `registry` module: the models that can be created and stored."""


def get_classes():
    """Returns every model class by name.

    The imports are local because the models themselves import `storage`.
    """
    from models.amenity import Amenity
    from models.base_model import BaseModel
    from models.city import City
    from models.place import Place
    from models.review import Review
    from models.state import State
    from models.user import User
    return {cls.__name__: cls for cls in (
        BaseModel, User, State, City, Amenity, Place, Review)}


class StorageError(Exception):
    """Raised when objects can't be read from or written to storage."""
