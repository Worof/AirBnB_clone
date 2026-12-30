#!/usr/bin/python3
"""The `place` module

It defines one class, `Place(),
which sub-classes the `BaseModel()` class.`
"""
from models.base_model import BaseModel


class Place(BaseModel):
    """A place/house in the application.

    It represents a place/house uploaded
    by the users of the application.

    Attributes:
        name
        user_id
        city_id
        description
        number_bathrooms
        price_by_night
        cleaning_fee
        kind: Apartment, House, ...
        status: published, pending, paused or rejected
        number_rooms
        longitude
        latitude
        max_guest
        amenity_ids
    """

    name = ""
    user_id = ""
    city_id = ""
    description = ""
    number_bathrooms = 0
    price_by_night = 0
    cleaning_fee = 0
    kind = "Apartment"
    status = "published"
    number_rooms = 0
    longitude = 0.0
    latitude = 0.0
    max_guest = 0
    amenity_ids = []

    def __init__(self, *args, **kwargs):
        """Gives every place its own amenity list.

        A list defined on the class would be shared by all places.
        """
        super().__init__(*args, **kwargs)
        self.amenity_ids = list(self.amenity_ids)
