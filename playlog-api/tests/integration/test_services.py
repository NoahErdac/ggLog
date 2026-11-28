"""
Integration & White-Box tests for app/services.py against an in-memory SQLite database.
Includes DU-path and branch coverage tests for get_catalog_stats.
"""

import pytest
from app.services import (
    NotFoundError,
    create_game,
    delete_game,
    get_catalog_stats,
    get_game_by_id,
    list_games,
    update_game_status,
)
from app.validators import ValidationError


@pytest.mark.positive
def test_create_and_fetch_game(db_conn):
    created = create_game(
        db_conn, {"title": "Sekiro", "platform": "PS5", "genre": "Action"}
    )
    assert created["id"] == 1
    assert created["status"] == "backlog"

    fetched = get_game_by_id(db_conn, 1)
    assert fetched == created


@pytest.mark.negative
def test_create_game_non_dict_payload_raises(db_conn):
    with pytest.raises(ValidationError) as exc_info:
        create_game(db_conn, ["not", "a", "dict"])
    assert exc_info.value.status_code == 400


@pytest.mark.negative
def test_get_game_by_id_not_found(db_conn):
    with pytest.raises(NotFoundError) as exc_info:
        get_game_by_id(db_conn, 999)
    assert exc_info.value.status_code == 404


@pytest.mark.positive
def test_list_games_with_and_without_filter(db_conn):
    g1 = create_game(db_conn, {"title": "Game 1"})
    create_game(db_conn, {"title": "Game 2"})
    update_game_status(db_conn, g1["id"], {"status": "playing"})

    all_games = list_games(db_conn)
    assert len(all_games) == 2

    playing_games = list_games(db_conn, status_filter="playing")
    assert len(playing_games) == 1
    assert playing_games[0]["title"] == "Game 1"


@pytest.mark.positive
@pytest.mark.state_transition
def test_update_status_to_played_and_back_to_playing_resets_metrics(db_conn):
    game = create_game(db_conn, {"title": "Baldur's Gate 3"})

    # Transition backlog -> playing
    playing = update_game_status(db_conn, game["id"], {"status": "playing"})
    assert playing["status"] == "playing"

    # Transition playing -> played (sets hours, rating, completed_at)
    played = update_game_status(
        db_conn,
        game["id"],
        {"status": "played", "hours_played": 120.5, "rating": 9.8},
    )
    assert played["status"] == "played"
    assert played["hours_played"] == 120.5
    assert played["rating"] == 9.8
    assert played["completed_at"] is not None

    # Transition played -> playing (replaying resets completion metrics)
    replaying = update_game_status(db_conn, game["id"], {"status": "playing"})
    assert replaying["status"] == "playing"
    assert replaying["hours_played"] is None
    assert replaying["rating"] is None
    assert replaying["completed_at"] is None


@pytest.mark.negative
def test_update_game_status_non_dict_payload(db_conn):
    game = create_game(db_conn, {"title": "Hades"})
    with pytest.raises(ValidationError):
        update_game_status(db_conn, game["id"], "invalid_payload")


@pytest.mark.positive
def test_delete_game_removes_record(db_conn):
    game = create_game(db_conn, {"title": "Outer Wilds"})
    delete_game(db_conn, game["id"])
    with pytest.raises(NotFoundError):
        get_game_by_id(db_conn, game["id"])


@pytest.mark.whitebox
def test_get_catalog_stats_empty_database(db_conn):
    """Covers empty loop and ratings == [] branch in get_catalog_stats."""
    stats = get_catalog_stats(db_conn)
    assert stats == {
        "total_games": 0,
        "counts_by_status": {"backlog": 0, "playing": 0, "played": 0},
        "total_hours_played": 0.0,
        "average_rating": None,
    }


@pytest.mark.whitebox
def test_get_catalog_stats_multi_game_du_paths(db_conn):
    """
    Covers loop-carried definitions and uses for total_hours and ratings list,
    plus edge branches where a row has unexpected/null fields in the DB.
    """
    g1 = create_game(db_conn, {"title": "Game A"})
    g2 = create_game(db_conn, {"title": "Game B"})
    g3 = create_game(db_conn, {"title": "Game C"})
    create_game(db_conn, {"title": "Game D"})  # Stays in backlog

    update_game_status(db_conn, g1["id"], {"status": "playing"})
    update_game_status(
        db_conn, g2["id"], {"status": "played", "hours_played": 25.5, "rating": 8.0}
    )
    update_game_status(
        db_conn, g3["id"], {"status": "played", "hours_played": 14.5, "rating": 9.0}
    )

    # White-box edge branch: directly insert a row with unknown status and a played row with NULL metrics
    db_conn.execute(
        "INSERT INTO games (title, status, hours_played, rating) VALUES ('Legacy', 'archived', NULL, NULL)"
    )
    db_conn.execute(
        "INSERT INTO games (title, status, hours_played, rating) VALUES ('NullPlayed', 'played', NULL, NULL)"
    )
    db_conn.commit()

    stats = get_catalog_stats(db_conn)
    assert stats["total_games"] == 6
    assert stats["counts_by_status"] == {"backlog": 1, "playing": 1, "played": 3}
    assert stats["total_hours_played"] == 40.0
    assert stats["average_rating"] == 8.5