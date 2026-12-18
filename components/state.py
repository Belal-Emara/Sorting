"""Session-state helpers shared by all pages."""

from __future__ import annotations

import streamlit as st

from core.array_generator import InputSpec
from core.benchmark import RunResult

INPUT = "input_spec"
RESULTS = "last_results"
SUITE = "suite_results"
SUITE_CONFIG = "suite_config"
SELECTED = "selected_keys"


def get_input() -> InputSpec | None:
    return st.session_state.get(INPUT)


def set_input(spec: InputSpec) -> None:
    st.session_state[INPUT] = spec
    st.session_state.pop(RESULTS, None)  # results belong to the previous input


def get_results() -> list[RunResult]:
    return st.session_state.get(RESULTS, [])


def set_results(results: list[RunResult]) -> None:
    st.session_state[RESULTS] = results


def get_suite() -> list[RunResult]:
    return st.session_state.get(SUITE, [])


def set_suite(results: list[RunResult], config: dict) -> None:
    st.session_state[SUITE] = results
    st.session_state[SUITE_CONFIG] = config
