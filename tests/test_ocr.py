"""Mocked offline tests for OCR helpers and main orchestration."""

from __future__ import annotations

import io
import json
from unittest.mock import MagicMock, patch

import pytest
import requests

from main import main, main_st
from ocr import _ocr_image_file, pdf_obj_to_text_with_ocr, pdf_to_text_with_ocr


def test_pdf_ocr_requires_api_key(monkeypatch):
    monkeypatch.delenv("OCR_SPACE_API_KEY", raising=False)
    with pytest.raises(ValueError, match="OCR_SPACE_API_KEY"):
        pdf_to_text_with_ocr("dummy.pdf", api_key=None)
    with pytest.raises(ValueError, match="OCR_SPACE_API_KEY"):
        pdf_obj_to_text_with_ocr(io.BytesIO(b"%PDF-1.4"), api_key="")


def test_ocr_image_file_parses_response(tmp_path):
    img = tmp_path / "page_1.jpg"
    img.write_bytes(b"fake-jpeg-bytes")

    mock_resp = MagicMock()
    mock_resp.json.return_value = {"ParsedResults": [{"ParsedText": "Question 1 Answer: hello"}]}
    mock_resp.raise_for_status.return_value = None

    with patch("ocr.requests.post", return_value=mock_resp) as mock_post:
        text = _ocr_image_file(str(img), "fake-key", 0)
        assert "Question 1 Answer: hello" in text
        assert mock_post.called


def test_ocr_image_file_handles_no_parsed_results(tmp_path):
    img = tmp_path / "page_1.jpg"
    img.write_bytes(b"fake-jpeg-bytes")

    mock_resp = MagicMock()
    mock_resp.json.return_value = {"ErrorMessage": "Invalid image"}
    mock_resp.raise_for_status.return_value = None

    with patch("ocr.requests.post", return_value=mock_resp):
        text = _ocr_image_file(str(img), "fake-key", 0)
        assert "Error: OCR failed" in text


def test_pdf_obj_to_text_handles_request_error():
    fake_img = MagicMock()

    def fake_save(path, fmt, quality=95):
        with open(path, "wb") as f:
            f.write(b"fake-jpeg")

    fake_img.save.side_effect = fake_save

    with (
        patch("pdf2image.convert_from_bytes", return_value=[fake_img]),
        patch("ocr.requests.post", side_effect=requests.ConnectionError("offline")),
    ):
        text = pdf_obj_to_text_with_ocr(io.BytesIO(b"%PDF-1.4"), api_key="fake-key")
        assert "OCR API request failed" in text


def test_main_and_main_st_orchestration(tmp_path):
    answer_key = {"answer1": {"answer": "Machine learning learns from data.", "Max Marks": 10}}
    key_path = tmp_path / "key.json"
    key_path.write_text(json.dumps(answer_key), encoding="utf-8")

    with patch("main.pdf_dict", return_value={"answer1": "Machine learning learns from data."}):
        scores = main("fake.pdf", str(key_path), api_key="fake-key", use_semantic=False)
        assert scores == {"answer1": 10}

    key_stream = io.BytesIO(json.dumps(answer_key).encode("utf-8"))
    with patch("main.pdf_dict_streamlit", return_value={"answer1": "Machine learning learns from data."}):
        scores_st = main_st(io.BytesIO(b"%PDF"), key_stream, api_key="fake-key", use_semantic=False)
        assert scores_st == {"answer1": 10}
