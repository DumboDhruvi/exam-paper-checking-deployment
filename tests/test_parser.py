"""Offline tests for OCR-typo-tolerant question/answer regex parsing."""

from pdf_to_answer_dict import raw_to_dict


def test_raw_to_dict_basic():
    text = (
        "Question No 1 Answer:\n"
        "Machine learning learns from data.\n"
        "Question number 2 ANSWER:\n"
        "Overfitting memorizes training noise."
    )
    parsed = raw_to_dict(text)
    assert parsed == {
        "answer1": "Machine learning learns from data.",
        "answer2": "Overfitting memorizes training noise.",
    }


def test_raw_to_dict_handles_ocr_typos():
    text = (
        "Questi0n 1\n"
        "asnwer: Gradient descent minimizes loss.\n"
        "qustion no. 2:\n"
        "ansr Neural networks stack layers."
    )
    parsed = raw_to_dict(text)
    assert parsed["answer1"] == "Gradient descent minimizes loss."
    assert parsed["answer2"] == "Neural networks stack layers."


def test_raw_to_dict_empty_or_no_matches():
    assert raw_to_dict("") == {}
    assert raw_to_dict("No question headers here.") == {}
