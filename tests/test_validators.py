import pytest
from taskflow.validators import validate_task


def valid_task():
    return {
        "title": "Study Software Engineering",
        "category": "Study",
        "deadline_date": "2026-12-18",
        "deadline_time": "17:00",
        "description": "Prepare the assignment.",
        "priority": "High",
        "status": "Pending",
    }


def test_valid_task():
    data, fields = validate_task(valid_task())

    assert fields == {}
    assert data["title"] == "Study Software Engineering"


def test_required_fields():
    data, fields = validate_task({})

    assert "title" in fields
    assert "category" in fields
    assert "deadline_date" in fields


def test_invalid_category():
    task = valid_task()
    task["category"] = "Invalid"

    _, fields = validate_task(task)

    assert "category" in fields


def test_invalid_deadline_date():
    task = valid_task()
    task["deadline_date"] = "2026-02-30"

    _, fields = validate_task(task)

    assert "deadline_date" in fields


def test_invalid_deadline_time():
    task = valid_task()
    task["deadline_time"] = "25:90"

    _, fields = validate_task(task)

    assert "deadline_time" in fields

@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("deadline_date", "2026-2-03"),
        ("deadline_date", "2026-02-3"),
        ("deadline_time", "9:05"),
        ("deadline_time", "09:5"),
    ],
)
def test_deadline_requires_exact_format(field, value):
    task = valid_task()
    task[field] = value

    _, fields = validate_task(task)

    assert field in fields

def test_invalid_priority_and_status():
    task = valid_task()
    task["priority"] = "Urgent"
    task["status"] = "Started"

    _, fields = validate_task(task)

    assert "priority" in fields
    assert "status" in fields


def test_default_values():
    task = valid_task()
    task.pop("deadline_time")
    task.pop("priority")
    task.pop("status")

    data, fields = validate_task(task)

    assert fields == {}
    assert data["deadline_time"] == "23:59"
    assert data["priority"] == "Medium"
    assert data["status"] == "Pending"


def test_title_and_description_limits():
    task = valid_task()
    task["title"] = "A" * 101
    task["description"] = "A" * 1001

    _, fields = validate_task(task)

    assert "title" in fields
    assert "description" in fields


def test_title_and_description_accept_maximum_length():
    task = valid_task()
    task["title"] = "T" * 100
    task["description"] = "D" * 1000

    data, fields = validate_task(task)

    assert fields == {}
    assert len(data["title"]) == 100
    assert len(data["description"]) == 1000