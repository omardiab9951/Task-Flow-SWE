
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Blueprint, jsonify, request, session

from .auth import login_required
from .validators import validate_task


tasks_bp = Blueprint("tasks", __name__)

CAIRO_TZ = ZoneInfo("Africa/Cairo")


def create_task(user_id, task_data):
    """
    Database adapter.

    Member 3 must implement database.models.create_task
    with the agreed signature: create_task(user_id, task_data).
    """
    from database.models import create_task as db_create_task

    return db_create_task(user_id, task_data)

def get_task_by_id(task_id, user_id):
    from database.models import get_task_by_id as db_get_task
    return db_get_task(task_id, user_id)


def update_task(task_id, user_id, task_data):
    from database.models import update_task as db_update_task
    return db_update_task(task_id, user_id, task_data)


def delete_task(task_id, user_id):
    from database.models import delete_task as db_delete_task
    return db_delete_task(task_id, user_id)


def complete_task(task_id, user_id):
    from database.models import complete_task as db_complete_task
    return db_complete_task(task_id, user_id)

def serialize_created_task(record):
    """Convert a database task record to the API response format."""
    deadline = datetime.strptime(
        record["deadline"], "%Y-%m-%d %H:%M"
    )

    created_at = datetime.fromisoformat(record["created_at"])

    # SQLite CURRENT_TIMESTAMP is UTC when it has no timezone suffix.
    if created_at.tzinfo is None:
        from datetime import timezone
        created_at = created_at.replace(tzinfo=timezone.utc)

    created_at = created_at.astimezone(CAIRO_TZ)

    now = datetime.now(CAIRO_TZ)
    deadline = deadline.replace(tzinfo=CAIRO_TZ)

    return {
        "id": record["id"],
        "title": record["title"],
        "description": record["description"] or "",
        "category": record["category"],
        "priority": record["priority"],
        "status": record["status"],
        "deadline": deadline.strftime("%Y-%m-%d %H:%M"),
        "created_at": created_at.strftime("%Y-%m-%d %H:%M"),
        "is_overdue": (
            record["status"] != "Completed" and deadline < now
        ),
    }


@tasks_bp.route("/api/tasks", methods=["POST"])
@login_required
def create_task_endpoint():
    data, fields = validate_task(request.get_json(silent=True) or {})

    if fields:
        return jsonify({
            "error": "Please correct the highlighted fields.",
            "fields": fields
        }), 400

    deadline = (
        f'{data["deadline_date"]} {data["deadline_time"]}'
    )

    task_data = {
        "title": data["title"],
        "category": data["category"],
        "description": data["description"],
        "priority": data["priority"],
        "status": data["status"],
        "deadline": deadline,
    }

    try:
        record = create_task(session["user_id"], task_data)
        task = serialize_created_task(record)

    except sqlite3.IntegrityError:
        return jsonify({
            "error": "Unable to create task.",
            "fields": {}
        }), 400

    return jsonify({"task": task}), 201



@tasks_bp.route("/api/tasks/<int:task_id>", methods=["GET"])
@login_required
def get_task_endpoint(task_id):
    record = get_task_by_id(task_id, session["user_id"])

    if record is None:
        return jsonify({
            "error": "Task not found.",
            "fields": {}
        }), 404

    return jsonify({
        "task": serialize_created_task(record)
    }), 200


@tasks_bp.route("/api/tasks/<int:task_id>", methods=["PUT"])
@login_required
def update_task_endpoint(task_id):
    data, fields = validate_task(request.get_json(silent=True) or {})

    if fields:
        return jsonify({
            "error": "Please correct the highlighted fields.",
            "fields": fields
        }), 400

    task_data = {
        "title": data["title"],
        "category": data["category"],
        "description": data["description"],
        "priority": data["priority"],
        "status": data["status"],
        "deadline": (
            f'{data["deadline_date"]} {data["deadline_time"]}'
        ),
    }

    try:
        record = update_task(
            task_id,
            session["user_id"],
            task_data
        )

        if record is None:
            return jsonify({
                "error": "Task not found.",
                "fields": {}
            }), 404

        return jsonify({
            "task": serialize_created_task(record)
        }), 200

    except sqlite3.IntegrityError:
        return jsonify({
            "error": "Unable to update task.",
            "fields": {}
        }), 400


@tasks_bp.route("/api/tasks/<int:task_id>", methods=["DELETE"])
@login_required
def delete_task_endpoint(task_id):
    deleted = delete_task(task_id, session["user_id"])

    if not deleted:
        return jsonify({
            "error": "Task not found.",
            "fields": {}
        }), 404

    return jsonify({
        "deleted": True,
        "id": task_id
    }), 200


@tasks_bp.route(
    "/api/tasks/<int:task_id>/complete",
    methods=["POST"]
)
@login_required
def complete_task_endpoint(task_id):
    record = complete_task(task_id, session["user_id"])

    if record is None:
        return jsonify({
            "error": "Task not found.",
            "fields": {}
        }), 404

    return jsonify({
        "task": serialize_created_task(record)
    }), 200
