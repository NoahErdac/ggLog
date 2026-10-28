"""
REST API Route handlers for PlayLog.
"""

from flask import Blueprint, jsonify, request
from app.models import get_db
from app.services import (
     create_game,
    delete_game,
    get_catalog_stats,
    get_game_by_id,
    list_games,
    update_game_status,
)
from app.validators import ValidationError

api_bp = Blueprint("api", __name__)


def _require_json_dict() -> dict:
    """Extracts JSON object payload or raises ValidationError."""
    if not request.is_json:
        raise ValidationError("Content-Type must be application/json.", 400)
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        raise ValidationError("Malformed or non-object JSON payload.", 400)
    return data


@api_bp.route("/games", methods=["POST"])
def post_game():
    payload = _require_json_dict()
    game = create_game(get_db(), payload)
    return jsonify(game), 201


@api_bp.route("/games", methods=["GET"])
def get_games():
    status_filter = request.args.get("status")
    games = list_games(get_db(), status_filter=status_filter)
    return jsonify(games), 200


@api_bp.route("/games/<int:game_id>", methods=["GET"])
def get_single_game(game_id: int):
    game = get_game_by_id(get_db(), game_id)
    return jsonify(game), 200


@api_bp.route("/games/<int:game_id>/status", methods=["PATCH"])
def patch_game_status(game_id: int):
    payload = _require_json_dict()
    game = update_game_status(get_db(), game_id, payload)
    return jsonify(game), 200


@api_bp.route("/games/<int:game_id>", methods=["DELETE"])
def remove_game(game_id: int):
    delete_game(get_db(), game_id)
    return jsonify({"message": f"Game {game_id} deleted successfully."}), 200


@api_bp.route("/stats", methods=["GET"])
def get_stats():
    stats = get_catalog_stats(get_db())
    return jsonify(stats), 200