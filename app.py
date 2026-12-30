#!/usr/bin/python3
"""The website. Vercel serves the `app` object; `python3 app.py` runs it
on this computer."""
from web import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
