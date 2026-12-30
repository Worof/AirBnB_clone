"""Protection that applies to the whole site."""
import hashlib
import os
from urllib.parse import urlsplit
from flask import abort, g, request
from web import db

ON_VERCEL = bool(os.environ.get("VERCEL"))
POLICY = "; ".join((
    "default-src 'none'",
    "style-src 'self'",
    "script-src 'self'",
    "font-src 'self'",
    "img-src 'self' https://images.unsplash.com "
    "https://tile.openstreetmap.org",
    "connect-src 'self'",
    "form-action 'self' https://checkout.stripe.com",
    "manifest-src 'self'",
    "base-uri 'none'",
    "frame-ancestors 'none'",
))


def refuse_foreign_forms():
    """Stops other sites from sending forms in a visitor's name.

    Browsers say where a request comes from. Tools that aren't browsers
    don't, but they don't carry a visitor's cookies either.
    """
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    source = request.headers.get("Sec-Fetch-Site")
    if source:
        if source not in ("same-origin", "none"):
            abort(403)
        return
    origin = request.headers.get("Origin")
    if origin and urlsplit(origin).netloc != request.host:
        abort(403)


def visitor_address():
    """Returns the visitor's IP address."""
    if ON_VERCEL:
        # Vercel sets this one itself, so visitors can't fake it.
        return request.headers.get("x-real-ip", "")
    return request.remote_addr or ""


def count_hit(name, who, minutes):
    """Counts one use of `name` by `who` and returns the total."""
    bucket = "{}:{}".format(
        name, hashlib.sha256(str(who).encode()).hexdigest()[:32])
    seconds = minutes * 60
    return db.one(
        "insert into rate_limits (bucket, window_start) values (%s, "
        "to_timestamp(floor(extract(epoch from now()) / %s) * %s)) "
        "on conflict (bucket, window_start) "
        "do update set hits = rate_limits.hits + 1 returning hits",
        (bucket, seconds, seconds))["hits"]


def limit(name, who, most, minutes):
    """Answers "too many tries" after `most` uses in `minutes`."""
    if count_hit(name, who, minutes) > most:
        abort(429)


def clean_up():
    """Deletes what has expired. Runs now and then, during sign-ins."""
    db.run("delete from rate_limits "
           "where window_start < now() - interval '2 days'")
    db.run("delete from sessions where expires_at < now()")
    db.run("delete from mail_tokens where expires_at < now()")
    for user in db.rows("select id from users where expires_at < now() "
                        "limit 20"):
        delete_user(user["id"])


def delete_user(user_id):
    """Deletes an account with everything that belongs to it.

    Reviews stay, without a name, because they describe the place.
    """
    with db.transaction():
        db.run("delete from reviews r using users u where r.user_id = u.id "
               "and u.id = %s and u.expires_at is not null", (user_id,))
        db.run("update reviews set user_id = null where user_id = %s",
               (user_id,))
        db.run("delete from places where user_id = %s", (user_id,))
        db.run("delete from users where id = %s", (user_id,))


def add_headers(response):
    """Adds the security and caching headers."""
    headers = response.headers
    headers["Content-Security-Policy"] = POLICY
    headers["X-Content-Type-Options"] = "nosniff"
    headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    headers["Permissions-Policy"] = "camera=(), geolocation=(), microphone=()"
    if ON_VERCEL:
        headers["Strict-Transport-Security"] = "max-age=63072000"
    if request.endpoint != "static":
        headers.setdefault("Cache-Control", "private, no-store")
        headers["X-Request-Id"] = g.get("request_id", "")
    return response
