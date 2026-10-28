"""
SQLite database connection management and schema initialization.
"""

import sqlite3
from flask import current_app, g


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    platform TEXT,
    genre TEXT,
    status TEXT NOT NULL DEFAULT 'backlog',
    hours_played REAL,
    rating REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);
"""


def get_db() -> sqlite3.Connection:
    """Returns a SQLite connection bound to the current Flask application context."""
    if "db" not in g:
        db_path = current_app.config.get("DATABASE", "playlog.db")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


def close_db(e=None) -> None:
    """Closes the database connection at the end of the request context."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(conn: sqlite3.Connection) -> None:
    """Creates the database tables if they do not exist."""
    conn.executescript(SCHEMA_SQL)
    conn.commit()


def row_to_dict(row: sqlite3.Row | None) -> dict | None:
    """Converts a sqlite3.Row object into a standard Python dictionary."""
    if row is None:
        return None
    return {
        "id": row["id"],
        "title": row["title"],
        "platform": row["platform"],
        "genre": row["genre"],
        "status": row["status"],
        "hours_played": row["hours_played"],
        "rating": row["rating"],
        "created_at": row["created_at"],
        "completed_at": row["completed_at"],
    }