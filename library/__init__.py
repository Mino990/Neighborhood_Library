"""Application factory: build and configure the Flask app."""
from datetime import date, datetime

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS
from psycopg2 import IntegrityError

from . import db
from .books import bp as books_bp
from .errors import APIError
from .loans import bp as loans_bp
from .members import bp as members_bp


class ISOJSONProvider(DefaultJSONProvider):
    """Serialise datetimes as ISO-8601 instead of Flask's HTTP-date string."""

    def default(self, obj):
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        return super().default(obj)


def create_app():
    load_dotenv()

    app = Flask(__name__)
    app.json = ISOJSONProvider(app)
    CORS(app)

    db.init_pool()

    app.register_blueprint(members_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(loans_bp)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.errorhandler(APIError)
    def handle_api_error(err):
        return jsonify({"error": err.message}), err.status

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(_err):
        return jsonify({"error": "A record with these details already exists."}), 409

    @app.errorhandler(404)
    def handle_not_found(_err):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception(err)
        return jsonify({"error": "Internal server error"}), 500

    return app
