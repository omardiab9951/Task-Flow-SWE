"""Calendar view: FR-33 to FR-36 (Member 1)."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

import taskflow.calendar as calendar_module


@pytest.fixture
def db_calls(monkeypatch, task_record):
    """Replace the database adapter; record every call it receives."""
    calls = []

    def fake_list_tasks_between(user_id, start, end):
        calls.append({"user_id": user_id, "start": start, "end": end})
        return [task_record()]

    monkeypatch.setattr(calendar_module, "list_tasks_between", fake_list_tasks_between)
    return calls


# ---------- Page ----------

def test_calendar_page_requires_login(client):
    response = client.get("/calendar")

    assert response.status_code == 302
    assert response.location.endswith("/login")


def test_calendar_page_loads(logged_in_client):
    response = logged_in_client.get("/calendar")

    assert response.status_code == 200
    assert b'id="calendar-app"' in response.data
    assert b"data-today=" in response.data
    assert b"js/calendar.js" in response.data


# ---------- JSON endpoint ----------

def test_calendar_api_requires_login(client, db_calls):
    response = client.get("/api/calendar?year=2026&month=12")

    assert response.status_code == 401
    assert response.json["error"] == "Authentication required."
    assert db_calls == []


def test_calendar_api_returns_tasks_of_the_month(logged_in_client, db_calls):
    response = logged_in_client.get("/api/calendar?year=2026&month=12")

    assert response.status_code == 200
    assert response.json["year"] == 2026
    assert response.json["month"] == 12
    assert response.json["tasks"][0]["id"] == 1
    assert response.json["tasks"][0]["title"] == "Read Chapter 3"
    assert "is_overdue" in response.json["tasks"][0]


def test_calendar_api_uses_session_user_and_month_range(logged_in_client, db_calls):
    logged_in_client.get("/api/calendar?year=2026&month=11")

    assert db_calls[0] == {
        "user_id": 1,
        "start": "2026-11-01 00:00",
        "end": "2026-12-01 00:00",
    }


def test_calendar_api_december_ends_in_next_year(logged_in_client, db_calls):
    logged_in_client.get("/api/calendar?year=2026&month=12")

    assert db_calls[0]["start"] == "2026-12-01 00:00"
    assert db_calls[0]["end"] == "2027-01-01 00:00"


def test_calendar_api_defaults_to_current_month(logged_in_client, db_calls):
    now = datetime.now(ZoneInfo("Africa/Cairo"))

    response = logged_in_client.get("/api/calendar")

    assert response.status_code == 200
    assert response.json["year"] == now.year
    assert response.json["month"] == now.month


def test_calendar_api_sorts_tasks_by_deadline(logged_in_client, monkeypatch, task_record):
    records = [
        task_record(id=2, title="Later", deadline="2026-12-20 09:00"),
        task_record(id=1, title="Sooner", deadline="2026-12-03 18:30"),
    ]
    monkeypatch.setattr(
        calendar_module, "list_tasks_between", lambda user_id, start, end: records
    )

    response = logged_in_client.get("/api/calendar?year=2026&month=12")

    assert [task["title"] for task in response.json["tasks"]] == ["Sooner", "Later"]


@pytest.mark.parametrize("query, bad_field", [
    ("year=2026&month=13", "month"),
    ("year=2026&month=0", "month"),
    ("year=2026&month=abc", "month"),
    ("year=1999&month=5", "year"),
    ("year=abc&month=5", "year"),
])
def test_calendar_api_rejects_invalid_values(logged_in_client, db_calls, query, bad_field):
    response = logged_in_client.get(f"/api/calendar?{query}")

    assert response.status_code == 400
    assert bad_field in response.json["fields"]
    assert db_calls == []
