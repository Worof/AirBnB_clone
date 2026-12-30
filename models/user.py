#!/usr/bin/python3
"""The `user` module.

It defines one class, `User`, which sub-classes the `BaseModel` class.
"""
import base64
import hashlib
import hmac
import os
import re
from models.base_model import BaseModel

HASH_PATTERN = re.compile(r"scrypt\$[A-Za-z0-9+/=]{24}\$[A-Za-z0-9+/=]{44}")


def _scrypt(password, salt):
    """Derives a 32-byte key from a password."""
    return hashlib.scrypt(password.encode("utf-8"), salt=salt,
                          n=2 ** 14, r=8, p=1, dklen=32)


def hash_password(password):
    """Returns `password` as a salted hash, safe to store."""
    salt = os.urandom(16)
    return "scrypt${}${}".format(
        base64.b64encode(salt).decode(),
        base64.b64encode(_scrypt(password, salt)).decode())


class User(BaseModel):
    """A user of the application.

    Attributes:
        email
        password: only ever held as a salted hash
        first_name
        last_name
        role: member or admin
    """
    email = ""
    password = ""
    first_name = ""
    last_name = ""
    role = "member"

    def __setattr__(self, name, value):
        """Hashes passwords on the way in, so none is stored readable."""
        if name == "password" and value:
            value = str(value)
            if not HASH_PATTERN.fullmatch(value):
                value = hash_password(value)
        super().__setattr__(name, value)

    def check_password(self, password):
        """Tells whether `password` is this user's password."""
        if not self.password:
            return False
        _, salt, digest = self.password.split("$")
        return hmac.compare_digest(
            base64.b64decode(digest),
            _scrypt(password, base64.b64decode(salt)))
