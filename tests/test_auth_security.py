
import re
from datetime import timedelta

import pytest
from flask import jsonify

from taskflow import create_app
from taskflow.auth import login_required
import taskflow.auth as auth


@pytest.fixture
def secure_app():
    class TestConfig:
        SECRET_KEY = "test-secret-key"
        TESTING = True
        WTF_CSRF_ENABLED = True

    app = create_app(TestConfig)

    # Temporary protected routes for testing the decorator
    app.add_url_rule(
        "/protected-page",
        endpoint="test_protected_page",
        view_func=login_required(lambda: "OK")
    )

    app.add_url_rule(
        "/api/protected",
        endpoint="test_protected_api",
        view_func=login_required(
            lambda: jsonify({"message": "OK"})
        )
    )

    return app


@pytest.fixture
def client(secure_app):
    return secure_app.test_client()


def get_csrf_token(client):
    response = client.get("/register")
    assert response.status_code == 200

    html = response.get_data(as_text=True)

    match = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        html
    )

    assert match is not None
    return match.group(1)


def test_register_rejects_missing_csrf(client):
    response = client.post("/register", data={
        "name": "Mahmoud",
        "email": "test@example.com",
        "password": "12345678"
    })

    assert response.status_code == 400
    assert b"CSRF" in response.data


def test_register_accepts_valid_csrf(client, monkeypatch):
    monkeypatch.setattr(
        auth,
        "create_user",
        lambda *args: 1
    )

    token = get_csrf_token(client)

    response = client.post("/register", data={
        "csrf_token": token,
        "name": "Mahmoud",
        "email": "test@example.com",
        "password": "12345678"
    })

    assert response.status_code == 302
    assert response.location.endswith("/login")


def test_logout_rejects_missing_csrf(client):
    with client.session_transaction() as session:
        session["user_id"] = 10

    response = client.post("/logout")

    assert response.status_code == 400


def test_protected_page_requires_login(client):
    response = client.get("/protected-page")

    assert response.status_code == 302
    assert response.location.endswith("/login")


def test_protected_api_returns_401(client):
    response = client.get("/api/protected")

    assert response.status_code == 401
    assert response.is_json
    assert response.json["error"] == "Authentication required."


def test_authenticated_user_cannot_open_auth_pages(client):
    with client.session_transaction() as session:
        session["user_id"] = 10

    register_response = client.get("/register")
    login_response = client.get("/login")

    assert register_response.status_code == 302
    assert login_response.status_code == 302

    assert register_response.location.endswith("/dashboard")
    assert login_response.location.endswith("/dashboard")


def test_session_security_configuration(secure_app):
    config = secure_app.config

    assert config["PERMANENT_SESSION_LIFETIME"] == timedelta(minutes=30)
    assert config["SESSION_COOKIE_HTTPONLY"] is True
    assert config["SESSION_COOKIE_SAMESITE"] == "Lax"
