# TaskFlow Demo

## Run on Windows

```powershell
cd C:\Users\o3995\Downloads\SWE_SUT_Project\System\TaskFlow_Demo
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SECRET_KEY = 'replace-with-a-long-random-value'
python run.py
```

Open `http://127.0.0.1:5000/register`. The app initializes SQLite at `instance\taskflow.db`. `SESSION_COOKIE_SECURE` is false for local HTTP development.

## Verification report

- Integrated the Sprint 2 backend, Sprint 2 SQLite schema, frontend templates and assets, and Full-Stack category, calendar, and profile modules. Original branch folders were left untouched.
- Restored database model operations, retained the original database function signatures, and adapted the HTTP backend to them. Added filtered task queries, calendar range queries, and profile persistence.
- Implemented dashboard and All Tasks page routes and nonempty dashboard, category, filter, and task card templates. No zero-byte files remain in `taskflow/`.
- `test_results.txt`: `151 passed in 27.66s` using the project virtual environment and temporary SQLite fixtures.
- Started `run.py` and checked HTTP content for Register, Login, Dashboard, All Tasks, Category, Calendar, and Profile. Exercised register, login, create, edit, complete, search, calendar lookup, profile update, password change, delete, and logout through HTTP requests against the app's SQLite database.
- `/` redirects to `/dashboard` for a session and `/login` otherwise.
- Visually inspected desktop and mobile Chrome screenshots: `dashboard-desktop.png` and `dashboard-mobile.png`. Browser checks confirmed the task modal opens, mobile navigation expands, the checked pages render content, and no JavaScript `error` or unhandled rejection events fire.
- Polished the Add/Edit Task dialog with a clear heading, helper copy, grouped inputs, backdrop, close control, and sticky mobile actions. Screenshots: `task-modal-desktop.png` and `task-modal-mobile.png`.
- Existing contract differences retained: calendar accepts `year` and `month`; password change includes `confirm_password`.

No known failing tests or checked flow failures remain. Not every interactive control was manually clicked in Chrome; task actions were exercised through HTTP and the Add Task and mobile navigation controls were checked in-browser.
