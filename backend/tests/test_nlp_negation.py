"""Regression tests for negation scope, historical context, and NER dedup."""
from app.services.ner_service import ner_service
from app.services.negation_service import negation_service


def analyze(sentence):
    ents = ner_service.extract_entities(sentence)
    return negation_service.contextualize_entities(sentence, ents)


def by_text(annotated, text):
    return [e for e in annotated if e["text"].lower() == text.lower()]


def test_coordinated_negation_shared_scope():
    s = "No fever, cough, dizziness, or palpitations reported."
    a = analyze(s)
    for t in ["fever", "cough", "dizziness", "palpitations"]:
        matches = by_text(a, t)
        assert matches, f"{t} not extracted"
        assert all(e["context_type"] == "negated" and e["is_negated"] for e in matches), f"{t} not negated"


def test_denies_coordinated_list():
    s = "Denies chest pain, shortness of breath, and nausea."
    a = analyze(s)
    for t in ["chest pain", "shortness of breath", "nausea"]:
        matches = by_text(a, t)
        assert matches and all(e["is_negated"] for e in matches), f"{t} not negated"


def test_without_coordinated():
    s = "Without fever or cough."
    a = analyze(s)
    for t in ["fever", "cough"]:
        assert all(e["is_negated"] for e in by_text(a, t)), f"{t} not negated"


def test_no_evidence_of_list():
    s = "No evidence of edema or wheezing."
    a = analyze(s)
    for t in ["edema", "wheezing"]:
        matches = by_text(a, t)
        assert matches and all(e["is_negated"] for e in matches), f"{t} not negated"


def test_historical_condition():
    s = "She has a known history of hypertension."
    a = analyze(s)
    htn = by_text(a, "hypertension")
    assert htn and all(e["context_type"] == "historical" and not e["is_negated"] for e in htn)


def test_negative_history_not_positive():
    s = "No previous history of myocardial infarction documented."
    a = analyze(s)
    mi = by_text(a, "myocardial infarction")
    assert mi, "MI not extracted"
    assert all(e["is_negated"] or e["context_type"] != "positive" for e in mi)
    assert all(not e["context_type"] == "positive" or e["is_negated"] for e in mi)


def test_negation_does_not_leak_past_but():
    s = "No chest pain, but shortness of breath is present."
    a = analyze(s)
    assert all(e["is_negated"] for e in by_text(a, "chest pain"))
    sob = by_text(a, "shortness of breath")
    assert sob and all(not e["is_negated"] and e["context_type"] == "positive" for e in sob)


def test_history_plus_current_negation():
    s = "History of asthma, currently denies wheezing."
    a = analyze(s)
    assert all(e["context_type"] == "historical" for e in by_text(a, "asthma"))
    wh = by_text(a, "wheezing")
    assert wh and all(e["is_negated"] for e in wh)


def test_positive_findings_unaffected():
    s = "Patient reports fever and cough."
    a = analyze(s)
    for t in ["fever", "cough"]:
        assert all(not e["is_negated"] and e["context_type"] == "positive" for e in by_text(a, t))


def test_no_evidence_pneumonia_respiratory_distress():
    s = "No evidence of pneumonia or respiratory distress."
    a = analyze(s)
    assert all(e["is_negated"] for e in by_text(a, "pneumonia"))
    rd = by_text(a, "respiratory distress")
    assert rd and all(e["is_negated"] for e in rd)


def test_dedupe_case_and_repeats():
    s = "Patient has hypertension. Heart rate noted. heart sounds clear. Hypertension again noted."
    ents = ner_service.extract_entities(s)
    hearts = [e for e in ents if e["text"].lower() == "heart" and e["category"] == "anatomy"]
    htn = [e for e in ents if e["text"].lower() == "hypertension"]
    assert len(hearts) == 1, f"expected 1 heart entity, got {len(hearts)}"
    assert len(htn) == 1, f"expected 1 hypertension entity, got {len(htn)}"
    assert htn[0].get("occurrence_count") == 2


def test_hpi_header_not_historical():
    s = "HISTORY OF PRESENT ILLNESS: 58-year-old female with chest tightness."
    a = analyze(s)
    ct = by_text(a, "chest tightness")
    assert ct and all(e["context_type"] == "positive" for e in ct)


def test_coordinated_negation_tingling():
    s = "No fever, numbness, or tingling reported."
    a = analyze(s)
    for t in ["fever", "numbness", "tingling"]:
        matches = by_text(a, t)
        assert matches and all(e["is_negated"] for e in matches), f"{t} not negated"


def test_denies_cough_fever_chest_pain():
    s = "Denies cough, fever, and chest pain."
    a = analyze(s)
    for t in ["cough", "fever", "chest pain"]:
        assert all(e["is_negated"] for e in by_text(a, t)), f"{t} not negated"


def test_no_evidence_swelling_tenderness():
    s = "No evidence of swelling or tenderness."
    a = analyze(s)
    for t in ["swelling", "tenderness"]:
        matches = by_text(a, t)
        assert matches and all(e["is_negated"] for e in matches), f"{t} not negated"


def test_no_previous_history_mi_negated():
    s = "No previous history of myocardial infarction."
    a = analyze(s)
    mi = by_text(a, "myocardial infarction")
    assert mi and all(e["is_negated"] for e in mi)


def test_positive_after_negated_clause():
    s = "No fever or cough. Patient reports chest pain and nausea."
    a = analyze(s)
    assert all(e["is_negated"] for e in by_text(a, "fever"))
    assert all(e["is_negated"] for e in by_text(a, "cough"))
    for t in ["chest pain", "nausea"]:
        assert all(not e["is_negated"] and e["context_type"] == "positive" for e in by_text(a, t)), f"{t} wrongly affected"


def test_previous_history_ankle_sprain():
    s = "He has a previous history of a minor ankle sprain."
    a = analyze(s)
    sp = by_text(a, "ankle sprain")
    assert sp and all(e["context_type"] == "historical" for e in sp), "ankle sprain not historical"


def test_suspected_meniscal_injury():
    s = "Review the right knee MRI to investigate a possible meniscal injury."
    a = analyze(s)
    mi = by_text(a, "meniscal injury")
    assert mi and all(e["context_type"] == "suspected" and not e["is_negated"] for e in mi)


def test_negated_redness_open_wound_calf_tenderness():
    s = "No redness, open wound, or calf tenderness is observed."
    a = analyze(s)
    for t in ["redness", "open wound", "calf tenderness"]:
        matches = by_text(a, t)
        assert matches and all(e["is_negated"] for e in matches), f"{t} not negated"


def test_anatomy_no_nested_duplicate():
    s = "Review the right knee MRI. Right knee is stable."
    ents = ner_service.extract_entities(s)
    # 'knee' inside 'right knee' must not be separately extracted at same span
    for e in ents:
        if e["text"].lower() == "right knee":
            for o in ents:
                if o is not e and o["text"].lower() == "knee" and e["start_char"] <= o["start_char"] < e["end_char"]:
                    raise AssertionError("nested 'knee' extracted inside 'right knee'")
    # separate later mention of knee may still exist legitimately


def test_negation_scope_reset_by_verb():
    s = "Patient has no known drug allergies, reports fever."
    a = analyze(s)
    fever = by_text(a, "fever")
    assert fever and all(not e["is_negated"] for e in fever), "fever wrongly negated across clause reset"
