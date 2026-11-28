"""
Week 11: System & Acceptance Testing (End-to-End API Workflows)
Validates all three primary user stories and negative system scenarios.
"""

import pytest


@pytest.mark.positive
@pytest.mark.acceptance
def test_story_1_add_game_to_backlog_and_filter(client):
    """
    Story 1: As a user, I can add a game to my backlog and immediately retrieve it
    via category filtering.
    """
    create_resp = client.post(
        "/games",
        json={"title": "Hollow Knight", "platform": "PC", "genre": "Metroidvania"},
    )
    assert create_resp.status_code == 201
    game_id = create_resp.get_json()["id"]

    backlog_resp = client.get("/games?status=backlog")
    assert backlog_resp.status_code == 200
    backlog_games = backlog_resp.get_json()
    assert len(backlog_games) == 1
    assert backlog_games[0]["id"] == game_id
    assert backlog_games[0]["title"] == "Hollow Knight"

    # Confirm it does not appear in other buckets
    assert client.get("/games?status=playing").get_json() == []
    assert client.get("/games?status=played").get_json() == []


@pytest.mark.negative
@pytest.mark.acceptance
@pytest.mark.state_transition
def test_story_2_played_transition_requires_valid_metrics(client):
    """
    Story 2: As a user, I am prevented from marking a game as 'played' unless
    valid play hours and rating scores (1.0-10.0) are supplied.
    """
    game_id = client.post("/games", json={"title": "Sekiro"}).get_json()["id"]
    assert client.patch(f"/games/{game_id}/status", json={"status": "playing"}).status_code == 200

    # Missing both metrics
    r_missing = client.patch(f"/games/{game_id}/status", json={"status": "played"})
    assert r_missing.status_code == 422

    # Out-of-bounds rating (> 10.0)
    r_bad_rating = client.patch(
        f"/games/{game_id}/status",
        json={"status": "played", "hours_played": 45.0, "rating": 11.0},
    )
    assert r_bad_rating.status_code == 422

    # Negative hours
    r_bad_hours = client.patch(
        f"/games/{game_id}/status",
        json={"status": "played", "hours_played": -2.0, "rating": 9.0},
    )
    assert r_bad_hours.status_code == 422

    # Confirm status never changed after failed attempts
    assert client.get(f"/games/{game_id}").get_json()["status"] == "playing"

    # Valid completion succeeds
    r_valid = client.patch(
        f"/games/{game_id}/status",
        json={"status": "played", "hours_played": 45.0, "rating": 9.5},
    )
    assert r_valid.status_code == 200
    body = r_valid.get_json()
    assert body["status"] == "played"
    assert body["hours_played"] == 45.0
    assert body["rating"] == 9.5
    assert body["completed_at"] is not None


@pytest.mark.positive
@pytest.mark.acceptance
@pytest.mark.state_transition
def test_story_3_stats_recalculation_across_full_lifecycle(client):
    """
    Story 3: As a user, I can query library metrics and receive an accurate
    recalculation of total logged hours and average ratings across additions,
    completions, replays, and deletions.
    """
    # 1. Add three games
    id1 = client.post("/games", json={"title": "Elden Ring"}).get_json()["id"]
    id2 = client.post("/games", json={"title": "Slay the Spire"}).get_json()["id"]
    id3 = client.post("/games", json={"title": "Celeste"}).get_json()["id"]

    # 2. Move game 1 through backlog -> playing -> played; game 2 directly to played
    client.patch(f"/games/{id1}/status", json={"status": "playing"})
    client.patch(
        f"/games/{id1}/status",
        json={"status": "played", "hours_played": 110.0, "rating": 9.5},
    )
    client.patch(
        f"/games/{id2}/status",
        json={"status": "played", "hours_played": 40.0, "rating": 8.5},
    )

    stats_1 = client.get("/stats").get_json()
    assert stats_1 == {
        "total_games": 3,
        "counts_by_status": {"backlog": 1, "playing": 0, "played": 2},
        "total_hours_played": 150.0,
        "average_rating": 9.0,
    }

    # 3. Replay game 1 (played -> playing resets its hours and rating)
    replay_resp = client.patch(f"/games/{id1}/status", json={"status": "playing"})
    assert replay_resp.status_code == 200
    assert replay_resp.get_json()["hours_played"] is None

    stats_2 = client.get("/stats").get_json()
    assert stats_2 == {
        "total_games": 3,
        "counts_by_status": {"backlog": 1, "playing": 1, "played": 1},
        "total_hours_played": 40.0,
        "average_rating": 8.5,
    }

    # 4. Delete game 2 and verify stats drop to zero completed metrics
    assert client.delete(f"/games/{id2}").status_code == 200
    stats_3 = client.get("/stats").get_json()
    assert stats_3 == {
        "total_games": 2,
        "counts_by_status": {"backlog": 1, "playing": 1, "played": 0},
        "total_hours_played": 0.0,
        "average_rating": None,
    }
    assert client.get(f"/games/{id3}").status_code == 200