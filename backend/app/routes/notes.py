"""
Clinical Notes Management API Endpoints
Clinical Documentation & Medical Coding Assistant
"""

from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, g
from backend.app.models.database import db
from backend.app.services.auth_service import require_auth, log_audit_event

notes_bp = Blueprint("notes", __name__)


@notes_bp.route("/notes", methods=["GET"])
@require_auth
def get_notes():
    """Lists clinical notes with multi-attribute filtering, search, and pagination."""
    search = request.args.get("search", "").strip()
    department = request.args.get("department", "").strip()
    ai_status = request.args.get("ai_status", "").strip()
    review_status = request.args.get("review_status", "").strip()

    query = """
        SELECT cn.*, p.full_name AS patient_name, p.patient_id AS patient_code,
               u.name AS author_name
        FROM clinical_notes cn
        LEFT JOIN patients p ON cn.patient_id = p.id
        LEFT JOIN users u ON cn.author_id = u.id
        WHERE 1=1
    """
    params = []

    if search:
        query += " AND (cn.title LIKE %s OR cn.transcription LIKE %s OR p.full_name LIKE %s)"
        w = f"%{search}%"
        params.extend([w, w, w])

    if department:
        query += " AND (cn.department = %s OR cn.predicted_department = %s)"
        params.extend([department, department])

    if ai_status:
        query += " AND cn.ai_status = %s"
        params.append(ai_status)

    if review_status:
        query += " AND cn.review_status = %s"
        params.append(review_status)

    query += " ORDER BY cn.created_at DESC"

    notes = db.execute_query(query, tuple(params), fetch_all=True) or []
    return jsonify({"notes": notes, "total": len(notes)}), 200


@notes_bp.route("/notes/<int:note_id>", methods=["GET"])
@require_auth
def get_note_detail(note_id):
    """Returns single clinical note details, extracted entities, and ICD suggestions."""
    note = db.execute_query(
        """
        SELECT cn.*, p.full_name AS patient_name, p.patient_id AS patient_code,
               p.age AS patient_age, p.gender AS patient_gender, u.name AS author_name
        FROM clinical_notes cn
        LEFT JOIN patients p ON cn.patient_id = p.id
        LEFT JOIN users u ON cn.author_id = u.id
        WHERE cn.id = %s
        """,
        (note_id,),
        fetch_one=True
    )
    if not note:
        return jsonify({"error": "Clinical note not found."}), 404

    entities = db.execute_query(
        "SELECT * FROM clinical_entities WHERE note_id = %s ORDER BY start_char ASC",
        (note_id,),
        fetch_all=True
    ) or []

    suggestions = db.execute_query(
        "SELECT * FROM note_icd_suggestions WHERE note_id = %s ORDER BY ranking ASC",
        (note_id,),
        fetch_all=True
    ) or []

    feedback = db.execute_query(
        """
        SELECT cf.*, u.name AS reviewer_name
        FROM clinical_feedback cf
        LEFT JOIN users u ON cf.user_id = u.id
        WHERE cf.note_id = %s
        ORDER BY cf.created_at DESC
        """,
        (note_id,),
        fetch_all=True
    ) or []

    res = dict(note)
    res["entities"] = entities
    res["icd_suggestions"] = suggestions
    res["feedback_history"] = feedback

    return jsonify({"note": res}), 200


@notes_bp.route("/notes", methods=["POST"])
@require_auth
def create_note():
    """Creates a new clinical note draft or ready-to-process note."""
    data = request.get_json() or {}
    title = data.get("title", "").strip()
    transcription = data.get("transcription", "").strip()
    patient_id = data.get("patient_id")
    department = data.get("department", "").strip()

    if not title or not transcription:
        return jsonify({"error": "Note title and clinical transcription text are required."}), 400

    word_count = len(transcription.split())
    author_id = g.current_user["id"]

    note_id = db.execute_query(
        """
        INSERT INTO clinical_notes (patient_id, author_id, title, department, transcription, word_count, ai_status, review_status)
        VALUES (%s, %s, %s, %s, %s, %s, 'unprocessed', 'pending_review')
        """,
        (patient_id, author_id, title, department, transcription, word_count),
        commit=True
    )

    log_audit_event(author_id, g.current_user["email"], "CREATE_NOTE", "clinical_notes", str(note_id), f"Created note: '{title}'.")

    return jsonify({
        "message": "Clinical note created successfully.",
        "note_id": note_id,
        "title": title
    }), 201


@notes_bp.route("/notes/<int:note_id>", methods=["PUT"])
@require_auth
def update_note(note_id):
    """Updates a clinical note."""
    note = db.execute_query("SELECT * FROM clinical_notes WHERE id = %s", (note_id,), fetch_one=True)
    if not note:
        return jsonify({"error": "Clinical note not found."}), 404

    data = request.get_json() or {}
    title = data.get("title", note["title"]).strip()
    transcription = data.get("transcription", note["transcription"]).strip()
    department = data.get("department", note["department"])
    patient_id = data.get("patient_id", note["patient_id"])
    word_count = len(transcription.split())

    now = datetime.now(timezone.utc).isoformat()
    db.execute_query(
        """
        UPDATE clinical_notes
        SET title = %s, transcription = %s, department = %s, patient_id = %s, word_count = %s, updated_at = %s
        WHERE id = %s
        """,
        (title, transcription, department, patient_id, word_count, now, note_id),
        commit=True
    )

    log_audit_event(g.current_user["id"], g.current_user["email"], "UPDATE_NOTE", "clinical_notes", str(note_id), f"Updated note {note_id}.")
    return jsonify({"message": "Note updated successfully."}), 200


@notes_bp.route("/notes/<int:note_id>", methods=["DELETE"])
@require_auth
def delete_note(note_id):
    """Deletes a clinical note and cascading associations."""
    note = db.execute_query("SELECT id, title FROM clinical_notes WHERE id = %s", (note_id,), fetch_one=True)
    if not note:
        return jsonify({"error": "Clinical note not found."}), 404

    db.execute_query("DELETE FROM clinical_entities WHERE note_id = %s", (note_id,), commit=True)
    db.execute_query("DELETE FROM note_icd_suggestions WHERE note_id = %s", (note_id,), commit=True)
    db.execute_query("DELETE FROM clinical_feedback WHERE note_id = %s", (note_id,), commit=True)
    db.execute_query("DELETE FROM clinical_notes WHERE id = %s", (note_id,), commit=True)
    log_audit_event(g.current_user["id"], g.current_user["email"], "DELETE_NOTE", "clinical_notes", str(note_id), f"Deleted note '{note['title']}'.")

    return jsonify({"message": "Clinical note deleted successfully."}), 200
