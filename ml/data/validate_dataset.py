"""
Dataset Validation, Specialty Mapping & Stratified Splitting Module
Clinical Documentation & Medical Coding Assistant

Cleans raw clinical transcripts, maps source specialties to documented clinical
departments (while strictly preserving original labels), prevents duplicate
leakage, and produces reproducible, stratified train and test partitions.
"""

import sys
import json
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DATA_PATH = BASE_DIR / "ml" / "data" / "raw" / "mtsamples.csv"
PROCESSED_DIR = BASE_DIR / "ml" / "data" / "processed"
TRAIN_PATH = PROCESSED_DIR / "train.csv"
TEST_PATH = PROCESSED_DIR / "test.csv"
MAPPING_PATH = PROCESSED_DIR / "specialty_mapping.json"
SUMMARY_PATH = PROCESSED_DIR / "validation_summary.json"

# Generic procedural and document-type tags in MTSamples
GENERIC_TAGS = {
    "Surgery",
    "Consult - History and Phy.",
    "SOAP / Chart / Progress Notes",
    "Discharge Summary",
    "Office Notes",
    "Emergency Room Reports",
    "Letters"
}

# Standardized clinical department mappings
SPECIFIC_DEPARTMENT_MAPPING = {
    "Cardiovascular / Pulmonary": "Cardiovascular / Pulmonary",
    "Orthopedic": "Orthopedics",
    "Gastroenterology": "Gastroenterology",
    "Neurology": "Neurology",
    "Neurosurgery": "Neurology",
    "Obstetrics / Gynecology": "Obstetrics / Gynecology",
    "Urology": "Urology",
    "ENT - Otolaryngology": "ENT / Otolaryngology",
    "Ophthalmology": "Ophthalmology",
    "Hematology - Oncology": "Hematology / Oncology",
    "Nephrology": "Nephrology",
    "Pediatrics - Neonatal": "Pediatrics",
    "Psychiatry / Psychology": "Psychiatry",
    "Dermatology": "Dermatology",
    "Podiatry": "Orthopedics",
    "General Medicine": "General Medicine",
    "Radiology": "Radiology",
    "Pain Management": "Pain Management"
}


def resolve_clinical_department(tags: list[str]) -> str | None:
    """
    Resolves the primary clinical department from a list of specialty tags assigned
    to a unique clinical note.
    
    Clinical Rationale:
    In MTSamples, many notes carry a generic procedural tag ('Surgery' or 'Consult - History and Phy.')
    paired with an organ-system specialty (e.g. 'Cardiovascular / Pulmonary' or 'Orthopedic').
    Assigning the organ system identifies the true medical specialty/department while
    pure procedural notes without organ-system tags resolve to 'General Surgery' or 'General Medicine'.
    """
    # 1. Look for specific anatomical / organ-system specialties
    specific = [t for t in tags if t in SPECIFIC_DEPARTMENT_MAPPING]
    if specific:
        return SPECIFIC_DEPARTMENT_MAPPING[specific[0]]

    # 2. Pure procedural or general consult notes
    if "Surgery" in tags:
        return "Surgery"
    if "Consult - History and Phy." in tags or "General Medicine" in tags or "SOAP / Chart / Progress Notes" in tags:
        return "General Medicine"
    if "Radiology" in tags:
        return "Radiology"

    return None


def validate_and_prepare_dataset(min_words: int = 25, min_class_samples: int = 50, test_size: float = 0.2, random_state: int = 42) -> dict:
    """
    Cleans raw data, deduplicates transcripts, resolves primary clinical departments,
    and generates leak-free stratified train and test partitions.
    """
    if not RAW_DATA_PATH.exists():
        raise FileNotFoundError(f"Raw dataset not found at {RAW_DATA_PATH}. Run download_dataset.py first.")

    print(f"Loading raw dataset from {RAW_DATA_PATH}...")
    df_raw = pd.read_csv(RAW_DATA_PATH)
    initial_count = len(df_raw)

    # Filter null or blank transcriptions
    df_valid = df_raw.dropna(subset=["transcription"]).copy()
    df_valid["transcription"] = df_valid["transcription"].astype(str).str.strip()
    df_valid["medical_specialty"] = df_valid["medical_specialty"].astype(str).str.strip()
    
    # Filter short note fragments
    df_valid["word_count"] = df_valid["transcription"].str.split().str.len()
    df_valid = df_valid[df_valid["word_count"] >= min_words].copy()

    # Aggregate by unique transcription to eliminate duplicate leakage across tags
    grouped = df_valid.groupby("transcription").agg({
        "medical_specialty": lambda x: sorted(list(set(x))),
        "description": "first",
        "sample_name": "first",
        "word_count": "first"
    }).reset_index()

    # Assign primary target department and preserve all original specialty tags
    grouped["target_department"] = grouped["medical_specialty"].apply(resolve_clinical_department)
    grouped["original_specialty"] = grouped["medical_specialty"].apply(lambda tags: "; ".join(tags))

    # Drop unmapped or unsupported categories
    df_mapped = grouped.dropna(subset=["target_department"]).copy()

    # Filter classes with sufficient samples for robust stratified learning
    class_counts = df_mapped["target_department"].value_counts()
    active_departments = class_counts[class_counts >= min_class_samples].index.tolist()
    df_final = df_mapped[df_mapped["target_department"].isin(active_departments)].copy()

    # Order columns
    df_final = df_final[[
        "original_specialty",
        "target_department",
        "sample_name",
        "description",
        "transcription",
        "word_count"
    ]].reset_index(drop=True)

    # Perform stratified split (train: 80%, test: 20%)
    train_df, test_df = train_test_split(
        df_final,
        test_size=test_size,
        stratify=df_final["target_department"],
        random_state=random_state
    )

    # Critical sanity check: verify absolute zero leakage
    train_texts = set(train_df["transcription"])
    test_texts = set(test_df["transcription"])
    overlap = len(train_texts.intersection(test_texts))
    assert overlap == 0, f"Data leakage detected! {overlap} notes overlap."

    # Save to disk
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    train_df.to_csv(TRAIN_PATH, index=False)
    test_df.to_csv(TEST_PATH, index=False)

    mapping_info = {
        "mapping_rationale": "Organ-system specialty priority over generic procedural/documentation tags.",
        "active_departments": active_departments,
        "class_distribution_total": df_final["target_department"].value_counts().to_dict(),
        "class_distribution_train": train_df["target_department"].value_counts().to_dict(),
        "class_distribution_test": test_df["target_department"].value_counts().to_dict(),
    }
    with open(MAPPING_PATH, "w", encoding="utf-8") as f:
        json.dump(mapping_info, f, indent=2)

    summary = {
        "initial_raw_records": initial_count,
        "unique_valid_notes": len(grouped),
        "final_clean_records": len(df_final),
        "train_records": len(train_df),
        "test_records": len(test_df),
        "leakage_overlap_count": overlap,
        "num_target_departments": len(active_departments),
        "target_departments": active_departments,
        "train_file": str(TRAIN_PATH),
        "test_file": str(TEST_PATH)
    }

    with open(SUMMARY_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n--- DATASET VALIDATION & STRATIFIED SPLIT SUMMARY ---")
    print(f"Initial raw rows: {initial_count:,}")
    print(f"Unique clinical notes: {len(grouped):,}")
    print(f"Retained for active departments (>= {min_class_samples} samples): {len(df_final):,}")
    print(f"Train split: {len(train_df):,} samples ({100*(1-test_size):.0f}%)")
    print(f"Test split: {len(test_df):,} samples ({100*test_size:.0f}%)")
    print(f"Active clinical departments ({len(active_departments)} classes):")
    for dept in active_departments:
        tot = (df_final["target_department"] == dept).sum()
        tr = (train_df["target_department"] == dept).sum()
        te = (test_df["target_department"] == dept).sum()
        print(f"  - {dept:<32} Total: {tot:>4} | Train: {tr:>4} | Test: {te:>3}")
    print(f"Train/Test Overlap: {overlap} (Verified zero leakage)")

    return summary


if __name__ == "__main__":
    validate_and_prepare_dataset()
