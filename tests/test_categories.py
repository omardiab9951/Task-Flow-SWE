"""Category Tasks page: FR-11, FR-24 to FR-26 (Member 1)."""

import pytest

import taskflow.categories as categories_module


@pytest.fixture
def db_calls(monkeypatch, task_record):
    """Replace the database adapter; record every call it receives."""
    calls = []

    def fake_list_tasks(user_id, filters):
        calls.append({"user_id": user_id, "filters": filters})
        return [task_record()]

    monkeypatch.setattr(categories_module, "list_tasks", fake_list_tasks)
    return calls


def test_category_requires_login(client, db_calls):
    response = client.get("/category/Study")

    assert response.status_code == 302
    assert response.location.endswith("/login")
    assert db_calls == []


def test_unknown_category_returns_404(logged_in_client, db_calls):
    response = logged_in_client.get("/category/Hobbies")

    assert response.status_code == 404
    assert db_calls == []


def test_category_shows_tasks_for_current_user(logged_in_client, db_calls):
    response = logged_in_client.get("/category/Study")

    assert response.status_code == 200
    assert b"Read Chapter 3" in response.data
    assert db_calls[0]["user_id"] == 1
    assert db_calls[0]["filters"]["category"] == "Study"


@pytest.mark.parametrize("url, expected", [
    ("/category/study", "Study"),
    ("/category/PERSONAL", "Personal"),
    ("/category/work", "Work"),
])
def test_category_name_is_case_insensitive(logged_in_client, db_calls, url, expected):
    response = logged_in_client.get(url)

    assert response.status_code == 200
    assert db_calls[0]["filters"]["category"] == expected


def test_query_string_cannot_override_category(logged_in_client, db_calls):
    logged_in_client.get("/category/Study?category=Work")

    assert db_calls[0]["filters"]["category"] == "Study"


def test_filters_are_passed_to_the_database(logged_in_client, db_calls):
    logged_in_client.get(
        "/category/Work?priority=High&status=Pending&q=exam&sort=deadline_desc"
    )

    filters = db_calls[0]["filters"]
    assert filters["priority"] == "High"
    assert filters["status"] == "Pending"
    assert filters["q"] == "exam"
    assert filters["sort"] == "deadline_desc"


def test_invalid_filters_are_ignored(logged_in_client, db_calls):
    logged_in_client.get("/category/Work?priority=Urgent&status=Done&sort=random")

    filters = db_calls[0]["filters"]
    assert filters["priority"] is None
    assert filters["status"] is None
    assert filters["sort"] == "deadline_asc"


def test_empty_category_shows_empty_state(logged_in_client, monkeypatch):
    monkeypatch.setattr(categories_module, "list_tasks", lambda user_id, filters: [])

    response = logged_in_client.get("/category/Personal")

    assert response.status_code == 200
    assert b"No personal tasks" in response.data


def test_task_title_is_escaped(logged_in_client, monkeypatch, task_record):
    evil = "<script>alert(1)</script>"
    monkeypatch.setattr(
        categories_module,
        "list_tasks",
        lambda user_id, filters: [task_record(title=evil)],
    )

    response = logged_in_client.get("/category/Study")

    assert evil.encode() not in response.data
    assert b"&lt;script&gt;" in response.data
