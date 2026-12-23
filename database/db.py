
import sqlite3
from pathlib import Path

# Folder that contains this file. Using it (instead of a bare "taskflow.db")
# means the same database file is used no matter which folder the app,
# pytest, or a script is started from.
BASE_DIR = Path(__file__).resolve().parent.parent

# Database file path (tests replace this value with a temporary file)
DATABASE_PATH = str(BASE_DIR / "instance" / "taskflow.db")

# Schema file path
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_db_connection():
    # DATABASE_PATH is read at call time so tests can point it elsewhere
    Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)

    # Return rows as dictionary-like objects
    conn.row_factory = sqlite3.Row

    # Enable foreign key enforcement
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def init_db():
    """Create the tables and the 3 categories from schema.sql.

    Safe to run on an existing database: schema.sql uses
    CREATE TABLE IF NOT EXISTS and INSERT OR IGNORE, so no data is lost.
    """
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    conn = get_db_connection()

    try:
        conn.executescript(schema)
        conn.commit()

    finally:
        conn.close()
