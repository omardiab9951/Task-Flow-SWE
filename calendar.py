"""Calendar view (owner: Member 1).

Routes:
    GET /calendar                       the calendar page
    GET /api/calendar?year=YYYY&month=M tasks whose deadline falls in that month (JSON)

Month and year default to the current month in Cairo time.
Success response: {"year": 2026, "month": 12, "tasks": [<task>, ...]}
Each <task> has the same shape as the task endpoints (see serialize_created_task).
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from flask import Blueprint, jsonify, render_template, request, session

from .auth import login_required
from .tasks import serialize_created_task


calendar_bp = Blueprint("calendar", __name__)

CAIRO_TZ = ZoneInfo("Africa/Cairo")

MIN_YEAR = 2000
MAX_YEAR = 2100


def list_tasks_between(user_id, start, end):
    """
    Database adapter.

    Member 3 must implement database.models.get_tasks_between(user_id, start, end).
    start and end are strings in the deadline format "YYYY-MM-DD HH:MM".
    Return the user's tasks with start <= deadline < end, ordered by deadline.
    """
    from database.models import get_tasks_between

    return get_tasks_between(user_id, start, end)


def _parse_int(raw, default, low, high, label):
    """Return (value, error_message). An empty value falls back to default."""
    raw = (raw or "").strip()

    if not raw:
        return default, None

    try:
        value = int(raw)
    except ValueError:
        return None, f"{label} must be a number."

    if not low <= value <= high:
        return None, f"{label} must be between {low} and {high}."

    return value, None


def _month_range(year, month):
    """Return (start, end) strings; end is the first moment of the next month."""
    first_of_next = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)

    return (
        f"{year:04d}-{month:02d}-01 00:00",
        f"{first_of_next:%Y-%m-%d} 00:00",
    )


@calendar_bp.route("/calendar")
@login_required
def calendar_page():
    today = datetime.now(CAIRO_TZ).strftime("%Y-%m-%d")

    return render_template("calendar.html", today=today)


@calendar_bp.route("/api/calendar")
@login_required
def calendar_api():
    now = datetime.now(CAIRO_TZ)
    fields = {}

    year, error = _parse_int(request.args.get("year"), now.year, MIN_YEAR, MAX_YEAR, "Year")
    if error:
        fields["year"] = error

    month, error = _parse_int(request.args.get("month"), now.month, 1, 12, "Month")
    if error:
        fields["month"] = error

    if fields:
        return jsonify({
            "error": "Please correct the highlighted fields.",
            "fields": fields,
        }), 400

    start, end = _month_range(year, month)
    records = list_tasks_between(session["user_id"], start, end)
    tasks = sorted(
        (serialize_created_task(record) for record in records),
        key=lambda task: task["deadline"],
    )

    return jsonify({"year": year, "month": month, "tasks": tasks}), 200
