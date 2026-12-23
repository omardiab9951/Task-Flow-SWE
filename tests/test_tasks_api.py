import re
import pytest
import sqlite3
from datetime import datetime

from taskflow import create_app
import taskflow.tasks as tasks_module


@pytest.fixture
def client():
    class TestConfig:
        SECRET_KEY = "test-secret-key"
        TESTING = True
        WTF_CSRF_ENABLED = True

    app = create_app(TestConfig)
    return app.test_client()


def login_test_user(client):
    with client.session_transaction() as session:
        session["user_id"] = 1



def get_csrf_token(client):
    response = client.get("/login")
    assert response.status_code == 200

    html = response.get_data(as_text=True)
    match = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        html
    )

    assert match is not None
    return match.group(1)


def valid_task_payload():
    return {
        "title": "Study Software Engineering",
        "category": "Study",
        "deadline_date": "2026-12-18",
        "deadline_time": "17:00",
        "description": "Prepare the assignment.",
        "priority": "High",
        "status": "Pending",
    }



def test_create_task_requires_login(client):
    csrf_token = get_csrf_token(client)

    response = client.post(
        "/api/tasks",
        json=valid_task_payload(),
        headers={"X-CSRFToken": csrf_token}
    )

    assert response.status_code == 401
    assert response.json["error"] == "Authentication required."


def test_create_task_requires_csrf(client):
    login_test_user(client)

    response = client.post(
        "/api/tasks",
        json=valid_task_payload()
    )

    assert response.status_code == 400


def test_create_task_validates_payload(client):
    csrf_token = get_csrf_token(client)
    login_test_user(client)

    response = client.post(
        "/api/tasks",
        json={"title": ""},
        headers={"X-CSRFToken": csrf_token}
    )

    assert response.status_code == 400
    assert "title" in response.json["fields"]
    assert "category" in response.json["fields"]


def test_create_task_success(client, monkeypatch):
    csrf_token = get_csrf_token(client)
    login_test_user(client)

    fake_record = {
        "id": 10,
        "title": "Study Software Engineering",
        "description": "Prepare the assignment.",
        "category": "Study",
        "priority": "High",
        "status": "Pending",
        "deadline": "2026-12-18 17:00",
        "created_at": "2026-11-28 10:00:00",
    }

    def fake_create_task(user_id, task_data):
        assert user_id == 1
        assert task_data["category"] == "Study"
        assert task_data["deadline"] == "2026-12-18 17:00"
        return fake_record

    monkeypatch.setattr(
        tasks_module,
        "create_task",
        fake_create_task
    )

    response = client.post(
        "/api/tasks",
        json=valid_task_payload(),
        headers={"X-CSRFToken": csrf_token}
    )

    assert response.status_code == 201
    assert response.json["task"]["id"] == 10
    assert response.json["task"]["title"] == "Study Software Engineering"
    assert response.json["task"]["category"] == "Study"
    assert response.json["task"]["deadline"] == "2026-12-18 17:00"
    assert "is_overdue" in response.json["task"]


def test_create_task_uses_contract_defaults(client, monkeypatch):
    csrf_token = get_csrf_token(client)
    login_test_user(client)

    fake_record = {
        "id": 11,
        "title": "Read Chapter",
        "description": "",
        "category": "Study",
        "priority": "Medium",
        "status": "Pending",
        "deadline": "2026-12-18 23:59",
        "created_at": "2026-11-28 10:00:00",
    }

    def fake_create_task(user_id, task_data):
        assert task_data["deadline"] == "2026-12-18 23:59"
        assert task_data["priority"] == "Medium"
        assert task_data["status"] == "Pending"
        return fake_record

    monkeypatch.setattr(
        tasks_module,
        "create_task",
        fake_create_task
    )

    payload = {
        "title": "Read Chapter",
        "category": "Study",
        "deadline_date": "2026-12-18",
    }

    response = client.post(
        "/api/tasks",
        json=payload,
        headers={"X-CSRFToken": csrf_token}
    )

    assert response.status_code == 201
    assert response.json["task"]["priority"] == "Medium"
    assert response.json["task"]["deadline"] == "2026-12-18 23:59"


def fake_task_record(task_id=20, status="Pending"):
    return {
        "id": task_id,
        "title": "Study Software Engineering",
        "description": "Prepare the assignment.",
        "category": "Study",
        "priority": "High",
        "status": status,
        "deadline": "2026-12-18 17:00",
        "created_at": "2026-12-08 10:00:00",
    }


def test_get_task_success_uses_session_owner(client, monkeypatch):
    login_test_user(client)
    calls = []

    def fake_get_task(task_id, user_id):
        calls.append((task_id, user_id))
        return fake_task_record(task_id)

    monkeypatch.setattr(tasks_module, "get_task_by_id", fake_get_task)

    response = client.get("/api/tasks/20")

    assert response.status_code == 200
    assert response.json["task"]["id"] == 20
    assert calls == [(20, 1)]


def test_get_task_returns_404_when_not_found_or_not_owned(client, monkeypatch):
    login_test_user(client)
    calls = []

    def fake_get_task(task_id, user_id):
        calls.append((task_id, user_id))
        return None

    monkeypatch.setattr(tasks_module, "get_task_by_id", fake_get_task)

    response = client.get("/api/tasks/20")

    assert response.status_code == 404
    assert response.json["error"] == "Task not found."
    assert calls == [(20, 1)]


def test_update_task_success_uses_session_owner(client, monkeypatch):
    csrf_token = get_csrf_token(client)
    login_test_user(client)
    calls = []

    def fake_update_task(task_id, user_id, task_data):
        calls.append((task_id, user_id, task_data))
        return fake_task_record(task_id)

    monkeypatch.setattr(tasks_module, "update_task", fake_update_task)

    response = client.put(
        "/api/tasks/20",
        json=valid_task_payload(),
        headers={"X-CSRFToken": csrf_token},
    )

    assert response.status_code == 200
    assert response.json["task"]["id"] == 20
    assert calls[0][0:2] == (20, 1)
    assert calls[0][2]["deadline"] == "2026-12-18 17:00"


def test_update_task_returns_404_for_unowned_task(client, monkeypatch):
    csrf_token = get_csrf_token(client)
    login_test_user(client)
    calls = []

    def fake_update_task(task_id, user_id, task_data):
        calls.append((task_id, user_id))
        return None

    monkeypatch.setattr(tasks_module, "update_task", fake_update_task)

    response = client.put(
        "/api/tasks/20",
        json=valid_task_payload(),
        headers={"X-CSRFToken": csrf_token},
    )

    assert response.status_code == 404
    assert response.json["error"] == "Task not found."
    assert calls == [(20, 1)]


def test_delete_task_success_uses_session_owner(client, monkeypatch):
    csrf_token = get_csrf_token(client)
    login_test_user(client)
    calls = []

    def fake_delete_task(task_id, user_id):
        calls.append((task_id, user_id))
        return True

    monkeypatch.setattr(tasks_module, "delete_task", fake_delete_task)

    response = client.delete(
        "/api/tasks/20",
        headers={"X-CSRFToken": csrf_token},
    )

    assert response.status_code == 200
    assert response.json == {"deleted": True, "id": 20}
    assert calls == [(20, 1)]


def test_delete_task_returns_404_for_unowned_task(client, monkeypatch):
    csrf_token = get_csrf_token(client)
    login_test_user(client)
    calls = []

    def fake_delete_task(task_id, user_id):
        calls.append((task_id, user_id))
        return False

    monkeypatch.setattr(tasks_module, "delete_task", fake_delete_task)

    response = client.delete(
        "/api/tasks/20",
        headers={"X-CSRFToken": csrf_token},
    )

    assert response.status_code == 404
    assert response.json["error"] == "Task not found."
    assert calls == [(20, 1)]


def test_complete_task_success_uses_session_owner(client, monkeypatch):
    csrf_token = get_csrf_token(client)
    login_test_user(client)
    calls = []

    def fake_complete_task(task_id, user_id):
        calls.append((task_id, user_id))
        return fake_task_record(task_id, status="Completed")

    monkeypatch.setattr(tasks_module, "complete_task", fake_complete_task)

    response = client.post(
        "/api/tasks/20/complete",
        headers={"X-CSRFToken": csrf_token},
    )

    assert response.status_code == 200
    assert response.json["task"]["status"] == "Completed"
    assert response.json["task"]["is_overdue"] is False
    assert calls == [(20, 1)]


def test_complete_task_returns_404_for_unowned_task(client, monkeypatch):
    csrf_token = get_csrf_token(client)
    login_test_user(client)
    calls = []

    def fake_complete_task(task_id, user_id):
        calls.append((task_id, user_id))
        return None

    monkeypatch.setattr(tasks_module, "complete_task", fake_complete_task)

    response = client.post(
        "/api/tasks/20/complete",
        headers={"X-CSRFToken": csrf_token},
    )

    assert response.status_code == 404
    assert response.json["error"] == "Task not found."
    assert calls == [(20, 1)]


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("put", "/api/tasks/20"),
        ("delete", "/api/tasks/20"),
        ("post", "/api/tasks/20/complete"),
    ],
)
def test_task_mutations_require_csrf(client, method, path):
    login_test_user(client)

    if method == "put":
        response = client.put(path, json=valid_task_payload())
    else:
        response = getattr(client, method)(path)

    assert response.status_code == 400



@pytest.mark.parametrize(
    ("deadline", "status", "expected_overdue"),
    [
        ("2026-01-01 12:00", "Pending", True),
        ("2026-01-01 12:00", "Completed", False),
        ("2099-12-31 23:59", "Pending", False),
    ],
)
def test_is_overdue_calculation(
    deadline,
    status,
    expected_overdue
):
    record = fake_task_record(status=status)
    record["deadline"] = deadline

    task = tasks_module.serialize_created_task(record)

    assert task["is_overdue"] is expected_overdue

@pytest.mark.parametrize(
    ("now_hour", "now_minute", "expected_overdue"),
    [
        (17, 0, False),  # Exactly at the deadline
        (17, 1, True),   # One minute after the deadline
    ],
)
def test_is_overdue_deadline_boundary(
    monkeypatch,
    now_hour,
    now_minute,
    expected_overdue,
):
    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(
                2026, 12, 9,
                now_hour, now_minute,
                tzinfo=tz,
            )

    monkeypatch.setattr(
        tasks_module,
        "datetime",
        FrozenDateTime,
    )

    record = fake_task_record(status="Pending")
    record["deadline"] = "2026-12-09 17:00"

    task = tasks_module.serialize_created_task(record)

    assert task["is_overdue"] is expected_overdue


def test_created_at_converts_utc_to_cairo():
    record = fake_task_record()
    record["created_at"] = "2026-12-08 10:00:00"

    task = tasks_module.serialize_created_task(record)

    assert task["created_at"] == "2026-12-08 12:00"

def test_create_task_handles_database_error(client, monkeypatch):
    csrf_token = get_csrf_token(client)
    login_test_user(client)

    def fake_create_task(user_id, task_data):
        raise sqlite3.IntegrityError

    monkeypatch.setattr(
        tasks_module,
        "create_task",
        fake_create_task
    )

    response = client.post(
        "/api/tasks",
        json=valid_task_payload(),
        headers={"X-CSRFToken": csrf_token}
    )

    assert response.status_code == 400
    assert response.json["error"] == "Unable to create task."
    assert response.json["fields"] == {}

def test_update_task_handles_database_error(client, monkeypatch):
    csrf_token = get_csrf_token(client)
    login_test_user(client)

    def fake_update_task(task_id, user_id, task_data):
        raise sqlite3.IntegrityError

    monkeypatch.setattr(
        tasks_module,
        "update_task",
        fake_update_task
    )

    response = client.put(
        "/api/tasks/20",
        json=valid_task_payload(),
        headers={"X-CSRFToken": csrf_token},
    )

    assert response.status_code == 400
    assert response.json["error"] == "Unable to update task."
    assert response.json["fields"] == {}

def test_create_task_handles_unexpected_server_error(client, monkeypatch):
    csrf_token = get_csrf_token(client)
    login_test_user(client)

    client.application.config["PROPAGATE_EXCEPTIONS"] = False

    def fake_create_task(user_id, task_data):
        raise RuntimeError("Unexpected database failure")

    monkeypatch.setattr(
        tasks_module,
        "create_task",
        fake_create_task
    )

    response = client.post(
        "/api/tasks",
        json=valid_task_payload(),
        headers={"X-CSRFToken": csrf_token}
    )

    assert response.status_code == 500
    assert response.json == {
        "error": "Internal server error.",
        "fields": {}
    }


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/tasks/20"),
        ("put", "/api/tasks/20"),
        ("delete", "/api/tasks/20"),
        ("post", "/api/tasks/20/complete"),
    ],
)
def test_task_endpoints_require_login(client, method, path):
    csrf_token = get_csrf_token(client)
    headers = {"X-CSRFToken": csrf_token}

    if method == "get":
        response = client.get(path)
    elif method == "put":
        response = client.put(
            path,
            json=valid_task_payload(),
            headers=headers,
        )
    else:
        response = getattr(client, method)(
            path,
            headers=headers,
        )

    assert response.status_code == 401
    assert response.json["error"] == "Authentication required."



@pytest.mark.parametrize(
    ("method", "path", "adapter"),
    [
        ("get", "/api/tasks/20", "get_task_by_id"),
        ("put", "/api/tasks/20", "update_task"),
        ("delete", "/api/tasks/20", "delete_task"),
        ("post", "/api/tasks/20/complete", "complete_task"),
    ],
)
def test_task_endpoints_handle_unexpected_server_errors(
    client, monkeypatch, method, path, adapter
):
    csrf_token = get_csrf_token(client)
    login_test_user(client)

    client.application.config["PROPAGATE_EXCEPTIONS"] = False

    def fake_database_operation(*args, **kwargs):
        raise RuntimeError("Unexpected database failure")

    monkeypatch.setattr(
        tasks_module,
        adapter,
        fake_database_operation,
    )

    headers = {"X-CSRFToken": csrf_token}

    if method == "get":
        response = client.get(path)
    elif method == "put":
        response = client.put(
            path,
            json=valid_task_payload(),
            headers=headers,
        )
    else:
        response = getattr(client, method)(
            path,
            headers=headers,
        )

    assert response.status_code == 500
    assert response.json == {
        "error": "Internal server error.",
        "fields": {},
    }

