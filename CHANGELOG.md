# Changelog

All notable changes to `exam-paper-checking-deployment` are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-21

### Security
- Removed hardcoded OCR.Space API key from `app.py`; now loaded from `OCR_SPACE_API_KEY` env var or password-masked sidebar input.

### Added
- Offline **Demo & Text Grading** tab in `app.py` with bundled sample answer key, sample student text, KPI metrics, bar chart, and CSV export.
- Pure-stdlib `lexical_cosine_similarity` fallback in `AnswerToMarks.py` when `sentence-transformers` is unavailable or offline.
- `grade_answer_detailed` and `calculate_max_marks` helpers in `AnswerToMarks.py`.
- `grade_text_answers`, `get_sample_answer_key`, and `get_sample_student_text` in `main.py`.
- Offline `pytest` suite (`tests/test_parser.py`, `tests/test_grader.py`, `tests/test_ocr.py`, and Streamlit `AppTest` smoke test `tests/test_app.py`).
- GitHub Actions CI workflow (`.github/workflows/ci.yml`) running `ruff check` and `pytest` on Python 3.11 and 3.12.
- `README.md`, `CHANGELOG.md`, `.env.example`, and `pyproject.toml`.

### Changed
- Decoupled `ocr.py` from `streamlit` (switched to `logging`, added request timeouts, proper cleanup in `finally`, and clear error handling when `OCR_SPACE_API_KEY` is missing).
- Fixed `app.py` `max_marks` calculation to sum actual `Max Marks` from the answer key JSON instead of hardcoding `10` per question.
- Removed star imports, duplicate `import json`, and fragile external background image URLs.
- Fixed `.gitignore` so `tests/` is no longer ignored.
- Added missing `pandas` dependency to `requirements.txt`.
