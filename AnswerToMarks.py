"""Semantic and lexical answer grading engine for automated exam checking."""

from __future__ import annotations

import logging
import math
import re
from collections import Counter
from typing import Any

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "to",
        "was",
        "were",
        "with",
    }
)


def _tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenization with lightweight stopword filtering."""
    tokens = _TOKEN_RE.findall((text or "").lower())
    filtered = [t for t in tokens if t not in _STOPWORDS]
    return filtered or tokens


def lexical_cosine_similarity(text_a: str, text_b: str) -> float:
    """Compute pure-stdlib cosine similarity between token frequency vectors."""
    tokens_a = _tokenize(text_a)
    tokens_b = _tokenize(text_b)
    if not tokens_a or not tokens_b:
        return 0.0

    counts_a = Counter(tokens_a)
    counts_b = Counter(tokens_b)
    dot = sum(counts_a[t] * counts_b[t] for t in counts_a.keys() & counts_b.keys())
    norm_a = math.sqrt(sum(v * v for v in counts_a.values()))
    norm_b = math.sqrt(sum(v * v for v in counts_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))


def calculate_max_marks(answer_key_json: dict[str, Any]) -> int | float:
    """Sum the configured Max Marks across all questions in an answer key."""
    return sum(
        entry.get("Max Marks", 0)
        for entry in answer_key_json.values()
        if isinstance(entry, dict)
    )


class Grader:
    """Grade textual answers against an answer key using semantic or lexical similarity."""

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        use_semantic: bool | None = None,
        min_similarity_threshold: float = 0.1,
    ) -> None:
        """Initialize the Grader.

        Args:
            model_name: HuggingFace SentenceTransformer model name for semantic mode.
            use_semantic: True to require SentenceTransformer, False to force offline lexical
                cosine similarity, None (default) to try semantic and fall back gracefully.
            min_similarity_threshold: Minimum similarity required to award non-zero marks.
        """
        self.model_name = model_name
        self.min_similarity_threshold = min_similarity_threshold
        self.model: Any = None
        self._util: Any = None
        self.backend = "lexical"

        if use_semantic is False:
            return

        try:
            from sentence_transformers import SentenceTransformer, util

            self.model = SentenceTransformer(model_name)
            self._util = util
            self.backend = "semantic"
        except Exception as exc:
            if use_semantic is True:
                raise
            logger.warning(
                "SentenceTransformer '%s' unavailable (%s); falling back to offline lexical grading.",
                model_name,
                exc,
            )
            self.backend = "lexical"

    def generate_embeddings(self, text: str) -> Any:
        """Convert text into an embedding tensor (semantic) or raw text (lexical)."""
        if self.backend == "semantic" and self.model is not None:
            return self.model.encode(text, convert_to_tensor=True)
        return text

    def find_similarity(self, answer_text: Any, answer_key: Any) -> float:
        """Calculate similarity score in [0.0, 1.0] between answer and reference."""
        if (
            self.backend == "semantic"
            and self._util is not None
            and not isinstance(answer_text, str)
            and not isinstance(answer_key, str)
        ):
            score = float(self._util.pytorch_cos_sim(answer_text, answer_key).item())
            return max(0.0, min(1.0, score))

        return lexical_cosine_similarity(str(answer_text), str(answer_key))

    def grade_answer(self, input_json: dict[str, str], answer_key_json: dict[str, Any]) -> dict[str, int]:
        """Grade student answers against the answer key and return per-question marks."""
        detailed = self.grade_answer_detailed(input_json, answer_key_json)
        return {key: entry["score"] for key, entry in detailed.items()}

    def grade_answer_detailed(
        self, input_json: dict[str, str], answer_key_json: dict[str, Any]
    ) -> dict[str, dict[str, Any]]:
        """Grade answers and return score, max marks, and similarity per question."""
        results: dict[str, dict[str, Any]] = {}
        for key, student_answer in input_json.items():
            if key not in answer_key_json:
                continue
            ref_entry = answer_key_json[key]
            correct_answer = ref_entry["answer"]
            max_marks = ref_entry["Max Marks"]

            emb_student = self.generate_embeddings(student_answer)
            emb_key = self.generate_embeddings(correct_answer)
            similarity = self.find_similarity(emb_student, emb_key)

            raw_score = math.ceil(max_marks * similarity) if similarity > self.min_similarity_threshold else 0
            score = max(0, min(int(max_marks), raw_score))

            results[key] = {
                "score": score,
                "max_marks": max_marks,
                "similarity": round(similarity, 4),
                "student_answer": student_answer,
                "reference_answer": correct_answer,
                "backend": self.backend,
            }
        return results
