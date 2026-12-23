"""Database-level pytest tests (Member 3).

Every test runs on its own temporary SQLite file, created from schema.sql.
The real taskflow.db is never opened by these tests.
Run from the project folder:   pytest -v
"""

import sqlite3

import pytest

from database import db, models


# ---------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------

@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Point db.py to a fresh temporary database for every test."""
    test_db = tmp_path / "test_taskflow.db"
    monkeypatch.setattr(db, "DATABASE_PATH", str(test_db))
    db.init_db()
    return test_db


@pytest.fixture
def user_a():
    return models.create_user("User A", "a@example.com", "password-a")


@pytest.fixture
def user_b():
    return models.create_user("User B", "b@example.com", "password-b")


def category_id(name):
    """Look up a category id by name (no hardcoded ids)."""
    conn = db.get_db_connection()
    try:
        return conn.execute(
            "SELECT id FROM categories WHERE name = ?", (name,)
        ).fetchone()["id"]
    finally:
        conn.close()


def make_task(user_id, title="Task", deadline="2026-12-20 10:00", **extra):
    return models.create_task(
        user_id, category_id("Study"), title, deadline, **extra
    )


# ---------------------------------------------------------------------
# Safety: tests must not touch the real database
# ---------------------------------------------------------------------

def test_tests_use_temporary_database(temp_db):
    assert db.DATABASE_PATH == str(temp_db)
    assert db.DATABASE_PATH != str(db.BASE_DIR / "taskflow.db")


# ---------------------------------------------------------------------
# Schema / connection
# ---------------------------------------------------------------------

def test_init_db_creates_tables_and_three_categories():
    conn = db.get_db_connection()
    try:
        tables = {
            r["name"] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        names = {r["name"] for r in conn.execute("SELECT name FROM categories")}
    finally:
        conn.close()

    assert {"users", "categories", "tasks"} <= tables
    assert names == {"Study", "Personal", "Work"}


def test_init_db_twice_keeps_data_and_does_not_duplicate_categories(user_a):
    make_task(user_a)
    db.init_db()

    conn = db.get_db_connection()
    try:
        categories = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        tasks = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    finally:
        conn.close()

    assert categories == 3
    assert tasks == 1


def test_foreign_keys_are_enabled():
    conn = db.get_db_connection()
    try:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    finally:
        conn.close()


# ---------------------------------------------------------------------
# Sprint 1 - user functions still work
# ---------------------------------------------------------------------

def test_create_user_and_find_by_email():
    user_id = models.create_user("Ahmed", "ahmed@example.com", "123456")
    user = models.find_user_by_email("ahmed@example.com")

    assert user is not None
    assert user["id"] == user_id
    assert user["name"] == "Ahmed"


def test_password_is_hashed_not_plain_text():
    models.create_user("Ahmed", "ahmed@example.com", "123456")
    user = models.find_user_by_email("ahmed@example.com")

    assert user["password_hash"] != "123456"
    assert "123456" not in user["password_hash"]


def test_find_unknown_email_returns_none():
    assert models.find_user_by_email("nobody@example.com") is None


def test_duplicate_email_is_rejected():
    models.create_user("One", "same@example.com", "pw1")
    with pytest.raises(sqlite3.IntegrityError):
        models.create_user("Two", "same@example.com", "pw2")


# ---------------------------------------------------------------------
# A. create_task
# ---------------------------------------------------------------------

def test_create_task_returns_id_and_saves_all_fields(user_a):
    task_id = models.create_task(
        user_a, category_id("Work"), "Write report", "2026-12-25 23:59",
        description="Quarterly", priority="High", status="In Progress",
    )
    task = models.get_task_by_id(task_id, user_a)

    assert isinstance(task_id, int)
    assert task["user_id"] == user_a
    assert task["category_id"] == category_id("Work")
    assert task["category_name"] == "Work"
    assert task["title"] == "Write report"
    assert task["description"] == "Quarterly"
    assert task["priority"] == "High"
    assert task["status"] == "In Progress"
    assert task["deadline"] == "2026-12-25 23:59"
    assert task["created_at"] is not None


def test_create_task_uses_defaults(user_a):
    task = models.get_task_by_id(make_task(user_a), user_a)

    assert task["priority"] == "Medium"
    assert task["status"] == "Pending"
    assert task["description"] is None


def test_create_task_unknown_user_is_rejected():
    with pytest.raises(sqlite3.IntegrityError):
        models.create_task(9999, category_id("Study"), "T", "2026-12-20 10:00")


def test_create_task_unknown_category_is_rejected(user_a):
    with pytest.raises(sqlite3.IntegrityError):
        models.create_task(user_a, 9999, "T", "2026-12-20 10:00")
    assert models.list_tasks(user_a) == []


def test_create_task_invalid_priority_or_status_is_rejected(user_a):
    with pytest.raises(sqlite3.IntegrityError):
        make_task(user_a, priority="Urgent")
    with pytest.raises(sqlite3.IntegrityError):
        make_task(user_a, status="Overdue")
    assert models.list_tasks(user_a) == []


def test_create_task_requires_title_and_deadline(user_a):
    with pytest.raises(sqlite3.IntegrityError):
        models.create_task(user_a, category_id("Study"), None, "2026-12-20 10:00")
    with pytest.raises(sqlite3.IntegrityError):
        models.create_task(user_a, category_id("Study"), "T", None)


def test_create_task_sql_injection_text_is_stored_as_plain_text(user_a):
    evil = "x'); DROP TABLE tasks; --"
    task = models.get_task_by_id(make_task(user_a, title=evil), user_a)

    assert task["title"] == evil
    assert len(models.list_tasks(user_a)) == 1


# ---------------------------------------------------------------------
# B. get_task_by_id
# ---------------------------------------------------------------------

def test_get_existing_task(user_a):
    task_id = make_task(user_a, title="Mine")
    assert models.get_task_by_id(task_id, user_a)["title"] == "Mine"


def test_get_nonexistent_task_returns_none(user_a):
    assert models.get_task_by_id(9999, user_a) is None


def test_get_other_users_task_returns_none(user_a, user_b):
    task_id = make_task(user_a)
    assert models.get_task_by_id(task_id, user_b) is None


def test_get_task_does_not_expose_password_data(user_a):
    task = models.get_task_by_id(make_task(user_a), user_a)
    assert "password_hash" not in task.keys()
    assert "email" not in task.keys()


# ---------------------------------------------------------------------
# C. update_task
# ---------------------------------------------------------------------

def test_update_task_changes_only_given_fields(user_a):
    task_id = make_task(user_a, title="Old", description="Keep me")

    updated = models.update_task(task_id, user_a, {
        "title": "New", "priority": "High",
        "category_id": category_id("Personal"),
        "deadline": "2027-01-01 08:30", "status": "In Progress",
    })
    task = models.get_task_by_id(task_id, user_a)

    assert updated is True
    assert task["title"] == "New"
    assert task["priority"] == "High"
    assert task["category_name"] == "Personal"
    assert task["deadline"] == "2027-01-01 08:30"
    assert task["status"] == "In Progress"
    assert task["description"] == "Keep me"  # untouched


def test_update_task_can_clear_description(user_a):
    task_id = make_task(user_a, description="Something")
    assert models.update_task(task_id, user_a, {"description": None}) is True
    assert models.get_task_by_id(task_id, user_a)["description"] is None


def test_update_other_users_task_is_blocked(user_a, user_b):
    task_id = make_task(user_a, title="Original")

    assert models.update_task(task_id, user_b, {"title": "Hacked"}) is False
    assert models.get_task_by_id(task_id, user_a)["title"] == "Original"


def test_update_nonexistent_task_returns_false(user_a):
    assert models.update_task(9999, user_a, {"title": "x"}) is False


def test_update_cannot_change_owner(user_a, user_b):
    task_id = make_task(user_a)

    with pytest.raises(ValueError):
        models.update_task(task_id, user_a, {"user_id": user_b})
    with pytest.raises(ValueError):
        models.update_task(task_id, user_a, {"id": 123})

    assert models.get_task_by_id(task_id, user_a) is not None
    assert models.get_task_by_id(task_id, user_b) is None


def test_update_with_no_fields_raises(user_a):
    task_id = make_task(user_a)
    with pytest.raises(ValueError):
        models.update_task(task_id, user_a, {})


def test_update_rejects_unknown_field_name_injection(user_a):
    task_id = make_task(user_a)
    with pytest.raises(ValueError):
        models.update_task(task_id, user_a, {"title = 'x' --": "y"})


def test_update_invalid_values_rejected_and_task_unchanged(user_a):
    task_id = make_task(user_a, title="Stable", priority="Low")

    with pytest.raises(sqlite3.IntegrityError):
        models.update_task(task_id, user_a, {"title": "Changed", "category_id": 9999})
    with pytest.raises(sqlite3.IntegrityError):
        models.update_task(task_id, user_a, {"priority": "Urgent"})

    task = models.get_task_by_id(task_id, user_a)
    assert task["title"] == "Stable"
    assert task["priority"] == "Low"


# ---------------------------------------------------------------------
# D. delete_task
# ---------------------------------------------------------------------

def test_delete_task(user_a):
    task_id = make_task(user_a)

    assert models.delete_task(task_id, user_a) is True
    assert models.get_task_by_id(task_id, user_a) is None
    assert models.list_tasks(user_a) == []


def test_delete_other_users_task_is_blocked(user_a, user_b):
    task_id = make_task(user_a)

    assert models.delete_task(task_id, user_b) is False
    assert models.get_task_by_id(task_id, user_a) is not None


def test_delete_nonexistent_task_returns_false(user_a):
    assert models.delete_task(9999, user_a) is False


def test_delete_only_removes_the_requested_task(user_a):
    keep = make_task(user_a, title="Keep")
    gone = make_task(user_a, title="Gone")

    models.delete_task(gone, user_a)

    assert [t["id"] for t in models.list_tasks(user_a)] == [keep]


# ---------------------------------------------------------------------
# E. complete_task
# ---------------------------------------------------------------------

def test_complete_task(user_a):
    task_id = make_task(user_a)

    assert models.complete_task(task_id, user_a) is True
    assert models.get_task_by_id(task_id, user_a)["status"] == "Completed"


def test_complete_task_twice_still_true(user_a):
    task_id = make_task(user_a)
    models.complete_task(task_id, user_a)

    assert models.complete_task(task_id, user_a) is True
    assert models.get_task_by_id(task_id, user_a)["status"] == "Completed"


def test_complete_other_users_task_is_blocked(user_a, user_b):
    task_id = make_task(user_a)

    assert models.complete_task(task_id, user_b) is False
    assert models.get_task_by_id(task_id, user_a)["status"] == "Pending"


def test_complete_nonexistent_task_returns_false(user_a):
    assert models.complete_task(9999, user_a) is False


# ---------------------------------------------------------------------
# F. list_tasks
# ---------------------------------------------------------------------

def test_list_tasks_empty_for_new_user(user_a):
    assert models.list_tasks(user_a) == []


def test_list_tasks_only_returns_current_users_tasks(user_a, user_b):
    mine = make_task(user_a, title="A task")
    make_task(user_b, title="B task")

    tasks = models.list_tasks(user_a)

    assert [t["id"] for t in tasks] == [mine]
    assert all(t["user_id"] == user_a for t in tasks)


def test_list_tasks_unknown_user_returns_empty_list():
    assert models.list_tasks(9999) == []


def test_list_tasks_order_deadline_then_id(user_a):
    late = make_task(user_a, title="late", deadline="2026-12-30 09:00")
    early = make_task(user_a, title="early", deadline="2026-12-10 09:00")
    tie_1 = make_task(user_a, title="tie 1", deadline="2026-12-20 12:00")
    tie_2 = make_task(user_a, title="tie 2", deadline="2026-12-20 12:00")

    ids = [t["id"] for t in models.list_tasks(user_a)]

    assert ids == [early, tie_1, tie_2, late]


def test_list_tasks_includes_all_statuses(user_a):
    done = make_task(user_a, title="done")
    make_task(user_a, title="open")
    models.complete_task(done, user_a)

    statuses = {t["status"] for t in models.list_tasks(user_a)}

    assert statuses == {"Completed", "Pending"}
