"""Shared pytest fixtures for TaskFlow (owner: Member 1).

Run the tests from the project root:   python -m pytest -v

The fixtures follow the same style as the existing tests: create_app takes a config
CLASS, a login is faked by putting user_id in the session, and the database layer is
replaced with monkeypatch. The repository root is added to sys.path so that the
top-level `database` package can be imported (taskflow/auth.py imports it).
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from taskflow import create_app  # noqa: E402


class ConfigForTests:
    SECRET_KEY = "test-secret-key"
    TESTING = True
    WTF_CSRF_ENABLED = False


class ConfigWithCsrf(ConfigForTests):
    WTF_CSRF_ENABLED = True


def _login(client, user_id=1):
    with client.session_transaction() as session:
        session["user_id"] = user_id


@pytest.fixture
def app():
    return create_app(ConfigForTests)


@pytest.fixture
def client(app):
    """A browser-like client that is NOT logged in."""
    return app.test_client()


@pytest.fixture
def logged_in_client(client):
    """A client logged in as user 1."""
    _login(client, 1)
    return client


@pytest.fixture
def csrf_client():
    """A logged-in client for an app with CSRF protection turned ON."""
    client = create_app(ConfigWithCsrf).test_client()
    _login(client, 1)
    return client


@pytest.fixture
def task_record():
    """Factory for a fake database task record: task_record(title="...", ...)."""

    def build(**overrides):
        record = {
            "id": 1,
            "title": "Read Chapter 3",
            "description": "Software Engineering",
            "category": "Study",
            "priority": "High",
            "status": "Pending",
            "deadline": "2026-12-18 17:00",
            "created_at": "2026-11-28 10:00:00",
        }
        record.update(overrides)
        return record

    return build
