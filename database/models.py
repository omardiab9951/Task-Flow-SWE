
import sqlite3
from werkzeug.security import generate_password_hash
from .db import get_db_connection


def create_user(name, email, password):

    # Hash the password
    password_hash = generate_password_hash(password)

    # Open database connection
    conn = get_db_connection()

    try:
        cursor = conn.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (?, ?, ?)
            """,
            (name, email, password_hash)
        )

        conn.commit()

        return cursor.lastrowid

    finally:
        conn.close()

def find_user_by_email(email):

    conn = get_db_connection()

    try:
        user = conn.execute(
            """
            SELECT * FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        return user

    finally:
        conn.close()


# =====================================================================
# Sprint 2 - Task operations
# =====================================================================
#
# Rules for every function below:
#   * All SQL uses ? placeholders (no string concatenation of values).
#   * Ownership is enforced inside the SQL (WHERE ... AND user_id = ?),
#     so a task that belongs to someone else behaves exactly like a task
#     that does not exist.
#   * Validation (empty title, date format, allowed values) belongs to
#     Member 4's validators. The database CHECK / FOREIGN KEY constraints
#     are the last line of defence and raise sqlite3.IntegrityError.
#   * Deadline format stored as text: "YYYY-MM-DD HH:MM" (Africa/Cairo).
#     The backend adds 23:59 when only a date is entered.

# Columns that an ordinary task edit may change.
# user_id and id are intentionally NOT here: the owner can never change.
EDITABLE_TASK_FIELDS = (
    "category_id",
    "title",
    "description",
    "priority",
    "status",
    "deadline",
)

# Shared SELECT part: task columns + the category name for display.
# No users columns are selected, so password_hash can never leak.
_TASK_SELECT = """
    SELECT
        tasks.id,
        tasks.user_id,
        tasks.category_id,
        categories.name AS category,
        categories.name AS category_name,
        tasks.title,
        tasks.description,
        tasks.priority,
        tasks.status,
        tasks.deadline,
        tasks.created_at
    FROM tasks
    JOIN categories ON categories.id = tasks.category_id
"""


def create_task(user_id, category_id, title, deadline,
                description=None, priority="Medium", status="Pending"):
    """Insert a new task for user_id. Returns the new task id.

    Raises sqlite3.IntegrityError if user_id / category_id do not exist,
    or priority / status / title / deadline break a table constraint.
    """
    conn = get_db_connection()

    try:
        with conn:  # commit on success, rollback on error
            cursor = conn.execute(
                """
                INSERT INTO tasks
                    (user_id, category_id, title, description,
                     priority, status, deadline)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, category_id, title, description,
                 priority, status, deadline)
            )

        return cursor.lastrowid

    finally:
        conn.close()


def get_task_by_id(task_id, user_id):
    """Return one task (sqlite3.Row) or None.

    None means "no such task for this user" - the task may not exist or
    may belong to another user; the caller cannot tell the difference.
    """
    conn = get_db_connection()

    try:
        task = conn.execute(
            _TASK_SELECT + """
            WHERE tasks.id = ? AND tasks.user_id = ?
            """,
            (task_id, user_id)
        ).fetchone()

        return task

    finally:
        conn.close()


def update_task(task_id, user_id, fields):
    """Edit a task owned by user_id. Only the keys in `fields` are changed.

    `fields` is a dict. Allowed keys: category_id, title, description,
    priority, status, deadline. Example:
        update_task(5, 1, {"title": "New title", "priority": "High"})

    Returns True if a task was updated, False if the task does not exist
    or is not owned by user_id.
    Raises ValueError for an empty dict or a key that cannot be edited
    (for example user_id or id), and sqlite3.IntegrityError for bad values.
    """
    if not fields:
        raise ValueError("update_task needs at least one field to change")

    fields = dict(fields)  # work on a copy

    unknown = set(fields) - set(EDITABLE_TASK_FIELDS)
    if unknown:
        raise ValueError(
            "Fields cannot be edited: " + ", ".join(sorted(unknown))
        )

    # Column names come ONLY from the fixed whitelist above (never from
    # user input); every value is passed as a ? parameter.
    columns = [name for name in EDITABLE_TASK_FIELDS if name in fields]
    set_clause = ", ".join(name + " = ?" for name in columns)
    values = [fields[name] for name in columns]

    conn = get_db_connection()

    try:
        with conn:
            cursor = conn.execute(
                "UPDATE tasks SET " + set_clause +
                " WHERE id = ? AND user_id = ?",
                values + [task_id, user_id]
            )

        return cursor.rowcount > 0

    finally:
        conn.close()


def delete_task(task_id, user_id):
    """Delete a task owned by user_id.

    Returns True if deleted, False if not found / not owned.
    """
    conn = get_db_connection()

    try:
        with conn:
            cursor = conn.execute(
                """
                DELETE FROM tasks
                WHERE id = ? AND user_id = ?
                """,
                (task_id, user_id)
            )

        return cursor.rowcount > 0

    finally:
        conn.close()


def complete_task(task_id, user_id):
    """Set status = 'Completed' for a task owned by user_id.

    Returns True if the task was found (even if it was already
    Completed), False if not found / not owned.
    """
    conn = get_db_connection()

    try:
        with conn:
            cursor = conn.execute(
                """
                UPDATE tasks
                SET status = 'Completed'
                WHERE id = ? AND user_id = ?
                """,
                (task_id, user_id)
            )

        return cursor.rowcount > 0

    finally:
        conn.close()


def list_tasks(user_id):
    """Return ALL tasks of user_id as a list of sqlite3.Row (maybe empty).

    Order: nearest deadline first, then id (stable and predictable).
    Deadline text "YYYY-MM-DD HH:MM" sorts correctly as plain text.
    Filtering / searching / sorting options are Sprint 3.
    """
    conn = get_db_connection()

    try:
        tasks = conn.execute(
            _TASK_SELECT + """
            WHERE tasks.user_id = ?
            ORDER BY tasks.deadline ASC, tasks.id ASC
            """,
            (user_id,)
        ).fetchall()

        return tasks

    finally:
        conn.close()

def get_tasks(user_id, filters):
    conn = get_db_connection()
    try:
        sql = _TASK_SELECT + " WHERE tasks.user_id = ?"
        params = [user_id]
        for key, column in (("category", "categories.name"), ("priority", "tasks.priority"), ("status", "tasks.status")):
            if filters.get(key):
                sql += f" AND {column} = ?"
                params.append(filters[key])
        if filters.get("q"):
            sql += " AND tasks.title LIKE ?"
            params.append("%" + filters["q"] + "%")
        sql += " ORDER BY tasks.deadline " + ("DESC" if filters.get("sort") == "deadline_desc" else "ASC") + ", tasks.id ASC"
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()

def get_tasks_between(user_id, start, end):
    conn = get_db_connection()
    try:
        return conn.execute(_TASK_SELECT + " WHERE tasks.user_id = ? AND tasks.deadline >= ? AND tasks.deadline < ? ORDER BY tasks.deadline, tasks.id", (user_id, start, end)).fetchall()
    finally:
        conn.close()

def get_user_by_id(user_id):
    conn = get_db_connection()
    try:
        return conn.execute("SELECT id, name, email, password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
    finally:
        conn.close()

def update_user_profile(user_id, name, email):
    conn = get_db_connection()
    try:
        with conn:
            conn.execute("UPDATE users SET name = ?, email = ? WHERE id = ?", (name, email.lower(), user_id))
    finally:
        conn.close()

def update_user_password(user_id, password_hash):
    conn = get_db_connection()
    try:
        with conn:
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id))
    finally:
        conn.close()

