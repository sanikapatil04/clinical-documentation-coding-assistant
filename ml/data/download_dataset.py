"""
Dataset Download and Provenance Tracking Module
Clinical Documentation & Medical Coding Assistant

Downloads the MTSamples clinical transcription dataset from verified open-access
research mirrors and logs complete provenance metadata, licensing terms, and
academic disclaimers.
"""

import os
import sys
import json
import hashlib
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DATA_DIR = BASE_DIR / "ml" / "data" / "raw"
DATASET_PATH = RAW_DATA_DIR / "mtsamples.csv"
METADATA_PATH = RAW_DATA_DIR / "metadata.json"

# Remote URLs
PRIMARY_URL = "https://raw.githubusercontent.com/singla007/MTSamples/master/mtsamples.csv"
BACKUP_URL = "https://huggingface.co/datasets/harishnair04/mtsamples/raw/main/mtsamples.csv"

# Dataset Provenance Metadata
DATASET_PROVENANCE = {
    "dataset_name": "MTSamples Medical Transcription Dataset",
    "original_publisher": "MTSamples (mtsamples.com)",
    "description": "Collection of anonymized sample medical transcription reports categorized by medical specialty, commonly used in clinical NLP research and benchmarking.",
    "license": "Public Domain / Sample Clinical Transcriptions for Educational and NLP Research",
    "academic_disclaimer": "Academic decision-support prototype. Contains sample transcription notes only; contains NO Protected Health Information (PHI) and is NOT a diagnostic system.",
    "primary_source_url": PRIMARY_URL,
    "backup_source_url": BACKUP_URL,
    "limitations": [
        "Sample transcribed notes collected across varied healthcare providers and clinical documentation styles.",
        "Significant class imbalance across specialties.",
        "Transcriptions may reflect regional or institutional documentation idioms.",
        "Synthetic and sample notes must not be used as gold-standard clinical diagnoses."
    ]
}


def compute_sha256(file_path: Path) -> str:
    """Compute SHA-256 checksum of a file."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def download_dataset(force_download: bool = False) -> Path:
    """
    Download the dataset to ml/data/raw/mtsamples.csv if not already present.
    Creates provenance metadata.json.
    """
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    if DATASET_PATH.exists() and not force_download:
        print(f"Dataset already exists at {DATASET_PATH} ({DATASET_PATH.stat().st_size:,} bytes). Skipping download.")
        return DATASET_PATH

    print(f"Downloading MTSamples dataset from: {PRIMARY_URL}...")
    headers = {"User-Agent": "ClinicalDocAssistant-Researcher/1.0"}
    
    downloaded = False
    for url in [PRIMARY_URL, BACKUP_URL]:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=60) as response, open(DATASET_PATH, "wb") as out_file:
                chunk_size = 65536
                while True:
                    chunk = response.read(chunk_size)
                    if not chunk:
                        break
                    out_file.write(chunk)
            print(f"Successfully downloaded dataset from {url} ({DATASET_PATH.stat().st_size:,} bytes).")
            downloaded = True
            break
        except Exception as e:
            print(f"Warning: Failed downloading from {url}: {e}")

    if not downloaded:
        raise RuntimeError("Failed to download MTSamples dataset from all available sources.")

    # Record provenance metadata
    file_size = DATASET_PATH.stat().st_size
    checksum = compute_sha256(DATASET_PATH)

    metadata = {
        **DATASET_PROVENANCE,
        "download_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "file_name": DATASET_PATH.name,
        "file_size_bytes": file_size,
        "sha256_checksum": checksum
    }

    with open(METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print(f"Provenance metadata written to {METADATA_PATH}")
    return DATASET_PATH


if __name__ == "__main__":
    download_dataset()
