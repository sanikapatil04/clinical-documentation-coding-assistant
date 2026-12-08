"""
Patient Management API Endpoints
Clinical Documentation & Medical Coding Assistant
"""

from flask import Blueprint, request, jsonify, g
from backend.app.models.database import db
from backend.app.services.auth_service import require_auth, log_audit_event

patients_bp = Blueprint("patients", __name__)


@patients_bp.route("/patients", methods=["GET"])
@require_auth
def get_patients():
    """Lists synthetic patients with search and summary note counts."""
    search = request.args.get("search", "").strip()
    
    if search:
        query = """
            SELECT p.*, COUNT(cn.id) as note_count
            FROM patients p
            LEFT JOIN clinical_notes cn ON p.id = cn.patient_id
            WHERE p.full_name LIKE %s OR p.patient_id LIKE %s OR p.primary_condition LIKE %s
            GROUP BY p.id
            ORDER BY p.id ASC
        """
        wildcard = f"%{search}%"
        patients = db.execute_query(query, (wildcard, wildcard, wildcard), fetch_all=True) or []
    else:
        query = """
            SELECT p.*, COUNT(cn.id) as note_count
            FROM patients p
            LEFT JOIN clinical_notes cn ON p.id = cn.patient_id
            GROUP BY p.id
            ORDER BY p.id ASC
        """
        patients = db.execute_query(query, fetch_all=True) or []

    return jsonify({"patients": patients, "total": len(patients)}), 200


@patients_bp.route("/patients/<int:patient_id>", methods=["GET"])
@require_auth
def get_patient_detail(patient_id):
    """Returns patient demographic details and their clinical note timeline."""
    patient = db.execute_query("SELECT * FROM patients WHERE id = %s", (patient_id,), fetch_one=True)
    if not patient:
        return jsonify({"error": "Patient not found."}), 404

    notes = db.execute_query(
        """
        SELECT id, title, department, predicted_department, prediction_confidence,
               ai_status, review_status, created_at
        FROM clinical_notes
        WHERE patient_id = %s
        ORDER BY created_at DESC
        """,
        (patient_id,),
        fetch_all=True
    ) or []

    patient_dict = dict(patient)
    patient_dict["clinical_notes"] = notes
    return jsonify({"patient": patient_dict}), 200


@patients_bp.route("/patients", methods=["POST"])
@require_auth
def create_patient():
    """Creates a synthetic patient record."""
    data = request.get_json() or {}
    full_name = data.get("full_name", "").strip()
    age = data.get("age")
    gender = data.get("gender", "").strip()
    primary_condition = data.get("primary_condition", "").strip()
    blood_type = data.get("blood_type", "O+")
    dob = data.get("dob")

    if not full_name or not age or not gender:
        return jsonify({"error": "Name, age, and gender are required."}), 400

    # Auto-generate synthetic patient ID
    max_id_row = db.execute_query("SELECT MAX(id) AS m FROM patients", fetch_one=True)
    next_num = (max_id_row["m"] or 0) + 1001
    patient_code = f"SYNTH-P{next_num}"

    pid = db.execute_query(
        """
        INSERT INTO patients (patient_id, full_name, age, gender, dob, blood_type, primary_condition)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (patient_code, full_name, int(age), gender, dob, blood_type, primary_condition),
        commit=True
    )

    log_audit_event(
        g.current_user["id"],
        g.current_user["email"],
        "CREATE_PATIENT",
        "patients",
        str(pid),
        f"Created synthetic patient {full_name} ({patient_code})."
    )

    return jsonify({"message": "Patient created successfully.", "patient_id": pid, "code": patient_code}), 201
