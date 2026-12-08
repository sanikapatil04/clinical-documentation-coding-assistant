"""
Clinical Named Entity Recognition (NER) Service
Clinical Documentation & Medical Coding Assistant

Extracts structured medical entities (symptoms, conditions, medications,
anatomical sites, procedures) from clinical notes with character offsets.
"""

import re
from typing import List, Dict, Any

# Clinical Lexicons curated from standard clinical terminologies (SNOMED-CT / RxNorm concepts)
CLINICAL_LEXICONS = {
    "symptom": [
        "chest pain", "chest tightness", "chest pressure", "shortness of breath", "dyspnea",
        "palpitations", "syncope", "diaphoresis", "cough", "hemoptysis", "fever", "chills",
        "blood in sputum", "coughing up blood", "coughing blood", "blood-tinged sputum", "cyanosis",
        "nausea", "vomiting", "diarrhea", "abdominal pain", "cramping", "heartburn", "pyrosis",
        "headache", "photophobia", "dizziness", "vertigo", "fatigue", "malaise",
        "joint pain", "arthralgia", "swelling", "edema", "stiffness", "numbness", "paresthesia",
        "weakness", "urinary hesitancy", "dysuria", "hematuria", "flank pain", "ear pain",
        "hearing loss", "tinnitus", "ocular discharge", "eye redness", "blurry vision", "sore throat",
        "wheezing", "wheeze", "crackles", "respiratory distress", "tingling", "numbness",
        "tenderness", "joint tenderness", "calf tenderness", "difficulty bearing weight",
        "unable to bear weight", "weight-bearing pain", "ankle pain", "knee pain",
        "locking", "catching", "instability", "redness", "open wound", "wound",
        "skin breakdown", "drainage", "deformity", "instability", "give way"
    ],
    "condition": [
        "coronary artery disease", "atherosclerosis", "myocardial infarction", "heart failure",
        "hypertension", "hyperlipidemia", "atrial fibrillation", "type 2 diabetes", "t2dm",
        "type 1 diabetes", "diabetic ketoacidosis", "copd", "chronic bronchitis", "emphysema",
        "asthma", "pneumonia", "pulmonary embolism", "deep vein thrombosis", "meniscal tear",
        "osteoarthritis", "rheumatoid arthritis", "gout", "sciatica", "lumbar radiculopathy",
        "carpal tunnel syndrome", "gastroenteritis", "colitis", "crohn's disease", "gerd",
        "peptic ulcer", "cholecystitis", "appendicitis", "diverticulitis", "stroke", "cva",
        "transient ischemic attack", "tia", "epilepsy", "seizure disorder", "multiple sclerosis", "migraine",
        "benign prostatic hyperplasia", "bph", "chronic kidney disease", "ckd", "renal failure",
        "carcinoma", "adenocarcinoma", "melanoma", "lymphoma", "leukemia", "sinusitis", "otitis media",
        "conjunctivitis", "cataract", "glaucoma", "hypothyroidism", "hyperthyroidism",
        "ankle sprain", "sprain", "meniscal injury", "meniscus tear", "knee injury",
        "seasonal allergies", "allergic rhinitis", "allergies", "allergy",
        "ligament sprain", "tendinitis", "bursitis", "fracture", "dislocation"
    ],
    "medication": [
        "aspirin", "clopidogrel", "plavix", "heparin", "warfarin", "coumadin", "eliquis", "apixaban",
        "atorvastatin", "lipitor", "simvastatin", "rosuvastatin", "metoprolol", "carvedilol", "atenolol",
        "lisinopril", "losartan", "amlodipine", "hydrochlorothiazide", "furosemide", "lasix",
        "metformin", "glipizide", "insulin", "empagliflozin", "jardiance", "semaglutide", "ozempic",
        "albuterol", "fluticasone", "prednisone", "methylprednisolone", "ibuprofen", "naproxen",
        "celecoxib", "acetaminophen", "tylenol", "tramadol", "morphine", "oxycodone", "gabapentin",
        "pregabalin", "omeprazole", "pantoprazole", "amoxicillin", "azithromycin", "ciprofloxacin",
        "doxycycline", "cephalexin", "levothyroxine", "synthroid", "sertraline", "escitalopram",
        "antihistamine", "antihistamines", "antihist medication", "antihist"
    ],
    "anatomy": [
        "chest", "substernal", "anterior chest wall", "heart", "coronary artery", "myocardium",
        "left anterior descending", "circumflex", "aorta", "left shoulder", "left arm", "neck",
        "jaw", "lung", "lungs", "bronchial", "pleura", "abdomen", "epigastrium", "right lower quadrant",
        "left lower quadrant", "right upper quadrant", "stomach", "colon", "gallbladder", "appendix",
        "liver", "pancreas", "kidney", "renal", "ureter", "bladder", "prostate", "knee", "left knee",
        "right knee", "medial meniscus", "lateral meniscus", "patella", "hip", "spine", "lumbar spine",
        "cervical spine", "head", "brain", "cerebral", "eye", "eyes", "cornea", "retina", "ear",
        "ears", "tympanic membrane", "sinus", "maxillary sinus", "throat", "pharynx", "breast",
        "ankle", "right ankle", "left ankle", "right knee", "left knee", "shin", "calf", "heel"
    ],
    "procedure": [
        "cardiac catheterization", "coronary angiography", "angioplasty", "percutaneous coronary intervention",
        "coronary artery bypass graft", "cabg", "echocardiogram", "ekg", "electrocardiogram", "arthroscopy",
        "meniscectomy", "total knee replacement", "total hip arthroplasty", "appendectomy", "cholecystectomy",
        "colonoscopy", "endoscopy", "egd", "biopsy", "mri", "ct scan", "computed tomography", "x-ray",
        "ultrasound", "debridement", "incision and drainage", "lumbar puncture", "hemodialysis", "intubation"
    ]
}


class ClinicalNERService:
    """Extracts medical named entities with token boundaries and character offsets."""

    def __init__(self):
        # Compile case-insensitive search patterns for each category
        self.compiled_patterns = {}
        for category, terms in CLINICAL_LEXICONS.items():
            # Sort terms descending by length so multi-word terms take precedence
            sorted_terms = sorted(terms, key=len, reverse=True)
            escaped_terms = [re.escape(t) for t in sorted_terms]
            regex_pattern = re.compile(r"\b(" + "|".join(escaped_terms) + r")\b", re.IGNORECASE)
            self.compiled_patterns[category] = regex_pattern

    def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """
        Extracts entities from the text, returning text, category, character span, and context.
        """
        if not isinstance(text, str) or not text.strip():
            return []

        entities = []
        occupied_spans = set()

        for category, pattern in self.compiled_patterns.items():
            for match in pattern.finditer(text):
                start, end = match.span()
                # Check for overlap with existing longer spans
                if any(start < o_end and end > o_start for o_start, o_end in occupied_spans):
                    continue

                entity_text = match.group()
                occupied_spans.add((start, end))

                entities.append({
                    "text": entity_text,
                    "normalized": entity_text.lower(),
                    "category": category,
                    "start_char": start,
                    "end_char": end,
                })

        # Normalize case and deduplicate identical entities (same normalized
        # text + category). The first occurrence keeps its evidence span;
        # later occurrences are recorded as additional evidence spans.
        seen = {}
        deduped = []
        for ent in entities:
            key = (ent["normalized"], ent["category"])
            if key in seen:
                seen[key]["occurrence_count"] = seen[key].get("occurrence_count", 1) + 1
                seen[key].setdefault("additional_spans", []).append(
                    {"start_char": ent["start_char"], "end_char": ent["end_char"]}
                )
                continue
            ent["occurrence_count"] = 1
            seen[key] = ent
            deduped.append(ent)

        # Sort entities by order of appearance in note
        deduped.sort(key=lambda x: x["start_char"])
        return deduped


# Singleton instance
ner_service = ClinicalNERService()
