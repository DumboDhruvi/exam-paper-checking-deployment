"""Offline tests for the Grader engine and lexical cosine fallback."""

from AnswerToMarks import Grader, calculate_max_marks, lexical_cosine_similarity
from main import get_sample_answer_key, get_sample_student_text, grade_text_answers


def test_lexical_cosine_similarity_bounds():
    assert lexical_cosine_similarity("", "hello") == 0.0
    assert lexical_cosine_similarity("machine learning data", "machine learning data") == 1.0
    partial = lexical_cosine_similarity(
        "machine learning learns patterns from data",
        "machine learning is a subset of AI using data",
    )
    assert 0.0 < partial < 1.0


def test_calculate_max_marks():
    answer_key = {
        "answer1": {"answer": "a", "Max Marks": 10},
        "answer2": {"answer": "b", "Max Marks": 5},
    }
    assert calculate_max_marks(answer_key) == 15


def test_grader_offline_lexical_mode_and_clamping():
    grader = Grader(use_semantic=False)
    assert grader.backend == "lexical"

    answer_key = {
        "answer1": {"answer": "Photosynthesis converts sunlight into chemical energy.", "Max Marks": 10},
        "answer2": {"answer": "Water boils at 100 degrees Celsius.", "Max Marks": 4},
    }
    student_answers = {
        "answer1": "Photosynthesis converts sunlight into chemical energy.",
        "answer2": "Unrelated astronomy sentence about Saturn rings.",
        "answer3": "Ignored extra question.",
    }

    scores = grader.grade_answer(student_answers, answer_key)
    assert scores == {"answer1": 10, "answer2": 0}

    detailed = grader.grade_answer_detailed(student_answers, answer_key)
    assert detailed["answer1"]["max_marks"] == 10
    assert detailed["answer1"]["similarity"] == 1.0
    assert detailed["answer1"]["backend"] == "lexical"


def test_grade_text_answers_sample_pipeline():
    scores, detailed = grade_text_answers(
        get_sample_student_text(),
        get_sample_answer_key(),
        use_semantic=False,
    )
    assert set(scores.keys()) == {"answer1", "answer2", "answer3"}
    assert sum(scores.values()) > 0
    assert all(0 <= scores[q] <= detailed[q]["max_marks"] for q in scores)
