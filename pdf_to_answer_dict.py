"""Parse OCR-extracted exam text into a structured dictionary of answers."""

from __future__ import annotations

import re
from typing import BinaryIO

from ocr import pdf_obj_to_text_with_ocr, pdf_to_text_with_ocr

_QUESTION_PATTERN = re.compile(
    r"""(?ix)
    (?:question|questi[o0]n|qustion|questin|ques\.?)  # Variations of 'question'
    \s* (?:number|no\.?)? \s* (\d+)                   # Optional 'number' or 'no', then number
    [.:]?                                             # Optional trailing punctuation
    """
)
_ANSWER_PREFIX_PATTERN = re.compile(
    r"^\s*(?:answer|answ[e3]r|anser|asnwer|ansr|ans\.?)\s*[:.\-]?\s*",
    flags=re.IGNORECASE,
)


def pdf_dict(pdf_path: str, api_key: str | None = None) -> dict[str, str]:
    """Extract and parse answers from a local scanned PDF file."""
    extracted_text = pdf_to_text_with_ocr(
        pdf_path,
        api_key=api_key,
        output_folder="output",
        dpi=100,
        delete_after_use=True,
    )
    return raw_to_dict(extracted_text)


def pdf_dict_streamlit(pdf_file: BinaryIO, api_key: str | None = None) -> dict[str, str]:
    """Extract and parse answers from a file-like uploaded PDF object."""
    extracted_text = pdf_obj_to_text_with_ocr(
        pdf_file,
        api_key=api_key,
        dpi=100,
        delete_after_use=True,
    )
    return raw_to_dict(extracted_text)


def raw_to_dict(extracted_text: str) -> dict[str, str]:
    """Split raw OCR text into ``{'answer<N>': '<text>'}`` entries."""
    if not extracted_text:
        return {}

    matches = list(_QUESTION_PATTERN.finditer(extracted_text))
    answers: dict[str, str] = {}

    for i, match in enumerate(matches):
        question_number = match.group(1).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(extracted_text)

        answer_text = extracted_text[start:end].strip()
        answer_text = _ANSWER_PREFIX_PATTERN.sub("", answer_text, count=1).strip()
        answers[f"answer{question_number}"] = answer_text

    return answers
