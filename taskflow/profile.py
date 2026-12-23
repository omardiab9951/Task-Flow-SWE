"""Profile page (owner: Member 1).

Routes:
    GET  /profile            show name and email
    POST /profile            update name and email (form fields: name, email)
    POST /profile/password   change password
                             (form fields: current_password, new_password, confirm_password)
"""

import re
import sqlite3

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from .auth import login_required


profile_bp = Blueprint("profile", __name__)

MIN_PASSWORD_LENGTH = 8


# ---------- Database adapters (Member 3 implements these in database.models) ----------

def get_user_by_id(user_id):
    """Return a dict-like user with id, name, email, password_hash, or None."""
    from database.models import get_user_by_id as db_get_user_by_id

    return db_get_user_by_id(user_id)


def update_user_profile(user_id, name, email):
    """
    Update name and email. Must raise sqlite3.IntegrityError when the email
    already belongs to another user.
    """
    from database.models import update_user_profile as db_update_user_profile

    return db_update_user_profile(user_id, name, email)


def update_user_password(user_id, password_hash):
    """Store a new password HASH (this file hashes; the database never sees the plain password)."""
    from database.models import update_user_password as db_update_user_password

    return db_update_user_password(user_id, password_hash)


# ---------- Validation ----------

def validate_profile(name, email):
    """Validate and normalize the profile form. Same rules as registration."""
    fields = {}

    name = (name or "").strip()
    email = (email or "").strip().lower()

    if not name:
        fields["name"] = "Name is required."
    elif len(name) > 100:
        fields["name"] = "Name must not exceed 100 characters."

    if not email:
        fields["email"] = "Email is required."
    elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        fields["email"] = "Enter a valid email address."

    return {"name": name, "email": email}, fields


def validate_password_change(current, new, confirm, password_hash):
    """Return a dict of field errors (empty when the change is valid)."""
    fields = {}

    if not current:
        fields["current_password"] = "Current password is required."
    elif not check_password_hash(password_hash, current):
        fields["current_password"] = "Current password is incorrect."

    if not new:
        fields["new_password"] = "New password is required."
    elif len(new) < MIN_PASSWORD_LENGTH:
        fields["new_password"] = (
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
        )
    elif new == current:
        fields["new_password"] = "New password must be different from the current one."

    if "new_password" not in fields and confirm != new:
        fields["confirm_password"] = "Passwords do not match."

    return fields


# ---------- Routes ----------

def _current_user():
    return get_user_by_id(session["user_id"])


def _logout_missing_user():
    session.clear()
    return redirect(url_for("auth.login"))


def _render(user, status=200, **context):
    context.setdefault("form", {"name": user["name"], "email": user["email"]})
    context.setdefault("profile_error", None)
    context.setdefault("profile_fields", {})
    context.setdefault("password_error", None)
    context.setdefault("password_fields", {})

    return render_template("profile.html", user=user, **context), status


@profile_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = _current_user()

    if user is None:
        return _logout_missing_user()

    if request.method == "GET":
        return _render(user)

    data, fields = validate_profile(request.form.get("name"), request.form.get("email"))

    if fields:
        return _render(
            user,
            status=400,
            form=data,
            profile_error="Please correct the highlighted fields.",
            profile_fields=fields,
        )

    try:
        update_user_profile(user["id"], data["name"], data["email"])

    except sqlite3.IntegrityError:
        return _render(
            user,
            status=400,
            form=data,
            profile_error="Please correct the highlighted fields.",
            profile_fields={"email": "This email is already registered."},
        )

    flash("Profile updated.", "success")
    return redirect(url_for("profile.profile"))


@profile_bp.route("/profile/password", methods=["POST"])
@login_required
def change_password():
    user = _current_user()

    if user is None:
        return _logout_missing_user()

    fields = validate_password_change(
        request.form.get("current_password") or "",
        request.form.get("new_password") or "",
        request.form.get("confirm_password") or "",
        user["password_hash"],
    )

    if fields:
        return _render(
            user,
            status=400,
            password_error="Please correct the highlighted fields.",
            password_fields=fields,
        )

    update_user_password(
        user["id"],
        generate_password_hash(request.form["new_password"]),
    )

    flash("Password changed.", "success")
    return redirect(url_for("profile.profile"))
