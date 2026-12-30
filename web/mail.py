"""Sending mail, once a mailbox is set up.

SMTP_USER and SMTP_PASSWORD switch it on. The default server is Gmail's,
which needs an app password. SMTP_HOST and MAIL_FROM change that.
"""
import hashlib
import logging
import os
import secrets
import smtplib
import threading
from email.message import EmailMessage
from email.utils import formataddr
from flask import render_template, request
from web import db
from web.words import day, t, using

log = logging.getLogger(__name__)


def ready():
    """Tells whether mail can be sent."""
    return bool(os.environ.get("SMTP_USER") and
                os.environ.get("SMTP_PASSWORD"))


def link(path):
    """Returns the full address of a page, for use in a mail."""
    site = os.environ.get("VERCEL_PROJECT_PRODUCTION_URL")
    return ("https://" + site if site else
            request.url_root.rstrip("/")) + path


def deliver(message):
    """Hands a mail to the server. Problems are only logged."""
    try:
        with smtplib.SMTP_SSL(os.environ.get("SMTP_HOST", "smtp.gmail.com"),
                              465, timeout=8) as server:
            server.login(os.environ["SMTP_USER"].strip(),
                         os.environ["SMTP_PASSWORD"].strip())
            server.send_message(message)
    except (OSError, smtplib.SMTPException) as error:
        log.warning("A mail wasn't sent: %s", type(error).__name__)


def send(address, subject, lines, button=None, path=None):
    """Sends a short mail with an optional link."""
    if not ready() or not address:
        return
    message = EmailMessage()
    message["Subject"] = " ".join(subject.split())
    message["To"] = address
    message["From"] = formataddr(("hbnb", os.environ.get(
        "MAIL_FROM", os.environ["SMTP_USER"]).strip()))
    target = link(path) if path else None
    note = t("This is a student project. The stays aren't real.")
    message.set_content("\n\n".join(
        lines + (["{}:\n{}".format(button, target)] if path else []) +
        [note]))
    message.add_alternative(render_template(
        "mail.html", subject=subject, lines=lines, button=button,
        target=target, note=note), subtype="html")
    sender = threading.Thread(target=deliver, args=(message,), daemon=True)
    sender.start()
    # Vercel stops the program after the answer, so this waits a little.
    sender.join(6)


def new_token(user_id, purpose, hours):
    """Makes a token for a link in a mail."""
    token = secrets.token_urlsafe(32)
    db.run("delete from mail_tokens where expires_at < now() or "
           "(user_id = %s and purpose = %s)", (user_id, purpose))
    db.run("insert into mail_tokens (token_hash, user_id, purpose, "
           "expires_at) values (%s, %s, %s, now() + make_interval(hours "
           "=> %s))", (digest(token), user_id, purpose, hours))
    return token


def digest(token):
    """Returns what the database keeps instead of the token."""
    return hashlib.sha256(token.encode()).digest()


def ask_to_verify(user):
    """Sends the link that confirms an address."""
    if ready():
        send(user["email"], t("Confirm your email"), [
            t("Press the button to get mail about your bookings and "
              "messages. The link works for two days."),
            t("If you didn't create an account, ignore this mail.")],
            t("Confirm my email"),
            "/verify/" + new_token(user["id"], "verify", 48))


def about_booking(booking_id, what):
    """Tells the guest and the host that a booking was made or cancelled."""
    if not ready():
        return
    booking = db.one(
        "select b.*, p.name, p.name_ar, g.email as guest_mail, g.lang as "
        "guest_lang, g.verified_at as guest_ok, g.first_name as guest, "
        "h.email as host_mail, h.lang as host_lang, h.verified_at as "
        "host_ok, (b.check_out - b.check_in) * b.price_by_night + "
        "b.cleaning_fee as total from bookings b join places p on p.id = "
        "b.place_id join users g on g.id = b.user_id left join users h on "
        "h.id = p.user_id where b.id = %s", (booking_id,))
    for side, path in (("guest", "/bookings"), ("host", "/hosting")):
        if not booking[side + "_ok"]:
            continue
        with using(booking[side + "_lang"]):
            name = booking["name_ar"] if booking[side + "_lang"] == "ar" \
                and booking["name_ar"] else booking["name"]
            dates = t("{} to {}, {} in total", day(booking["check_in"]),
                      day(booking["check_out"]),
                      "${:,}".format(booking["total"]))
            if what == "cancelled":
                subject = t("Cancelled: {}", name)
            elif side == "guest":
                subject = t("Booked: {}", name)
            else:
                subject = t("{} booked {}", booking["guest"], name)
            send(booking[side + "_mail"], subject, [subject + ".", dates],
                 t("Open the booking"), path)
