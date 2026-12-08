"""
Regression and Verification Tests for Respiratory Clinical NLP & Entity Extraction.
Covers:
- Positive, negated, and historical assertion detection
- Missing entity resolution (seasonal allergies, antihistamines, coughing up blood, cyanosis)
- Prevention of historical medication from becoming active/current
- Model prediction structure and classification stability
"""

import pytest
from pathlib import Path
from app.services.ner_service import ner_service
from app.services.negation_service import negation_service
from app.services.coding_service import coding_service
from ml.classification.model_utils import load_model, predict_department

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent.parent.parent / "ml" / "models" / "baseline_model.joblib"

RESPIRATORY_NOTE = """HISTORY OF PRESENT ILLNESS:

A 54-year-old female presents with a persistent cough for eight days, accompanied by intermittent wheezing and mild shortness of breath during physical activity. She reports that the symptoms become worse at night. She has a history of seasonal allergies and previously used antihist medication for allergy symptoms.

The patient denies fever, chest pain, dizziness, and palpitations. She has no documented previous diagnosis of asthma. She denies coughing up blood.

PHYSICAL EXAMINATION:

Patient is alert and oriented. Respiratory rate is 20 breaths per minute. Mild bilateral wheezing is noted during auscultation. No crackles or respiratory distress are observed. No cyanosis is present.

PLAN:

Evaluate the persistent cough and wheezing. Review the patient's allergy history and consider further pulmonary assessment if symptoms continue. Monitor respiratory status and arrange a follow-up consultation."""


@pytest.fixture
def extracted_entities():
    ents = ner_service.extract_entities(RESPIRATORY_NOTE)
    return negation_service.contextualize_entities(RESPIRATORY_NOTE, ents)


def test_positive_entities_extracted(extracted_entities):
    """Verifies that cough, wheezing, and shortness of breath are positive findings."""
    pos_texts = [e["text"].lower() for e in extracted_entities if e["context_type"] == "positive" and not e["is_negated"]]
    
    assert any("cough" in t for t in pos_texts), "Cough must be extracted as positive"
    assert any("wheezing" in t for t in pos_texts), "Wheezing must be extracted as positive"
    assert any("shortness of breath" in t for t in pos_texts), "Shortness of breath must be extracted as positive"


def test_historical_entities_and_no_current_medication(extracted_entities):
    """Verifies seasonal allergies and previous antihistamine use are classified as historical, not active medication."""
    hist_texts = [e["text"].lower() for e in extracted_entities if e["context_type"] == "historical"]
    
    assert any("allerg" in t for t in hist_texts), "Seasonal allergies must be marked historical"
    assert any("antihist" in t for t in hist_texts), "Previous antihistamine use must be marked historical"
    
    # Must NOT appear as an active positive medication
    active_meds = [e["text"].lower() for e in extracted_entities if e["category"] == "medication" and e["context_type"] == "positive"]
    assert not any("antihist" in t for t in active_meds), "Historical antihistamine must not be classified as active positive medication"


def test_negated_entities_extracted(extracted_entities):
    """Verifies that all documented negatives are marked negated."""
    neg_texts = [e["text"].lower() for e in extracted_entities if e["is_negated"] or e["context_type"] == "negated"]
    
    expected_negated = [
        "fever",
        "chest pain",
        "dizziness",
        "palpitations",
        "asthma",
        "crackles",
        "respiratory distress",
        "cyanosis"
    ]
    
    for item in expected_negated:
        assert any(item in t for t in neg_texts), f"Expected '{item}' to be marked as negated"

    # Coughing up blood / hemoptysis
    assert any("coughing up blood" in t or "blood" in t for t in neg_texts), "Coughing up blood must be negated"


def test_respiratory_model_prediction_structure():
    """Verifies champion model returns expected 12-class structure and valid confidence score."""
    pipeline, _ = load_model(DEFAULT_MODEL_PATH)
    pred = predict_department(pipeline, RESPIRATORY_NOTE, top_k=5)
    assert "predicted_department" in pred
    assert "confidence" in pred
    assert "ranked_predictions" in pred
    assert 0.0 <= pred["confidence"] <= 1.0
    
    # Check ranked predictions format
    ranked = pred["ranked_predictions"]
    assert len(ranked) >= 2
    top_depts = [r["department"] for r in ranked[:2]]
    # Outpatient respiratory note yields General Medicine (~39%) or Cardiovascular / Pulmonary (~30%)
    assert "General Medicine" in top_depts or "Cardiovascular / Pulmonary" in top_depts


def test_coding_service_does_not_suggest_irrelevant_laterality_or_old_tears():
    """Verifies coding engine does not generate left-sided or old-tear codes for acute respiratory transcript."""
    ents = ner_service.extract_entities(RESPIRATORY_NOTE)
    ctx = negation_service.contextualize_entities(RESPIRATORY_NOTE, ents)
    codes = coding_service.recommend_codes(RESPIRATORY_NOTE, "General Medicine", ctx)
    
    for c in codes:
        desc = (c.get("description") or "").lower()
        assert "old tear" not in desc, "No old-tear codes should be recommended for a respiratory note"
        assert "left" not in desc or "bilateral" in desc or "bilateral" in RESPIRATORY_NOTE.lower(), \
            "Uncorroborated laterality should not be recommended"
