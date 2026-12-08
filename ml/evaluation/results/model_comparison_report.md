# Medical Department Classification Model Comparison

## 1. Overall Performance Benchmark

| Metric | Word TF-IDF + Logistic Regression | Combined Word & Char TF-IDF + Logistic Regression |
| :--- | :---: | :---: |
| **Accuracy** | 0.7759 | 0.7901 |
| **Macro F1-Score** | 0.7763 | 0.7862 |
| **Macro Precision** | 0.8043 | 0.8037 |
| **Macro Recall** | 0.7616 | 0.7790 |
| **Weighted F1-Score** | 0.7842 | 0.7952 |
| **Weighted Precision** | 0.8065 | 0.8086 |
| **Weighted Recall** | 0.7759 | 0.7901 |

## 2. Per-Class F1-Score Breakdown

| Department | Word TF-IDF + Logistic Regression | Combined Word & Char TF-IDF + Logistic Regression | Support |
| :--- | :---: | :---: | :---: |
| **Cardiovascular / Pulmonary** | 0.8058 | 0.8194 | 74 |
| **ENT / Otolaryngology** | 0.8485 | 0.7879 | 18 |
| **Gastroenterology** | 0.8395 | 0.8235 | 43 |
| **General Medicine** | 0.6486 | 0.6667 | 60 |
| **Hematology / Oncology** | 0.5714 | 0.5714 | 15 |
| **Nephrology** | 0.7200 | 0.8148 | 13 |
| **Neurology** | 0.8393 | 0.8571 | 56 |
| **Obstetrics / Gynecology** | 0.8800 | 0.9231 | 28 |
| **Ophthalmology** | 1.0000 | 1.0000 | 16 |
| **Orthopedics** | 0.8148 | 0.8440 | 57 |
| **Surgery** | 0.5217 | 0.5532 | 19 |
| **Urology** | 0.8261 | 0.7727 | 25 |

## 3. Champion Model Selection

**Champion**: `Combined Word & Char TF-IDF + Logistic Regression` with Macro F1 of **0.7862** and Accuracy of **79.01%**.

Character n-grams provide subword morphological context for Latinate medical prefixes/suffixes (e.g., *nephro-*, *-ectomy*, *-itis*, *cardio-*), augmenting vocabulary overlap when distinct clinical subspecialties share terms.