"""
Audit Logging API Endpoints
Clinical Documentation & Medical Coding Assistant
"""

from flask import Blueprint, request, jsonify, g
from backend.app.models.database import db
from backend.app.services.auth_service import require_auth

audit_bp = Blueprint("audit", __name__)


@audit_bp.route("/audit-logs", methods=["GET"])
@require_auth
def get_audit_logs():
    """Returns paginated audit trail logs with filtering."""
    search = request.args.get("search", "").strip()
    action = request.args.get("action", "").strip()
    limit = min(int(request.args.get("limit", 50)), 100)

    query = "SELECT * FROM audit_logs WHERE 1=1"
    params = []

    if search:
        query += " AND (user_email LIKE %s OR details LIKE %s OR entity_type LIKE %s)"
        w = f"%{search}%"
        params.extend([w, w, w])

    if action:
        query += " AND action = %s"
        params.append(action)

    query += " ORDER BY timestamp DESC LIMIT %s"
    params.append(limit)

    logs = db.execute_query(query, tuple(params), fetch_all=True) or []
    return jsonify({"audit_logs": logs, "total": len(logs)}), 200
