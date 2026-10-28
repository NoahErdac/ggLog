"""
Service layer handling database CRUD operations, state progression, and analytics.
"""

from datetime import datetime, timezone
import sqlite3
from app.models import row_to_dict
from app.validators import (
    ValidationError,
    validate_optional_text,
    validate_state_transition,
    validate_status,
    validate_title,
)


class NotFoundError(LookupError):
    """Raised when a requested game ID does not exist in the database."""

    def __init__(self, game_id: int):
        super().__init__(f"Game with id {game_id} not found.")
        self.message = f"Game with id {game_id} not found."
        self.status_code = 404


def create_game(conn: sqlite3.Connection, payload: dict) -> dict:
    """Creates a new game record in the 'backlog' status by default."""
    if not isinstance(payload, dict):
        raise ValidationError("Request payload must be a JSON object.", 400)

    title = validate_title(payload.get("title"))
    platform = validate_optional_text(payload.get("platform"), "platform")
    genre = validate_optional_text(payload.get("genre"), "genre")

    cursor = conn.execute(
        """
        INSERT INTO games (title, platform, genre, status)
        VALUES (?, ?, ?, 'backlog')
        """,
        (title, platform, genre),
    )
    conn.commit()
    return get_game_by_id(conn, cursor.lastrowid)


def get_game_by_id(conn: sqlite3.Connection, game_id: int) -> dict:
    """Retrieves a single game by primary key or raises NotFoundError."""
    row = conn.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
    if row is None:
        raise NotFoundError(game_id)
    return row_to_dict(row)


def list_games(conn: sqlite3.Connection, status_filter: str | None = None) -> list[dict]:
    """Lists all games, optionally filtered by lifecycle status."""
    if status_filter is not None:
        valid_status = validate_status(status_filter)
        rows = conn.execute(
            "SELECT * FROM games WHERE status = ? ORDER BY id ASC",
            (valid_status,),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM games ORDER BY id ASC").fetchall()

    return [row_to_dict(r) for r in rows]


def update_game_status(
    conn: sqlite3.Connection, game_id: int, payload: dict
) -> dict:
    """
    Transitions a game's status according to the state machine rules.
    Persists hours_played, rating, and completed_at when moving to 'played'.
    """
    if not isinstance(payload, dict):
        raise ValidationError("Request payload must be a JSON object.", 400)

    existing = get_game_by_id(conn, game_id)
    target_status = payload.get("status")
    hours_played = payload.get("hours_played")
    rating = payload.get("rating")

    new_status, valid_hours, valid_rating = validate_state_transition(
        current_status=existing["status"],
        target_status=target_status,
        hours_played=hours_played,
        rating=rating,
    )

    if new_status == "played":
        completed_at = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """
            UPDATE games
            SET status = ?, hours_played = ?, rating = ?, completed_at = ?
            WHERE id = ?
            """,
            (new_status, valid_hours, valid_rating, completed_at, game_id),
        )
    else:
        # Reset completion metrics if moved back to playing or backlog
        conn.execute(
            """
            UPDATE games
            SET status = ?, hours_played = NULL, rating = NULL, completed_at = NULL
            WHERE id = ?
            """,
            (new_status, game_id),
        )

    conn.commit()
    return get_game_by_id(conn, game_id)


def delete_game(conn: sqlite3.Connection, game_id: int) -> None:
    """Deletes a game by ID or raises NotFoundError if it does not exist."""
    get_game_by_id(conn, game_id)
    conn.execute("DELETE FROM games WHERE id = ?", (game_id,))
    conn.commit()


def get_catalog_stats(conn: sqlite3.Connection) -> dict:
    """
    Computes aggregate statistics across the catalog.
    Includes control-flow branches for empty catalogs and multiple games.
    """
    rows = conn.execute("SELECT status, hours_played, rating FROM games").fetchall()

    counts = {"backlog": 0, "playing": 0, "played": 0}
    total_hours = 0.0
    ratings = []

    for row in rows:
        status = row["status"]
        if status in counts:
            counts[status] += 1
        if status == "played":
            if row["hours_played"] is not None:
                total_hours += float(row["hours_played"])
            if row["rating"] is not None:
                ratings.append(float(row["rating"]))

    avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None

    return {
        "total_games": len(rows),
        "counts_by_status": counts,
        "total_hours_played": round(total_hours, 2),
        "average_rating": avg_rating,
    }