"""Streamlit AppTest smoke tests for app.py."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_app_loads_without_exception():
    at = AppTest.from_file(str(APP_PATH), default_timeout=15)
    at.run()
    assert not at.exception
    assert len(at.title) >= 1
    assert "Automated Answer Checker" in at.title[0].value


def test_app_demo_grading_flow():
    at = AppTest.from_file(str(APP_PATH), default_timeout=15)
    at.run()
    assert not at.exception

    # Select offline lexical engine to guarantee fast deterministic offline execution
    at.sidebar.selectbox[0].set_value("Lexical (Offline)").run()
    assert not at.exception

    # Click "Grade Text Submission"
    grade_buttons = [b for b in at.button if b.label == "Grade Text Submission"]
    assert len(grade_buttons) == 1
    grade_buttons[0].click().run()

    assert not at.exception
    # KPI metrics should appear (Student, Score, Percentage, Engine)
    assert len(at.metric) == 4
    engine_metric = at.metric[3]
    assert engine_metric.value == "Lexical"
