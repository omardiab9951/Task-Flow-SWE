"""Category Tasks page (owner: Member 1).

Route:  GET /category/<name>   name is Study, Personal, or Work (case-insensitive)

The page shows only the tasks of one category. The category always comes from the
URL, never from the query string, so ?category=Work cannot change /category/Study.
"""

from flask import Blueprint, abort, render_template, request, session

from .auth import login_required
from .query_options import ALLOWED_CATEGORIES, parse_task_query_options
from .tasks import serialize_created_task


categories_bp = Blueprint("categories", __name__)


def list_tasks(user_id, filters):
    """
    Database adapter.

    Member 3 must implement database.models.get_tasks(user_id, filters), where
    filters is the dict returned by parse_task_query_options:
        category, priority, status (each a valid value or None),
        q (search keyword, may be ""), sort ("deadline_asc" or "deadline_desc").
    It returns the user's matching tasks (only that user's tasks).
    """
    from database.models import get_tasks

    return get_tasks(user_id, filters)


@categories_bp.route("/category/<name>")
@login_required
def category_tasks(name):
    category = name.strip().capitalize()

    if category not in ALLOWED_CATEGORIES:
        abort(404)

    filters = parse_task_query_options(request.args, allow_category=False)
    filters["category"] = category

    records = list_tasks(session["user_id"], filters)
    tasks = [serialize_created_task(record) for record in records]

    return render_template(
        "category.html",
        category=category,
        tasks=tasks,
        filters=filters,
    )
