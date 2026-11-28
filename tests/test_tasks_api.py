
import re
import pytest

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
