#!/usr/bin/python3
"""Checks that every text on the site has an Arabic version."""
import tests  # noqa: F401  (must come first)
import ast
import re
import unittest
from pathlib import Path
from web import MESSAGES, assistant, catalog, planner
from web.arabic import COUNTS, IN_BROWSER, TEXTS

ROOT = Path(__file__).resolve().parent.parent
QUOTED = r'"((?:[^"\\]|\\.)*)"'


def in_code():
    """Finds the texts in t("...") calls in the Python files."""
    found = set()
    for path in (ROOT / "web").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and node.args and \
                    getattr(node.func, "id", "") == "t":
                for part in ast.walk(node.args[0]):
                    if isinstance(part, ast.Constant) and isinstance(
                            part.value, str) and isinstance(
                            node.args[0], (ast.Constant, ast.IfExp)):
                        found.add(part.value)
    return found


def in_pages():
    """Finds the texts in t("...") calls in the templates."""
    found, nouns = set(), set()
    for path in (ROOT / "web" / "templates").glob("*.html"):
        source = path.read_text(encoding="utf-8")
        found.update(re.findall(r"\bt\(" + QUOTED, source))
        nouns.update(re.findall(r"count\(" + QUOTED, source))
    return found, nouns


class TestWords(unittest.TestCase):
    """The two languages have to stay in step."""

    def test_nothing_is_left_in_english(self):
        wanted = in_code() | in_pages()[0] | set(MESSAGES.values()) | set(
            assistant.STATUS.values()) | set(catalog.KINDS) | set(
            planner.TIMES)
        self.assertEqual(sorted(wanted - set(TEXTS)), [])

    def test_the_script(self):
        script = (ROOT / "public" / "js" / "app.js").read_text(
            encoding="utf-8")
        wanted = set(re.findall(r"\bt\(" + QUOTED, script))
        self.assertEqual(wanted, set(IN_BROWSER))
        self.assertEqual(sorted(wanted - set(TEXTS)), [])

    def test_counted_nouns(self):
        self.assertEqual(sorted(in_pages()[1] - set(COUNTS)), [])

    def test_the_same_blanks(self):
        for english, arabic in TEXTS.items():
            self.assertEqual(re.findall(r"\{.*?\}", english),
                             re.findall(r"\{.*?\}", arabic), english)

    def test_only_what_the_page_asks_for(self):
        """No doubled entries: a dictionary would hide them."""
        source = (ROOT / "web" / "arabic.py").read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Dict):
                keys = [k.value for k in node.keys]
                self.assertEqual(sorted({k for k in keys
                                         if keys.count(k) > 1}), [])


if __name__ == "__main__":
    unittest.main()
