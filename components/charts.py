"""Altair charts. Every function takes the DataFrame from results_table.numeric_frame."""

from __future__ import annotations

import altair as alt
import pandas as pd

from core import registry

KIND_COLORS = {"random": "#56B4E9", "sorted": "#D55E00", "reversed": "#7A7A7A"}
HEIGHT = 320


def _algo_scale(names: list[str]) -> alt.Scale:
    by_name = {s.name: s.color for s in registry.all_specs()}
    domain = [n for n in names if n in by_name]
    return alt.Scale(domain=domain, range=[by_name[n] for n in domain])


def _title(text: str, sub: str | None = None) -> alt.TitleParams:
    return alt.TitleParams(text, subtitle=sub, anchor="start", fontSize=15, subtitleFontSize=12)


def mixed_metrics(df: pd.DataFrame) -> bool:
    return df["metric"].nunique() > 1


METRIC_NOTE = (
    "Operation counts use different definitions (e.g. comparisons vs. operations), "
    "so they are not directly equivalent. Compare within one metric, or use execution time."
)


def count_bar_chart(df: pd.DataFrame) -> alt.Chart:
    """Chart 1: operation counts, coloured by metric so mixed definitions are visible."""
    metrics = sorted(df["metric"].unique())
    sub = "Different metrics are NOT directly equivalent" if len(metrics) > 1 else f"Metric: {metrics[0]}"
    return (
        alt.Chart(df, height=HEIGHT, title=_title("Operation count", sub))
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("algorithm:N", title=None, sort=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("count:Q", title="Count"),
            color=alt.Color(
                "metric:N",
                title="Metric",
                scale=alt.Scale(domain=metrics, range=["#4C78A8", "#F58518", "#54A24B", "#B279A2"][: len(metrics)]),
            ),
            tooltip=[
                alt.Tooltip("algorithm:N", title="Algorithm"),
                alt.Tooltip("metric:N", title="Metric"),
                alt.Tooltip("count:Q", title="Count", format=","),
            ],
        )
    )


def time_bar_chart(df: pd.DataFrame) -> alt.Chart:
    """Chart 2: execution time per algorithm."""
    return (
        alt.Chart(df, height=HEIGHT, title=_title("Execution time", "Median of repeats, algorithm call only"))
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("algorithm:N", title=None, sort=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("time_ms:Q", title="Time (ms)"),
            color=alt.Color("algorithm:N", legend=None, scale=_algo_scale(list(df["algorithm"].unique()))),
            tooltip=[
                alt.Tooltip("algorithm:N", title="Algorithm"),
                alt.Tooltip("time_ms:Q", title="Time (ms)", format=".4f"),
            ],
        )
    )


def size_chart(df: pd.DataFrame, value: str, kind: str) -> alt.Chart:
    """Chart 3: algorithms across input sizes, for one input kind.

    value: "time_ms" or "count".
    """
    data = df[df["input_kind"] == kind]
    is_time = value == "time_ms"
    names = list(data["algorithm"].unique())
    sub = f"Input kind: {kind}" + ("" if is_time or not mixed_metrics(data) else " · metrics differ, not equivalent")
    base = alt.Chart(data, height=HEIGHT, title=_title("Scaling with input size", sub)).encode(
        x=alt.X("n:Q", title="n", scale=alt.Scale(type="log"), axis=alt.Axis(values=sorted(data["n"].unique().tolist()))),
        y=alt.Y(f"{value}:Q", title="Time (ms)" if is_time else "Count", scale=alt.Scale(type="symlog")),
        color=alt.Color("algorithm:N", title="Algorithm", scale=_algo_scale(names)),
        tooltip=[
            alt.Tooltip("algorithm:N", title="Algorithm"),
            alt.Tooltip("n:Q", title="n"),
            alt.Tooltip("metric:N", title="Metric"),
            alt.Tooltip("count:Q", title="Count", format=","),
            alt.Tooltip("time_ms:Q", title="Time (ms)", format=".4f"),
        ],
    )
    return base.mark_line(point=alt.OverlayMarkDef(size=60), strokeWidth=2.5)


def kind_chart(df: pd.DataFrame, value: str, n: int) -> alt.Chart:
    """Chart 4: sorted vs. reversed vs. random for one input size."""
    data = df[df["n"] == n]
    is_time = value == "time_ms"
    kinds = [k for k in ("sorted", "reversed", "random") if k in set(data["input_kind"])]
    sub = f"n = {n}" + ("" if is_time or not mixed_metrics(data) else " · metrics differ, not equivalent")
    return (
        alt.Chart(data, height=HEIGHT, title=_title("Effect of input order", sub))
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("algorithm:N", title=None, sort=None, axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("input_kind:N", sort=kinds),
            y=alt.Y(f"{value}:Q", title="Time (ms)" if is_time else "Count"),
            color=alt.Color(
                "input_kind:N",
                title="Input kind",
                sort=kinds,
                scale=alt.Scale(domain=kinds, range=[KIND_COLORS[k] for k in kinds]),
            ),
            tooltip=[
                alt.Tooltip("algorithm:N", title="Algorithm"),
                alt.Tooltip("input_kind:N", title="Input kind"),
                alt.Tooltip("metric:N", title="Metric"),
                alt.Tooltip("count:Q", title="Count", format=","),
                alt.Tooltip("time_ms:Q", title="Time (ms)", format=".4f"),
            ],
        )
    )


def array_preview_chart(values: list[int]) -> alt.Chart:
    """Small line preview of a large array (value vs. position)."""
    df = pd.DataFrame({"index": range(len(values)), "value": values})
    return (
        alt.Chart(df, height=140)
        .mark_line(strokeWidth=1.2, color="#4C78A8")
        .encode(x=alt.X("index:Q", title="Position"), y=alt.Y("value:Q", title="Value"))
    )
