"""The website: a Flask app on top of a Postgres database."""
import os
import uuid
from datetime import date
from pathlib import Path
import psycopg
from flask import Flask, g, render_template, request
from werkzeug.exceptions import HTTPException
from web import accounts, admin, assistant, catalog, db, host, planner
from web import security, stays

PUBLIC = Path(__file__).resolve().parent.parent / "public"
UPLOAD_LIMIT = 4 * 1024 * 1024 + 200 * 1024  # Vercel stops at 4.5 MB.
MESSAGES = {
    "welcome": "Your account is ready.",
    "demo": "You're in a private demo account. It's deleted after 24 hours.",
    "signed-out": "Signed out.",
    "booked": "Booked. You'll find it here, with a file for your calendar.",
    "cancelled": "Booking cancelled.",
    "reviewed": "Review published.",
    "sent": "Saved. The listing will show on the site once it's approved.",
    "saved": "Changes saved.",
    "photo": "Photo added.",
    "photo-removed": "Photo removed.",
    "removed": "Listing deleted.",
    "paused": "Listing paused. Guests can't see it.",
    "resumed": "Listing is on the site again.",
    "password": "Password changed. Other devices were signed out.",
    "account-deleted": "Your account and its data were deleted.",
    "trip-deleted": "Plan deleted.",
}


def create_app():
    """Builds the app."""
    app = Flask(__name__, static_folder=str(PUBLIC), static_url_path="")
    app.config["MAX_CONTENT_LENGTH"] = UPLOAD_LIMIT
    app.json.sort_keys = False
    app.jinja_env.trim_blocks = app.jinja_env.lstrip_blocks = True
    version = os.environ.get("VERCEL_GIT_COMMIT_SHA", "dev")[:8]

    for module in (catalog, accounts, stays, host, admin, assistant,
                   planner):
        app.register_blueprint(module.bp)
    app.teardown_appcontext(db.close)
    app.before_request(security.refuse_foreign_forms)

    @app.before_request
    def start():
        g.request_id = uuid.uuid4().hex[:12]

    @app.after_request
    def finish(response):
        return security.add_headers(response)

    @app.context_processor
    def common():
        return {"version": version, "today": date.today(),
                "message": MESSAGES.get(request.args.get("done", ""))}

    app.jinja_env.globals["me"] = accounts.current_user

    @app.template_filter("count")
    def count_filter(number, noun):
        """1 guest, 2 guests."""
        return "{} {}{}".format(number, noun, "" if number == 1 else "s")

    @app.template_filter("day")
    def day_filter(value):
        """2 January 2027"""
        return "{0.day} {0:%B} {0:%Y}".format(value)

    @app.template_filter("photo")
    def photo_filter(photo, width):
        """The address of a photo, at about the width it is shown at."""
        if photo["url"]:
            return "{}?auto=format&fit=crop&q=70&w={}".format(
                photo["url"], width)
        return "/photos/{}.webp".format(photo["id"])

    register_errors(app)
    return app


def register_errors(app):
    """Gives errors a page (or JSON, for scripts) and a log line."""
    texts = {
        403: ("This request was blocked",
              "The form was sent from another site. Open the page here and "
              "try again."),
        404: ("Page not found",
              "The address is wrong, or the page was removed."),
        413: ("That file is too large", "Choose a photo under 4 MB."),
        429: ("Too many tries",
              "Wait a few minutes, then try again."),
    }

    def answer(code, title, text):
        if request.path.startswith("/api/") or request.is_json:
            return {"error": text}, code
        return render_template("message.html", title=title, text=text), code

    @app.errorhandler(HTTPException)
    def http_error(error):
        title, text = texts.get(error.code, (
            "That didn't work", "Go back and try again."))
        return answer(error.code, title, text)

    @app.errorhandler(psycopg.OperationalError)
    def database_down(_):
        app.logger.exception("Database unavailable [%s]", g.request_id)
        g.offline = True
        return answer(503, "The site can't load right now",
                      "The database isn't answering. Try again in a minute.")

    @app.errorhandler(Exception)
    def crash(_):
        app.logger.exception("Unexpected error [%s]", g.request_id)
        g.offline = True
        return answer(500, "Something broke on our side",
                      "Try again. If it keeps happening, the reference is "
                      "{}.".format(g.request_id))
