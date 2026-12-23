
import re
from datetime import datetime


def validate_registration(name, email, password):
    """Validate and normalize registration fields."""

    fields = {}

    name = (name or "").strip()
    email = (email or "").strip().lower()

    if not name:
        fields["name"] = "Name is required."
    elif len(name) > 100:
        fields["name"] = "Name must not exceed 100 characters."

    if not email:
        fields["email"] = "Email is required."
    elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        fields["email"] = "Enter a valid email address."

    if not password:
        fields["password"] = "Password is required."
    elif len(password) < 8:
        fields["password"] = "Password must be at least 8 characters."

    return {
        "name": name,
        "email": email,
        "password": password
    }, fields




ALLOWED_CATEGORIES = {"Study", "Personal", "Work"}
ALLOWED_PRIORITIES = {"Low", "Medium", "High"}
ALLOWED_STATUSES = {"Pending", "In Progress", "Completed"}


def validate_task(data):
    """Validate and normalize task data according to the API contract."""
    data = data or {}
    fields = {}

    title = (data.get("title") or "").strip()
    category = (data.get("category") or "").strip()
    deadline_date = (data.get("deadline_date") or "").strip()
    deadline_time = (data.get("deadline_time") or "23:59").strip()
    description = (data.get("description") or "").strip()
    priority = (data.get("priority") or "Medium").strip()
    status = (data.get("status") or "Pending").strip()

    if not title:
        fields["title"] = "Title is required."
    elif len(title) > 100:
        fields["title"] = "Title must not exceed 100 characters."

    if category not in ALLOWED_CATEGORIES:
        fields["category"] = "Select a valid category."

    if not deadline_date:
        fields["deadline_date"] = "Deadline date is required."
    elif not re.fullmatch(r"\d{4}-\d{2}-\d{2}", deadline_date):
        fields["deadline_date"] = "Use YYYY-MM-DD format."
    else:
        try:
            datetime.strptime(deadline_date, "%Y-%m-%d")
        except ValueError:
            fields["deadline_date"] = "Use YYYY-MM-DD format."

    if not re.fullmatch(r"\d{2}:\d{2}", deadline_time):
        fields["deadline_time"] = "Use HH:MM format."
    else:
        try:
            datetime.strptime(deadline_time, "%H:%M")
        except ValueError:
            fields["deadline_time"] = "Use HH:MM format."

    if len(description) > 1000:
        fields["description"] = "Description must not exceed 1000 characters."

    if priority not in ALLOWED_PRIORITIES:
        fields["priority"] = "Select a valid priority."

    if status not in ALLOWED_STATUSES:
        fields["status"] = "Select a valid status."

    normalized = {
        "title": title,
        "category": category,
        "deadline_date": deadline_date,
        "deadline_time": deadline_time,
        "description": description,
        "priority": priority,
        "status": status,
    }

    return normalized, fields
