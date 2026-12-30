"""Signing up, signing in, and the account page."""
import hashlib
import random
import secrets
import uuid
from functools import wraps
import psycopg
from flask import (Blueprint, abort, g, make_response, redirect,
                   render_template, request, url_for)
from models.user import User, hash_password
from web import db, security
from web.forms import Form

bp = Blueprint("accounts", __name__)
COOKIE = "__Host-session" if security.ON_VERCEL else "session"
DAYS = 30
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
                "u.expires_at from sessions s join users u on "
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
        first = form.text("first_name", "your first name", 60)
        last = form.text("last_name", "your last name", 60, least=0)
        email = form.email("email")
        password = form.password("password")
        if not form.errors:
            user_id = uuid.uuid4()
            try:
                db.run("insert into users (id, email, password, first_name, "
                       "last_name) values (%s, %s, %s, %s, %s)",
                       (user_id, email, hash_password(password), first,
                        last))
            except psycopg.errors.UniqueViolation:
                form.errors["email"] = "There is already an account with " \
                    "this email. Sign in instead."
            else:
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
        error = "The email or the password is wrong."
    return render_template("login.html", error=error, next=safe_next()), \
        422 if error else 200


@bp.post("/demo")
def demo():
    """Opens a private account for looking around, for 24 hours."""
    security.limit("demo", security.visitor_address(), 6, 60)
    security.clean_up()
    user_id = uuid.uuid4()
    with db.transaction():
        db.run("insert into users (id, first_name, expires_at) values "
               "(%s, 'Guest', now() + interval '1 day')", (user_id,))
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
    return sign_in(user_id, safe_next() or "/?done=demo")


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
    if section == "name":
        first = form.text("first_name", "your first name", 60)
        last = form.text("last_name", "your last name", 60, least=0)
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
            form.errors["current"] = "That isn't your current password."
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
