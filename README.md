# Automated Answer Checker (`exam-paper-checking-deployment`)

[![CI](https://github.com/DumboDhruvi/exam-paper-checking-deployment/actions/workflows/ci.yml/badge.svg)](https://github.com/DumboDhruvi/exam-paper-checking-deployment/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B.svg?logo=streamlit&logoColor=white)](https://streamlit.io/)

A Streamlit web application for automated exam paper checking. It extracts student answers from scanned PDF sheets via **OCR.Space** (or accepts pasted text in offline demo mode), parses question/answer blocks robustly even with OCR typos, grades answers against a JSON answer key using **SentenceTransformer semantic similarity** (with an automatic zero-dependency **lexical cosine fallback**), and exports detailed CSV grading reports.

---

## Features

- **Offline Demo & Text Grading Mode**: Try the full grading pipeline immediately with bundled sample data or pasted student text — no PDFs, GPU, or API keys required.
- **Batch PDF Grading (OCR.Space)**: Upload an answer key JSON and multiple student PDFs with real-time progress tracking and CSV export.
- **Dual Similarity Engine**: Uses `sentence-transformers` (`all-MiniLM-L6-v2`) when installed and falls back automatically to pure-stdlib lexical cosine similarity offline.
- **Resilient OCR Parsing**: Regex parser handles common OCR typos (e.g., `Questi0n`, `qustion`, `ansr`, `asnwer`).
- **Accurate Scoring**: Dynamically sums `Max Marks` from the answer key JSON (no hardcoded 10-mark assumption) and clamps scores to `[0, Max Marks]`.
- **Interactive Dashboard**: KPI summary cards, Score vs. Max Marks bar chart, detailed per-question similarity breakdown, and downloadable CSV reports.

---

## Architecture & Project Structure

```text
exam-paper-checking-deployment/
├── app.py                   # Streamlit dashboard (Offline Demo + Batch PDF OCR tabs)
├── main.py                  # Orchestration helpers, sample data, and offline text grading
├── AnswerToMarks.py         # Grader (SentenceTransformer semantic + lexical cosine fallback)
├── ocr.py                   # OCR.Space PDF-to-text helpers (decoupled from Streamlit)
├── pdf_to_answer_dict.py    # OCR-typo-tolerant question/answer regex parser
├── packages.txt             # System package dependency for Streamlit Cloud (poppler-utils)
├── requirements.txt         # Full runtime dependencies (including sentence-transformers)
├── pyproject.toml           # Project metadata, optional extras, pytest & ruff config
├── .env.example             # Environment variable template (OCR_SPACE_API_KEY)
├── CHANGELOG.md             # Release history
├── LICENSE                  # MIT License
└── tests/                   # Offline pytest unit & Streamlit AppTest smoke suite
    ├── test_app.py
    ├── test_grader.py
    ├── test_ocr.py
    └── test_parser.py
```

---

## Quickstart

### 1. Install

```bash
git clone https://github.com/DumboDhruvi/exam-paper-checking-deployment.git
cd exam-paper-checking-deployment

python3 -m venv .venv
source .venv/bin/activate

# Lightweight offline install (uses lexical cosine grading fallback)
pip install -e ".[dev]"

# Optional: full semantic similarity install (downloads SentenceTransformer)
pip install -r requirements.txt
```

> **Note for PDF OCR:** Install `poppler-utils` on Linux (`sudo apt-get install poppler-utils`) or via `packages.txt` on Streamlit Community Cloud.

### 2. Run the Streamlit App

```bash
streamlit run app.py
```

Open the local URL shown in your terminal. You can immediately click **Grade Text Submission** in the **Offline Demo & Text Grading** tab with zero setup.

### 3. Run Tests & Linter

```bash
ruff check .
pytest -v
```

---

## Configuration & Environment Variables

Copy `.env.example` to `.env` (or export the variable in your shell / enter it in the Streamlit sidebar):

| Variable | Required | Default | Description |
| :--- | :---: | :---: | :--- |
| `OCR_SPACE_API_KEY` | PDF OCR only | `""` | API key for [OCR.Space](https://ocr.space/ocrapi). Leave empty for Offline Demo & Text mode. |

### Answer Key JSON Format

```json
{
  "answer1": {
    "answer": "Machine learning is a subset of AI that enables computers to learn from data.",
    "Max Marks": 10
  },
  "answer2": {
    "answer": "Overfitting occurs when a model memorizes noise in training data.",
    "Max Marks": 5
  }
}
```

---

## License

This project is licensed under the [MIT License](LICENSE).
