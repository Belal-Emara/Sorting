"""Per-algorithm reference cards plus the latest measured values."""

from __future__ import annotations

import streamlit as st

from components import state
from components.results_table import render_outputs
from components.styles import badge, page_header
from core import registry
from core.benchmark import UNAVAILABLE, FAILED


def _measured(spec: registry.AlgorithmSpec) -> None:
    results = [r for r in state.get_results() if r.key == spec.key]
    st.markdown("**Latest measurement**")
    if not results:
        st.caption("Not measured yet. Run a benchmark on the Dashboard page.")
        return
    r = results[-1]
    if r.status in (UNAVAILABLE, FAILED, "skipped"):
        st.markdown(f"{badge(r.status)} &nbsp;{r.message}", unsafe_allow_html=True)
        return
    c = st.columns(4)
    c[0].metric("n", f"{r.n:,}")
    c[1].metric(f"Count ({r.metric_name})", f"{r.count:,}")
    c[2].metric("Execution time", f"{r.time_ms:.4f} ms")
    c[3].metric("Verification", "Passed" if r.status == "ok" else "Failed")
    if r.status != "ok":
        st.error(r.message)
    if r.extras:
        st.caption("Extra stats: " + ", ".join(f"{k} = {v}" for k, v in r.extras.items()))
    if r.output is not None:
        render_outputs([r], key=f"details_{spec.key}", nested=True)
    if r.trace:  # this card is already inside an expander, so no nested expander here
        st.markdown(f"**Steps** · {len(r.trace)} line(s)")
        st.code("\n".join(r.trace), language=None)
        if r.trace_truncated:
            st.caption("Trace cut off at 1000 lines.")
    if spec.bounds is not None and r.in_documented_range is not None:
        low, high = spec.bounds(r.n)
        verdict = "within" if r.in_documented_range else "OUTSIDE"
        st.caption(
            f"Documented range for n = {r.n:,}: {low:,} … {high:,} {spec.metric_name}. "
            f"The measured count is {verdict} that range."
        )
    if r.metric_name != spec.metric_name:
        st.warning(
            f"The algorithm reports '{r.metric_name}' but the registry documents '{spec.metric_name}'. "
            "Update the registry entry so the definition matches."
        )


def _card(spec: registry.AlgorithmSpec) -> None:
    res = registry.resolve(spec)
    state_tag = "ok" if res.available else res.state
    label = "Available" if res.available else None
    header = f"{spec.name}"
    with st.expander(header, expanded=res.available or len(registry.all_specs()) <= 4):
        top = st.columns([3, 2])
        top[0].markdown(f"**Owner:** {spec.owner}")
        if res.available:
            top[1].markdown(f'<span class="badge" style="background:#1B7F5C">{label}</span>', unsafe_allow_html=True)
        else:
            top[1].markdown(badge(state_tag), unsafe_allow_html=True)
            st.caption(res.reason)

        c = st.columns(4)
        c[0].metric("Best", spec.best)
        c[1].metric("Average", spec.average)
        c[2].metric("Worst", spec.worst)
        c[3].metric("Space", spec.space)

        st.markdown(f"**Operation count:** `{spec.metric_name}`")
        st.markdown(spec.metric_definition)
        st.markdown("**Formula / recurrence**")
        st.markdown(spec.formula)
        if spec.restrictions:
            st.info(spec.restrictions)
        elif spec.supports_negative:
            st.caption("Supports negative values.")
        st.divider()
        _measured(spec)


def render() -> None:
    page_header(
        "Algorithm Details",
        "Reference data comes from the central registry (core/registry.py); measurements come from your latest run.",
    )
    for spec in registry.all_specs():
        _card(spec)
