"""
Week 8 & 9: Route Integration, State-Transition HTTP tests, and White-Box Error Handler tests.
"""

from unittest.mock import patch
import pytest


@pytest.mark.positive
def test_post_and_get_game_endpoint(client):
    resp = client.post(
        "/games",
        json={"title": "Disco Elysium", "platform": "PC", "genre": "RPG"},
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["id"] == 1
    assert data["title"] == "Disco Elysium"
    assert data["status"] == "backlog"

    get_resp = client.get("/games/1")
    assert get_resp.status_code == 200
    assert get_resp.get_json()["title"] == "Disco Elysium"


@pytest.mark.positive
def test_get_games_filtering_by_status(client):
    client.post("/games", json={"title": "Game 1"})
    client.post("/games", json={"title": "Game 2"})
    client.patch("/games/1/status", json={"status": "playing"})

    resp_all = client.get("/games")
    assert resp_all.status_code == 200
    assert len(resp_all.get_json()) == 2

    resp_playing = client.get("/games?status=playing")
    assert resp_playing.status_code == 200
    assert len(resp_playing.get_json()) == 1
    assert resp_playing.get_json()[0]["title"] == "Game 1"


@pytest.mark.negative
def test_get_games_invalid_status_filter_returns_400(client):
    resp = client.get("/games?status=invalid_bucket")
    assert resp.status_code == 400
    assert "error" in resp.get_json()


@pytest.mark.positive
@pytest.mark.state_transition
def test_patch_game_status_valid_sequence(client):
    client.post("/games", json={"title": "Cyberpunk 2077"})

    # backlog -> playing
    r1 = client.patch("/games/1/status", json={"status": "playing"})
    assert r1.status_code == 200
    assert r1.get_json()["status"] == "playing"

    # playing -> played
    r2 = client.patch(
        "/games/1/status",
        json={"status": "played", "hours_played": 65.0, "rating": 9.2},
    )
    assert r2.status_code == 200
    body = r2.get_json()
    assert body["status"] == "played"
    assert body["hours_played"] == 65.0
    assert body["rating"] == 9.2


@pytest.mark.negative
@pytest.mark.state_transition
def test_patch_game_status_missing_metrics_returns_422(client):
    client.post("/games", json={"title": "Starfield"})
    resp = client.patch("/games/1/status", json={"status": "played"})
    assert resp.status_code == 422
    assert "requires both 'hours_played' and 'rating'" in resp.get_json()["error"]


@pytest.mark.negative
def test_non_existent_game_endpoints_return_404(client):
    assert client.get("/games/999").status_code == 404
    assert client.patch("/games/999/status", json={"status": "playing"}).status_code == 404
    assert client.delete("/games/999").status_code == 404


@pytest.mark.positive
def test_delete_game_endpoint(client):
    client.post("/games", json={"title": "Portal 2"})
    del_resp = client.delete("/games/1")
    assert del_resp.status_code == 200
    assert client.get("/games/1").status_code == 404


@pytest.mark.negative
@pytest.mark.whitebox
def test_request_missing_json_content_type_returns_400(client):
    resp = client.post("/games", data="title=Hades", content_type="text/plain")
    assert resp.status_code == 400
    assert "Content-Type must be application/json" in resp.get_json()["error"]


@pytest.mark.negative
@pytest.mark.whitebox
def test_request_malformed_or_list_json_returns_400(client):
    resp_malformed = client.post(
        "/games", data="{bad json", content_type="application/json"
    )
    assert resp_malformed.status_code == 400

    resp_list = client.post("/games", json=["not", "an", "object"])
    assert resp_list.status_code == 400


@pytest.mark.negative
@pytest.mark.whitebox
def test_unexpected_exception_returns_500(client):
    """Uses unittest.mock.patch to trigger the generic 500 error handler branch."""
    with patch("app.routes.get_catalog_stats", side_effect=RuntimeError("DB crashed")):
        resp = client.get("/stats")
        assert resp.status_code == 500
        assert resp.get_json() == {"error": "Internal server error."}

@pytest.mark.positive
def test_response_headers_use_application_json(client):
    resp = client.post("/games", json={"title": "Hades II"})
    assert resp.status_code == 201
    assert resp.content_type == "application/json"

    stats_resp = client.get("/stats")
    assert stats_resp.status_code == 200
    assert stats_resp.content_type == "application/json"


@pytest.mark.negative
def test_patch_status_wrong_mime_type_returns_400(client):
    client.post("/games", json={"title": "Control"})
    resp = client.patch(
        "/games/1/status",
        data="status=playing",
        content_type="application/x-www-form-urlencoded",
    )
    assert resp.status_code == 400
    assert "Content-Type must be application/json" in resp.get_json()["error"]


@pytest.mark.negative
def test_post_game_empty_json_object_returns_400(client):
    resp = client.post("/games", json={})
    assert resp.status_code == 400
    assert "Title must be a string" in resp.get_json()["error"]


@pytest.mark.negative
def test_sql_injection_payloads_handled_safely(client):
    # Parameterized queries must store SQL syntax as literal text, not execute it
    sqli_title = "Hades'; DROP TABLE games; --"
    post_resp = client.post("/games", json={"title": sqli_title})
    assert post_resp.status_code == 201
    assert post_resp.get_json()["title"] == sqli_title

    # Table must still exist and return the inserted record
    list_resp = client.get("/games")
    assert list_resp.status_code == 200
    assert len(list_resp.get_json()) == 1

    # SQL injection in query string status filter must be rejected with 400
    filter_resp = client.get("/games?status=backlog' OR '1'='1")
    assert filter_resp.status_code == 400
    assert "Invalid status" in filter_resp.get_json()["error"]


@pytest.mark.negative
def test_unknown_route_and_disallowed_method_return_json_4xx(client):
    resp_404 = client.get("/unknown-endpoint")
    assert resp_404.status_code == 404
    assert "error" in resp_404.get_json()

    resp_405 = client.put("/games", json={"title": "Invalid Method"})
    assert resp_405.status_code == 405
    assert "error" in resp_405.get_json()