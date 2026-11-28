
import sqlite3
from functools import wraps

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    jsonify
)

from werkzeug.security import check_password_hash

from database.models import create_user, find_user_by_email
from .validators import validate_registration


auth_bp = Blueprint("auth", __name__)


def login_required(view):
    """Require an authenticated user."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify({
                    "error": "Authentication required.",
                    "fields": {}
                }), 401

            return redirect(url_for("auth.login"))

        return view(*args, **kwargs)

    return wrapped_view


@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    if "user_id" in session:
        return redirect("/dashboard")

    if request.method == "GET":
        return render_template("register.html", error=None)

    data, fields = validate_registration(
        request.form.get("name"),
        request.form.get("email"),
        request.form.get("password")
    )

    if fields:
        return render_template(
            "register.html",
            error="Please correct the highlighted fields.",
            fields=fields,
            form=data
        ), 400

    try:
        create_user(
            data["name"],
            data["email"],
            data["password"]
        )

    except sqlite3.IntegrityError:
        return render_template(
            "register.html",
            error="Please correct the highlighted fields.",
            fields={"email": "This email is already registered."},
            form=data
        ), 400

    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        return redirect("/dashboard")

    if request.method == "GET":
        return render_template("login.html", error=None)

    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""

    user = find_user_by_email(email)

    if not user or not check_password_hash(
        user["password_hash"], password
    ):
        return render_template(
            "login.html",
            error="Invalid email or password.",
            form={"email": email}
        ), 400

    session.clear()
    session["user_id"] = user["id"]
    session.permanent = True

    return redirect("/dashboard")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    return redirect(url_for("auth.login"))
