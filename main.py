"""High-level orchestration helpers for automated exam paper grading."""

from __future__ import annotations

import json
from typing import Any, BinaryIO

from AnswerToMarks import Grader
from pdf_to_answer_dict import pdf_dict, pdf_dict_streamlit, raw_to_dict

__version__ = "1.0.0"


def get_sample_answer_key() -> dict[str, dict[str, Any]]:
    """Return a bundled sample answer key for offline demo mode."""
    return {
        "answer1": {
            "answer": (
                "Machine learning is a subset of artificial intelligence that enables computers "
                "to learn patterns from data and improve performance without explicit programming."
            ),
            "Max Marks": 10,
        },
        "answer2": {
            "answer": (
                "Overfitting occurs when a model learns noise and random fluctuations in the training "
                "data, resulting in poor generalization to unseen test data."
            ),
            "Max Marks": 10,
        },
        "answer3": {
            "answer": (
                "Precision measures the fraction of predicted positives that are actually positive, "
                "while recall measures the fraction of actual positives correctly identified."
            ),
            "Max Marks": 5,
        },
    }


def get_sample_student_text() -> str:
    """Return sample OCR-style student answer text for offline demo mode."""
    return (
        "Question No 1 Answer:\n"
        "Machine learning is a subset of artificial intelligence where computers learn "
        "patterns from data instead of being explicitly programmed.\n\n"
        "Question No 2 Answer:\n"
        "Overfitting happens when a model memorizes noise in training data and performs "
        "poorly on unseen test data.\n\n"
        "Question No 3 Answer:\n"
        "Precision is true positives divided by predicted positives, and recall measures "
        "how many actual positives were correctly found."
    )


def grade_text_answers(
    student_text: str,
    answer_key: dict[str, Any],
    use_semantic: bool | None = None,
) -> tuple[dict[str, int], dict[str, dict[str, Any]]]:
    """Parse raw student answer text and grade it offline without OCR."""
    student_answers = raw_to_dict(student_text)
    grader = Grader(use_semantic=use_semantic)
    detailed = grader.grade_answer_detailed(student_answers, answer_key)
    scores = {q: entry["score"] for q, entry in detailed.items()}
    return scores, detailed


def main(
    pdf_path: str,
    answer_key_path: str,
    api_key: str | None = None,
    use_semantic: bool | None = None,
) -> dict[str, int]:
    """Extract answers from a scanned PDF file and grade them against a JSON answer key."""
    student_answers = pdf_dict(pdf_path, api_key=api_key)
    with open(answer_key_path, encoding="utf-8") as file:
        answer_key = json.load(file)

    grader = Grader(use_semantic=use_semantic)
    return grader.grade_answer(student_answers, answer_key)


def main_st(
    pdf_file: BinaryIO,
    answer_key_file: BinaryIO,
    api_key: str | None = None,
    use_semantic: bool | None = None,
) -> dict[str, int]:
    """Extract answers from an uploaded PDF file object and grade them against a JSON key."""
    student_answers = pdf_dict_streamlit(pdf_file, api_key=api_key)
    answer_key_file.seek(0)
    answer_key = json.load(answer_key_file)

    grader = Grader(use_semantic=use_semantic)
    return grader.grade_answer(student_answers, answer_key)
