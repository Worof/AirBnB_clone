#!/usr/bin/python3
"""Asks the real assistant the questions in web/checks.py.

Needs GEMINI_API_KEY, and TEST_DATABASE_URL for a disposable database,
which it wipes. Fails when more than two answers are wrong.
"""
import os
import sys
import time
from pathlib import Path
import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import setup_db  # noqa: E402
from web import checks, create_app  # noqa: E402


def main():
    """Runs the check and returns the exit code."""
    if not os.environ.get("GEMINI_API_KEY"):
        print("GEMINI_API_KEY isn't set, so there is nothing to check.")
        return 0
    url = os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
    with psycopg.connect(url) as connection:
        connection.execute("drop schema public cascade; create schema public")
    setup_db.migrate(url)
    app = create_app()
    client = app.test_client()
    client.post("/signup", data={
        "first_name": "Checker", "email": "checker@example.com",
        "password": "only for this run"})
    with psycopg.connect(url) as connection:
        connection.execute("update users set role = 'admin' where email = "
                           "'checker@example.com'")
    wrong = 0
    for number in range(len(checks.questions())):
        for wait in (0, 30, 60):
            time.sleep(wait)
            found = client.post("/api/checks/{}".format(number)).json
            if not found.get("busy"):
                break
        wrong += bool(found["problems"])
        print("{}  {} ({} s)".format("WRONG" if found["problems"] else "ok   ",
                                     found["question"], found["seconds"]))
        for problem in found["problems"]:
            print("       " + problem)
        if found["problems"]:
            print("       Answer: " + found["answer"][:600])
        time.sleep(5)
    print("{} of {} answers are right.".format(number + 1 - wrong,
                                               number + 1))
    return int(wrong > 2)


if __name__ == "__main__":
    sys.exit(main())
