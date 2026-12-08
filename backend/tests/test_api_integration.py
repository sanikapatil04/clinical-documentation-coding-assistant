import os
import pytest
import json

ADMIN_PWD = os.environ["SEED_ADMIN_PASSWORD"]
CLINICIAN_PWD = os.environ["SEED_CLINICIAN_PASSWORD"]


def test_auth_login_flow(client):
    """Test successful login and credential rejection."""
    # 1. Invalid credentials
    res_bad = client.post("/api/auth/login", json={"email": "admin@hospital.org", "password": "WrongPassword"})
    assert res_bad.status_code == 401

    # 2. Valid login
    res_ok = client.post("/api/auth/login", json={"email": "admin@hospital.org", "password": ADMIN_PWD})
    assert res_ok.status_code == 200
    data = res_ok.get_json()
    assert "token" in data
    assert data["user"]["email"] == "admin@hospital.org"
    assert data["user"]["role"] == "admin"


def test_patients_list_endpoint(client):
    """Test listing synthetic patients with auth header."""
    # Login as clinician
    login_res = client.post("/api/auth/login", json={"email": "dr.chen@hospital.org", "password": CLINICIAN_PWD})
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get("/api/patients", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert "patients" in data
    assert data["total"] >= 6
    assert any(p["patient_id"] == "SYNTH-P1001" for p in data["patients"])


def test_clinical_note_creation_and_ai_pipeline(client):
    """Test full workflow: create note -> execute AI analysis -> verify outputs."""
    # Login
    login_res = client.post("/api/auth/login", json={"email": "dr.chen@hospital.org", "password": CLINICIAN_PWD})
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    sample_note = (
        "HISTORY: 55-year-old female presents with persistent knee pain and swelling after twisting injury. "
        "MRI confirms medial meniscus tear. Patient has no fever and denies shortness of breath. "
        "Take ibuprofen as needed."
    )

    # 1. Create note
    create_res = client.post(
        "/api/notes",
        headers=headers,
        json={
            "patient_id": 3,
            "title": "Orthopedic Consult - Knee Pain & Meniscal Tear",
            "transcription": sample_note
        }
    )
    assert create_res.status_code == 201
    note_id = create_res.get_json()["note_id"]

    # 2. Run AI Processing Pipeline
    ai_res = client.post(
        "/api/process-note",
        headers=headers,
        json={"note_id": note_id}
    )
    assert ai_res.status_code == 200
    ai_data = ai_res.get_json()

    # Verify department prediction
    dept_pred = ai_data["department_prediction"]
    assert "predicted_department" in dept_pred
    assert dept_pred["predicted_department"] == "Orthopedics"
    assert dept_pred["confidence"] > 0.0

    # Verify entities & negation
    entities = ai_data["entities"]
    assert len(entities["all_entities"]) > 0
    # "fever" and "shortness of breath" should be detected as negated
    negated_texts = [e["text"].lower() for e in entities["negated_findings"]]
    assert "fever" in negated_texts or "shortness of breath" in negated_texts

    # Verify ICD-10 recommendations
    recs = ai_data["icd10_recommendations"]
    assert len(recs) > 0
    assert any("M23" in r["icd_code"] or "M54" in r["icd_code"] for r in recs)


def test_coding_review_and_analytics(client):
    """Test submitting coding review action and verifying dashboard reflection."""
    login_res = client.post("/api/auth/login", json={"email": "dr.chen@hospital.org", "password": CLINICIAN_PWD})
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Review suggestion for note 1
    review_res = client.post(
        "/api/coding/review",
        headers=headers,
        json={
            "note_id": 1,
            "status": "accepted",
            "comments": "Confirmed primary coronary diagnosis."
        }
    )
    assert review_res.status_code == 200

    # Verify analytics summary reflects database data
    dash_res = client.get("/api/analytics/dashboard", headers=headers)
    assert dash_res.status_code == 200
    dash_data = dash_res.get_json()
    assert "kpis" in dash_data
    assert dash_data["kpis"]["total_notes"] >= 1
    assert "charts" in dash_data


def test_audit_logs_endpoint(client):
    """Test audit trail recording and access."""
    login_res = client.post("/api/auth/login", json={"email": "admin@hospital.org", "password": ADMIN_PWD})
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get("/api/audit-logs", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert "audit_logs" in data
    assert data["total"] > 0


def test_process_note_preserves_department_and_analysis_metadata(client):
    """Test direct /process-note preserves intake department, returns ranked predictions, and cleans up on delete."""
    login_res = client.post("/api/auth/login", json={"email": "dr.chen@hospital.org", "password": CLINICIAN_PWD})
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.post(
        "/api/process-note",
        headers=headers,
        json={
            "patient_id": 3,
            "title": "Temp Integration Check - Knee Pain",
            "department": "Orthopedics",
            "transcription": "Patient presents with acute right knee pain and swelling. Denies fever."
        }
    )
    assert res.status_code == 200
    payload = res.get_json()
    note_id = payload["note_id"]
    assert payload.get("department") == "Orthopedics"

    analysis_res = client.get(f"/api/notes/{note_id}/analysis", headers=headers)
    assert analysis_res.status_code == 200
    analysis = analysis_res.get_json()
    assert analysis["department"] == "Orthopedics"
    assert analysis["patient_name"]
    assert len(analysis["department_prediction"]["ranked_predictions"]) > 0

    del_res = client.delete(f"/api/notes/{note_id}", headers=headers)
    assert del_res.status_code == 200
    assert client.get(f"/api/notes/{note_id}", headers=headers).status_code == 404
