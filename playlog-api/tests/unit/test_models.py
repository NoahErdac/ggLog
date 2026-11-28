"""
Unit tests for database schema initialization and row serialization in app/models.py.
"""

import pytest
from app.models import row_to_dict


@pytest.mark.positive
def test_row_to_dict_returns_none_for_none():
    assert row_to_dict(None) is None


@pytest.mark.positive
def test_schema_creates_games_table_with_defaults(db_conn):
    cursor = db_conn.execute(
        "INSERT INTO games (title, platform, genre) VALUES (?, ?, ?)",
        ("Hollow Knight", "PC", "Metroidvania"),
    )
    db_conn.commit()

    row = db_conn.execute(
        "SELECT * FROM games WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    result = row_to_dict(row)

    assert result["id"] == 1
    assert result["title"] == "Hollow Knight"
    assert result["platform"] == "PC"
    assert result["genre"] == "Metroidvania"
    assert result["status"] == "backlog"
    assert result["hours_played"] is None
    assert result["rating"] is None
    assert result["created_at"] is not None
    assert result["completed_at"] is None