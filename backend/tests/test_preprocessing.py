import pytest
from ml.preprocessing.text_preprocessor import ClinicalTextPreprocessor, clean_clinical_text, extract_clinical_features


def test_lowercase_and_whitespace_normalization():
    raw = "   PATIENT    PRESENTS   WITH   ACUTE   CHEST   PAIN.   \n\n "
    cleaned = clean_clinical_text(raw)
    assert cleaned == "patient presents acute chest pain"


def test_negation_words_strictly_preserved():
    """
    Ensure critical clinical negation words are NOT removed by stopword filtering.
    """
    note = "Patient has no fever, not coughing, and denies shortness of breath without wheezing."
    cleaned = clean_clinical_text(note)
    
    # Critical negation terms must be present
    assert "no" in cleaned
    assert "not" in cleaned
    assert "denies" in cleaned
    assert "without" in cleaned


def test_medical_abbreviation_expansion():
    note = "65 y/o pt s/p CABG c/o shortness of breath, r/o MI, take aspirin daily p.r.n."
    cleaned = clean_clinical_text(note)
    
    assert "year_old" in cleaned
    assert "patient" in cleaned
    assert "status_post" in cleaned
    assert "complains_of" in cleaned
    assert "rule_out" in cleaned
    assert "as_needed" in cleaned


def test_dosage_and_decimal_preservation():
    note = "Administer 12.5 mg metoprolol tartrate and 0.5 ml epinephrine."
    cleaned = clean_clinical_text(note)
    
    assert "12.5" in cleaned
    assert "0.5" in cleaned
    assert "mg" in cleaned
    assert "ml" in cleaned


def test_clinical_feature_extraction():
    note = """
    HISTORY OF PRESENT ILLNESS:
    Patient is a 55-year-old male with no prior cardiac history.
    PHYSICAL EXAMINATION:
    BP 130/85, HR 72, denies chest pain.
    """
    features = extract_clinical_features(note)
    
    assert features["word_count"] > 10
    assert features["negation_term_count"] >= 2  # "no", "denies"
    assert features["section_header_count"] >= 2
    assert features["negation_density"] > 0
