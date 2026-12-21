"""Streamlit dashboard for automated exam paper checking."""

from __future__ import annotations

import json
import os
import warnings
from typing import Any

import pandas as pd
import streamlit as st

from AnswerToMarks import calculate_max_marks
from main import (
    __version__,
    get_sample_answer_key,
    get_sample_student_text,
    grade_text_answers,
    main_st,
)

warnings.filterwarnings("ignore", category=RuntimeWarning)

st.set_page_config(page_title="Automated Answer Checker", page_icon="📝", layout="wide")

st.title("📝 Automated Answer Checker")
st.caption(
    f"v{__version__} · Extract answers from scanned PDFs (OCR.Space) or pasted text "
    "and grade them automatically against a structured JSON answer key."
)

# Sidebar Configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    env_key = os.environ.get("OCR_SPACE_API_KEY", "")
    api_key = st.text_input(
        "OCR.Space API Key",
        value=env_key,
        type="password",
        help="Required only for scanned PDF OCR. Leave empty to use Demo / Text mode offline.",
    )
    backend_choice = st.selectbox(
        "Similarity Engine",
        options=["Auto (Semantic → Lexical fallback)", "Lexical (Offline)", "Semantic (SentenceTransformer)"],
        index=0,
    )
    use_semantic: bool | None = None
    if backend_choice.startswith("Lexical"):
        use_semantic = False
    elif backend_choice.startswith("Semantic"):
        use_semantic = True

    st.divider()
    sample_key_json = json.dumps(get_sample_answer_key(), indent=2)
    st.download_button(
        label="📄 Download Sample Answer Key",
        data=sample_key_json,
        file_name="sample_answer_key.json",
        mime="application/json",
    )

mode_tab_demo, mode_tab_pdf = st.tabs(["🧪 Offline Demo & Text Grading", "📤 Batch PDF Grading (OCR)"])

# ---------------------------------------------------------------------------
# Tab 1: Offline Demo & Text Grading (works with zero API keys / PDFs)
# ---------------------------------------------------------------------------
with mode_tab_demo:
    st.subheader("Grade Student Answer Text Offline")
    col_key, col_ans = st.columns(2)

    with col_key:
        uploaded_demo_key = st.file_uploader(
            "Upload Answer Key JSON (optional)",
            type="json",
            key="demo_answer_key_file",
        )
        default_key_str = sample_key_json
        if uploaded_demo_key is not None:
            uploaded_demo_key.seek(0)
            default_key_str = uploaded_demo_key.read().decode("utf-8")
        key_text = st.text_area(
            "Answer Key (JSON)",
            value=default_key_str,
            height=260,
            key="demo_key_text",
        )

    with col_ans:
        student_name_demo = st.text_input("Student Name", value="Sample Student", key="demo_student_name")
        student_roll_demo = st.text_input("Roll Number", value="101", key="demo_student_roll")
        student_text = st.text_area(
            "Extracted / Pasted Student Answers",
            value=get_sample_student_text(),
            height=205,
            key="demo_student_text",
        )

    if st.button("Grade Text Submission", type="primary", key="btn_grade_demo"):
        try:
            answer_key: dict[str, Any] = json.loads(key_text)
        except json.JSONDecodeError as exc:
            st.error(f"Invalid Answer Key JSON: {exc}")
        else:
            scores, detailed = grade_text_answers(student_text, answer_key, use_semantic=use_semantic)
            if not scores:
                st.warning("No matching questions found. Format answers with 'Question No 1 Answer: ...'.")
            else:
                total = sum(scores.values())
                max_marks = calculate_max_marks(answer_key)
                percentage = (total / max_marks) * 100 if max_marks > 0 else 0.0
                backend_used = next(iter(detailed.values())).get("backend", "lexical")

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Student", student_name_demo or "N/A")
                m2.metric("Score", f"{total} / {max_marks}")
                m3.metric("Percentage", f"{percentage:.1f}%")
                m4.metric("Engine", backend_used.title())

                rows = [
                    {
                        "Question": q,
                        "Score": info["score"],
                        "Max Marks": info["max_marks"],
                        "Similarity": info["similarity"],
                    }
                    for q, info in detailed.items()
                ]
                df = pd.DataFrame(rows)
                st.bar_chart(df.set_index("Question")[["Score", "Max Marks"]])
                st.dataframe(df, use_container_width=True)

                export_df = pd.DataFrame(
                    [{"Roll No": student_roll_demo, "Name": student_name_demo, **scores, "Total": total, "Max Marks": max_marks, "Percentage": round(percentage, 2)}]
                )
                st.download_button(
                    label="📥 Download Grading Report (CSV)",
                    data=export_df.to_csv(index=False),
                    file_name="demo_grading_results.csv",
                    mime="text/csv",
                )

# ---------------------------------------------------------------------------
# Tab 2: Batch PDF Grading via OCR.Space
# ---------------------------------------------------------------------------
with mode_tab_pdf:
    st.subheader("Upload Answer Key & Student PDF Answer Sheets")
    if not api_key:
        st.info("Set `OCR_SPACE_API_KEY` in the sidebar or environment to enable scanned PDF OCR.")

    answer_key_file = st.file_uploader("Upload Answer Key (JSON format)", type="json", key="pdf_answer_key")
    if answer_key_file is not None:
        answer_key_file.seek(0)
        try:
            pdf_answer_key = json.load(answer_key_file)
            st.success(f"Loaded answer key with {len(pdf_answer_key)} questions ({calculate_max_marks(pdf_answer_key)} max marks).")
        except json.JSONDecodeError as exc:
            st.error(f"Invalid Answer Key JSON: {exc}")
            pdf_answer_key = None

        if pdf_answer_key:
            num_students = st.number_input("Number of Students", min_value=1, max_value=50, value=1, key="num_students")
            submissions = []
            for i in range(int(num_students)):
                with st.expander(f"Student {i + 1}", expanded=(i == 0)):
                    name = st.text_input("Full Name", key=f"name_{i}")
                    roll_no = st.text_input("Roll Number", key=f"roll_{i}")
                    pdf_file = st.file_uploader("Upload Answer PDF", type=["pdf"], key=f"pdf_{i}")
                    if pdf_file is not None:
                        submissions.append({"name": name or f"Student {i + 1}", "roll_no": roll_no or "N/A", "pdf_file": pdf_file})

            if st.button("Grade All PDFs", key="btn_grade_pdfs"):
                if not submissions:
                    st.warning("Upload at least one student PDF to grade.")
                elif not api_key:
                    st.error("OCR.Space API key is required for PDF grading. Enter it in the sidebar.")
                else:
                    summary_data = []
                    detailed_data = []
                    max_marks = calculate_max_marks(pdf_answer_key)
                    progress_bar = st.progress(0)

                    for idx, student in enumerate(submissions, start=1):
                        try:
                            scores = main_st(
                                student["pdf_file"],
                                answer_key_file,
                                api_key=api_key,
                                use_semantic=use_semantic,
                            )
                            total = sum(scores.values())
                            percentage = (total / max_marks) * 100 if max_marks > 0 else 0.0
                            summary_data.append(
                                {
                                    "Roll No": student["roll_no"],
                                    "Name": student["name"],
                                    "Total": total,
                                    "Max Marks": max_marks,
                                    "Percentage": percentage,
                                }
                            )
                            detailed_data.append(
                                {
                                    "Roll No": student["roll_no"],
                                    "Name": student["name"],
                                    **scores,
                                    "Total": total,
                                    "Max Marks": max_marks,
                                    "Percentage": round(percentage, 2),
                                }
                            )
                        except Exception as exc:  # noqa: BLE001
                            st.error(f"Error processing {student['name']}: {exc}")
                        progress_bar.progress(int((idx / len(submissions)) * 100))

                    if summary_data:
                        st.dataframe(
                            pd.DataFrame(summary_data).style.format({"Percentage": "{:.2f}%"}),
                            use_container_width=True,
                        )
                        detailed_df = pd.DataFrame(detailed_data)
                        st.download_button(
                            label="📥 Download Batch Results (CSV)",
                            data=detailed_df.to_csv(index=False),
                            file_name="grading_results.csv",
                            mime="text/csv",
                        )

st.divider()
st.caption("Built with Streamlit · Licensed under MIT")
