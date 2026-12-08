"""
AI Clinical Processing Pipeline API Endpoints
Clinical Documentation & Medical Coding Assistant

Coordinates Champion ML model inference, Clinical NER extraction, Negation detection,
and ICD-10 recommendation generation, saving results to the database.
"""

from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, g
from backend.app.models.database import db
from backend.app.services.auth_service import require_auth, log_audit_event
from backend.app.services.ner_service import ner_service
from backend.app.services.negation_service import negation_service
from backend.app.services.coding_service import coding_service
from ml.classification.predict import predict

ai_bp = Blueprint("ai", __name__)


@ai_bp.route("/process-note", methods=["POST"])
@require_auth
def process_clinical_note():
    """
    Executes the complete multi-stage Clinical AI pipeline:
    1. Supervised Medical Department Prediction (Champion TF-IDF + LogReg Model)
    2. Medical Named Entity Recognition (Symptoms, Conditions, Medications, Anatomy, Procedures)
    3. Clinical Negation & Assertion Contextualization (Positive vs Negated vs Historical)
    4. Evidence-backed ICD-10 Code Recommendation
    5. Database Persistence & Audit Logging
    """
    data = request.get_json() or {}
    note_id = data.get("note_id")
    transcription = (data.get("transcription") or data.get("clinical_text") or data.get("text") or "").strip()
    title = data.get("title", "").strip()
    department = (data.get("department") or "").strip() or None
    patient_id = data.get("patient_id")
    user_id = g.current_user["id"]

    # If note_id is provided, retrieve note from database
    if note_id:
        note = db.execute_query("SELECT * FROM clinical_notes WHERE id = %s", (note_id,), fetch_one=True)
        if not note:
            return jsonify({"error": "Clinical note not found."}), 404
        transcription = note["transcription"]
        title = note["title"]
        department = note.get("department")
        patient_id = note["patient_id"]
    elif transcription:
        # Create new clinical note record first
        if not title:
            title = f"Clinical Note - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        word_count = len(transcription.split())
        note_id = db.execute_query(
            """
            INSERT INTO clinical_notes (patient_id, author_id, title, department, transcription, word_count, ai_status)
            VALUES (%s, %s, %s, %s, %s, %s, 'processing')
            """,
            (patient_id, user_id, title, department, transcription, word_count),
            commit=True
        )
    else:
        return jsonify({"error": "Either 'note_id' or 'transcription' text is required."}), 400

    # 1. Supervised Department Classification (using champion model loaded once from disk)
    clf_result = predict(transcription, top_k=3)
    predicted_dept = clf_result["predicted_department"]
    confidence = clf_result["confidence"]
    ranked_predictions = clf_result["ranked_predictions"]

    # 2. Clinical Named Entity Recognition
    raw_entities = ner_service.extract_entities(transcription)

    # 3. Negation & Clinical Assertion Analysis
    contextualized_entities = negation_service.contextualize_entities(transcription, raw_entities)

    # 4. Evidence-based ICD-10 Code Recommendation
    icd_recommendations = coding_service.recommend_codes(
        note_text=transcription,
        predicted_department=predicted_dept,
        entities=contextualized_entities,
        top_k=3
    )

    # 5. Persist Extracted Entities in Database
    # Delete previous entities if re-running
    db.execute_query("DELETE FROM clinical_entities WHERE note_id = %s", (note_id,), commit=True)
    for ent in contextualized_entities:
        db.execute_query(
            """
            INSERT INTO clinical_entities (note_id, entity_text, category, is_negated, context_type, start_char, end_char)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                note_id,
                ent["text"],
                ent["category"],
                bool(ent["is_negated"]),
                ent["context_type"],
                ent["start_char"],
                ent["end_char"]
            ),
            commit=True
        )

    # 6. Persist ICD-10 Suggestions in Database
    db.execute_query("DELETE FROM note_icd_suggestions WHERE note_id = %s", (note_id,), commit=True)
    for rec in icd_recommendations:
        db.execute_query(
            """
            INSERT INTO note_icd_suggestions (note_id, icd_code, description, confidence_score, ranking, evidence_text, status)
            VALUES (%s, %s, %s, %s, %s, %s, 'suggested')
            """,
            (
                note_id,
                rec["icd_code"],
                rec["description"],
                rec["confidence_score"],
                rec["ranking"],
                rec["evidence_text"]
            ),
            commit=True
        )

    # 7. Update Note Status and Predictions
    now = datetime.now(timezone.utc).isoformat()
    db.execute_query(
        """
        UPDATE clinical_notes
        SET ai_status = 'completed',
            predicted_department = %s,
            prediction_confidence = %s,
            model_version = 'v1.0.0-champion',
            updated_at = %s
        WHERE id = %s
        """,
        (predicted_dept, confidence, now, note_id),
        commit=True
    )

    # 8. Record Audit Event
    log_audit_event(
        user_id,
        g.current_user["email"],
        "RUN_AI_ANALYSIS",
        "clinical_notes",
        str(note_id),
        f"Executed AI inference pipeline for note {note_id}: {predicted_dept} ({confidence*100:.1f}% confidence)."
    )

    # Structure separate positive vs. negated findings
    positive_findings = [e for e in contextualized_entities if not e["is_negated"] and e["context_type"] != "historical"]
    negated_findings = [e for e in contextualized_entities if e["is_negated"]]
    historical_findings = [e for e in contextualized_entities if e["context_type"] == "historical"]

    return jsonify({
        "message": "AI clinical analysis completed successfully.",
        "note_id": note_id,
        "title": title,
        "department": department,
        "ai_status": "completed",
        "department_prediction": {
            "predicted_department": predicted_dept,
            "confidence": confidence,
            "ranked_predictions": ranked_predictions,
            "model_version": "v1.0.0-champion",
            "model_architecture": "Combined Word & Char TF-IDF + Logistic Regression"
        },
        "entities": {
            "all_entities": contextualized_entities,
            "positive_findings": positive_findings,
            "negated_findings": negated_findings,
            "historical_findings": historical_findings,
            "counts": {
                "total": len(contextualized_entities),
                "positive": len(positive_findings),
                "negated": len(negated_findings),
                "historical": len(historical_findings)
            }
        },
        "icd10_recommendations": icd_recommendations,
        "disclaimer": "Clinical decision-support output. Suggestion for clinician review only. NOT a diagnostic system."
    }), 200


@ai_bp.route("/notes/<int:note_id>/analysis", methods=["GET"])
@require_auth
def get_note_analysis(note_id):
    """Retrieves saved AI analysis results for a specific clinical note."""
    note = db.execute_query(
        """
        SELECT cn.*, p.full_name AS patient_name, p.patient_id AS patient_code
        FROM clinical_notes cn
        LEFT JOIN patients p ON cn.patient_id = p.id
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

    ranked_predictions = []
    if note.get("transcription"):
        try:
            ranked_predictions = predict(note["transcription"], top_k=3).get("ranked_predictions", [])
        except Exception:
            ranked_predictions = []

    positive = [e for e in entities if not e.get("is_negated") and e.get("context_type") != "historical"]
    negated = [e for e in entities if e.get("is_negated")]
    historical = [e for e in entities if e.get("context_type") == "historical"]

    return jsonify({
        "note_id": note_id,
        "title": note["title"],
        "patient_name": note.get("patient_name"),
        "patient_code": note.get("patient_code"),
        "department": note.get("department"),
        "confirmed_department": note.get("confirmed_department"),
        "ai_status": note["ai_status"],
        "review_status": note["review_status"],
        "department_prediction": {
            "predicted_department": note["predicted_department"],
            "confidence": note["prediction_confidence"],
            "ranked_predictions": ranked_predictions,
            "model_version": note["model_version"]
        },
        "entities": {
            "all_entities": entities,
            "positive_findings": positive,
            "negated_findings": negated,
            "historical_findings": historical,
            "counts": {
                "total": len(entities),
                "positive": len(positive),
                "negated": len(negated),
                "historical": len(historical)
            }
        },
        "icd10_recommendations": suggestions
    }), 200
