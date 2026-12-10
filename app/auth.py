"""Authentication and role-based access control."""
from functools import wraps

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .db import query

bp = Blueprint("auth", __name__)


def hash_password(pw):
    return generate_password_hash(pw)


def load_user():
    g.user = None
    g.roles = set()
    uid = session.get("user_id")
    if uid:
        user = query("SELECT * FROM app_user WHERE id = ? AND is_active = 1", (uid,), one=True)
        if user:
            g.user = user
            g.roles = {r["code"] for r in query(
                "SELECT r.code FROM role r JOIN user_role ur ON ur.role_id = r.id WHERE ur.user_id = ?", (uid,))}
            g.staff = query("SELECT * FROM staff WHERE user_id = ?", (uid,), one=True)
            g.student = query("SELECT * FROM student WHERE user_id = ?", (uid,), one=True)
            g.unread = query("SELECT COUNT(*) c FROM notification WHERE user_id = ? AND is_read = 0",
                             (uid,), one=True)["c"]


def has_role(*roles):
    return bool(g.get("roles")) and ("admin" in g.roles or bool(g.roles.intersection(roles)))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def roles_required(*roles):
    """Allow the view for users holding any of the given roles (admin always allowed)."""
    def deco(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if not has_role(*roles):
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return deco


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = query("SELECT * FROM app_user WHERE username = ? AND is_active = 1",
                     (request.form.get("username", "").strip(),), one=True)
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session["user_id"] = user["id"]
            nxt = request.args.get("next")
            return redirect(nxt if nxt and nxt.startswith("/") else url_for("main.dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")


@bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
