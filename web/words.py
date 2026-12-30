"""The languages of the site: English, and Arabic from web/arabic.py.

The English text is the key: t("Sign in") gives the Arabic when the visitor
reads the site in Arabic. A test checks that nothing is left untranslated.
"""
from contextlib import contextmanager
from flask import g, has_request_context, request
from web.arabic import COUNTS, IN_BROWSER, MONTHS, TEXTS

LANGUAGES = ("en", "ar")
COOKIE = "lang"
ENGLISH_MONTHS = ("January", "February", "March", "April", "May", "June",
                  "July", "August", "September", "October", "November",
                  "December")


def lang():
    """Returns the language to write in: "en" or "ar"."""
    if "lang" not in g:
        chosen = None
        if has_request_context():
            chosen = request.cookies.get(COOKIE)
            if chosen not in LANGUAGES:
                chosen = request.accept_languages.best_match(LANGUAGES)
        g.lang = chosen or "en"
    return g.lang


@contextmanager
def using(language):
    """Writes in another language for a while, such as in a mail."""
    before = lang()
    g.lang = language if language in LANGUAGES else "en"
    try:
        yield
    finally:
        g.lang = before


def t(text, *values):
    """Returns a text in the visitor's language, with its values."""
    text = "" if text is None else str(text)
    if lang() == "ar":
        # The mark keeps a dollar sign on the left of its number.
        text = TEXTS.get(text, text).replace("$", "\u200e$")
    return text.format(*values) if values else text


def count(number, noun):
    """1 guest, 2 guests. Arabic has a form for one, two, few and many."""
    if lang() == "ar":
        one, two, few, many = COUNTS[noun]
        if number == 1:
            return one
        if number == 2:
            return two
        return "{} {}".format(
            number, few if 3 <= number % 100 <= 10 or not number else many)
    return "{} {}{}".format(number, noun, "" if number == 1 else "s")


def month(value):
    """January 2027"""
    names = MONTHS if lang() == "ar" else ENGLISH_MONTHS
    return "{} {}".format(names[value.month - 1], value.year)


def day(value):
    """2 January 2027"""
    return "{} {}".format(value.day, month(value))


def short_day(value):
    """2 January"""
    return day(value).rsplit(" ", 1)[0]


def weekday(value):
    """Saturday"""
    return t(("Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
              "Saturday", "Sunday")[value.weekday()])


def english(text):
    """Turns the Arabic name of a town or an area into the English one."""
    wanted = (text or "").strip()
    for name, arabic in TEXTS.items():
        if arabic == wanted and len(name) < 40:
            return name
    return text


def ai_rule():
    """Tells a language model which language to write in."""
    return " Write every text for people in clear Modern Standard Arabic." \
        if lang() == "ar" else ""


def in_browser():
    """Returns the texts that the script in the page needs."""
    return {text: TEXTS[text] for text in IN_BROWSER} \
        if lang() == "ar" else {}
