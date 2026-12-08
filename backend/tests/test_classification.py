import pytest
from pathlib import Path
from ml.classification.model_utils import load_model, predict_department

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent.parent.parent / "ml" / "models" / "baseline_model.joblib"


def test_baseline_model_artifact_exists():
    assert DEFAULT_MODEL_PATH.exists(), f"Model file missing at {DEFAULT_MODEL_PATH}"


def test_model_loading_and_classes():
    pipeline, metadata = load_model(DEFAULT_MODEL_PATH)
    assert pipeline is not None
    assert hasattr(pipeline, "classes_")
    assert len(pipeline.classes_) >= 10
    assert "Cardiovascular / Pulmonary" in pipeline.classes_
    assert "Orthopedics" in pipeline.classes_


def test_predict_department_output_structure():
    pipeline, _ = load_model(DEFAULT_MODEL_PATH)
    sample_note = "Patient has acute appendicitis with abdominal pain in right lower quadrant. Emergency appendectomy performed."
    
    result = predict_department(pipeline, sample_note, top_k=3)
    
    assert "predicted_department" in result
    assert "confidence" in result
    assert "ranked_predictions" in result
    assert isinstance(result["confidence"], float)
    assert 0.0 <= result["confidence"] <= 1.0
    assert len(result["ranked_predictions"]) == 3
    
    # Check probabilities are sorted descending
    probs = [item["probability"] for item in result["ranked_predictions"]]
    assert probs == sorted(probs, reverse=True)


def test_empty_input_handling():
    pipeline, _ = load_model(DEFAULT_MODEL_PATH)
    result = predict_department(pipeline, "", top_k=3)
    assert result["predicted_department"] == "Unknown"
    assert result["confidence"] == 0.0
