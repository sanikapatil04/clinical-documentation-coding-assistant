"""
Clinical Text Preprocessing Module
Clinical Documentation & Medical Coding Assistant

Implements domain-aware clinical text normalization, section header handling,
medical abbreviation preservation, and negation-preserving tokenization.
Does NOT over-clean medical notes.
"""

import re
import string
from typing import List, Set, Iterable
from sklearn.base import BaseEstimator, TransformerMixin

# Standard English stopwords (excluding all negation words)
BASE_STOPWORDS: Set[str] = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but",
    "by", "could", "did", "do", "does", "doing", "down", "during", "each", "few", "for", "from",
    "further", "had", "has", "have", "having", "he", "her", "here", "hers", "herself", "him",
    "himself", "his", "how", "i", "if", "in", "into", "is", "it", "its", "itself", "just", "me",
    "more", "most", "my", "myself", "of", "off", "on", "once", "only", "or", "other", "our",
    "ours", "ourselves", "out", "over", "own", "same", "she", "should", "so", "some", "such",
    "than", "that", "the", "their", "theirs", "them", "themselves", "then", "there", "these",
    "they", "this", "those", "through", "to", "too", "under", "until", "up", "very", "was",
    "we", "were", "what", "when", "where", "which", "while", "who", "whom", "why", "with",
    "would", "you", "your", "yours", "yourself", "yourselves"
}

# Critical clinical negation terms that MUST BE PRESERVED
CLINICAL_NEGATION_WORDS: Set[str] = {
    "no", "not", "nor", "neither", "none", "never", "without",
    "denies", "denied", "denying", "negative", "non", "ruled",
    "rule", "out", "unremarkable", "clear", "absence", "absent",
    "resolved", "free"
}

# Ensure no negation word is inadvertently in the stopword list
SAFE_STOPWORDS: Set[str] = BASE_STOPWORDS - CLINICAL_NEGATION_WORDS

# Common medical abbreviations mapped to standardized tokens
MEDICAL_ABBREVIATIONS = {
    r"\bs/p\b": "status_post",
    r"\bh/o\b": "history_of",
    r"\br/o\b": "rule_out",
    r"\bw/o\b": "without",
    r"\bc/o\b": "complains_of",
    r"\bp/w\b": "presents_with",
    r"\bq\.?d\.?\b": "daily",
    r"\bb\.?i\.?d\.?\b": "twice_daily",
    r"\bt\.?i\.?d\.?\b": "three_times_daily",
    r"\bq\.?i\.?d\.?\b": "four_times_daily",
    r"\bp\.?r\.?n\.?\b": "as_needed",
    r"\bp\.?o\.?\b": "orally",
    r"\bn\.?p\.?o\.?\b": "nothing_by_mouth",
    r"\bd/c\b": "discharge",
    r"\by/o\b": "year_old",
    r"\byo\b": "year_old",
    r"\bpt\b": "patient",
}


class ClinicalTextPreprocessor(BaseEstimator, TransformerMixin):
    """
    Scikit-learn compatible transformer for clinical note text preprocessing.
    """

    def __init__(
        self,
        lowercase: bool = True,
        expand_abbreviations: bool = True,
        preserve_negations: bool = True,
        remove_stopwords: bool = True,
        min_token_len: int = 2
    ):
        self.lowercase = lowercase
        self.expand_abbreviations = expand_abbreviations
        self.preserve_negations = preserve_negations
        self.remove_stopwords = remove_stopwords
        self.min_token_len = min_token_len
        self.stopwords = SAFE_STOPWORDS if preserve_negations else BASE_STOPWORDS

    def fit(self, X: Iterable[str], y=None):
        return self

    def transform(self, X: Iterable[str]) -> List[str]:
        return [self.clean_text(text) for text in X]

    def clean_text(self, text: str) -> str:
        """
        Cleans and normalizes a single clinical document without over-cleaning.
        """
        if not isinstance(text, str) or not text.strip():
            return ""

        cleaned = text

        # 1. Expand clinical abbreviations if configured
        if self.expand_abbreviations:
            for pattern, replacement in MEDICAL_ABBREVIATIONS.items():
                cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)

        # 2. Lowercase normalization
        if self.lowercase:
            cleaned = cleaned.lower()

        # 3. Protect decimals and dosages (e.g. 5.0 mg -> 5_0 mg)
        cleaned = re.sub(r"(\d+)\.(\d+)", r"\1_\2", cleaned)

        # 4. Standardize hyphens in compound medical words (e.g., non-steroidal -> non_steroidal)
        cleaned = re.sub(r"\bnon-([a-z]+)\b", r"non_\1", cleaned)

        # 5. Remove irrelevant noise / special punctuation while preserving letters, numbers, underscores
        cleaned = re.sub(r"[^\w\s_]", " ", cleaned)

        # 6. Normalize whitespace
        tokens = cleaned.split()

        # 7. Stopword filtering with negation preservation
        if self.remove_stopwords:
            tokens = [
                token for token in tokens
                if (token not in self.stopwords or (self.preserve_negations and token in CLINICAL_NEGATION_WORDS))
                and len(token) >= self.min_token_len
            ]

        # Restore decimal markers if needed
        cleaned_text = " ".join(tokens)
        cleaned_text = re.sub(r"(\d+)_(\d+)", r"\1.\2", cleaned_text)
        return cleaned_text

    def extract_features(self, text: str) -> dict:
        """
        Extract document-level quantitative and clinical lexical features.
        """
        if not isinstance(text, str):
            text = ""

        raw_words = text.split()
        cleaned = self.clean_text(text)
        cleaned_words = cleaned.split()

        negation_count = sum(1 for w in cleaned_words if w in CLINICAL_NEGATION_WORDS)
        numeric_count = sum(1 for w in raw_words if any(ch.isdigit() for ch in w))
        header_count = len(re.findall(r"\b[A-Z\s/]{3,30}:", text))

        return {
            "char_count": len(text),
            "word_count": len(raw_words),
            "cleaned_word_count": len(cleaned_words),
            "negation_term_count": negation_count,
            "numeric_token_count": numeric_count,
            "section_header_count": header_count,
            "negation_density": round(negation_count / max(len(cleaned_words), 1), 4)
        }


# Module-level convenience functions
_default_preprocessor = ClinicalTextPreprocessor()


def clean_clinical_text(text: str) -> str:
    """Convenience wrapper for cleaning a clinical note."""
    return _default_preprocessor.clean_text(text)


def extract_clinical_features(text: str) -> dict:
    """Convenience wrapper for extracting clinical document metrics."""
    return _default_preprocessor.extract_features(text)
