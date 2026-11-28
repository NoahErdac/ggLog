"""
Pytest fixtures for isolated database and Flask test client testing.
"""

import sqlite3
import pytest
from app import create_app
from app.models import init_db


@pytest.fixture
def db_conn():
    """Provides an isolated in-memory SQLite connection for unit/service tests."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_db(conn)
    yield conn
    conn.close()


@pytest.fixture
def app(tmp_path):
    """Creates a Flask application configured with a temporary per-test SQLite DB file."""
    db_file = tmp_path / "test_playlog.db"
    flask_app = create_app({"TESTING": True, "DATABASE": str(db_file)})
    yield flask_app


@pytest.fixture
def client(app):
    """Provides a Flask test_client for HTTP route and E2E tests."""
    return app.test_client()