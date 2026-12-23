# Member 1: what I need from the team

## Member 4: register my blueprints in `taskflow/__init__.py`

Add these lines next to the existing `auth_bp` and `tasks_bp` registration inside `create_app`:

```python
    from .categories import categories_bp
    from .calendar import calendar_bp
    from .profile import profile_bp

    app.register_blueprint(categories_bp)
    app.register_blueprint(calendar_bp)
    app.register_blueprint(profile_bp)
```

The Dashboard category cards must link to `/category/Study`, `/category/Personal`, `/category/Work`
(lowercase also works).

## Member 3: functions needed in `database/models.py`

All functions must only touch the rows of the given `user_id`.

| Function | Returns |
|---|---|
| `get_tasks(user_id, filters)` | The user's tasks. `filters` has `category`, `priority`, `status` (a valid value or `None`), `q` (keyword, may be `""`), `sort` (`"deadline_asc"` or `"deadline_desc"`). Each record needs `id, title, description, category, priority, status, deadline ("YYYY-MM-DD HH:MM"), created_at`. `category` is the category NAME (Study / Personal / Work). |
| `get_tasks_between(user_id, start, end)` | Tasks with `start <= deadline < end`. `start` and `end` are strings like `"2026-12-01 00:00"`. |
| `get_user_by_id(user_id)` | `id, name, email, password_hash`, or `None`. |
| `update_user_profile(user_id, name, email)` | Updates both. Raises `sqlite3.IntegrityError` if the email belongs to another user. |
| `update_user_password(user_id, password_hash)` | Stores the hash. `profile.py` hashes with `generate_password_hash`; the database must not hash again. |

## Member 5: what my pages use

- `category.html`, `profile.html`, `calendar.html` extend `base.html` and use only classes that already exist in `style.css`.
- The calendar page keeps its own small `<style>` block (via `head_extra`), so `style.css` is untouched.
- Each task on the Category page has `data-task-id`, so the shared task JavaScript can attach edit, complete, and delete later.
- Forms use the hidden `csrf_token` field, same as Login and Register.

## Running the tests

From the project root: `python -m pytest -v`
(`taskflow/auth.py` imports the top-level `database` package, so it must exist.)
