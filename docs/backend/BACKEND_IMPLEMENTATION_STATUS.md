# TaskFlow Backend – Member 4 Implementation Documentation

**Project:** TaskFlow – Task Management System  
**Owner:** Member 4 – Backend Developer  
**Documentation scope:** Work implemented and verified up to the current checkpoint  
**Status:** In progress – Sprint 1 foundation completed; Sprint 2 task API implementation present, with test coverage still incomplete  
**Last verified checkpoint:** 42 project tests passed; 39 Member 4 tests passed

---

## 1. Purpose

This document records the actual Backend implementation completed by Member 4. It is an implementation record, not a replacement for the shared API Contract Agreement, SRS, database design, or team task-ownership documents.

Only implemented behavior is described as implemented. Planned routes and features that are not present in the current code are listed as pending.

## 2. Backend ownership

According to `docs/Development_Task_Division.md`, Member 4 owns:

- `taskflow/__init__.py`: Flask application factory, CSRF, session settings, JSON error handlers, and backend blueprint registration.
- `taskflow/auth.py`: registration, login, logout, and authentication guard.
- `taskflow/tasks.py`: task JSON endpoints and, in Sprint 3, Dashboard and All Tasks page routes.
- `taskflow/validators.py`: registration and task input validation.
- `taskflow/query_options.py`: safe parsing of task filtering, search, and sorting options.
- Direct tests for the code above.

Database queries and schema remain Member 3's responsibility. Templates, CSS, and most JavaScript remain Member 5's responsibility. Shared fixtures and integration tests remain Member 1's responsibility. Repository setup and final project documentation remain Member 2's responsibility.

## 3. Current implementation structure

The Member 4 source files and direct tests are:

```text
taskflow/
├── __init__.py
├── auth.py
├── tasks.py
├── validators.py
└── query_options.py

tests/
├── test_auth.py
├── test_auth_security.py
├── test_tasks_api.py
├── test_validators.py
└── test_query_options.py
```

The application currently imports the database layer from the top-level `database` package:

- `database.models`
- `database.db`

This is the path used by the current implementation. Some earlier planning documents show `db.py` and `models.py` inside `taskflow/`, while the current working tree has the active implementation under `database/`. The team should keep one agreed database location; this documentation does not move or duplicate database files.

## 4. Application initialization – `taskflow/__init__.py`

The `create_app(config_object=None)` factory:

1. Creates the Flask application.
2. Loads default application settings.
3. Applies an optional configuration object.
4. Requires a configured `SECRET_KEY`; app creation fails if it is missing.
5. Initializes Flask-WTF `CSRFProtect`.
6. Registers error handlers for CSRF errors, 404, and 500.
7. Registers the authentication and task blueprints.

### Current configuration

| Setting | Current behavior |
|---|---|
| `SECRET_KEY` | Read from the environment by default; custom config can override it. Missing key raises `RuntimeError`. |
| `PERMANENT_SESSION_LIFETIME` | 30 minutes |
| `SESSION_REFRESH_EACH_REQUEST` | Enabled |
| `SESSION_COOKIE_HTTPONLY` | True |
| `SESSION_COOKIE_SAMESITE` | `Lax` |
| `SESSION_COOKIE_SECURE` | False in the current default configuration; HTTPS production configuration still needs to be finalized. |
| CSRF | Flask-WTF CSRF protection initialized for the application. |

### Error response behavior

For paths under `/api/`:

- CSRF failure returns HTTP 400 with JSON containing `error` and `fields`.
- 404 returns a JSON `Resource not found.` error.
- 500 returns a JSON `Internal server error.` error.

For non-API paths, the handlers return a short text response or the original Flask error response.

### Registered blueprints

Currently registered:

- `auth`
- `tasks`

The Category, Calendar, and Profile blueprints are not part of the current Member 4 implementation.

## 5. Authentication – `taskflow/auth.py`

### 5.1 Registration

Route: `GET /register`, `POST /register`

Implemented behavior:

1. If a user is already authenticated, redirect to `/dashboard`.
2. GET renders `register.html`.
3. POST validates and normalizes the submitted name, email, and password.
4. Calls `database.models.create_user(name, email, password)`.
5. A database uniqueness error is converted into a user-facing duplicate-email validation response.
6. Successful registration redirects to `/login`.

Passwords are passed to the database model, where the current database implementation hashes them with Werkzeug before storage. Plain-text password storage is not intended.

### 5.2 Login

Route: `GET /login`, `POST /login`

Implemented behavior:

1. Authenticated users are redirected to `/dashboard`.
2. GET renders `login.html`.
3. POST trims and lowercases the email.
4. Looks up the user by email through `database.models.find_user_by_email`.
5. Verifies the submitted password against `password_hash` using Werkzeug.
6. Invalid credentials return the same generic message: `Invalid email or password.`
7. On success, clears the previous session, stores `user_id`, marks the session permanent, and redirects to `/dashboard`.

### 5.3 Logout

Route: `POST /logout`

Logout is protected by `login_required`. It clears the session and redirects to `/login`. CSRF protection applies to this state-changing request.

### 5.4 Authentication guard

The `login_required` decorator:

- Redirects unauthenticated page requests to the login page.
- Returns HTTP 401 JSON for unauthenticated requests under `/api/`.
- Uses the session as the source of the authenticated user's identity.

## 6. Input validation – `taskflow/validators.py`

### 6.1 Registration validation

`validate_registration(name, email, password)` returns a normalized data dictionary and a field-error dictionary.

Rules currently implemented:

- Name is required, trimmed, and limited to 100 characters.
- Email is required, trimmed, lowercased, and checked against a basic email format.
- Password is required and must contain at least 8 characters.

### 6.2 Task validation

`validate_task(data)` returns normalized task data and field errors.

| Field | Validation / default |
|---|---|
| `title` | Required; trimmed; maximum 100 characters |
| `category` | Must be `Study`, `Personal`, or `Work` |
| `deadline_date` | Required; valid `YYYY-MM-DD` date |
| `deadline_time` | Valid `HH:MM`; defaults to `23:59` |
| `description` | Optional; trimmed; maximum 1000 characters; defaults to empty |
| `priority` | `Low`, `Medium`, or `High`; defaults to `Medium` |
| `status` | `Pending`, `In Progress`, or `Completed`; defaults to `Pending` |

The validator checks the date using Python date parsing, so impossible dates such as February 30 are rejected.

## 7. Task API – `taskflow/tasks.py`

The current task blueprint exposes the following JSON routes:

| Method | Route | Current implementation |
|---|---|---|
| POST | `/api/tasks` | Validates the payload, builds the deadline, calls the database adapter, serializes the created task, and returns 201. |
| GET | `/api/tasks/<task_id>` | Calls the database adapter with task ID and session user ID; returns 200 or 404. |
| PUT | `/api/tasks/<task_id>` | Validates a full task payload, builds the deadline, updates through the database adapter, and returns 200 or 404. |
| DELETE | `/api/tasks/<task_id>` | Deletes through the database adapter; returns 200 or 404. |
| POST | `/api/tasks/<task_id>/complete` | Marks the task completed through the database adapter; returns the updated task or 404. |

All these routes use `login_required`. CSRF protection is provided centrally by the Flask application for mutation methods.

### 7.1 Create task request processing

The create endpoint:

1. Reads JSON input.
2. Calls `validate_task`.
3. Returns HTTP 400 with field errors if validation fails.
4. Combines `deadline_date` and `deadline_time` into `YYYY-MM-DD HH:MM`.
5. Builds the database payload using the category name, not a category ID.
6. Passes `session["user_id"]` to the database adapter.
7. Converts the database record into the API response format.
8. Returns HTTP 201 with `{"task": ...}`.

### 7.2 Update task behavior

The current PUT implementation validates a complete task payload using the same task validator used for creation. It is therefore a full task update, not a partial PATCH operation.

### 7.3 Ownership boundary

Task route adapters receive the authenticated user ID from the session. They do not accept a user ID from the JSON request. The database functions are expected to scope task reads and writes by both task ID and user ID, as required by the shared API contract.

A missing task and a task owned by another user should both result in 404. This depends on the database layer enforcing the agreed ownership condition.

### 7.4 Task serialization and time handling

`serialize_created_task(record)`:

- Parses the stored deadline using `%Y-%m-%d %H:%M`.
- Parses `created_at` from the database record.
- Treats a naive SQLite `CURRENT_TIMESTAMP` value as UTC.
- Converts `created_at` to `Africa/Cairo`.
- Treats the deadline as Cairo local time.
- Calculates `is_overdue` dynamically: the task is overdue when its status is not `Completed` and its deadline is earlier than the current Cairo time.

The serialized task contains:

`id`, `title`, `description`, `category`, `priority`, `status`, `deadline`, `created_at`, and `is_overdue`.

The overdue flag is calculated at response time and is not stored by the Backend.

## 8. Query option parsing – `taskflow/query_options.py`

The function `parse_task_query_options(args, allow_category=True)` parses query-string values for future task-list routes.

Supported options:

| Option | Accepted values / behavior |
|---|---|
| `category` | `Study`, `Personal`, `Work`; can be disabled using `allow_category=False` |
| `priority` | `Low`, `Medium`, `High` |
| `status` | `Pending`, `In Progress`, `Completed` |
| `q` | Search keyword, trimmed; defaults to empty string |
| `sort` | `deadline_asc` or `deadline_desc`; invalid values fall back to `deadline_asc` |

Invalid filter values are ignored by returning `None` for that filter. The function only parses and normalizes options; it does not execute SQL and is not yet connected to a task-list route.

## 9. Current API response conventions

### Successful task creation

HTTP 201:

```json
{
  "task": {
    "id": 12,
    "title": "Submit SE report",
    "description": "Submit through the university portal.",
    "category": "Study",
    "priority": "High",
    "status": "Pending",
    "deadline": "2026-12-18 17:00",
    "created_at": "2026-11-28 12:00",
    "is_overdue": false
  }
}
```

The values above are an illustrative shape, not a claim about a current database row.

### Validation error

HTTP 400:

```json
{
  "error": "Please correct the highlighted fields.",
  "fields": {
    "title": "Title is required."
  }
}
```

### Authentication error

HTTP 401:

```json
{
  "error": "Authentication required.",
  "fields": {}
}
```

### Task not found / not owned

HTTP 404:

```json
{
  "error": "Task not found.",
  "fields": {}
}
```

## 10. Test coverage and verification record

### 10.1 Member 4 test files

The following command was run against the five direct Member 4 test files:

```powershell
py -3.13 -m pytest -q tests/test_auth.py tests/test_auth_security.py tests/test_tasks_api.py tests/test_validators.py tests/test_query_options.py
```

Recorded result:

```text
39 passed
```

Coverage includes:

- Registration, login, logout, and authentication page behavior.
- CSRF rejection and acceptance cases.
- Protected page and API behavior.
- Session security configuration.
- Registration and task validation.
- Query option defaults, allowed values, invalid values, and combined filters.
- Task creation API authentication, CSRF, validation, successful response, and defaults.

### 10.2 Full project test suite

The full project suite was run while excluding the duplicate review-package folder:

```powershell
py -3.13 -m pytest -q --ignore=backend_pr_ready
```

Recorded result:

```text
42 passed
```

### 10.3 Python compilation

The following compilation check completed successfully:

```powershell
py -3.13 -m compileall -q taskflow backend_pr_ready\taskflow tests backend_pr_ready\tests
```

### 10.4 Important test coverage limitation

The task API tests currently mock the task-create database adapter. The 39 Member 4 tests do not yet prove live-database behavior for every task API operation. In particular, the GET, PUT, DELETE, and complete routes need dedicated endpoint tests, and the database functions need their own database-backed tests.

The recorded 42-test result is a checkpoint result for the current working tree; it is not a claim that every planned Sprint 2–4 feature is complete.

## 11. Completed work by sprint

### Sprint 1 – Setup and authentication foundation

**Implemented and verified in the current code:**

- Flask application factory.
- CSRF initialization and API CSRF error response.
- 30-minute permanent session configuration.
- HttpOnly and SameSite=Lax cookie settings.
- Authentication blueprint.
- Registration, login, logout.
- Session-based `login_required`.
- Registration validation.
- Authentication and security tests.

**Verification:** The relevant tests pass as part of the 39 Member 4 tests and 42 full-project tests.

### Sprint 2 – Core task API

**Implemented in source:**

- Task payload validation.
- Default deadline time of 23:59.
- Default priority Medium.
- Default status Pending.
- Deadline string construction.
- Task serialization and Cairo time conversion.
- Dynamic `is_overdue` calculation.
- Create, get, update, delete, and complete JSON routes.
- Database adapter calls using the session user ID.

**Still requiring stronger verification:**

- Dedicated endpoint tests for GET, PUT, DELETE, and complete.
- Live database integration for all task operations.
- Explicit cross-user ownership tests at the endpoint level.

### Sprint 3 – Dashboard and organization

**Implemented so far:**

- `query_options.py` parser and its unit tests.

**Not implemented yet in Member 4 code:**

- `GET /dashboard`.
- `GET /tasks`.
- Dashboard task and category-count integration.
- Connecting parsed query options to database list queries.
- Search, filtering, and sorting through the actual task-list route.

### Sprint 4 – Calendar, profile, and finalization

Not yet implemented by Member 4. Calendar and Profile routes are assigned to Member 1 in the task division.

## 12. Outstanding Backend work

The next work should follow the agreed sprint order and shared file ownership.

### Priority 1 – Complete Sprint 2 verification

1. Add tests for GET one task.
2. Add tests for PUT update.
3. Add tests for DELETE.
4. Add tests for complete.
5. Test missing task behavior.
6. Test that one user cannot read, update, delete, or complete another user's task.
7. Coordinate with Member 3 to verify the real database adapter signatures and return shapes.

### Priority 2 – Sprint 3 routes

1. Agree the database list-query function signatures with Member 3.
2. Implement `/dashboard` using the agreed dashboard query results.
3. Implement `/tasks` using the list-query function.
4. Connect `parse_task_query_options` to the All Tasks route.
5. Verify combined category, priority, status, keyword, and sort behavior.
6. Add route tests for authentication, filters, search, sorting, and empty results.

### Priority 3 – Integration and hand-off

1. Verify the frontend templates and CSRF token integration with Member 5.
2. Verify shared database setup with Member 3 and Member 1.
3. Run the full suite after integration.
4. Record any API contract changes through the team process; do not silently change response formats.

## 13. Known integration dependencies and risks

| Item | Current state | Required coordination |
|---|---|---|
| Database import path | Current code imports `database.models` | Keep this consistent with the active database package and team agreement. |
| Database function signatures | Task routes call `create_task(user_id, task_data)`, `get_task_by_id(task_id, user_id)`, `update_task(task_id, user_id, task_data)`, `delete_task(task_id, user_id)`, and `complete_task(task_id, user_id)`. | Member 3 must maintain matching signatures and return values. |
| Task record shape | Serializer expects mapping-style fields including category name and created_at. | Database layer must return these fields. |
| Login and registration templates | Routes render `login.html` and `register.html`. | Member 5 supplies templates and CSRF form fields. |
| Dashboard redirect target | Successful login and authenticated visits to auth pages redirect to `/dashboard`. | Dashboard route is not yet implemented; until it exists, the redirect target may return 404. |
| CSRF for JavaScript | CSRFProtect is enabled globally. | Frontend must send `X-CSRFToken` for JSON mutation requests, as specified in the contract. |
| Production cookie security | Current default `SESSION_COOKIE_SECURE=False`. | Configure Secure=True for HTTPS deployment through the agreed configuration mechanism. |

## 14. PR packaging and scope

The review bundle is located at:

```text
backend_pr_ready/
├── README.md
├── docs/
│   └── BACKEND_IMPLEMENTATION_STATUS.md
├── taskflow/
│   ├── __init__.py
│   ├── auth.py
│   ├── tasks.py
│   ├── validators.py
│   └── query_options.py
└── tests/
    ├── test_auth.py
    ├── test_auth_security.py
    ├── test_tasks_api.py
    ├── test_validators.py
    └── test_query_options.py
```

This folder is a review copy. It is not intended to be committed as a nested duplicate application package. For the actual Backend PR, stage the owned files at their original project paths, after checking the branch and the staged file list.

No database, frontend, shared integration, configuration, or other member-owned files are included in this Member 4 scope.

## 15. Source documents

This implementation record follows the current project documents:

- `docs/Development_Task_Division.md`
- `docs/Project_Structure_and_Ownership.md`
- `docs/API_Contract_Agreement.md`
- `docs/research/Backend_Development_Planning.md`
- `docs/research/TaskFlow_Database_Design.md`

If this implementation record and the shared API contract differ, the team-approved API contract takes precedence. Any agreed contract change must be recorded in its change log and reflected in the affected implementation and documentation.
