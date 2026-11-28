"""
Flask Application Factory and centralized error handling.
"""

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from app.models import close_db, get_db, init_db
from app.routes import api_bp
from app.services import NotFoundError
from app.validators import ValidationError


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(DATABASE="playlog.db", TESTING=False)

    if test_config is not None:
        app.config.update(test_config)

    app.teardown_appcontext(close_db)
    app.register_blueprint(api_bp)

    @app.errorhandler(ValidationError)
    def handle_validation_error(err: ValidationError):
        return jsonify({"error": err.message}), err.status_code

    @app.errorhandler(NotFoundError)
    def handle_not_found_error(err: NotFoundError):
        return jsonify({"error": err.message}), err.status_code

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return jsonify({"error": err.description}), err.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        return jsonify({"error": "Internal server error."}), 500

    with app.app_context():
        init_db(get_db())

    return app