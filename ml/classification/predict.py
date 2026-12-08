"""
Inference Module for Medical Department Classification
Clinical Documentation & Medical Coding Assistant

Loads trained pipeline once from disk and predicts medical departments
for arbitrary clinical note texts.
"""

import sys
import json
import argparse
from pathlib import Path
from typing import Dict, Any

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from ml.classification.model_utils import load_model, predict_department

DEFAULT_MODEL_PATH = BASE_DIR / "ml" / "models" / "baseline_model.joblib"

# Module-level model cache to avoid re-loading on every call
_CACHED_PIPELINE = None
_CACHED_METADATA = None


def get_pipeline(model_path: str | Path = DEFAULT_MODEL_PATH):
    """Retrieves or lazily loads the cached classifier pipeline."""
    global _CACHED_PIPELINE, _CACHED_METADATA
    if _CACHED_PIPELINE is None:
        _CACHED_PIPELINE, _CACHED_METADATA = load_model(model_path)
    return _CACHED_PIPELINE, _CACHED_METADATA


def predict(note_text: str, top_k: int = 3, model_path: str | Path = DEFAULT_MODEL_PATH) -> Dict[str, Any]:
    """
    Predicts the medical specialty department for a given clinical note.
    """
    pipeline, metadata = get_pipeline(model_path)
    result = predict_department(pipeline, note_text, top_k=top_k)
    result["model_type"] = metadata.get("model_type", "Trained Classifier")
    return result


def main():
    parser = argparse.ArgumentParser(description="Predict medical department for a clinical note.")
    parser.add_argument("--text", type=str, help="Clinical note text string")
    parser.add_argument("--file", type=str, help="Path to text file containing clinical note")
    parser.add_argument("--top_k", type=int, default=3, help="Number of ranked departments to return")
    parser.add_argument("--model", type=str, default=str(DEFAULT_MODEL_PATH), help="Path to serialized model")

    args = parser.parse_args()

    if args.file:
        note_text = Path(args.file).read_text(encoding="utf-8")
    elif args.text:
        note_text = args.text
    else:
        print("Enter clinical note text (Press Ctrl+D or Ctrl+Z on Windows then Enter to submit):")
        note_text = sys.stdin.read()

    prediction = predict(note_text, top_k=args.top_k, model_path=args.model)
    print("\n--- CLINICAL PREDICTION RESULT ---")
    print(json.dumps(prediction, indent=2))


if __name__ == "__main__":
    main()
