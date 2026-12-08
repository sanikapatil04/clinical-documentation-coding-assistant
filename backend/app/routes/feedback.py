"""
Clinician Review & Feedback API Endpoints
Clinical Documentation & Medical Coding Assistant
"""

from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, g
from backend.app.models.database import db
from backend.app.services.auth_service import require_auth, log_audit_event

feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.route("/feedback", methods=["POST"])
@require_auth
def submit_feedback():
    """
    Submits comprehensive clinician feedback on both medical department prediction
    and recommended ICD-10 codes.
    """
    data = request.get_json() or {}
    note_id = data.get("note_id")
    confirmed_department = data.get("confirmed_department")
    confirmed_icd_code = data.get("confirmed_icd_code")
    is_department_accepted = data.get("is_department_accepted", True)
    is_coding_accepted = data.get("is_coding_accepted", True)
    comments = data.get("comments", "").strip()
    user_id = g.current_user["id"]

    if not note_id:
        return jsonify({"error": "note_id is required."}), 400

    note = db.execute_query(
        "SELECT department, predicted_department, review_status FROM clinical_notes WHERE id = %s",
        (note_id,),
        fetch_one=True
    )
    if not note:
        return jsonify({"error": "Clinical note not found."}), 404

    # Duplicate submission prevention (debounce within 10s)
    recent = db.execute_query(
        """
        SELECT id, created_at FROM clinical_feedback
        WHERE note_id = %s AND user_id = %s
        ORDER BY created_at DESC LIMIT 1
        """,
        (note_id, user_id),
        fetch_one=True
    )
    if recent and recent.get("created_at"):
        try:
            created_str = str(recent["created_at"]).replace("Z", "+00:00")
            if "+" in created_str:
                created_dt = datetime.fromisoformat(created_str)
            else:
                created_dt = datetime.fromisoformat(created_str + "+00:00")
            if (datetime.now(timezone.utc) - created_dt).total_seconds() < 10:
                return jsonify({
                    "message": "Clinician feedback already recorded.",
                    "feedback_id": recent["id"],
                    "review_status": note.get("review_status", "confirmed")
                }), 200
        except Exception:
            pass

    # Determine original suggestions
    sug = db.execute_query(
        "SELECT icd_code FROM note_icd_suggestions WHERE note_id = %s ORDER BY ranking ASC LIMIT 1",
        (note_id,),
        fetch_one=True
    )
    orig_code = sug["icd_code"] if sug else None

    confirmed_dept_val = confirmed_department or note.get("predicted_department") or note.get("department")

    # Insert into feedback table
    feedback_id = db.execute_query(
        """
        INSERT INTO clinical_feedback (
            note_id, user_id, original_department, confirmed_department,
            original_icd_code, confirmed_icd_code, is_department_accepted,
            is_coding_accepted, comments
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            note_id,
            user_id,
            note["predicted_department"] or note.get("department"),
            confirmed_dept_val,
            orig_code,
            confirmed_icd_code or orig_code,
            bool(is_department_accepted),
            bool(is_coding_accepted),
            comments
        ),
        commit=True
    )

    # Update note review status and confirmed department (preserving original pre-classification department)
    new_status = "confirmed" if (is_department_accepted and is_coding_accepted) else "corrected"
    now = datetime.now(timezone.utc).isoformat()
    db.execute_query(
        """
        UPDATE clinical_notes
        SET review_status = %s, confirmed_department = %s, updated_at = %s
        WHERE id = %s
        """,
        (new_status, confirmed_dept_val, now, note_id),
        commit=True
    )

    log_audit_event(
        user_id,
        g.current_user["email"],
        "SUBMIT_FEEDBACK",
        "clinical_feedback",
        str(feedback_id),
        f"Clinician submitted feedback on note {note_id} (Status: {new_status})."
    )

    return jsonify({
        "message": "Clinician feedback recorded successfully.",
        "feedback_id": feedback_id,
        "review_status": new_status
    }), 201


@feedback_bp.route("/feedback", methods=["GET"])
@require_auth
def get_all_feedback():
    """Retrieves all clinician feedback entries with associated note titles and reviewer info."""
    feedback_list = db.execute_query(
        """
        SELECT cf.*, cn.title AS note_title, u.name AS reviewer_name, u.email AS reviewer_email
        FROM clinical_feedback cf
        LEFT JOIN clinical_notes cn ON cf.note_id = cn.id
        LEFT JOIN users u ON cf.user_id = u.id
        ORDER BY cf.created_at DESC
        """,
        fetch_all=True
    ) or []

    return jsonify({"feedback": feedback_list, "total": len(feedback_list)}), 200
