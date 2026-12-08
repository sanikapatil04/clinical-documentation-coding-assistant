"""
Medical Coding and Review API Endpoints
Clinical Documentation & Medical Coding Assistant
"""

from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, g
from backend.app.models.database import db
from backend.app.services.auth_service import require_auth, log_audit_event

coding_bp = Blueprint("coding", __name__)


@coding_bp.route("/coding/review", methods=["POST"])
@require_auth
def review_coding_suggestion():
    """
    Submits clinician review action on an ICD-10 suggestion (confirm, reject, or modify).
    Records decision in clinical_feedback and audit_logs.
    """
    data = request.get_json() or {}
    note_id = data.get("note_id")
    suggestion_id = data.get("suggestion_id")
    status = data.get("status")  # 'accepted', 'rejected', 'modified'
    confirmed_code = data.get("confirmed_code")
    comments = data.get("comments", "").strip()
    user_id = g.current_user["id"]

    if not note_id or not status:
        return jsonify({"error": "note_id and review status are required."}), 400

    if status not in ("accepted", "rejected", "modified"):
        return jsonify({"error": "Status must be 'accepted', 'rejected', or 'modified'."}), 400

    # 1. Update the specific suggestion if id is provided
    original_code = None
    if suggestion_id:
        sug = db.execute_query("SELECT * FROM note_icd_suggestions WHERE id = %s", (suggestion_id,), fetch_one=True)
        if sug:
            original_code = sug["icd_code"]
            db.execute_query(
                "UPDATE note_icd_suggestions SET status = %s WHERE id = %s",
                (status, suggestion_id),
                commit=True
            )

    # 2. Update note review status
    note = db.execute_query("SELECT department, predicted_department, review_status FROM clinical_notes WHERE id = %s", (note_id,), fetch_one=True)
    if not note:
        return jsonify({"error": "Note not found."}), 404

    # Debounce / idempotency check within 10 seconds to prevent rapid duplicate clicks
    recent_feedback = db.execute_query(
        """
        SELECT id, created_at FROM clinical_feedback
        WHERE note_id = %s AND user_id = %s
        ORDER BY created_at DESC LIMIT 1
        """,
        (note_id, user_id),
        fetch_one=True
    )
    if recent_feedback and recent_feedback.get("created_at"):
        try:
            created_str = str(recent_feedback["created_at"]).replace("Z", "+00:00")
            if "+" in created_str:
                created_dt = datetime.fromisoformat(created_str)
            else:
                created_dt = datetime.fromisoformat(created_str + "+00:00")
            if (datetime.now(timezone.utc) - created_dt).total_seconds() < 10:
                if suggestion_id:
                    sug_curr = db.execute_query("SELECT status FROM note_icd_suggestions WHERE id = %s", (suggestion_id,), fetch_one=True)
                    if sug_curr and sug_curr.get("status") == status:
                        return jsonify({
                            "message": f"ICD-10 suggestion already marked as {status}.",
                            "note_id": note_id,
                            "suggestion_id": suggestion_id,
                            "new_status": status,
                            "review_status": note.get("review_status", "confirmed")
                        }), 200
        except Exception:
            pass

    new_review_status = "confirmed" if status == "accepted" else ("corrected" if status == "modified" else "rejected")
    now = datetime.now(timezone.utc).isoformat()
    db.execute_query(
        "UPDATE clinical_notes SET review_status = %s, updated_at = %s WHERE id = %s",
        (new_review_status, now, note_id),
        commit=True
    )

    # 3. Insert record into clinical_feedback
    is_coding_accepted = (status == "accepted")
    db.execute_query(
        """
        INSERT INTO clinical_feedback (
            note_id, user_id, original_department, confirmed_department,
            original_icd_code, confirmed_icd_code, is_department_accepted,
            is_coding_accepted, comments
        ) VALUES (%s, %s, %s, %s, %s, %s, TRUE, %s, %s)
        """,
        (
            note_id,
            user_id,
            note["predicted_department"],
            note["predicted_department"],
            original_code,
            confirmed_code or original_code,
            bool(is_coding_accepted),
            comments
        ),
        commit=True
    )

    # 4. Audit Log
    log_audit_event(
        user_id,
        g.current_user["email"],
        "REVIEW_ICD_CODE",
        "note_icd_suggestions",
        str(suggestion_id) if suggestion_id else str(note_id),
        f"Clinician {status} ICD code {original_code or confirmed_code} for note {note_id}."
    )

    return jsonify({
        "message": f"ICD-10 suggestion successfully marked as {status}.",
        "note_id": note_id,
        "suggestion_id": suggestion_id,
        "new_status": status,
        "review_status": new_review_status
    }), 200


@coding_bp.route("/notes/<int:note_id>/codes", methods=["GET"])
@require_auth
def get_note_codes(note_id):
    """Retrieves all ICD-10 suggestions for a clinical note."""
    suggestions = db.execute_query(
        "SELECT * FROM note_icd_suggestions WHERE note_id = %s ORDER BY ranking ASC",
        (note_id,),
        fetch_all=True
    ) or []
    return jsonify({"suggestions": suggestions}), 200


@coding_bp.route("/icd10", methods=["GET"])
@require_auth
def search_icd10():
    """Searches the verified ICD-10-CM directory."""
    search = request.args.get("search", "").strip()
    department = request.args.get("department", "").strip()

    query = "SELECT * FROM icd10_directory WHERE is_active = TRUE"
    params = []

    if search:
        query += " AND (code LIKE %s OR description LIKE %s OR keywords LIKE %s)"
        w = f"%{search}%"
        params.extend([w, w, w])

    if department:
        query += " AND department = %s"
        params.append(department)

    query += " ORDER BY code ASC LIMIT 50"
    codes = db.execute_query(query, tuple(params), fetch_all=True) or []
    return jsonify({"codes": codes, "total": len(codes)}), 200
