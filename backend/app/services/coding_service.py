"""
ICD-10 Recommendation Engine Service
Clinical Documentation & Medical Coding Assistant

Ranks official ICD-10-CM codes for human clinician review based on
predicted medical departments, positive extracted entities, and textual evidence.
"""

import re
from typing import List, Dict, Any
from backend.app.models.database import db


def _contains_phrase(haystack: str, needle: str) -> bool:
    """Whole-word/phrase containment — prevents 'mi' matching inside 'minor'."""
    return re.search(r"(?<![a-z0-9])" + re.escape(needle.lower()) + r"(?![a-z0-9])", haystack.lower()) is not None


def _fuzzy_token_match(entity: str, target: str) -> bool:
    """
    Matches morphological variants (e.g. entity 'meniscus tear' vs keyword
    'meniscal tear') via shared token prefixes of >=6 chars. Requires at least
    one shared significant token so unrelated terms never match.
    """
    ent_tokens = [t for t in re.split(r"[^a-z0-9]+", entity.lower()) if len(t) >= 4]
    tgt_tokens = [t for t in re.split(r"[^a-z0-9]+", target.lower()) if len(t) >= 4]
    shared = 0
    for et in ent_tokens:
        for tt in tgt_tokens:
            if et == tt or (len(et) >= 6 and len(tt) >= 6 and et[:6] == tt[:6]):
                shared += 1
                break
    # Require >=2 shared significant tokens so generic words like 'pain' alone
    # cannot create a false entity-keyword match.
    return shared >= 2


class MedicalCodingService:
    """Generates evidence-backed ICD-10 suggestions from verified directory."""

    def recommend_codes(
        self,
        note_text: str,
        predicted_department: str,
        entities: List[Dict[str, Any]],
        top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Ranks top-k ICD-10 codes based on active positive clinical entities and predicted department.
        Filters out negated, suspected, and unsupported findings so ruled-out or
        unconfirmed conditions are not coded.
        """
        if not note_text:
            return []

        # Filter strictly for active confirmed positive clinical entities.
        # Negated, suspected/differential, and historical findings must not drive primary recommendations.
        positive_entities = [
            e["text"].lower() for e in entities
            if not e.get("is_negated", False)
            and e.get("context_type") not in ("negated", "suspected", "historical")
            and e.get("category") in ("condition", "symptom")
        ]
        lower_note = note_text.lower()
        note_has_right = bool(re.search(r"\bright\b", lower_note))
        note_has_left = bool(re.search(r"\bleft\b", lower_note))
        note_has_bilateral = bool(re.search(r"\b(bilateral|both)\b", lower_note))

        # Spans covered by negated entities — keyword evidence inside them is invalid
        negated_spans = [
            (e.get("start_char", -1), e.get("end_char", -1))
            for e in entities if e.get("is_negated")
        ]

        def _kw_in_note(kw: str) -> bool:
            for m in re.finditer(r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])", lower_note):
                if not any(s <= m.start() and m.end() <= e for s, e in negated_spans if s >= 0):
                    return True
            return False

        # Fetch active ICD-10 directory
        directory = db.execute_query(
            "SELECT code, description, chapter, department, keywords FROM icd10_directory WHERE is_active = TRUE",
            fetch_all=True
        ) or []

        if not directory:
            return []

        scored_candidates = []
        lower_note = note_text.lower()

        for item in directory:
            score = 0.0
            evidence_points = []
            entity_matched = False
            code = item["code"]
            desc = item["description"].lower()
            dept = item["department"]
            keywords = [k.strip().lower() for k in (item["keywords"] or "").split(",") if k.strip()]

            # Laterality guard: never recommend a lateralized code (left, right, bilateral)
            # without explicit corroborating documentation in the note.
            desc_lower = desc
            if "left" in desc_lower and not note_has_left:
                continue
            if "right" in desc_lower and not note_has_right:
                continue
            if "bilateral" in desc_lower and not note_has_bilateral:
                continue

            # 1. Department alignment score
            if dept and predicted_department and dept.lower() == predicted_department.lower():
                score += 0.25

            # 2. Entity overlap score (exact phrase or morphological variant)
            for ent in positive_entities:
                if _contains_phrase(desc, ent) or any(
                    _contains_phrase(kw, ent) or _fuzzy_token_match(ent, kw) for kw in keywords
                ):
                    score += 0.35
                    entity_matched = True
                    evidence_points.append(f"Documented entity '{ent}'")

            # 3. Direct keyword presence in clinical note (whole-word, non-negated spans only)
            for kw in keywords:
                if _kw_in_note(kw):
                    score += 0.15
                    if f"Mention of '{kw}'" not in evidence_points:
                        evidence_points.append(f"Mention of '{kw}'")

            # 4. Direct code mention in note (rare, but high confidence if present)
            if _contains_phrase(lower_note, code):
                score += 0.40
                entity_matched = True
                evidence_points.append(f"Direct code reference '{code}'")

            # Chronicity guard: codes describing OLD tears or remote injury require
            # explicit clinical documentation of an old or historical tear/injury.
            if ("old tear" in desc_lower or "due to old" in desc_lower or "remote" in desc_lower):
                has_old_tear_doc = bool(re.search(
                    r"\b(old tear|previous tear|prior tear|remote tear|chronic tear|old injury|previous injury|prior injury|remote injury|history of.*tear)\b",
                    lower_note
                ))
                if not has_old_tear_doc:
                    continue

            # Evidence guard: department concordance alone is not sufficient
            # clinical evidence — require at least one content signal
            # (entity overlap, keyword mention, or direct code reference).
            has_content_evidence = entity_matched or any(
                f"Mention of '{kw}'" in evidence_points for kw in keywords
            )
            if not has_content_evidence:
                continue

            if score > 0.10:
                # Normalize confidence to [0.25, 0.95]
                confidence = float(min(0.95, max(0.35, round(score / 1.5, 3))))
                evidence_str = "; ".join(evidence_points[:3]) if evidence_points else "Department concordance"
                
                scored_candidates.append({
                    "icd_code": code,
                    "description": item["description"],
                    "chapter": item["chapter"],
                    "department": dept,
                    "confidence_score": confidence,
                    "evidence_text": f"Clinical Evidence: {evidence_str}"
                })

        # Sort candidates descending by confidence
        scored_candidates.sort(key=lambda x: x["confidence_score"], reverse=True)

        # No department-concordance fallback: codes without traceable clinical
        # evidence are never recommended. An empty result is surfaced to the
        # clinician as "no suitable verified code in the curated directory".

        # Assign rankings (1, 2, 3...)
        top_suggestions = []
        for i, cand in enumerate(scored_candidates[:top_k], 1):
            cand["ranking"] = i
            cand["status"] = "suggested"
            top_suggestions.append(cand)

        return top_suggestions


# Singleton instance
coding_service = MedicalCodingService()
