"""
Analytics and Reporting API Endpoints
Clinical Documentation & Medical Coding Assistant

Delivers operational KPI metrics, clinical department distributions, and
strictly separates offline ML evaluation metrics from live clinician feedback metrics.
"""

import json
from pathlib import Path
from flask import Blueprint, jsonify, request
from backend.app.models.database import db
from backend.app.services.auth_service import require_auth

analytics_bp = Blueprint("analytics", __name__)
RESULTS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "ml" / "evaluation" / "results"


@analytics_bp.route("/analytics/dashboard", methods=["GET"])
@require_auth
def get_dashboard_summary():
    """
    Returns live operational KPIs and chart aggregations from the database.
    """
    # 1. Summary KPI Metrics
    total_notes = db.execute_query("SELECT COUNT(*) AS c FROM clinical_notes", fetch_one=True)["c"]
    total_patients = db.execute_query("SELECT COUNT(*) AS c FROM patients", fetch_one=True)["c"]
    ai_processed = db.execute_query("SELECT COUNT(*) AS c FROM clinical_notes WHERE ai_status = 'completed'", fetch_one=True)["c"]
    pending_reviews = db.execute_query("SELECT COUNT(*) AS c FROM clinical_notes WHERE review_status = 'pending_review'", fetch_one=True)["c"]
    accepted_icd = db.execute_query("SELECT COUNT(*) AS c FROM note_icd_suggestions WHERE status = 'accepted'", fetch_one=True)["c"]
    
    # SQLite vs PostgreSQL date comparison
    if db.engine_type == "sqlite":
        notes_today = db.execute_query("SELECT COUNT(*) AS c FROM clinical_notes WHERE date(created_at) = date('now')", fetch_one=True)["c"]
    else:
        notes_today = db.execute_query("SELECT COUNT(*) AS c FROM clinical_notes WHERE DATE(created_at) = CURRENT_DATE", fetch_one=True)["c"]

    # 2. Department Breakdown
    dept_rows = db.execute_query(
        """
        SELECT COALESCE(predicted_department, department, 'Unassigned') AS name, COUNT(*) AS count
        FROM clinical_notes
        GROUP BY name
        ORDER BY count DESC
        """,
        fetch_all=True
    ) or []

    # 3. AI Processing Status Distribution
    ai_status_rows = db.execute_query(
        """
        SELECT ai_status AS name, COUNT(*) AS count
        FROM clinical_notes
        GROUP BY ai_status
        """,
        fetch_all=True
    ) or []

    # 4. Review Status Distribution
    review_status_rows = db.execute_query(
        """
        SELECT review_status AS name, COUNT(*) AS count
        FROM clinical_notes
        GROUP BY review_status
        """,
        fetch_all=True
    ) or []

    # 5. Coding Status Breakdown
    coding_status_rows = db.execute_query(
        """
        SELECT status AS name, COUNT(*) AS count
        FROM note_icd_suggestions
        GROUP BY status
        """,
        fetch_all=True
    ) or []

    # 6. Recent Activity
    recent_notes = db.execute_query(
        """
        SELECT cn.id, cn.title, cn.department, cn.predicted_department, cn.prediction_confidence,
               cn.ai_status, cn.review_status, cn.created_at, p.full_name AS patient_name
        FROM clinical_notes cn
        LEFT JOIN patients p ON cn.patient_id = p.id
        ORDER BY cn.created_at DESC
        LIMIT 6
        """,
        fetch_all=True
    ) or []

    return jsonify({
        "kpis": {
            "total_notes": total_notes,
            "total_patients": total_patients,
            "ai_processed_notes": ai_processed,
            "pending_reviews": pending_reviews,
            "accepted_icd_codes": accepted_icd,
            "notes_today": notes_today
        },
        "charts": {
            "department_distribution": dept_rows,
            "ai_status_distribution": ai_status_rows,
            "review_status_distribution": review_status_rows,
            "coding_status_distribution": coding_status_rows
        },
        "recent_notes": recent_notes
    }), 200


@analytics_bp.route("/analytics/departments", methods=["GET"])
@require_auth
def get_department_analytics():
    """Returns department volume and confidence statistics."""
    rows = db.execute_query(
        """
        SELECT COALESCE(predicted_department, department, 'General') AS department,
               COUNT(*) AS total_notes,
               ROUND(AVG(COALESCE(prediction_confidence, 0.0)), 3) AS avg_confidence,
               SUM(CASE WHEN review_status = 'confirmed' THEN 1 ELSE 0 END) AS confirmed_count,
               SUM(CASE WHEN review_status = 'pending_review' THEN 1 ELSE 0 END) AS pending_count
        FROM clinical_notes
        GROUP BY 1
        ORDER BY total_notes DESC
        """,
        fetch_all=True
    ) or []

    return jsonify({"departments": rows}), 200


@analytics_bp.route("/analytics/performance", methods=["GET"])
@require_auth
def get_performance_metrics():
    """
    Returns separate evaluation modules:
    1. Offline ML Evaluation Benchmark (Test split results from disk)
    2. Live Clinician Feedback Evaluation (Actual user review data from PostgreSQL)
    """
    # 1. Offline ML Benchmark
    offline_metrics = {}
    eval_file = RESULTS_DIR / "combined_word_&_char_tf-idf_plus_logistic_regression_evaluation.json"
    if not eval_file.exists():
        eval_file = RESULTS_DIR / "combined_word_&_char_tf-idf_+_logistic_regression_evaluation.json"
    if not eval_file.exists():
        # Fallback to any evaluation json
        jsons = list(RESULTS_DIR.glob("*evaluation.json"))
        if jsons:
            eval_file = jsons[0]

    if eval_file.exists():
        try:
            with open(eval_file, "r", encoding="utf-8") as f:
                offline_metrics = json.load(f)
        except Exception:
            pass

    # 2. Live Clinician Feedback Metrics (from DB)
    feedback_total = db.execute_query("SELECT COUNT(*) AS c FROM clinical_feedback", fetch_one=True)["c"]
    dept_confirmed = db.execute_query("SELECT COUNT(*) AS c FROM clinical_feedback WHERE is_department_accepted = TRUE", fetch_one=True)["c"]
    dept_corrected = feedback_total - dept_confirmed
    
    icd_accepted = db.execute_query("SELECT COUNT(*) AS c FROM clinical_feedback WHERE is_coding_accepted = TRUE", fetch_one=True)["c"]
    icd_rejected = feedback_total - icd_accepted

    clinician_metrics = {
        "total_reviews_logged": feedback_total,
        "department_concordance_rate": round(dept_confirmed / max(feedback_total, 1), 3),
        "department_confirmed_count": dept_confirmed,
        "department_corrected_count": dept_corrected,
        "icd_acceptance_rate": round(icd_accepted / max(feedback_total, 1), 3),
        "icd_accepted_count": icd_accepted,
        "icd_rejected_count": icd_rejected
    }

    return jsonify({
        "offline_ml_evaluation": offline_metrics,
        "clinician_feedback_evaluation": clinician_metrics
    }), 200
