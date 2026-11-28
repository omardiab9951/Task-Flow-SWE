
ALLOWED_CATEGORIES = {"Study", "Personal", "Work"}
ALLOWED_PRIORITIES = {"Low", "Medium", "High"}
ALLOWED_STATUSES = {"Pending", "In Progress", "Completed"}

ALLOWED_SORT_OPTIONS = {
    "deadline_asc",
    "deadline_desc",
}


def parse_task_query_options(args, allow_category=True):
    """
    Parse and normalize task filtering, search, and sorting options.

    Invalid filter values are ignored.
    Invalid sort values fall back to deadline_asc.
    """

    category = (args.get("category") or "").strip()
    priority = (args.get("priority") or "").strip()
    status = (args.get("status") or "").strip()
    keyword = (args.get("q") or "").strip()
    sort = (args.get("sort") or "deadline_asc").strip()

    filters = {
        "category": (
            category
            if allow_category and category in ALLOWED_CATEGORIES
            else None
        ),
        "priority": (
            priority
            if priority in ALLOWED_PRIORITIES
            else None
        ),
        "status": (
            status
            if status in ALLOWED_STATUSES
            else None
        ),
        "q": keyword,
        "sort": (
            sort
            if sort in ALLOWED_SORT_OPTIONS
            else "deadline_asc"
        ),
    }

    return filters
