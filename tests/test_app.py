"""Tests for the web page itself, using Streamlit's built-in app tester (no browser needed)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


def run(app=None):
    at = app or AppTest.from_file(APP, default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    return at


def page_html(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def results_html(at) -> str:
    """The results window is the markdown block containing 'Your steps'."""
    return next(m.value for m in at.markdown if m.value.startswith('<div class="sc"><div class="window window--flat"'))


def test_page_loads_with_default_example():
    at = run()
    html = results_html(at)
    assert "First mistake" in html and "Check your signs" in html
    assert at.text_area(key="work").value.startswith("2x + 5 = 11")


@pytest.mark.parametrize("name,expect", [
    ("Sign mistake", "Check your signs"),
    ("Parentheses", "Check the parentheses"),
    ("Inequality", "flip"),
    ("Two answers", "another answer to find"),
    ("All correct", "Every step is correct"),
])
def test_each_example_pill(name, expect):
    at = run()
    at.button_group(key="example").set_value(name)
    at.run()
    assert not at.exception
    assert expect in results_html(at), name


def test_typing_your_own_work():
    at = run()
    at.text_area(key="work").set_value("3x - 4 = 11\n3x = 15\nx = 5")
    at.button[0].click()
    at.run()
    html = results_html(at)
    assert html.count("step--ok") == 3 and "Every step is correct" in html


def test_empty_input_shows_empty_state():
    at = run()
    at.text_area(key="work").set_value("   \n\n")
    at.run()
    assert "Type your work on the left" in results_html(at)


def test_html_in_input_is_escaped():
    at = run()
    at.text_area(key="work").set_value('<img src=x onerror=alert(1)>\n<script>alert(1)</script>')
    at.run()
    html = results_html(at)
    assert "<img" not in html and "<script" not in html
    assert "&lt;img" in html


def test_markdown_characters_are_shown_literally():
    """*, _, # and backticks in math must not turn into Markdown formatting."""
    at = run()
    at.text_area(key="work").set_value("2*x*3 = 12\nx = 2\n# heading\n`code`")
    at.run()
    html = results_html(at)
    assert "2*x*3 = 12" in html and "<em>" not in html and "<h1" not in html


def test_very_long_input():
    at = run()
    at.text_area(key="work").set_value("\n".join(["2x + 5 = 11", "2x = 6", "x = 3"] * 20))
    at.run()
    assert results_html(at).count('class="step ') == 60


def test_example_pill_does_not_stay_selected():
    at = run()
    at.button_group(key="example").set_value("Inequality")
    at.run()
    assert not at.exception
    assert at.text_area(key="work").value.startswith("-2x + 1 < 7")
    assert at.button_group(key="example").value is None


def test_all_sections_present():
    html = page_html(run())
    for anchor in ('id="top"', 'id="try"', 'id="catches"', 'id="how"', 'id="faq"'):
        assert anchor in html, anchor
    for link in ('href="#try"', 'href="#catches"', 'href="#how"', 'href="#faq"'):
        assert link in html, link
    assert "github.com/abhishekkavuri29/slipfinder" in html


def test_page_html_has_no_markdown_artifacts():
    """Our HTML must never leak as visible Markdown (code blocks, stray asterisks)."""
    html = page_html(run())
    assert "```" not in html
    assert html.count("<div") >= html.count("</div>") - 2  # roughly balanced


def test_typing_after_an_example_is_never_overwritten():
    """Regression: a selected example pill used to re-load itself over the student's typing."""
    at = run()
    at.button_group(key="example").set_value("Inequality")
    at.run()
    at.text_area(key="work").set_value("x + 1 = 3\nx = 2")
    at.run()
    at.button[0].click()
    at.run()
    assert not at.exception
    assert at.text_area(key="work").value == "x + 1 = 3\nx = 2"
    assert "Every step is correct" in results_html(at)


def test_partial_answer_is_not_called_finished():
    at = run()
    at.button_group(key="example").set_value("Two answers")
    at.run()
    html = results_html(at)
    assert "Every step is correct. Nice work." not in html
    assert "another answer to find" in html
