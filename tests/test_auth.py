
import sqlite3

import pytest
from werkzeug.security import generate_password_hash

from taskflow import create_app
import taskflow.auth as auth


@pytest.fixture
def app():
    class TestConfig:
        SECRET_KEY = "test-secret-key"
        TESTING = True
        WTF_CSRF_ENABLED = False

    return create_app(TestConfig)


@pytest.fixture
def client(app):
    return app.test_client()


def test_register_success(client, monkeypatch):
    created_users = []

    def fake_create_user(name, email, password):
        created_users.append((name, email, password))
        return 1

    monkeypatch.setattr(auth, "create_user", fake_create_user)

    response = client.post("/register", data={
        "name": " Mahmoud ",
        "email": "TEST@EXAMPLE.COM ",
        "password": "12345678"
    })

    assert response.status_code == 302
    assert response.location.endswith("/login")

    assert created_users == [
        ("Mahmoud", "test@example.com", "12345678")
    ]


def test_register_invalid_data(client, monkeypatch):
    def fake_create_user(*args):
        pytest.fail("Database should not be called")

    monkeypatch.setattr(auth, "create_user", fake_create_user)

    response = client.post("/register", data={
        "name": "",
        "email": "invalid-email",
        "password": "123"
    })

    assert response.status_code == 400
    assert b"Name is required" in response.data
    assert b"valid email address" in response.data
    assert b"at least 8 characters" in response.data


def test_register_duplicate_email(client, monkeypatch):
    def fake_create_user(*args):
        raise sqlite3.IntegrityError("Duplicate email")

    monkeypatch.setattr(auth, "create_user", fake_create_user)

    response = client.post("/register", data={
        "name": "Mahmoud",
        "email": "test@example.com",
        "password": "12345678"
    })

    assert response.status_code == 400
    assert b"already registered" in response.data


def test_login_success(client, monkeypatch):
    password_hash = generate_password_hash("12345678")

    def fake_find_user(email):
        assert email == "test@example.com"

        return {
            "id": 10,
            "email": "test@example.com",
            "password_hash": password_hash
        }

    monkeypatch.setattr(auth, "find_user_by_email", fake_find_user)

    response = client.post("/login", data={
        "email": "TEST@EXAMPLE.COM",
        "password": "12345678"
    })

    assert response.status_code == 302
    assert response.location.endswith("/dashboard")

    with client.session_transaction() as session:
        assert session["user_id"] == 10
        assert session.permanent is True


def test_login_invalid_credentials(client, monkeypatch):
    def fake_find_user(email):
        return None

    monkeypatch.setattr(auth, "find_user_by_email", fake_find_user)

    response = client.post("/login", data={
        "email": "wrong@example.com",
        "password": "wrong-password"
    })

    assert response.status_code == 400
    assert b"Invalid email or password" in response.data


def test_logout_clears_session(client):
    with client.session_transaction() as session:
        session["user_id"] = 10

    response = client.post("/logout")

    assert response.status_code == 302
    assert response.location.endswith("/login")

    with client.session_transaction() as session:
        assert "user_id" not in session


def test_logout_requires_login(client):
    response = client.post("/logout")

    assert response.status_code == 302
    assert response.location.endswith("/login")


def test_login_page(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert b"Log in" in response.data


def test_register_page(client):
    response = client.get("/register")

    assert response.status_code == 200
    assert b"Create your account" in response.data


def test_csrf_protection():
    class SecureConfig:
        SECRET_KEY = "test-secret-key"
        TESTING = True
        WTF_CSRF_ENABLED = True

    app = create_app(SecureConfig)
    client = app.test_client()

    response = client.post("/register", data={
        "name": "Mahmoud",
        "email": "test@example.com",
        "password": "12345678"
    })

    assert response.status_code == 400
