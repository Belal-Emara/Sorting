"""Headless UI tests with Streamlit's AppTest."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core import registry
from core.registry import AlgorithmSpec

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT = 60


def _spec(key, name, fn, metric="comparisons"):
    return AlgorithmSpec(
        key=key, name=name, module="tests.reference_algos", function=fn, owner="Tester", best="O(n)",
        average="O(n²)", worst="O(n²)", space="O(1)", metric_name=metric, metric_definition="def",
        formula="f", color="#0072B2",
        bounds=registry.insertion_bounds if fn == "ref_insertion" else None,
    )


@pytest.fixture
def with_algos():
    registry.register(_spec("t_ins", "Test Insertion", "ref_insertion"))
    registry.register(_spec("t_mrg", "Test Merge", "ref_merge"))
    registry.register(_spec("t_cnt", "Test Counting", "ref_counting", "operations"))
    yield
    for k in ("t_ins", "t_mrg", "t_cnt"):
        registry.unregister(k)


ROOT_STR = str(ROOT)


def make_app(module):
    src = (
        "import sys\n"
        f"sys.path.insert(0, {ROOT_STR!r})\n"
        "import streamlit as st\n"
        "from components.styles import inject_css\n"
        "inject_css()\n"
        f"from pages import {module}\n"
        f"{module}.render()\n"
    )
    return AppTest.from_string(src, default_timeout=TIMEOUT)


def test_main_script_boots_with_placeholders_only():
    at = AppTest.from_file(str(ROOT / "main.py"), default_timeout=TIMEOUT).run()
    assert not at.exception, at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Not available yet" in text and "Insertion Sort" in text


def test_dashboard_placeholders_disable_run():
    at = make_app("home").run()
    assert not at.exception
    at.button[0].click().run()  # Generate array
    assert not at.exception
    run = [b for b in at.button if b.label == "Run benchmark"][0]
    assert run.disabled
    assert any("No algorithm is implemented" in i.value for i in at.info)


def test_dashboard_full_run(with_algos):
    at = make_app("home").run()
    at.button[0].click().run()
    assert not at.exception, at.exception
    next(r for r in at.radio if r.label == "Selection").set_value("All available").run()
    next(b for b in at.button if b.label == "Run benchmark").click().run()
    assert not at.exception, at.exception
    res = at.session_state["last_results"]
    assert {r.key for r in res} >= {"t_ins", "t_mrg", "t_cnt"}
    assert all(r.status == "ok" for r in res if r.key.startswith("t_"))
    # unimplemented placeholders must not appear in results at all
    assert not any(r.key in ("insertion", "merge", "counting", "radix") for r in res)


def test_custom_input_errors_and_empty():
    at = make_app("home").run()
    at.radio[0].set_value("custom").run()
    at.text_area[0].set_value("1, two, 3").run()
    next(b for b in at.button if b.label == "Use this array").click().run()
    assert any("not an integer" in e.value for e in at.error)
    at.text_area[0].set_value("").run()
    next(b for b in at.button if b.label == "Use this array").click().run()
    assert at.session_state["input_spec"].n == 0


def test_results_page_empty_then_populated(with_algos):
    at = make_app("benchmark_results").run()
    assert not at.exception
    from core.benchmark import run_benchmark
    at.session_state["last_results"] = run_benchmark(
        [5, 2, 9, 1], [registry.get_spec("t_ins"), registry.get_spec("t_cnt")], "custom"
    )
    at.run()
    assert not at.exception, at.exception
    assert any("not directly equivalent" in w.value for w in at.warning)  # mixed metrics warning


def test_suite_form(with_algos):
    at = make_app("benchmark_results").run()
    submit = [b for b in at.get("form_submit_button")]
    assert submit
    submit[0].click().run()
    assert not at.exception, at.exception
    suite = at.session_state["suite_results"]
    assert len(suite) == 3 * 3 * 3 and all(r.status == "ok" for r in suite)


def test_algorithm_details_page(with_algos):
    at = make_app("algorithm_details").run()
    assert not at.exception, at.exception
    assert len(at.expander) == len(registry.all_specs())


def test_course_preset_loads_and_runs(with_algos):
    at = make_app("home").run()
    at.radio[0].set_value("course").run()
    assert not at.exception, at.exception
    next(sb for sb in at.selectbox if sb.label.startswith("Test input")).set_value(
        "Counting · k=4 · A = [4, 1, 3, 4, 0, 2, 1, 4]").run()
    next(b for b in at.button if b.label == "Load test input").click().run()
    assert at.session_state["input_spec"].as_list() == [4, 1, 3, 4, 0, 2, 1, 4]
    next(r for r in at.radio if r.label == "Selection").set_value("All available").run()
    next(b for b in at.button if b.label == "Run benchmark").click().run()
    assert not at.exception, at.exception
    # the counting reference algo returns a trace -> Steps panel must show it
    assert any("c = [" in c.value for c in at.code)


def test_distinct_checkbox_generates_1_to_n():
    at = make_app("home").run()
    at.radio[0].set_value("reversed").run()
    cb = next(c for c in at.checkbox if c.label.startswith("Use distinct"))
    assert cb.value is True
    next(b for b in at.button if b.label == "Generate array").click().run()
    assert at.session_state["input_spec"].as_list() == list(range(10, 0, -1))
    cb = next(c for c in at.checkbox if c.label.startswith("Use distinct"))
    cb.set_value(False).run()
    next(b for b in at.button if b.label == "Generate array").click().run()
    spec = at.session_state["input_spec"]
    assert spec.distinct is False and spec.seed == 42 and spec.as_list() == sorted(spec.as_list(), reverse=True)


def test_results_page_theory_table_and_nested_expanders(with_algos):
    from core.benchmark import run_benchmark
    at = make_app("benchmark_results").run()
    at.session_state["last_results"] = run_benchmark(
        list(range(10, 0, -1)), [registry.get_spec("t_ins"), registry.get_spec("t_cnt")], "reversed")
    at.run()
    assert not at.exception, at.exception
    # counting ref algo has no bounds -> n/a; insertion has them -> within
    at2 = make_app("algorithm_details").run()
    at2.session_state["last_results"] = at.session_state["last_results"]
    at2.run()
    assert not at2.exception, at2.exception
