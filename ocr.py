"""OCR helpers for converting scanned PDF exam sheets to text via OCR.Space."""

from __future__ import annotations

import logging
import os
import tempfile
from typing import BinaryIO

import requests

logger = logging.getLogger(__name__)

OCR_SPACE_URL = "https://api.ocr.space/parse/image"
MAX_IMAGE_BYTES = 1024 * 1024  # 1 MB OCR.Space free-tier limit


def _resolve_api_key(api_key: str | None) -> str:
    """Return explicit API key or fall back to OCR_SPACE_API_KEY env var."""
    return (api_key if api_key is not None else os.environ.get("OCR_SPACE_API_KEY", "")).strip()


def _ocr_image_file(image_path: str, api_key: str, page_index: int) -> str:
    """Send a single image file to OCR.Space and return extracted text."""
    with open(image_path, "rb") as image_file:
        response = requests.post(
            OCR_SPACE_URL,
            files={"image": image_file},
            data={"apikey": api_key, "OCREngine": 2, "isTable": True},
            timeout=30,
        )
    response.raise_for_status()
    result = response.json()
    parsed = result.get("ParsedResults")
    if parsed:
        return parsed[0].get("ParsedText", "")
    error_msg = result.get("ErrorMessage") or "No parsed results"
    logger.warning("OCR returned no parsed results for page %d: %s", page_index + 1, error_msg)
    return f"\n[Error: OCR failed for page {page_index + 1} - {error_msg}]\n"


def pdf_to_text_with_ocr(
    pdf_path: str,
    api_key: str | None = None,
    output_folder: str = "output",
    dpi: int = 200,
    delete_after_use: bool = True,
) -> str:
    """Convert a PDF file path to images and extract text via OCR.Space."""
    resolved_key = _resolve_api_key(api_key)
    if not resolved_key:
        raise ValueError("OCR_SPACE_API_KEY is required for PDF OCR. Set it in the environment or sidebar.")

    from pdf2image import convert_from_path

    os.makedirs(output_folder, exist_ok=True)
    images = convert_from_path(pdf_path, dpi=dpi)
    extracted_text = ""
    image_paths: list[str] = []

    try:
        for i, img in enumerate(images):
            image_path = os.path.join(output_folder, f"page_{i + 1}.jpg")
            img.save(image_path, "JPEG", quality=95)
            image_paths.append(image_path)

            file_size = os.path.getsize(image_path)
            if file_size > MAX_IMAGE_BYTES:
                logger.warning(
                    "Image %s exceeds 1MB limit (%.2f KB). Reduce dpi and retry.",
                    image_path,
                    file_size / 1024,
                )
                extracted_text += f"\n[Error: Page {i + 1} image too large ({file_size / 1024:.0f} KB)]\n"
                continue

            try:
                extracted_text += _ocr_image_file(image_path, resolved_key, i) + "\n"
            except requests.RequestException as exc:
                logger.error("OCR request failed for page %d: %s", i + 1, exc)
                extracted_text += f"\n[Error: OCR API request failed for page {i + 1} - {exc}]\n"
    finally:
        if delete_after_use:
            for img_path in image_paths:
                if os.path.exists(img_path):
                    os.remove(img_path)

    return extracted_text


def pdf_obj_to_text_with_ocr(
    pdf_file: BinaryIO,
    api_key: str | None = None,
    dpi: int = 100,
    delete_after_use: bool = True,
) -> str:
    """Convert an uploaded PDF file object into images and extract text via OCR.Space."""
    resolved_key = _resolve_api_key(api_key)
    if not resolved_key:
        raise ValueError("OCR_SPACE_API_KEY is required for PDF OCR. Set it in the environment or sidebar.")

    from pdf2image import convert_from_bytes

    pdf_file.seek(0)
    images = convert_from_bytes(pdf_file.read(), dpi=dpi)
    extracted_text = ""
    temp_files: list[str] = []

    try:
        for i, img in enumerate(images):
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as temp_image:
                img.save(temp_image.name, "JPEG", quality=95)
                temp_files.append(temp_image.name)

            try:
                text = _ocr_image_file(temp_files[-1], resolved_key, i)
                extracted_text += f"Page {i + 1}: {text}\n"
            except requests.RequestException as exc:
                logger.error("OCR request failed for page %d: %s", i + 1, exc)
                extracted_text += f"\n[Error: OCR API request failed for page {i + 1} - {exc}]\n"
    finally:
        if delete_after_use:
            for temp_path in temp_files:
                if os.path.exists(temp_path):
                    os.remove(temp_path)

    return extracted_text
