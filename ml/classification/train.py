"""
Supervised Training Pipeline for Medical Department Classification
Clinical Documentation & Medical Coding Assistant

Trains two distinct clinical NLP pipelines:
  1. Word-level TF-IDF (1,2) + Balanced Logistic Regression
  2. Combined Word (1,2) & Character (3,5) TF-IDF + Balanced Logistic Regression
Evaluates both on the held-out test split, persists trained pipelines, and saves
the champion model as baseline_model.joblib.
"""

import sys
import shutil
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from ml.classification.model_utils import (
    build_word_tfidf_pipeline,
    build_word_char_tfidf_pipeline,
    save_model
)
from ml.classification.evaluate import evaluate_pipeline, generate_comparison_report

TRAIN_DATA_PATH = BASE_DIR / "ml" / "data" / "processed" / "train.csv"
TEST_DATA_PATH = BASE_DIR / "ml" / "data" / "processed" / "test.csv"
MODELS_DIR = BASE_DIR / "ml" / "models"


def run_training() -> dict:
    """
    Executes training and evaluation for both models.
    """
    if not TRAIN_DATA_PATH.exists() or not TEST_DATA_PATH.exists():
        raise FileNotFoundError(
            f"Processed data files not found ({TRAIN_DATA_PATH}, {TEST_DATA_PATH}). "
            "Please run validate_dataset.py first."
        )

    print(f"Loading training data from {TRAIN_DATA_PATH}...")
    train_df = pd.read_csv(TRAIN_DATA_PATH)
    test_df = pd.read_csv(TEST_DATA_PATH)

    X_train = train_df["transcription"].tolist()
    y_train = train_df["target_department"].tolist()
    X_test = test_df["transcription"].tolist()
    y_test = test_df["target_department"].tolist()

    classes = sorted(list(set(y_train)))
    print(f"Training samples: {len(X_train):,}")
    print(f"Testing samples:  {len(X_test):,}")
    print(f"Number of classes: {len(classes)} ({', '.join(classes[:5])}...)")

    results = []

    # ==============================================================
    # 1. MODEL 1: Word-level TF-IDF + Logistic Regression
    # ==============================================================
    print("\n" + "="*60)
    print("Training Model 1: Word-level TF-IDF + Logistic Regression...")
    print("="*60)
    pipe_word = build_word_tfidf_pipeline(random_state=42)
    pipe_word.fit(X_train, y_train)

    eval_word = evaluate_pipeline(
        pipeline=pipe_word,
        X_test=X_test,
        y_test=y_test,
        model_name="Word TF-IDF + Logistic Regression",
        classes=classes
    )
    save_model(
        pipeline=pipe_word,
        model_filename="word_tfidf_logreg.joblib",
        metadata={
            "model_type": "Word TF-IDF + Logistic Regression",
            "metrics": eval_word["metrics"],
            "classes": classes,
            "train_samples": len(X_train),
            "test_samples": len(X_test)
        }
    )
    results.append(eval_word)
    print(f"Model 1 Test Accuracy: {eval_word['metrics']['accuracy'] * 100:.2f}% | Macro F1: {eval_word['metrics']['macro_f1']:.4f}")

    # ==============================================================
    # 2. MODEL 2: Combined Word & Char TF-IDF + Logistic Regression
    # ==============================================================
    print("\n" + "="*60)
    print("Training Model 2: Combined Word + Char TF-IDF + Logistic Regression...")
    print("="*60)
    pipe_word_char = build_word_char_tfidf_pipeline(random_state=42)
    pipe_word_char.fit(X_train, y_train)

    eval_word_char = evaluate_pipeline(
        pipeline=pipe_word_char,
        X_test=X_test,
        y_test=y_test,
        model_name="Combined Word & Char TF-IDF + Logistic Regression",
        classes=classes
    )
    save_model(
        pipeline=pipe_word_char,
        model_filename="word_char_tfidf_logreg.joblib",
        metadata={
            "model_type": "Combined Word & Char TF-IDF + Logistic Regression",
            "metrics": eval_word_char["metrics"],
            "classes": classes,
            "train_samples": len(X_train),
            "test_samples": len(X_test)
        }
    )
    results.append(eval_word_char)
    print(f"Model 2 Test Accuracy: {eval_word_char['metrics']['accuracy'] * 100:.2f}% | Macro F1: {eval_word_char['metrics']['macro_f1']:.4f}")

    # ==============================================================
    # 3. Champion Selection & baseline_model.joblib Deployment
    # ==============================================================
    champion_res = max(results, key=lambda r: r["metrics"]["macro_f1"])
    champion_filename = (
        "word_char_tfidf_logreg.joblib"
        if champion_res["model_name"] == "Combined Word & Char TF-IDF + Logistic Regression"
        else "word_tfidf_logreg.joblib"
    )

    baseline_target = MODELS_DIR / "baseline_model.joblib"
    shutil.copyfile(MODELS_DIR / champion_filename, baseline_target)
    print(f"\nChampion Model: {champion_res['model_name']}")
    print(f"Copied champion to {baseline_target} for production/API inference (MODEL_PATH).")

    # ==============================================================
    # 4. Generate Comparative Benchmark Report
    # ==============================================================
    generate_comparison_report(results)

    return {
        "champion_model": champion_res["model_name"],
        "champion_macro_f1": champion_res["metrics"]["macro_f1"],
        "champion_accuracy": champion_res["metrics"]["accuracy"],
        "results": results
    }


if __name__ == "__main__":
    run_training()
