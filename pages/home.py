"""Dashboard: configure the input, pick algorithms, run the benchmark."""

from __future__ import annotations

import streamlit as st

from components import charts, state
from components.results_table import render_outputs, render_results_table, render_traces
from components.styles import badge, page_header
from core import registry
from core.array_generator import (
    ALLOWED_SIZES,
    COURSE_TESTS,
    InputSpec,
    generate_array,
    new_seed,
    parse_custom_array,
    summarize,
)
from core.benchmark import STATUS_LABELS, run_benchmark

KIND_LABELS = {
    "random": "Random",
    "sorted": "Already sorted",
    "reversed": "Reversed",
    "custom": "Custom (manual)",
    "course": "Course test input",
}
COMPACT_THRESHOLD = 40  # show every value up to this size; summarize beyond


# ---------------------------------------------------------------------------
# Input configuration
# ---------------------------------------------------------------------------
def _input_section() -> None:
    st.subheader("1 · Input")
    kind = st.radio(
        "Input source",
        list(KIND_LABELS),
        format_func=KIND_LABELS.get,
        horizontal=True,
        help="Sorted and reversed arrays use the same seeded random draw as 'random', then order it.",
    )

    if kind == "course":
        label = st.selectbox("Test input from the project sheet", list(COURSE_TESTS))
        if st.button("Load test input", type="primary"):
            course_kind, values = COURSE_TESTS[label]
            state.set_input(InputSpec(course_kind, tuple(values), label=label))
        return

    if kind == "custom":
        text = st.text_area(
            "Values (integers separated by commas, spaces or new lines)",
            value="5, 3, 8, 1, 9, 2, 5",
            height=90,
        )
        if st.button("Use this array", type="primary"):
            try:
                values = parse_custom_array(text)
            except ValueError as exc:
                st.error(str(exc))
            else:
                state.set_input(InputSpec("custom", tuple(values)))
                if not values:
                    st.warning("Empty array accepted: algorithms must handle n = 0.")
        return

    ordered = kind in ("sorted", "reversed")
    distinct = False
    if ordered:
        distinct = st.checkbox(
            "Use distinct values (1 … n for sorted, n … 1 for reversed)",
            value=True,
            help="Matches the course test input: insertion sort then gives exactly n − 1 "
            "(sorted) and n(n − 1)/2 (reversed) comparisons. Untick to sort/reverse a random draw "
            "(may contain duplicates).",
        )
    c1, c2, c3 = st.columns(3)
    n = c1.radio("Array size (n)", ALLOWED_SIZES, horizontal=True)
    min_v = c2.number_input("Minimum value", value=0, step=1, disabled=distinct)
    max_v = c3.number_input("Maximum value", value=1000, step=1, disabled=distinct)
    s1, s2 = st.columns([1, 2])
    use_seed = s1.checkbox(
        "Fixed random seed", value=True, help="Same seed + settings = same array.", disabled=distinct
    )
    seed = s2.number_input("Seed", value=42, step=1, min_value=0, disabled=distinct or not use_seed)

    if st.button("Generate array", type="primary"):
        if min_v > max_v and not distinct:
            st.error("Minimum value must not exceed maximum value.")
            return
        used_seed = int(seed) if (use_seed or distinct) else new_seed()
        values = generate_array(kind, int(n), int(min_v), int(max_v), used_seed, distinct)
        state.set_input(
            InputSpec(
                kind, tuple(values), None if distinct else used_seed,
                None if distinct else int(min_v), None if distinct else int(max_v), distinct,
            )
        )


def _show_array(spec: InputSpec) -> None:
    values = spec.as_list()
    st.markdown(f"**Original array (before sorting)**" + (f" · {spec.label}" if spec.label else ""))
    if len(values) <= COMPACT_THRESHOLD:
        st.code(str(values) if values else "[] (empty)", language=None)
        return
    info = summarize(values)
    c = st.columns(5)
    c[0].metric("n", f"{info['n']:,}")
    c[1].metric("Min", info["min"])
    c[2].metric("Max", info["max"])
    c[3].metric("Mean", f"{info['mean']:.1f}")
    c[4].metric("Distinct", f"{info['distinct']:,}")
    st.code(f"{values[:8]} … {values[-8:]}", language=None)
    st.altair_chart(charts.array_preview_chart(values), width="stretch")
    st.download_button(
        "Download full array (CSV)",
        ",".join(map(str, values)).encode(),
        file_name="input_array.csv",
        mime="text/csv",
    )


# ---------------------------------------------------------------------------
# Algorithm selection
# ---------------------------------------------------------------------------
def _algorithm_section() -> list[registry.AlgorithmSpec]:
    st.subheader("2 · Algorithms")
    specs = registry.all_specs()
    resolutions = {s.key: registry.resolve(s) for s in specs}
    available = [s for s in specs if resolutions[s.key].available]
    unavailable = [s for s in specs if not resolutions[s.key].available]

    if unavailable:
        with st.container(border=True):
            st.markdown("**Not available yet** — these are registered but cannot run:")
            for s in unavailable:
                res = resolutions[s.key]
                tag = "unavailable" if res.state == "unavailable" else "failed"
                st.markdown(f"{badge(tag)} &nbsp;**{s.name}** — {res.reason}", unsafe_allow_html=True)

    if not available:
        st.info("No algorithm is implemented yet. Integrate one (see README) and it will appear here.")
        return []

    mode = st.radio(
        "Selection",
        ["One", "Multiple", "All available"],
        horizontal=True,
        help="Only implemented algorithms can be executed.",
    )
    names = {s.name: s for s in available}
    if mode == "One":
        choice = st.selectbox("Algorithm", list(names))
        return [names[choice]]
    if mode == "Multiple":
        chosen = st.multiselect("Algorithms", list(names), default=list(names))
        return [names[c] for c in chosen]
    return available


# ---------------------------------------------------------------------------
# Run + summary
# ---------------------------------------------------------------------------
def _run_section(spec: InputSpec | None, selected: list[registry.AlgorithmSpec]) -> None:
    st.subheader("3 · Run")
    repeats = st.number_input(
        "Repeats per algorithm",
        min_value=1,
        max_value=25,
        value=1,
        help="The reported time is the median. Operation counts come from the last repeat.",
    )
    disabled = spec is None or not selected
    if st.button("Run benchmark", type="primary", disabled=disabled):
        results = run_benchmark(spec.as_list(), selected, spec.kind, int(repeats))
        state.set_results(results)
    if spec is None:
        st.caption("Generate or enter an input array first.")


def _summary(spec: InputSpec | None) -> None:
    results = state.get_results()
    if not results:
        return
    st.divider()
    st.subheader("Latest run")
    counts = {k: sum(r.status == k for r in results) for k in STATUS_LABELS}
    cols = st.columns(4)
    cols[0].metric("Verified OK", counts["ok"], help="Sorted, a permutation of the input, input untouched.")
    problems = counts["failed"] + counts["incorrect"]
    cols[1].metric("Failed / incorrect", problems)
    cols[2].metric("Skipped / unavailable", counts["skipped"] + counts["unavailable"])
    ok = [r for r in results if r.status == "ok"]
    if ok:
        fastest = min(ok, key=lambda r: r.time_s)
        cols[3].metric("Fastest", fastest.algorithm, f"{fastest.time_ms:.4f} ms", delta_color="off")
    else:
        cols[3].metric("Fastest", "—")
    render_results_table(results, key="home")
    st.markdown("**Sorted output**")
    render_outputs(results, key="home")
    st.markdown("**Steps**")
    render_traces(results)
    st.caption("Charts and the counted-vs-Θ table are on the **Benchmark Results** page.")


def render() -> None:
    page_header("Sorting Algorithms Dashboard", "Configure one input, run every selected algorithm on identical copies of it.")
    spec = state.get_input()

    left, right = st.columns([3, 2], gap="large")
    with left:
        _input_section()
        spec = state.get_input()
        if spec is not None:
            _show_array(spec)
    with right:
        selected = _algorithm_section()
        _run_section(spec, selected)

    _summary(spec)
