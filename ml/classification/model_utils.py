"""
Model Utilities and Pipeline Definitions
Clinical Documentation & Medical Coding Assistant

Provides pipeline builders, serialization, and inference helpers for
medical department classification.
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, Any, Tuple, List
import joblib
import numpy as np
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# Ensure project root is available
BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from ml.preprocessing.text_preprocessor import ClinicalTextPreprocessor

MODELS_DIR = BASE_DIR / "ml" / "models"


def build_word_tfidf_pipeline(random_state: int = 42) -> Pipeline:
    """
    Model 1: Clinical Preprocessor + Word-level TF-IDF (1,2 n-grams) + Logistic Regression.
    Uses class_weight='balanced' to handle specialty distribution skew.
    """
    return Pipeline([
        ("preprocessor", ClinicalTextPreprocessor(
            lowercase=True,
            expand_abbreviations=True,
            preserve_negations=True,
            remove_stopwords=True
        )),
        ("tfidf_word", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=12000,
            sublinear_tf=True,
            min_df=2
        )),
        ("classifier", LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            C=1.5,
            solver="lbfgs",
            random_state=random_state
        ))
    ])


def build_word_char_tfidf_pipeline(random_state: int = 42) -> Pipeline:
    """
    Model 2: Clinical Preprocessor + Combined Word (1,2) and Character (3,5) TF-IDF + Logistic Regression.
    Character n-grams capture morphological subword patterns in medical jargon (e.g. -ectomy, cardio-).
    """
    union_features = FeatureUnion([
        ("word_features", TfidfVectorizer(
            ngram_range=(1, 2),
            analyzer="word",
            max_features=10000,
            sublinear_tf=True,
            min_df=2
        )),
        ("char_features", TfidfVectorizer(
            ngram_range=(3, 5),
            analyzer="char_wb",
            max_features=15000,
            sublinear_tf=True,
            min_df=3
        ))
    ])

    return Pipeline([
        ("preprocessor", ClinicalTextPreprocessor(
            lowercase=True,
            expand_abbreviations=True,
            preserve_negations=True,
            remove_stopwords=True
        )),
        ("features", union_features),
        ("classifier", LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            C=1.5,
            solver="lbfgs",
            random_state=random_state
        ))
    ])


def save_model(pipeline: Pipeline, model_filename: str, metadata: Dict[str, Any] = None) -> Path:
    """
    Serializes a fitted scikit-learn pipeline to disk.
    """
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = MODELS_DIR / model_filename
    
    payload = {
        "pipeline": pipeline,
        "metadata": metadata or {}
    }
    joblib.dump(payload, out_path, compress=3)
    print(f"Model saved to {out_path} ({out_path.stat().st_size:,} bytes)")
    return out_path


def load_model(model_path_or_name: str | Path) -> Tuple[Pipeline, Dict[str, Any]]:
    """
    Loads a serialized model pipeline and metadata from disk.
    """
    path = Path(model_path_or_name)
    if not path.is_absolute() and not path.exists():
        path = MODELS_DIR / model_path_or_name

    if not path.exists():
        raise FileNotFoundError(f"Model artifact not found at {path}")

    loaded = joblib.load(path)
    if isinstance(loaded, dict) and "pipeline" in loaded:
        return loaded["pipeline"], loaded.get("metadata", {})
    return loaded, {}


def predict_department(pipeline: Pipeline, note_text: str, top_k: int = 3) -> Dict[str, Any]:
    """
    Generates department prediction and top-k ranked probabilities for a single clinical note.
    """
    if not isinstance(note_text, str) or not note_text.strip():
        return {
            "predicted_department": "Unknown",
            "confidence": 0.0,
            "ranked_predictions": []
        }

    probs = pipeline.predict_proba([note_text])[0]
    classes = pipeline.classes_

    # Sort descending by probability
    ranked_indices = np.argsort(probs)[::-1]
    top_indices = ranked_indices[:top_k]

    ranked_predictions = [
        {
            "department": str(classes[idx]),
            "probability": float(round(probs[idx], 4)),
            "percentage": f"{probs[idx] * 100:.1f}%"
        }
        for idx in top_indices
    ]

    return {
        "predicted_department": str(classes[ranked_indices[0]]),
        "confidence": float(round(probs[ranked_indices[0]], 4)),
        "ranked_predictions": ranked_predictions
    }
