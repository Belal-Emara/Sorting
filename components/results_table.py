"""Results table: DataFrame conversion and rendering."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core import registry
from core.benchmark import (
    FAILED,
    INCORRECT,
    SKIPPED,
    STATUS_LABELS,
    UNAVAILABLE,
    RunResult,
)

COLUMNS = ["Algorithm", "Input Kind", "n", "Metric", "Count", "Execution Time (ms)", "Status", "Details"]


def results_to_dataframe(results: list[RunResult]) -> pd.DataFrame:
    rows = []
    for r in results:
        rows.append(
            {
                "Algorithm": r.algorithm,
                "Input Kind": r.input_kind,
                "n": r.n,
                "Metric": r.metric_name or "—",
                "Count": r.count,
                "Execution Time (ms)": r.time_ms,
                "Status": STATUS_LABELS.get(r.status, r.status),
                "Details": r.message,
            }
        )
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["Count"] = df["Count"].astype("Int64")
    return df


def numeric_frame(results: list[RunResult]) -> pd.DataFrame:
    """Only rows with real measurements (status OK), with machine-friendly columns for charts."""
    rows = [
        {
            "algorithm": r.algorithm,
            "key": r.key,
            "input_kind": r.input_kind,
            "n": r.n,
            "metric": r.metric_name,
            "count": r.count,
            "time_ms": r.time_ms,
        }
        for r in results
        if r.status == "ok"
    ]
    return pd.DataFrame(rows, columns=["algorithm", "key", "input_kind", "n", "metric", "count", "time_ms"])


_ROW_TINTS = {
    STATUS_LABELS[UNAVAILABLE]: "rgba(107,114,128,0.14)",
    STATUS_LABELS[SKIPPED]: "rgba(154,103,0,0.16)",
    STATUS_LABELS[FAILED]: "rgba(180,35,24,0.16)",
    STATUS_LABELS[INCORRECT]: "rgba(180,35,24,0.16)",
}


def _tint(row: pd.Series) -> list[str]:
    color = _ROW_TINTS.get(row["Status"], "")
    return [f"background-color: {color}" if color else "" for _ in row]


def render_results_table(results: list[RunResult], key: str = "results") -> None:
    if not results:
        st.info("No results yet.")
        return
    df = results_to_dataframe(results)
    st.dataframe(
        df.style.apply(_tint, axis=1),
        hide_index=True,
        width="stretch",
        column_config={
            "n": st.column_config.NumberColumn("n", format="%d"),
            "Count": st.column_config.NumberColumn(
                "Count", format="%d", help="Meaning depends on the Metric column; not comparable across metrics."
            ),
            "Execution Time (ms)": st.column_config.NumberColumn(
                "Execution Time (ms)", format="%.4f", help="Median of the repeats; algorithm call only."
            ),
            "Status": st.column_config.TextColumn(
                "Status",
                help="OK = ran and verified · Unavailable = not implemented yet · "
                "Skipped = input violates a restriction · Failed = crashed / broke the interface · "
                "Incorrect = output failed verification",
            ),
        },
    )
    st.download_button(
        "Download CSV",
        df.to_csv(index=False).encode(),
        file_name="benchmark_results.csv",
        mime="text/csv",
        key=f"dl_{key}",
    )


def theory_dataframe(results: list[RunResult]) -> pd.DataFrame:
    """Counted steps next to the documented Θ and recurrence (one row per verified run)."""
    rows = []
    for r in results:
        if r.status != "ok":
            continue
        spec = registry.get_spec(r.key)
        expected = "—"
        verdict = "n/a"
        if spec.bounds is not None:
            low, high = spec.bounds(r.n)
            expected = f"{low:,}" if low == high else f"{low:,} … {high:,}"
            if r.in_documented_range is not None:
                verdict = "within" if r.in_documented_range else "OUTSIDE"
        rows.append(
            {
                "Algorithm": r.algorithm,
                "Input Kind": r.input_kind,
                "n": r.n,
                "Metric": r.metric_name,
                "Counted": r.count,
                "Expected (formula)": expected,
                "Check": verdict,
                "Best": spec.best,
                "Average": spec.average,
                "Worst": spec.worst,
                "Recurrence / formula": spec.formula,
            }
        )
    return pd.DataFrame(rows)


def render_theory_table(results: list[RunResult], key: str = "theory") -> None:
    df = theory_dataframe(results)
    if df.empty:
        st.info("No verified runs to compare yet.")
        return
    st.dataframe(
        df,
        hide_index=True,
        width="stretch",
        column_config={
            "Counted": st.column_config.NumberColumn("Counted", format="%d"),
            "Check": st.column_config.TextColumn(
                "Check",
                help="'within' = counted value lies inside the range given by the documented formula. "
                "n/a = no closed form documented for this algorithm.",
            ),
        },
    )
    st.caption(
        "Expected (formula) is the best…worst count from the registry's formula for this n. "
        "Sorted and reversed inputs should land on its two ends."
    )


OUTPUT_COMPACT_THRESHOLD = 40  # print every value up to this size; preview + CSV beyond


def _render_output_body(r: RunResult, button_key: str) -> None:
    assert r.output is not None
    values = r.output
    if len(values) <= OUTPUT_COMPACT_THRESHOLD:
        st.code(str(values) if values else "[] (empty)", language=None)
        return
    st.code(f"{values[:12]} … {values[-12:]}", language=None)
    st.caption(f"Showing first 12 and last 12 of {len(values):,} elements.")
    st.download_button(
        f"Download {r.algorithm} output (CSV)",
        ",".join(map(str, values)).encode(),
        file_name=f"{r.key}_sorted_output.csv",
        mime="text/csv",
        key=button_key,
    )


def render_outputs(results: list[RunResult], key: str = "outputs", nested: bool = False) -> None:
    """Sorted output arrays returned by each executed algorithm.

    nested=True is for use inside another expander (Streamlit forbids nesting),
    so the output is shown under a plain label instead of its own expander.
    """
    with_output = [r for r in results if r.output is not None]
    if not with_output:
        st.caption("No sorted output available for this run.")
        return
    for idx, r in enumerate(with_output):
        assert r.output is not None
        suffix = "" if r.status == "ok" else f" ({STATUS_LABELS.get(r.status, r.status)})"
        button_key = f"dl_out_{key}_{r.key}_{idx}"
        if nested:
            st.markdown(f"**Sorted output** · {len(r.output):,} item(s){suffix}")
            _render_output_body(r, button_key)
            continue
        label = f"{r.algorithm} · {len(r.output):,} item(s){suffix}"
        with st.expander(label, expanded=len(with_output) <= 4):
            _render_output_body(r, button_key)


def render_traces(results: list[RunResult], nested: bool = False) -> None:
    """Step printouts that algorithms returned in stats['trace'].

    nested=True is for use inside another expander (Streamlit forbids nesting),
    so each trace is shown under a plain label instead of its own expander.
    """
    traced = [r for r in results if r.status == "ok" and r.trace]
    if not traced:
        st.caption("No step printouts: algorithms return them in stats['trace'] (see README).")
        return
    for r in traced:
        if nested:
            st.markdown(f"**{r.algorithm}** · {len(r.trace)} line(s)")
            st.code("\n".join(r.trace), language=None)
            if r.trace_truncated:
                st.caption("Trace cut off at 1000 lines.")
            continue
        with st.expander(f"{r.algorithm} · {len(r.trace)} line(s)", expanded=len(traced) == 1):
            st.code("\n".join(r.trace), language=None)
            if r.trace_truncated:
                st.caption("Trace cut off at 1000 lines.")
