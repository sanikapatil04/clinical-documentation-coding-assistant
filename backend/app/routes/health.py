from datetime import datetime, timezone
from flask import Blueprint, jsonify, current_app
from backend.app.models.database import db

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health_check():
    """
    Health check endpoint returning the status of the backend API service.
    """
    db_status = "connected"
    try:
        db.execute_query("SELECT 1 AS ok", fetch_one=True)
    except Exception:
        db_status = "unreachable"

    overall = "healthy" if db_status == "connected" else "degraded"

    return jsonify({
        "status": overall,
        "service": "Clinical Documentation & ICD-10 Coding Assistant",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": current_app.config.get("FLASK_ENV", "development"),
        "version": "1.0.0-stage1",
        "database_engine": db.engine_type,
        "database": db_status
    }), 200
