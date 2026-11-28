"""
Week 12: Automated Regression Test Suite.
Each test directly corresponds to a documented defect in docs/defect_log.md.
"""

import pytest
from app.services import create_game, update_game_status
from app.validators import ValidationError, validate_hours, validate_rating


@pytest.mark.regression
@pytest.mark.negative
@pytest.mark.parametrize("bool_val", [True, False])
def test_regression_def_001_boolean_rejected_for_numeric_fields(bool_val):
    """DEF-001: Booleans must not pass int/float checks in hours or rating."""
    with pytest.raises(ValidationError) as h_exc:
        validate_hours(bool_val)
    assert h_exc.value.status_code == 422

    with pytest.raises(ValidationError) as r_exc:
        validate_rating(bool_val)
    assert r_exc.value.status_code == 422


@pytest.mark.regression
@pytest.mark.state_transition
def test_regression_def_002_replay_clears_previous_completion_metrics(db_conn):
    """DEF-002: Moving a game from played -> playing must clear hours, rating, completed_at."""
    game = create_game(db_conn, {"title": "The Witcher 3"})
    update_game_status(
        db_conn,
        game["id"],
        {"status": "played", "hours_played": 95.0, "rating": 9.7},
    )

    replayed = update_game_status(db_conn, game["id"], {"status": "playing"})
    assert replayed["hours_played"] is None
    assert replayed["rating"] is None
    assert replayed["completed_at"] is None


@pytest.mark.regression
@pytest.mark.negative
@pytest.mark.parametrize("non_finite", [float("nan"), float("inf"), float("-inf")])
def test_regression_def_003_non_finite_floats_rejected(non_finite):
    """DEF-003: NaN and +/-Infinity must not bypass range boundary comparisons."""
    with pytest.raises(ValidationError) as h_exc:
        validate_hours(non_finite)
    assert h_exc.value.status_code == 422

    with pytest.raises(ValidationError) as r_exc:
        validate_rating(non_finite)
    assert r_exc.value.status_code == 422


@pytest.mark.regression
@pytest.mark.negative
def test_regression_def_004_http_exceptions_preserve_4xx_codes(client):
    """DEF-004: Unknown routes (404) and invalid HTTP methods (405) must not become 500."""
    r404 = client.get("/non-existent-path")
    assert r404.status_code == 404
    assert "error" in r404.get_json()

    r405 = client.delete("/stats")
    assert r405.status_code == 405
    assert "error" in r405.get_json()