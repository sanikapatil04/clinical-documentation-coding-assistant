import os
import time
import logging
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from .config.config import get_config
from .models.database import db
from .routes import (
    health_bp,
    auth_bp,
    patients_bp,
    notes_bp,
    ai_bp,
    coding_bp,
    feedback_bp,
    analytics_bp,
    audit_bp,
    users_bp
)


def create_app(config_object=None):
    """
    Application factory for the Clinical Documentation & Medical Coding Assistant.
    """
    app = Flask(__name__)

    if config_object is None:
        config_object = get_config()

    if isinstance(config_object, type):
        app.config.from_object(config_object)
    else:
        app.config.from_object(config_object)

    # Validate environment configuration (raises in production on unsafe settings)
    try:
        config_object.validate()
    except AttributeError:
        pass

    # Enable Cross-Origin Resource Sharing (CORS) for API routes
    cors_origins = app.config.get("CORS_ORIGINS", "*")
    origins = [o.strip() for o in cors_origins.split(",") if o.strip()] if cors_origins != "*" else "*"
    CORS(app, resources={r"/api/*": {"origins": origins}})

    # Initialize database schema and synthetic seed data
    with app.app_context():
        try:
            db.init_schema_and_seed()
        except Exception as e:
            print(f"Database initialization status: {e}")

    # Register API blueprints under /api prefix
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(patients_bp, url_prefix="/api")
    app.register_blueprint(notes_bp, url_prefix="/api")
    app.register_blueprint(ai_bp, url_prefix="/api")
    app.register_blueprint(coding_bp, url_prefix="/api")
    app.register_blueprint(feedback_bp, url_prefix="/api")
    app.register_blueprint(analytics_bp, url_prefix="/api")
    app.register_blueprint(audit_bp, url_prefix="/api")
    app.register_blueprint(users_bp, url_prefix="/api")

    # Request logging & timing
    logger = logging.getLogger("clinical_doc.api")

    @app.before_request
    def _start_timer():
        request._start_time = time.time()

    @app.after_request
    def _log_request(response):
        elapsed = (time.time() - getattr(request, "_start_time", time.time())) * 1000
        logger.info("%s %s -> %s (%.1f ms)", request.method, request.path, response.status_code, elapsed)
        return response

    @app.errorhandler(Exception)
    def _handle_unexpected_error(exc):
        logger.exception("Unhandled error on %s %s", request.method, request.path)
        if app.config.get("TESTING") or app.config.get("DEBUG"):
            raise exc
        return jsonify({"error": "Internal server error."}), 500

    # Production: serve built frontend with SPA fallback
    dist_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
    if app.config.get("FLASK_ENV") == "production" and dist_dir.exists():
        @app.route("/", defaults={"path": ""})
        @app.route("/<path:path>")
        def serve_frontend(path):
            if path.startswith("api/"):
                return jsonify({"error": "Not found."}), 404
            target = dist_dir / path
            if path and target.exists() and target.is_file():
                return send_from_directory(dist_dir, path)
            return send_from_directory(dist_dir, "index.html")

    return app
