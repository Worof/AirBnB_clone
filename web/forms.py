"""Reads and checks what people type."""
import re
import uuid
from datetime import date
from web.words import t

EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class Form():
    """Collects the values of a form, and one error per field."""

    def __init__(self, data):
        self.data = data
        self.errors = {}

    def text(self, name, label, longest, least=1):
        """Returns trimmed text."""
        value = self.data.get(name, "").replace("\r\n", "\n")
        value = value.replace("\x00", "").strip()
        if len(value) < least:
            self.errors[name] = t("Enter {}.", label) if least < 2 \
                else t("Use at least {} characters.", least)
        elif len(value) > longest:
            self.errors[name] = t("Use at most {} characters.", longest)
        return value

    def number(self, name, least, most):
        """Returns a whole number."""
        try:
            value = int(self.data.get(name, ""))
        except ValueError:
            value = None
        if value is None or not least <= value <= most:
            self.errors[name] = t("Enter a number from {} to {:,}.", least,
                                  most)
            return least
        return value

    def email(self, name):
        """Returns an email address in lower case."""
        value = self.data.get(name, "").strip().lower()
        if len(value) > 254 or not EMAIL.fullmatch(value) or "\x00" in value:
            self.errors[name] = t("Enter an email address, like "
                                  "name@mail.com.")
        return value

    def password(self, name):
        """Returns a new password."""
        value = self.data.get(name, "")
        if len(value) < 10:
            self.errors[name] = t("Use at least {} characters.", 10)
        elif len(value) > 200:
            self.errors[name] = t("Use at most {} characters.", 200)
        return value

    def choice(self, name, options):
        """Returns one of `options`."""
        value = self.data.get(name, "")
        if value not in options:
            self.errors[name] = t("Choose one from the list.")
        return value


def as_date(text):
    """Returns the date, or None."""
    try:
        return date.fromisoformat(text or "")
    except (TypeError, ValueError):
        return None


def as_number(text, least, most):
    """Returns the number if it's in range, or None."""
    try:
        value = int(text)
    except (TypeError, ValueError):
        return None
    return value if least <= value <= most else None


def as_ids(texts):
    """Returns the texts that are ids."""
    found = []
    for text in texts:
        try:
            found.append(str(uuid.UUID(text)))
        except (AttributeError, TypeError, ValueError):
            continue
    return found
