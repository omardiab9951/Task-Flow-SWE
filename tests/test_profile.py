"""Profile: FR-37 to FR-39 (Member 1)."""

import sqlite3

import pytest
from werkzeug.security import check_password_hash, generate_password_hash

import taskflow.profile as profile_module


OLD_PASSWORD = "OldPassword1"
NEW_PASSWORD = "NewPassword1"


@pytest.fixture
def db(monkeypatch):
    """Fake database layer for the profile adapters; records the write calls."""
    state = {
        "user": {
            "id": 1,
            "name": "Mahmoud",
            "email": "mahmoud@example.com",
            "password_hash": generate_password_hash(OLD_PASSWORD),
        },
        "profile_updates": [],
        "password_updates": [],
        "duplicate_email": False,
    }

    def fake_get_user_by_id(user_id):
        assert user_id == 1
        return state["user"]

    def fake_update_profile(user_id, name, email):
        if state["duplicate_email"]:
            raise sqlite3.IntegrityError("duplicate email")
        state["profile_updates"].append((user_id, name, email))

    def fake_update_password(user_id, password_hash):
        state["password_updates"].append((user_id, password_hash))

    monkeypatch.setattr(profile_module, "get_user_by_id", fake_get_user_by_id)
    monkeypatch.setattr(profile_module, "update_user_profile", fake_update_profile)
    monkeypatch.setattr(profile_module, "update_user_password", fake_update_password)

    return state


def password_form(current=OLD_PASSWORD, new=NEW_PASSWORD, confirm=None):
    return {
        "current_password": current,
        "new_password": new,
        "confirm_password": new if confirm is None else confirm,
    }


# ---------- Access ----------

@pytest.mark.parametrize("method, url", [
    ("get", "/profile"),
    ("post", "/profile"),
    ("post", "/profile/password"),
])
def test_profile_routes_require_login(client, db, method, url):
    response = getattr(client, method)(url)

    assert response.status_code == 302
    assert response.location.endswith("/login")


def test_profile_post_requires_csrf_token(csrf_client, db):
    response = csrf_client.post("/profile", data={"name": "X", "email": "x@example.com"})

    assert response.status_code == 400
    assert db["profile_updates"] == []


def test_profile_for_missing_user_logs_out(logged_in_client, db):
    db["user"] = None

    response = logged_in_client.get("/profile")

    assert response.status_code == 302
    assert response.location.endswith("/login")
    with logged_in_client.session_transaction() as session:
        assert "user_id" not in session


# ---------- View and update information ----------

def test_profile_page_shows_name_and_email(logged_in_client, db):
    response = logged_in_client.get("/profile")

    assert response.status_code == 200
    assert b"Mahmoud" in response.data
    assert b"mahmoud@example.com" in response.data


def test_update_profile_success(logged_in_client, db):
    response = logged_in_client.post(
        "/profile", data={"name": " New Name ", "email": "NEW@Example.com "}
    )

    assert response.status_code == 302
    assert response.location.endswith("/profile")
    assert db["profile_updates"] == [(1, "New Name", "new@example.com")]


def test_update_profile_invalid_data(logged_in_client, db):
    response = logged_in_client.post("/profile", data={"name": "", "email": "not-an-email"})

    assert response.status_code == 400
    assert b"Name is required" in response.data
    assert b"valid email address" in response.data
    assert db["profile_updates"] == []


def test_update_profile_duplicate_email(logged_in_client, db):
    db["duplicate_email"] = True

    response = logged_in_client.post(
        "/profile", data={"name": "Mahmoud", "email": "taken@example.com"}
    )

    assert response.status_code == 400
    assert b"already registered" in response.data
    assert db["profile_updates"] == []


# ---------- Change password ----------

def test_change_password_success(logged_in_client, db):
    response = logged_in_client.post("/profile/password", data=password_form())

    assert response.status_code == 302
    assert response.location.endswith("/profile")

    user_id, stored_hash = db["password_updates"][0]
    assert user_id == 1
    assert stored_hash != NEW_PASSWORD
    assert check_password_hash(stored_hash, NEW_PASSWORD)


def test_change_password_wrong_current_password(logged_in_client, db):
    response = logged_in_client.post(
        "/profile/password", data=password_form(current="WrongPassword1")
    )

    assert response.status_code == 400
    assert b"Current password is incorrect" in response.data
    assert db["password_updates"] == []


def test_change_password_too_short(logged_in_client, db):
    response = logged_in_client.post("/profile/password", data=password_form(new="short"))

    assert response.status_code == 400
    assert b"at least 8 characters" in response.data
    assert db["password_updates"] == []


def test_change_password_confirmation_mismatch(logged_in_client, db):
    response = logged_in_client.post(
        "/profile/password", data=password_form(confirm="SomethingElse1")
    )

    assert response.status_code == 400
    assert b"do not match" in response.data
    assert db["password_updates"] == []


def test_change_password_must_differ_from_current(logged_in_client, db):
    response = logged_in_client.post(
        "/profile/password", data=password_form(new=OLD_PASSWORD)
    )

    assert response.status_code == 400
    assert b"must be different" in response.data
    assert db["password_updates"] == []


def test_passwords_are_never_sent_back_to_the_page(logged_in_client, db):
    response = logged_in_client.post(
        "/profile/password", data=password_form(confirm="SomethingElse1")
    )

    assert NEW_PASSWORD.encode() not in response.data
    assert OLD_PASSWORD.encode() not in response.data
