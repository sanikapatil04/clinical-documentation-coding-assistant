"""
Model Evaluation and Metrics Reporting Module
Clinical Documentation & Medical Coding Assistant

Computes comprehensive classification metrics (accuracy, macro/micro/weighted
precision, recall, F1, per-class breakdown, confusion matrix) and generates
side-by-side comparative analysis between NLP pipelines.
"""

import sys
import json
from pathlib import Path
from typing import Dict, Any, List
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    classification_report,
    confusion_matrix
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = BASE_DIR / "ml" / "evaluation" / "results"


def evaluate_pipeline(
    pipeline,
    X_test: List[str],
    y_test: List[str],
    model_name: str,
    classes: List[str] = None
) -> Dict[str, Any]:
    """
    Evaluates a fitted pipeline on test notes and computes all clinical metrics.
    """
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    y_pred = pipeline.predict(X_test)
    y_true = list(y_test)

    if classes is None:
        classes = sorted(list(set(y_true).union(set(y_pred))))

    # Aggregate scores
    acc = float(accuracy_score(y_true, y_pred))
    p_macro, r_macro, f1_macro, _ = precision_recall_fscore_support(y_true, y_pred, average="macro", zero_division=0)
    p_weight, r_weight, f1_weight, _ = precision_recall_fscore_support(y_true, y_pred, average="weighted", zero_division=0)

    # Per-class metrics
    p_per, r_per, f1_per, sup_per = precision_recall_fscore_support(y_true, y_pred, labels=classes, zero_division=0)
    per_class = {
        cls_name: {
            "precision": float(round(p_per[i], 4)),
            "recall": float(round(r_per[i], 4)),
            "f1_score": float(round(f1_per[i], 4)),
            "support": int(sup_per[i])
        }
        for i, cls_name in enumerate(classes)
    }

    # Confusion Matrix
    cm = confusion_matrix(y_true, y_pred, labels=classes)
    cm_dict = {
        "labels": classes,
        "matrix": cm.tolist()
    }

    # Text report
    clf_report_str = classification_report(y_true, y_pred, labels=classes, zero_division=0)

    eval_result = {
        "model_name": model_name,
        "test_sample_count": len(y_test),
        "num_classes": len(classes),
        "metrics": {
            "accuracy": float(round(acc, 4)),
            "macro_precision": float(round(p_macro, 4)),
            "macro_recall": float(round(r_macro, 4)),
            "macro_f1": float(round(f1_macro, 4)),
            "weighted_precision": float(round(p_weight, 4)),
            "weighted_recall": float(round(r_weight, 4)),
            "weighted_f1": float(round(f1_weight, 4))
        },
        "per_class_metrics": per_class,
        "confusion_matrix": cm_dict,
        "classification_report_text": clf_report_str
    }

    # Save individual evaluation result
    safe_name = model_name.lower().replace(" ", "_").replace("+", "plus")
    out_json = RESULTS_DIR / f"{safe_name}_evaluation.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(eval_result, f, indent=2)

    return eval_result


def generate_comparison_report(results: List[Dict[str, Any]]) -> str:
    """
    Generates and saves a markdown side-by-side comparison report between multiple evaluated models.
    """
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    comparison_file = RESULTS_DIR / "model_comparison_report.md"

    md_lines = [
        "# Medical Department Classification Model Comparison",
        "",
        "## 1. Overall Performance Benchmark",
        "",
        "| Metric | " + " | ".join(r["model_name"] for r in results) + " |",
        "| :--- | " + " | ".join(":---:" for _ in results) + " |"
    ]

    metrics_keys = [
        ("Accuracy", "accuracy"),
        ("Macro F1-Score", "macro_f1"),
        ("Macro Precision", "macro_precision"),
        ("Macro Recall", "macro_recall"),
        ("Weighted F1-Score", "weighted_f1"),
        ("Weighted Precision", "weighted_precision"),
        ("Weighted Recall", "weighted_recall")
    ]

    for label, key in metrics_keys:
        row = f"| **{label}** | " + " | ".join(f"{r['metrics'][key]:.4f}" for r in results) + " |"
        md_lines.append(row)

    md_lines.extend([
        "",
        "## 2. Per-Class F1-Score Breakdown",
        ""
    ])

    all_classes = results[0]["confusion_matrix"]["labels"]
    md_lines.append("| Department | " + " | ".join(r["model_name"] for r in results) + " | Support |")
    md_lines.append("| :--- | " + " | ".join(":---:" for _ in results) + " | :---: |")

    for cls in all_classes:
        support = results[0]["per_class_metrics"][cls]["support"]
        f1_vals = [f"{r['per_class_metrics'][cls]['f1_score']:.4f}" for r in results]
        md_lines.append(f"| **{cls}** | " + " | ".join(f1_vals) + f" | {support} |")

    # Determine champion
    champion = max(results, key=lambda x: x["metrics"]["macro_f1"])
    md_lines.extend([
        "",
        "## 3. Champion Model Selection",
        "",
        f"**Champion**: `{champion['model_name']}` with Macro F1 of **{champion['metrics']['macro_f1']:.4f}** and Accuracy of **{champion['metrics']['accuracy']*100:.2f}%**.",
        "",
        "Character n-grams provide subword morphological context for Latinate medical prefixes/suffixes (e.g., *nephro-*, *-ectomy*, *-itis*, *cardio-*), augmenting vocabulary overlap when distinct clinical subspecialties share terms."
    ])

    report_text = "\n".join(md_lines)
    with open(comparison_file, "w", encoding="utf-8") as f:
        f.write(report_text)

    print(f"\nModel comparison report saved to: {comparison_file}")
    return report_text
