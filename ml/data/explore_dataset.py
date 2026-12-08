"""
Dataset Exploration Module
Clinical Documentation & Medical Coding Assistant

Analyzes MTSamples clinical dataset structure, completeness, text length metrics,
class imbalance across specialties, and duplicate records.
"""

import sys
import json
from pathlib import Path
import pandas as pd
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DATA_PATH = BASE_DIR / "ml" / "data" / "raw" / "mtsamples.csv"
REPORT_PATH = BASE_DIR / "ml" / "data" / "dataset_exploration_report.json"


def explore_dataset(csv_path: Path = RAW_DATA_PATH) -> dict:
    """
    Run exploratory data analysis on the raw dataset.
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"Raw dataset not found at {csv_path}. Please run download_dataset.py first.")

    print(f"Loading raw dataset from {csv_path}...")
    df = pd.read_csv(csv_path)

    total_records = len(df)
    columns = list(df.columns)
    print(f"Total records: {total_records:,}")
    print(f"Columns: {columns}")

    # Missing value analysis
    missing_counts = df.isnull().sum().to_dict()
    missing_percentages = (df.isnull().sum() / total_records * 100).round(2).to_dict()

    # Transcription column checks
    transcription_col = "transcription" if "transcription" in df.columns else None
    specialty_col = "medical_specialty" if "medical_specialty" in df.columns else None

    # Duplicates
    exact_duplicates = int(df.duplicated().sum())
    transcription_duplicates = int(df[transcription_col].dropna().duplicated().sum()) if transcription_col else 0

    # Text length metrics (character and word count)
    text_metrics = {}
    if transcription_col:
        valid_texts = df[transcription_col].dropna().astype(str)
        char_lengths = valid_texts.str.len()
        word_counts = valid_texts.str.split().str.len()

        text_metrics = {
            "valid_transcription_count": int(len(valid_texts)),
            "char_length": {
                "min": int(char_lengths.min()),
                "p25": float(char_lengths.quantile(0.25)),
                "median": float(char_lengths.median()),
                "mean": float(round(char_lengths.mean(), 1)),
                "p75": float(char_lengths.quantile(0.75)),
                "p95": float(char_lengths.quantile(0.95)),
                "max": int(char_lengths.max()),
                "std": float(round(char_lengths.std(), 1)),
            },
            "word_count": {
                "min": int(word_counts.min()),
                "p25": float(word_counts.quantile(0.25)),
                "median": float(word_counts.median()),
                "mean": float(round(word_counts.mean(), 1)),
                "p75": float(word_counts.quantile(0.75)),
                "p95": float(word_counts.quantile(0.95)),
                "max": int(word_counts.max()),
                "std": float(round(word_counts.std(), 1)),
            }
        }

    # Specialty distribution & class imbalance
    specialty_distribution = {}
    imbalance_ratio = 1.0
    if specialty_col:
        # Strip whitespace from specialty labels
        cleaned_specialties = df[specialty_col].astype(str).str.strip()
        val_counts = cleaned_specialties.value_counts()
        specialty_distribution = {
            k: {
                "count": int(v),
                "percentage": float(round(v / total_records * 100, 2))
            }
            for k, v in val_counts.items()
        }
        if len(val_counts) > 1:
            imbalance_ratio = float(round(val_counts.iloc[0] / val_counts.iloc[-1], 2))

    report = {
        "dataset_path": str(csv_path),
        "total_rows": total_records,
        "columns": columns,
        "missing_counts": missing_counts,
        "missing_percentages": missing_percentages,
        "exact_duplicates": exact_duplicates,
        "transcription_duplicates": transcription_duplicates,
        "unique_specialties_count": len(specialty_distribution),
        "class_imbalance_ratio_max_to_min": imbalance_ratio,
        "text_length_metrics": text_metrics,
        "specialties_distribution": specialty_distribution
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("\n--- DATASET EXPLORATION SUMMARY ---")
    print(f"Total Rows: {total_records:,}")
    print(f"Unique Medical Specialties: {len(specialty_distribution)}")
    print(f"Class Imbalance Ratio (Max / Min): {imbalance_ratio}:1")
    if text_metrics:
        wc = text_metrics['word_count']
        print(f"Word Count per Note -> Median: {wc['median']:.0f}, Mean: {wc['mean']:.1f}, Min: {wc['min']}, Max: {wc['max']:,}")
    print(f"\nTop 10 Specialties:")
    for i, (spec, data) in enumerate(list(specialty_distribution.items())[:10], 1):
        print(f"  {i}. {spec}: {data['count']} samples ({data['percentage']}%)")
    print(f"\nDetailed report saved to: {REPORT_PATH}")

    return report


if __name__ == "__main__":
    explore_dataset()
