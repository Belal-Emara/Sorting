"""Results page: table, bar charts, and the size / input-kind experiment suite."""

from __future__ import annotations

import streamlit as st

from components import charts, state
from components.results_table import (
    numeric_frame,
    render_outputs,
    render_results_table,
    render_theory_table,
    render_traces,
)
from components.styles import page_header
from core import registry
from core.array_generator import ALLOWED_SIZES, GENERATED_KINDS, new_seed
from core.benchmark import run_suite


def _latest_run() -> None:
    results = state.get_results()
    spec = state.get_input()
    st.subheader("Latest run")
    if not results:
        st.info("No run yet. Configure an input and press **Run benchmark** on the Dashboard page.")
        return
    if spec is not None:
        c = st.columns(3)
        c[0].metric("Input kind", spec.kind)
        c[1].metric("n", f"{spec.n:,}")
        c[2].metric("Seed", spec.seed if spec.seed is not None else "—")

    render_results_table(results, key="results_page")
    for r in results:
        if r.status == "failed" and r.extras.get("traceback"):
            with st.expander(f"Traceback: {r.algorithm}"):
                st.code(r.extras["traceback"], language=None)

    st.markdown("**Sorted output**")
    render_outputs(results, key="results_page")
    st.markdown("**Counted steps vs. Θ / recurrence**")
    render_theory_table(results, key="latest")
    st.markdown("**Step printouts**")
    render_traces(results)

    df = numeric_frame(results)
    if df.empty:
        st.warning("No successful runs to chart. Unavailable algorithms are not charted.")
        return
    if charts.mixed_metrics(df):
        st.warning(charts.METRIC_NOTE)
    a, b = st.columns(2)
    a.altair_chart(charts.count_bar_chart(df), width="stretch")
    b.altair_chart(charts.time_bar_chart(df), width="stretch")


def _suite_section() -> None:
    st.subheader("Size and input-kind comparison")
    st.caption(
        "Runs real benchmarks across several sizes and input orders. Every algorithm sees the "
        "same data for a given size and kind. Nothing is shown until you run it."
    )
    runnable = [s for s in registry.all_specs() if registry.resolve(s).available]
    if not runnable:
        st.info("No algorithm is implemented yet, so there is nothing to compare.")
        return

    spec = state.get_input()
    default_min = spec.min_value if spec and spec.min_value is not None else 0
    default_max = spec.max_value if spec and spec.max_value is not None else 1000
    default_seed = spec.seed if spec and spec.seed is not None else 42

    with st.form("suite_form"):
        c1, c2 = st.columns(2)
        sizes = c1.multiselect("Sizes", ALLOWED_SIZES, default=list(ALLOWED_SIZES))
        kinds = c2.multiselect("Input kinds", GENERATED_KINDS, default=list(GENERATED_KINDS))
        names = st.multiselect("Algorithms", [s.name for s in runnable], default=[s.name for s in runnable])
        distinct = st.checkbox(
            "Sorted = 1 … n, reversed = n … 1 (course test input, distinct values)",
            value=True,
            help="Random input still uses the min/max/seed below.",
        )
        d1, d2, d3, d4 = st.columns(4)
        min_v = d1.number_input("Minimum value (random)", value=int(default_min), step=1)
        max_v = d2.number_input("Maximum value (random)", value=int(default_max), step=1)
        seed = d3.number_input("Seed (random)", value=int(default_seed), step=1, min_value=0)
        repeats = d4.number_input("Repeats", min_value=1, max_value=25, value=1)
        go = st.form_submit_button("Run comparison suite", type="primary")

    if go:
        if not (sizes and kinds and names):
            st.error("Choose at least one size, input kind and algorithm.")
        elif min_v > max_v:
            st.error("Minimum value must not exceed maximum value.")
        else:
            bar = st.progress(0.0, text="Starting…")
            chosen = [s for s in runnable if s.name in names]
            results = run_suite(
                chosen, sorted(sizes), kinds, int(min_v), int(max_v), int(seed), int(repeats),
                progress=lambda f, label: bar.progress(f, text=label),
                distinct=distinct,
            )
            bar.empty()
            state.set_suite(results, {"min": int(min_v), "max": int(max_v), "seed": int(seed), "repeats": int(repeats), "distinct": distinct})

    suite = state.get_suite()
    if not suite:
        return
    cfg = st.session_state.get(state.SUITE_CONFIG, {})
    st.caption(
        f"Suite settings: values {cfg.get('min')}…{cfg.get('max')}, seed {cfg.get('seed')}, "
        f"{cfg.get('repeats')} repeat(s)"
        + (", sorted/reversed = 1…n / n…1." if cfg.get("distinct") else ".")
    )
    bad = [r for r in suite if r.status != "ok"]
    if bad:
        st.error(f"{len(bad)} run(s) did not verify. See the table below.")
    df = numeric_frame(suite)
    if df.empty:
        render_results_table(suite, key="suite_bad")
        return
    if charts.mixed_metrics(df):
        st.warning(charts.METRIC_NOTE)

    tab_size, tab_kind, tab_table, tab_theory = st.tabs(
        ["Across input sizes", "Across input kinds", "All runs", "Counted vs. Θ"]
    )
    with tab_size:
        a, b = st.columns(2)
        value_label = a.radio("Value", ["Execution time", "Operation count"], horizontal=True, key="size_val")
        kind_options = [k for k in GENERATED_KINDS if k in set(df["input_kind"])]
        kind = b.selectbox("Input kind", kind_options, key="size_kind")
        value = "time_ms" if value_label == "Execution time" else "count"
        if df[df["input_kind"] == kind]["n"].nunique() < 2:
            st.info("Run the suite with at least two sizes to see scaling.")
        st.altair_chart(charts.size_chart(df, value, kind), width="stretch")
        st.caption("Both axes are logarithmic (symlog for values) so small and large sizes stay readable.")
    with tab_kind:
        a, b = st.columns(2)
        value_label = a.radio("Value", ["Execution time", "Operation count"], horizontal=True, key="kind_val")
        sizes_present = sorted(df["n"].unique().tolist())
        n = b.selectbox("Array size (n)", sizes_present, index=len(sizes_present) - 1, key="kind_n")
        value = "time_ms" if value_label == "Execution time" else "count"
        if df[df["n"] == n]["input_kind"].nunique() < 2:
            st.info("Run the suite with more than one input kind to compare orders.")
        st.altair_chart(charts.kind_chart(df, value, int(n)), width="stretch")
    with tab_table:
        render_results_table(suite, key="suite")
    with tab_theory:
        render_theory_table(suite, key="suite_theory")


def render() -> None:
    page_header("Benchmark Results", "Measured results only. Nothing here is estimated or pre-filled.")
    _latest_run()
    st.divider()
    _suite_section()
