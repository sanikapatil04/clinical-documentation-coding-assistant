"""Regression tests for ICD-10 recommendation grounding and specificity."""
from app.services.coding_service import coding_service
from app.services.ner_service import ner_service
from app.services.negation_service import negation_service


def analyze(text):
    ents = ner_service.extract_entities(text)
    return negation_service.contextualize_entities(text, ents)


def codes_for(text, dept="Orthopedics"):
    ents = analyze(text)
    return coding_service.recommend_codes(text, dept, ents)


def test_meniscal_injury_never_triggers_mi():
    s = "Right knee pain and swelling. Possible meniscal injury on exam. No fever, numbness, or tingling reported."
    codes = codes_for(s)
    assert not any(c["icd_code"] == "I21.9" for c in codes), "MI code suggested for orthopedic note"


def test_mild_swelling_never_triggers_mi():
    s = "Mild swelling of the right knee after a fall. Denies chest pain."
    codes = codes_for(s)
    assert not any(c["icd_code"] == "I21.9" for c in codes)


def test_negative_history_mi_no_positive_recommendation():
    s = "No previous history of myocardial infarction documented. Patient has knee pain."
    codes = codes_for(s, dept="Orthopedics")
    assert not any(c["icd_code"] == "I21.9" for c in codes)


def test_ortho_note_gets_no_mi():
    s = "Orthopedic consultation for right knee pain and swelling. Tenderness to palpation. Difficulty bearing weight."
    codes = codes_for(s)
    assert not any(c["icd_code"].startswith("I21") for c in codes)


def test_no_left_sided_code_for_right_knee():
    s = "Right knee pain with possible meniscal tear. Orthopedic evaluation."
    codes = codes_for(s)
    for c in codes:
        assert "left" not in (c["description"] or "").lower() or "right" in (c["description"] or "").lower(), \
            f"{c['icd_code']} is left-sided but note documents right-sided findings"


def test_no_old_tear_without_entity_evidence():
    s = "Right knee pain and swelling after minor trauma. Possible meniscal injury."
    codes = codes_for(s)
    for c in codes:
        assert "old tear" not in (c["description"] or "").lower(), \
            f"{c['icd_code']} describes an old tear not documented in the note"


def test_every_recommendation_has_note_evidence():
    s = "Patient with chest tightness and elevated troponin. Take aspirin."
    codes = codes_for(s, dept="Cardiovascular / Pulmonary")
    for c in codes:
        ev = (c.get("evidence_text") or "").lower()
        assert "clinical evidence" in ev or "department concordance" in ev


def test_suspected_condition_excluded_from_coding():
    s = "Review the right knee MRI to investigate a possible meniscal injury. Patient has knee pain."
    ents = analyze(s)
    suspected = [e for e in ents if e.get("context_type") == "suspected"]
    assert suspected, "meniscal injury should be suspected"
    codes = coding_service.recommend_codes(s, "Orthopedics", ents)
    for c in codes:
        assert "old tear" not in (c["description"] or "").lower()
        assert "meniscus" not in (c["description"] or "").lower() or "meniscal injury" not in (c.get("evidence_text") or "")


def test_suspected_entity_not_used_for_coding():
    s = "Possible pneumonia under evaluation. Patient has fever."
    ents = analyze(s)
    suspected = [e for e in ents if e.get("context_type") == "suspected"]
    assert suspected, "expected suspected context for 'possible pneumonia'"
    codes = coding_service.recommend_codes(s, "Cardiovascular / Pulmonary", ents)
    assert not any("pneumonia" in (c["description"] or "").lower() or c["icd_code"] == "J18.9" for c in codes)
