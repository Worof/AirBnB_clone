"""The website: a Flask app on top of a Postgres database."""
import os
import uuid
from datetime import date, timedelta
from pathlib import Path
import psycopg
from jinja2 import pass_context
from flask import Flask, g, render_template, request
from werkzeug.exceptions import HTTPException
from web import accounts, admin, assistant, catalog, checks, db, host, mail
from web import messages, pay, planner, security, stays, trips, words
from web.words import t

PUBLIC = Path(__file__).resolve().parent.parent / "public"
UPLOAD_LIMIT = 4 * 1024 * 1024 + 200 * 1024  # Vercel stops at 4.5 MB.
MESSAGES = {
    "welcome": "Your account is ready.",
    "demo": "You're in a private demo account. It's deleted after 24 hours.",
    "signed-out": "Signed out.",
    "booked": "Booked and paid. There's a file for your calendar below.",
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
    "shared": "The link is ready. Anyone who has it can see the plan.",
    "unshared": "The link doesn't work anymore.",
    "verify": "Look in your mail and press the button there.",
    "verified": "Your email is confirmed.",
}


def each_time(work):
    """Stops Jinja from working out {{ 2 | count("night") }} only once, in
    the language of whoever comes first."""
    return pass_context(lambda context, *args: work(*args))


def create_app():
    """Builds the app."""
    app = Flask(__name__, static_folder=str(PUBLIC), static_url_path="")
    app.config["MAX_CONTENT_LENGTH"] = UPLOAD_LIMIT
    app.json.sort_keys = False
    app.jinja_env.trim_blocks = app.jinja_env.lstrip_blocks = True
    version = os.environ.get("VERCEL_GIT_COMMIT_SHA", "dev")[:8]

    for module in (catalog, accounts, stays, host, admin, assistant,
                   planner, trips, messages, pay, checks):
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
                "message": t(MESSAGES.get(request.args.get("done", "")))}

    app.jinja_env.globals["me"] = accounts.current_user

    app.jinja_env.globals.update(
        t=words.t, lang=words.lang, mail_ready=mail.ready,
        in_browser=words.in_browser, timedelta=timedelta)
    for name in ("t", "count", "day", "month", "weekday", "short_day"):
        app.jinja_env.filters[name] = each_time(getattr(words, name))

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
    def texts():
        return {
            403: (t("This request was blocked"),
                  t("The form was sent from another site. Open the page here "
                    "and try again.")),
            404: (t("Page not found"),
                  t("The address is wrong, or the page was removed.")),
            413: (t("That file is too large"),
                  t("Choose a photo under 4 MB.")),
            429: (t("Too many tries"),
                  t("Wait a few minutes, then try again.")),
        }

    def answer(code, title, text):
        if request.path.startswith("/api/") or request.is_json:
            return {"error": text}, code
        return render_template("message.html", title=title, text=text), code

    @app.errorhandler(HTTPException)
    def http_error(error):
        title, text = texts().get(error.code, (
            t("That didn't work"), t("Go back and try again.")))
        return answer(error.code, title, text)

    @app.errorhandler(psycopg.OperationalError)
    def database_down(_):
        app.logger.exception("Database unavailable [%s]", g.request_id)
        g.offline = True
        return answer(503, t("The site can't load right now"),
                      t("The database isn't answering. Try again in a "
                        "minute."))

    @app.errorhandler(Exception)
    def crash(_):
        app.logger.exception("Unexpected error [%s]", g.request_id)
        g.offline = True
        return answer(500, t("Something broke on our side"),
                      t("Try again. If it keeps happening, the reference "
                        "is {}.", g.request_id))
