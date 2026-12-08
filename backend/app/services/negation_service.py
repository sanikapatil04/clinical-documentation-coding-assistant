"""
Clinical Negation and Context Detection Service
Clinical Documentation & Medical Coding Assistant

Implements rule-grounded clinical assertion classification (positive, negated,
historical) inspired by NegEx algorithms for clinical records.
"""

import re
from typing import List, Dict, Any

# Pre-negation triggers (scope extends rightwards through coordinated lists)
FORWARD_NEGATION_TRIGGERS = [
    r"\bdenies\b", r"\bdenied\b", r"\bdenying\b", r"\bno\b", r"\bnot\b",
    r"\bnegative for\b", r"\bwithout\b", r"\bwithout any\b", r"\bruled out\b",
    r"\brule out\b", r"\br/o\b", r"\bno evidence of\b", r"\bfree of\b",
    r"\babsence of\b", r"\bunremarkable for\b", r"\bnever had\b", r"\bpatient denies\b"
]

# Post-negation triggers (scope moves leftwards)
BACKWARD_NEGATION_TRIGGERS = [
    r"\bwas ruled out\b", r"\bis ruled out\b", r"\bunlikely\b", r"\bwas negative\b",
    r"\bresolved\b"
]

# Historical context triggers
HISTORICAL_TRIGGERS = [
    r"\bhistory of\b", r"\bpast medical history\b", r"\bpmh\b", r"\bh/o\b",
    r"\bpast history of\b", r"\bstatus post\b", r"\bs/p\b", r"\bprior\b",
    r"\bprevious\b", r"\bremote\b", r"\bpreviously diagnosed\b",
    r"\bpreviously used\b", r"\bpreviously taken\b", r"\bpreviously\b",
    r"\bpast use of\b", r"\bknown history\b", r"\bhx of\b"
]

# Suspected / unconfirmed context triggers (differential, plan, uncertainty)
SUSPECTED_TRIGGERS = re.compile(
    r"\b(possible|suspected|differential|concern for|cannot exclude|rule out|"
    r"under evaluation|being evaluated|investigate|workup|work-up|pending)\b",
    re.IGNORECASE
)

# HARD clause boundaries: sentence/semicolon punctuation and contrast
# conjunctions. Commas AND single newlines are soft — clinical notes wrap
# arbitrarily, so "or\ntingling" must share the negation scope of "No fever".
HARD_CLAUSE_BOUNDARIES = re.compile(
    r"[.;]|\n\s*\n|\bbut\b|\bhowever\b|\balthough\b|\byet\b|\bnevertheless\b", re.IGNORECASE
)

# Words that signal a new clinical statement inside a comma-separated clause;
# their presence between a trigger and an entity ends the negation scope.
SCOPE_RESET_PATTERN = re.compile(
    r"\b(reports?|denies|denied|denying|presents?|experiences?|underwent|undergoing|"
    r"takes?|taking|took|patient|she|he|they|currently|now|today|this)\b",
    re.IGNORECASE
)


class ClinicalNegationService:
    """Classifies clinical entities into positive, negated, or historical assertions."""

    def __init__(self):
        self.forward_pattern = re.compile(r"|".join(FORWARD_NEGATION_TRIGGERS), re.IGNORECASE)
        self.backward_pattern = re.compile(r"|".join(BACKWARD_NEGATION_TRIGGERS), re.IGNORECASE)
        self.historical_pattern = re.compile(r"|".join(HISTORICAL_TRIGGERS), re.IGNORECASE)

    @staticmethod
    def _current_clause(text: str) -> str:
        """Returns text after the last HARD clause boundary (commas stay inside)."""
        matches = list(HARD_CLAUSE_BOUNDARIES.finditer(text))
        if matches:
            return text[matches[-1].end():]
        return text

    def contextualize_entities(self, text: str, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Determines whether each extracted entity is positive, negated, or historical.
        """
        if not text or not entities:
            return []

        annotated = []
        for ent in entities:
            start_pos = ent["start_char"]
            end_pos = ent["end_char"]

            # 1. Lookback window (~120 chars) reduced to the current hard clause
            lookback_start = max(0, start_pos - 120)
            pre_window = text[lookback_start:start_pos]
            current_clause_pre = self._current_clause(pre_window)

            # 2. Lookahead window (~45 chars) truncated at the first hard boundary
            lookahead_end = min(len(text), end_pos + 45)
            post_window = text[end_pos:lookahead_end]
            post_matches = list(HARD_CLAUSE_BOUNDARIES.finditer(post_window))
            current_clause_post = post_window[:post_matches[0].start()] if post_matches else post_window

            is_negated = False
            context_type = "positive"
            trigger_found = None

            # Forward negation: evaluate forward triggers in the current clause.
            # Checking from the closest trigger rightwards prevents a subsequent trigger
            # (e.g. "no fever and denies shortness of breath") from falsely resetting scope.
            f_matches = list(self.forward_pattern.finditer(current_clause_pre))
            closest_f_match = None
            if f_matches:
                for f_match in reversed(f_matches):
                    between = current_clause_pre[f_match.end():]
                    if not SCOPE_RESET_PATTERN.search(between):
                        is_negated = True
                        context_type = "negated"
                        trigger_found = f_match.group()
                        closest_f_match = f_match
                        break

            # Backward negation in post-window if not already negated
            if not is_negated:
                b_match = self.backward_pattern.search(current_clause_post)
                if b_match:
                    is_negated = True
                    context_type = "negated"
                    trigger_found = b_match.group()

            # Historical context: check even if an earlier forward trigger exists,
            # because phrases like "denies fever, and has a history of hypertension"
            # introduce a new historical clause unless the historical trigger itself
            # is directly negated (e.g. "no previous history of MI").
            h_match = self.historical_pattern.search(current_clause_pre)
            if h_match:
                after = current_clause_pre[h_match.end():h_match.end() + 20].strip().lower()
                if not after.startswith("present illness"):
                    directly_negated = False
                    if is_negated and closest_f_match is not None:
                        prefix_before_hist = current_clause_pre[:h_match.start()]
                        local_prefix = prefix_before_hist.rsplit(",", 1)[-1].strip()
                        if closest_f_match.start() > h_match.start() or re.search(
                            r"\b(no|not|never|without|denies|denied|denying)(?:\s+\w+){0,2}$",
                            local_prefix,
                            re.IGNORECASE,
                        ):
                            directly_negated = True
                    elif is_negated:
                        directly_negated = True

                    if not directly_negated:
                        is_negated = False
                        context_type = "historical"
                        trigger_found = h_match.group()

            # Suspected/unconfirmed context if still positive — must not be
            # treated as a confirmed finding by downstream coding logic.
            if context_type == "positive":
                s_match = SUSPECTED_TRIGGERS.search(current_clause_pre)
                if s_match and not self.forward_pattern.search(current_clause_pre[:s_match.start()]):
                    context_type = "suspected"
                    trigger_found = s_match.group()

            annotated.append({
                **ent,
                "is_negated": is_negated,
                "context_type": context_type,
                "trigger": trigger_found
            })

        return annotated


# Singleton instance
negation_service = ClinicalNegationService()
