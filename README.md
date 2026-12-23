# ✅ TaskFlow

A simple web app to organize your Study, Personal and Work tasks, meet deadlines and track progress.

> Software Engineering course project

## ✨ Features

- 🔐 Register, log in and log out, with private tasks for each user
- 📊 Dashboard with the 3 nearest upcoming tasks and category cards
- 📝 Create, edit, complete and delete tasks
- 🚦 Priorities (Low, Medium, High), statuses and deadlines
- 🔎 Search by title, filter and sort by deadline
- 📅 Calendar view
- 👤 Edit your profile and change your password

## 🛠️ Tech Stack

| Part | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Flask |
| Database | SQLite |
| Testing | pytest |

## 🚀 Getting Started (Windows PowerShell)

You need Python 3 installed. Open PowerShell in the project folder, then run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:SECRET_KEY = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))")
.\.venv\Scripts\python.exe run.py
```

Open http://127.0.0.1:5000 in your browser. Press `Ctrl + C` to stop.

## 🧪 Run the Tests

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest
```

## 📁 Project Structure

```
taskflow/    Flask routes, HTML templates, CSS and JavaScript
database/    Database connection, queries and schema
tests/       Automated tests
run.py       Starts the app
config.py    Settings
```

## 📌 Note

This is a local demo. Some features in the design documents, such as account lockout and activity logs, are not implemented.
