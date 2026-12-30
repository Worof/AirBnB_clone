"""Paying for a stay, always with pretend money.

Without a key, the site has its own pretend card. With STRIPE_SECRET_KEY,
guests pay on Stripe's page in test mode. A live key is refused, because
the stays aren't real.
"""
import base64
import json
import logging
import os
import time
import urllib.parse
import urllib.request
from flask import (Blueprint, abort, redirect, render_template, request,
                   url_for)
from web import db, mail, security
from web.accounts import current_user, signed_in
from web.words import t

bp = Blueprint("pay", __name__)
STRIPE = "https://api.stripe.com/v1/"
log = logging.getLogger(__name__)


class PaymentError(Exception):
    """Raised when Stripe doesn't do what was asked."""


def key():
    """Returns the Stripe key, if it is one for test mode."""
    value = os.environ.get("STRIPE_SECRET_KEY", "").strip()
    if value and not value.startswith(("sk_test_", "rk_test_")):
        log.warning("STRIPE_SECRET_KEY isn't a test key, so it's not used")
        return None
    return value or None


def stripe(path, once=None, **fields):
    """Calls Stripe. Sends the fields if there are any."""
    headers = {"Authorization": "Basic " + base64.b64encode(
        (key() + ":").encode()).decode()}
    if once:
        # Stripe does the same thing only once for the same key.
        headers["Idempotency-Key"] = once
    call = urllib.request.Request(
        STRIPE + path, headers=headers,
        data=urllib.parse.urlencode(fields).encode() if fields else None)
    try:
        with urllib.request.urlopen(call, timeout=12) as answer:
            return json.load(answer)
    except (OSError, ValueError) as error:
        log.warning("Stripe failed at %s: %s", path.split("/")[0], error)
        raise PaymentError from error


def mark_paid(booking_id, reference):
    """Notes a payment, once, and tells both sides."""
    if db.one("update bookings set payment = 'paid', payment_ref = %s, "
              "hold_until = null, updated_at = now() where id = %s and "
              "payment = 'pending' and status = 'confirmed' returning id",
              (reference, booking_id)):
        mail.about_booking(booking_id, "booked")
        return True
    return False


def settle(booking):
    """Asks Stripe whether a booking was paid. Returns True if it was."""
    session = stripe("checkout/sessions/" + booking["stripe_session"])
    if session.get("payment_status") != "paid":
        return False
    mark_paid(booking["id"], session.get("payment_intent"))
    return True


def release_holds():
    """Frees the nights of bookings that weren't paid in time."""
    for booking in db.rows(
            "select id, stripe_session from bookings where payment = "
            "'pending' and status = 'confirmed' and hold_until < now() "
            "limit 10"):
        try:
            if booking["stripe_session"] and key() and settle(booking):
                continue
        except PaymentError:
            continue  # Unknown, so the nights stay taken for now.
        db.run("update bookings set status = 'cancelled', updated_at = "
               "now() where id = %s and payment = 'pending'",
               (booking["id"],))


def refund(booking):
    """Gives the pretend money back."""
    if booking["payment"] != "paid":
        return
    if (booking["payment_ref"] or "").startswith("pi_"):
        if not key():
            raise PaymentError
        stripe("refunds", once="refund-{}".format(booking["id"]),
               payment_intent=booking["payment_ref"])


def unpaid(booking_id):
    """Returns this person's booking if it still has to be paid."""
    from web.stays import find_booking  # It imports this module too.
    release_holds()
    booking = find_booking(booking_id)
    if booking["user_id"] != current_user()["id"]:
        abort(404)
    return booking


def page(booking, error=None):
    """Shows the page to pay on."""
    return render_template("pay.html", booking=booking, stripe=bool(key()),
                           error=error), 422 if error else 200


@bp.get("/bookings/<booking_id>/pay")
@signed_in
def pay_page(booking_id):
    """Shows what there is to pay."""
    booking = unpaid(booking_id)
    if booking["payment"] != "pending" or \
            booking["status"] != "confirmed":
        return redirect("/bookings", 303)
    return page(booking)


@bp.post("/bookings/<booking_id>/pay")
@signed_in
def pay_now(booking_id):
    """Pays with the pretend card, or goes on to Stripe."""
    booking = unpaid(booking_id)
    security.limit("pay", booking["user_id"], 30, 60)
    if booking["payment"] != "pending" or \
            booking["status"] != "confirmed":
        return redirect("/bookings", 303)
    if key():
        back = url_for("pay.paid", booking_id=booking["id"],
                       _external=True)
        try:
            session = stripe("checkout/sessions", **{
                "mode": "payment", "success_url": back,
                "cancel_url": url_for("pay.pay_page", _external=True,
                                      booking_id=booking["id"]),
                "client_reference_id": booking["id"],
                "expires_at": int(time.time()) + 31 * 60,
                "line_items[0][quantity]": 1,
                "line_items[0][price_data][currency]": "usd",
                "line_items[0][price_data][unit_amount]":
                    booking["total"] * 100,
                "line_items[0][price_data][product_data][name]":
                    booking["name"]})
        except PaymentError:
            return page(booking, t("The payment page can't be opened "
                                   "right now. Try again."))
        db.run("update bookings set stripe_session = %s, hold_until = "
               "now() + interval '35 minutes' where id = %s",
               (session["id"], booking["id"]))
        return redirect(session["url"], 303)
    if request.form.get("card") != "good":
        return page(booking, t("The card was declined. Nothing was "
                               "charged. Try the other card."))
    mark_paid(booking["id"], "demo")
    return redirect("/bookings?done=booked", 303)


@bp.get("/bookings/<booking_id>/paid")
@signed_in
def paid(booking_id):
    """Where Stripe sends people back to. Checks before believing."""
    booking = unpaid(booking_id)
    if booking["payment"] == "pending" and booking["stripe_session"]:
        try:
            if not key() or not settle(booking):
                return redirect("/bookings/{}/pay".format(
                    booking["id"]), 303)
        except PaymentError:
            return page(booking, t("The payment can't be checked right "
                                   "now. Try again in a minute."))
    return redirect("/bookings?done=booked", 303)
