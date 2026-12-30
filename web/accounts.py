"""Signing up, signing in, and the account page."""
import hashlib
import random
import secrets
import time
import uuid
from functools import wraps
import psycopg
from flask import (Blueprint, abort, g, make_response, redirect,
                   render_template, request, url_for)
from models.user import User, hash_password
from web import db, mail, security, words
from web.forms import Form
from web.words import t

bp = Blueprint("accounts", __name__)
COOKIE = "__Host-session" if security.ON_VERCEL else "session"
DAYS = 30
SAMPLE_GUEST = "10000000-0000-4000-8000-000000000002"
NO_PASSWORD = hash_password(secrets.token_hex())


def password_matches(stored, password):
    """Checks a password. Takes as long when there's no such account."""
    user = User(id="", password=stored or NO_PASSWORD)
    return user.check_password(password) and bool(stored)


def current_user():
    """Returns the person who is signed in, or None."""
    if "user" not in g:
        g.user = None
        token = request.cookies.get(COOKIE)
        if token and not g.get("offline"):
            g.user = db.one(
                "select u.id, u.email, u.first_name, u.last_name, u.role, "
                "u.expires_at, u.lang, u.verified_at, "
                "(select count(*) from messages m join places p on p.id = "
                "m.place_id where m.read_at is null and ((m.guest_id = u.id "
                "and m.from_host) or (p.user_id = u.id and not "
                "m.from_host))) as unread from sessions s join users u on "
                "u.id = s.user_id where s.token_hash = %s and "
                "s.expires_at > now() and "
                "(u.expires_at is null or u.expires_at > now())",
                (digest(token),))
    return g.user


def digest(token):
    """Returns what the database keeps instead of the token."""
    return hashlib.sha256(token.encode()).digest()


def sign_in(user_id, address):
    """Starts a session and sends the person to `address`."""
    token = secrets.token_urlsafe(32)
    db.run("insert into sessions (token_hash, user_id, expires_at) values "
           "(%s, %s, now() + make_interval(days => %s))",
           (digest(token), user_id, DAYS))
    if random.random() < 0.1:
        security.clean_up()
    response = make_response(redirect(address, 303))
    response.set_cookie(COOKIE, token, max_age=DAYS * 86400, httponly=True,
                        secure=security.ON_VERCEL, samesite="Lax")
    return response


def safe_next():
    """Returns the page to go to afterwards, if it's on this site."""
    address = request.values.get("next", "")
    if address.startswith("/") and not address.startswith(("//", "/\\")) \
            and not any(ord(c) < 32 for c in address):
        return address
    return ""


def signed_in(view):
    """Sends people who aren't signed in to the sign-in page."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user():
            if request.method == "GET":
                address = request.full_path.rstrip("?")
            else:
                address = request.form.get("back", "/")
            return redirect(url_for("accounts.login", next=address), 303)
        return view(*args, **kwargs)
    return wrapper


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    """Creates an account."""
    form = Form(request.form)
    if request.method == "POST":
        security.limit("signup", security.visitor_address(), 10, 60)
        first = form.text("first_name", t("your first name"), 60)
        last = form.text("last_name", t("your last name"), 60, least=0)
        email = form.email("email")
        password = form.password("password")
        if not form.errors:
            user_id = uuid.uuid4()
            try:
                db.run("insert into users (id, email, password, first_name, "
                       "last_name, lang) values (%s, %s, %s, %s, %s, "
                       "%s)", (user_id, email, hash_password(password),
                               first, last, words.lang()))
            except psycopg.errors.UniqueViolation:
                form.errors["email"] = t(
                    "There is already an account with this email. Sign in "
                    "instead.")
            else:
                mail.ask_to_verify({"id": user_id, "email": email})
                return sign_in(user_id, safe_next() or "/?done=welcome")
    return render_template("signup.html", form=form, next=safe_next()), \
        422 if form.errors else 200


@bp.route("/login", methods=["GET", "POST"])
def login():
    """Signs a person in."""
    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()[:254]
        password = request.form.get("password", "")[:200]
        address = security.visitor_address()
        security.limit("login", address, 30, 15)
        security.limit("login-email", address + email, 8, 15)
        user = None
        if "\x00" not in email and email:
            user = db.one("select id, password from users where "
                          "lower(email) = %s and email <> ''", (email,))
        if password_matches(user and user["password"], password):
            return sign_in(user["id"], safe_next() or "/")
        error = t("The email or the password is wrong.")
    return render_template("login.html", error=error, next=safe_next()), \
        422 if error else 200


@bp.post("/demo")
def demo():
    """Opens a private account for looking around, for 24 hours."""
    security.limit("demo", security.visitor_address(), 6, 60)
    security.clean_up()
    user_id = uuid.uuid4()
    with db.transaction():
        db.run("insert into users (id, first_name, lang, expires_at) "
               "values (%s, %s, %s, now() + interval '1 day')",
               (user_id, t("Guest"), words.lang()))
        # A finished stay, so that reviews can be tried too.
        db.run("insert into bookings (place_id, user_id, check_in, "
               "check_out, guests, price_by_night, cleaning_fee) "
               "select p.id, %s, d.day, d.day + 2, 1, p.price_by_night, "
               "p.cleaning_fee from places p, "
               "lateral (select current_date - 4 - n * 2 as day "
               "from generate_series(0, 180) n) d "
               "where p.status = 'published' and not exists (select 1 from "
               "bookings b where b.place_id = p.id and b.status = "
               "'confirmed' and daterange(b.check_in, b.check_out) && "
               "daterange(d.day, d.day + 2)) order by d.day desc, random() "
               "limit 1", (user_id,))
        sample_listing(user_id)
    return sign_in(user_id, safe_next() or "/?done=demo")


def sample_listing(user_id):
    """Gives a demo account a listing with guests, to try hosting.

    Only that account sees it: it isn't published, and it can't be.
    """
    place = db.one(
        "insert into places (id, user_id, status, name, kind, city_id, "
        "description, number_rooms, number_bathrooms, max_guest, "
        "price_by_night, cleaning_fee, amenity_ids, extra) select "
        "gen_random_uuid(), %s, 'pending', %s, 'Apartment', p.city_id, "
        "%s, 2, 1, 4, 64, 15, p.amenity_ids, '{\"sample\": true}' from "
        "places p where p.id = '50000000-0000-4000-8000-000000000005' "
        "returning id",
        (user_id, t("Your sample flat in Zamalek"),
         t("This listing is only in your demo account, so you can try "
           "hosting: change the price, read the numbers and answer the "
           "guest.")))
    if not place:
        return
    for start, nights, guests in ((-96, 4, 2), (-71, 3, 1), (-58, 6, 4),
                                  (-33, 2, 2), (-20, 5, 3), (-9, 3, 2),
                                  (5, 4, 2), (16, 3, 4), (38, 5, 2)):
        db.run("insert into bookings (place_id, user_id, check_in, "
               "check_out, guests, price_by_night, cleaning_fee, payment) "
               "values (%s, %s, current_date + %s, current_date + %s, %s, "
               "64, 15, 'paid')", (place["id"], SAMPLE_GUEST, start,
                                   start + nights, guests))
    db.run("insert into messages (place_id, guest_id, from_host, text) "
           "values (%s, %s, false, %s)", (place["id"], SAMPLE_GUEST, t(
               "Hello! We land at 7 in the morning. Could we leave our "
               "bags at the flat before check-in? And is there a place "
               "nearby for breakfast?")))


@bp.post("/language/<language>")
def language(language):
    """Switches the site to another language."""
    if language not in words.LANGUAGES:
        abort(404)
    if current_user():
        db.run("update users set lang = %s where id = %s",
               (language, current_user()["id"]))
    response = make_response(redirect(safe_next() or "/", 303))
    response.set_cookie(words.COOKIE, language, max_age=365 * 86400,
                        secure=security.ON_VERCEL, samesite="Lax",
                        httponly=True)
    return response


@bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    """Sends a link to choose a new password."""
    if not mail.ready():
        abort(404)
    if request.method == "POST":
        security.limit("forgot", security.visitor_address(), 8, 60)
        began, form = time.monotonic(), Form(request.form)
        email = form.email("email")
        security.limit("forgot-email", email, 3, 60)
        user = None if form.errors else db.one(
            "select id, email, lang from users where lower(email) = %s and "
            "email <> '' and expires_at is null", (email,))
        if user:
            with words.using(user["lang"]):
                mail.send(user["email"], t("Choose a new password"), [
                    t("Press the button to choose a new password. The link "
                      "works for one hour."),
                    t("If you didn't ask for this, ignore this mail. Your "
                      "password stays the same.")], t("Choose a password"),
                    "/reset/" + mail.new_token(user["id"], "reset", 1))
        # The answer looks the same and takes as long for unknown addresses,
        # so it doesn't tell who has an account.
        time.sleep(max(0, 3 - (time.monotonic() - began)))
        return render_template("message.html", title=t("Look in your mail"),
                               text=t("If there is an account with that "
                                      "address, a link is on its way. Look "
                                      "in the spam folder too."))
    return render_template("forgot.html")


def token_owner(token, purpose):
    """Returns whom a mailed link belongs to."""
    return db.one("select user_id from mail_tokens where token_hash = %s "
                  "and purpose = %s and expires_at > now()",
                  (mail.digest(token), purpose))


def old_link():
    """Answers a link that is used up or too old."""
    return render_template(
        "message.html", title=t("This link doesn't work anymore"),
        text=t("It was used already, or it's too old. Ask for a new one.")
    ), 404


@bp.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    """Sets a new password with a mailed link."""
    owner, form = token_owner(token, "reset"), Form(request.form)
    if not owner:
        return old_link()
    if request.method == "POST":
        password = form.password("password")
        if not form.errors:
            with db.transaction():
                db.run("update users set password = %s, verified_at = "
                       "coalesce(verified_at, now()), updated_at = now() "
                       "where id = %s",
                       (hash_password(password), owner["user_id"]))
                db.run("delete from sessions where user_id = %s",
                       (owner["user_id"],))
                db.run("delete from mail_tokens where user_id = %s",
                       (owner["user_id"],))
            return sign_in(owner["user_id"], "/?done=password")
    return render_template("reset.html", form=form), \
        422 if form.errors else 200


@bp.route("/verify/<token>", methods=["GET", "POST"])
def verify(token):
    """Confirms an address. Asks for a press, since mail programs open
    links by themselves."""
    owner = token_owner(token, "verify")
    if not owner:
        return old_link()
    if request.method == "POST":
        db.run("update users set verified_at = now() where id = %s",
               (owner["user_id"],))
        db.run("delete from mail_tokens where token_hash = %s",
               (mail.digest(token),))
        return redirect("/?done=verified", 303)
    return render_template("verify.html")


@bp.post("/logout")
def logout():
    """Ends this session."""
    token = request.cookies.get(COOKIE)
    if token:
        db.run("delete from sessions where token_hash = %s",
               (digest(token),))
    response = make_response(redirect("/?done=signed-out", 303))
    response.delete_cookie(COOKIE, secure=security.ON_VERCEL,
                           httponly=True, samesite="Lax")
    return response


@bp.get("/account")
@signed_in
def account():
    """Shows the account settings."""
    return render_template("account.html", form=Form({}), section="")


@bp.post("/account/<section>")
@signed_in
def change_account(section):
    """Changes the name or the password, or deletes the account."""
    me, form = current_user(), Form(request.form)
    if section == "verify" and me["email"] and not me["verified_at"]:
        security.limit("verify", me["id"], 4, 60)
        mail.ask_to_verify(me)
        return redirect("/account?done=verify", 303)
    if section == "name":
        first = form.text("first_name", t("your first name"), 60)
        last = form.text("last_name", t("your last name"), 60, least=0)
        if not form.errors:
            db.run("update users set first_name = %s, last_name = %s, "
                   "updated_at = now() where id = %s",
                   (first, last, me["id"]))
            return redirect("/account?done=saved", 303)
    elif section in ("password", "delete") and not me["expires_at"]:
        security.limit("password", me["id"], 8, 15)
        stored = db.one("select password from users where id = %s",
                        (me["id"],))["password"]
        if not password_matches(stored, request.form.get("current", "")):
            form.errors["current"] = t(
                "That isn't your current password.")
        if section == "password":
            password = form.password("password")
            if not form.errors:
                db.run("update users set password = %s, updated_at = now() "
                       "where id = %s", (hash_password(password), me["id"]))
                db.run("delete from sessions where user_id = %s and "
                       "token_hash <> %s",
                       (me["id"], digest(request.cookies[COOKIE])))
                return redirect("/account?done=password", 303)
        elif not form.errors:
            return leave(me)
    elif section == "delete":
        return leave(me)
    else:
        abort(404)
    return render_template("account.html", form=form, section=section), 422


def leave(me):
    """Deletes the account and ends the visit."""
    security.delete_user(me["id"])
    response = make_response(redirect("/?done=account-deleted", 303))
    response.delete_cookie(COOKIE, secure=security.ON_VERCEL,
                           httponly=True, samesite="Lax")
    return response
