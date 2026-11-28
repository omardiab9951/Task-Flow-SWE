
import pytest
from werkzeug.datastructures import MultiDict

from taskflow.query_options import parse_task_query_options


def test_default_options():
    result = parse_task_query_options(MultiDict())

    assert result == {
        "category": None,
        "priority": None,
        "status": None,
        "q": "",
        "sort": "deadline_asc",
    }


def test_valid_all_filters():
    args = MultiDict({
        "category": "Study",
        "priority": "High",
        "status": "Pending",
        "q": "Python",
        "sort": "deadline_desc",
    })

    result = parse_task_query_options(args)

    assert result == {
        "category": "Study",
        "priority": "High",
        "status": "Pending",
        "q": "Python",
        "sort": "deadline_desc",
    }


@pytest.mark.parametrize(
    "key,value",
    [
        ("category", "Invalid"),
        ("priority", "Urgent"),
        ("status", "Unknown"),
    ],
)
def test_invalid_filter_is_ignored(key, value):
    result = parse_task_query_options(
        MultiDict({key: value})
    )

    assert result[key] is None


def test_invalid_sort_uses_default():
    result = parse_task_query_options(
        MultiDict({"sort": "random"})
    )

    assert result["sort"] == "deadline_asc"


def test_search_keyword_is_trimmed():
    result = parse_task_query_options(
        MultiDict({"q": "  Python  "})
    )

    assert result["q"] == "Python"


def test_category_is_ignored_when_not_allowed():
    args = MultiDict({
        "category": "Study",
        "priority": "High",
    })

    result = parse_task_query_options(
        args,
        allow_category=False
    )

    assert result["category"] is None
    assert result["priority"] == "High"


def test_filters_can_be_combined():
    args = MultiDict({
        "priority": "Medium",
        "status": "In Progress",
        "q": "Database",
    })

    result = parse_task_query_options(args)

    assert result["priority"] == "Medium"
    assert result["status"] == "In Progress"
    assert result["q"] == "Database"
    assert result["sort"] == "deadline_asc"
