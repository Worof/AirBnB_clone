#!/usr/bin/python3
"""The website. Vercel serves the `app` object; `python3 app.py` runs it
on this computer."""
import logging
from web import create_app

logging.basicConfig(level=logging.INFO, format="%(message)s")
app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
