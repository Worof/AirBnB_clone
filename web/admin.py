"""The admin page: approving listings."""
from functools import wraps
from flask import Blueprint, abort, redirect, render_template
from web import catalog, db
from web.accounts import current_user

bp = Blueprint("admin", __name__)


def admins_only(view):
    """Hides a page from everyone else."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        me = current_user()
        if not me or me["role"] != "admin":
            abort(404)
        return view(*args, **kwargs)
    return wrapper


@bp.get("/admin")
@admins_only
def dashboard():
    """Shows what waits for approval, and a few totals."""
    waiting = db.rows("select" + catalog.fields() + catalog.SOURCE +
                      "where p.status = 'pending' and u.expires_at is null "
                      "order by p.updated_at limit 50", {
                          "me": current_user()["id"]})
    totals = db.one(
        "select (select count(*) from places where status = 'published') "
        "as places, (select count(*) from users where expires_at is null) "
        "as members, (select count(*) from bookings b join users u on "
        "u.id = b.user_id where b.status = 'confirmed' and "
        "u.expires_at is null and u.first_name <> 'Sample') "
        "as bookings, (select count(*) from reviews "
        "where not is_sample) as reviews")
    return render_template("admin.html", waiting=waiting, totals=totals)


@bp.post("/admin/places/<place_id>/<decision>")
@admins_only
def decide(place_id, decision):
    """Approves or rejects a listing."""
    place = catalog.find(place_id)
    status = {"approve": "published", "reject": "rejected"}.get(decision)
    if not place or not status:
        abort(404)
    db.run("update places set status = %s, updated_at = now() where id = %s "
           "and status = 'pending'", (status, place["id"]))
    return redirect("/admin", 303)
