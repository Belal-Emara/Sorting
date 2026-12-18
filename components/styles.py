"""Shared look & feel: CSS, page header, status badges."""

from __future__ import annotations

import streamlit as st

from core.benchmark import STATUS_LABELS

STATUS_COLORS = {
    "ok": "#1B7F5C",
    "unavailable": "#6B7280",
    "skipped": "#9A6700",
    "failed": "#B42318",
    "incorrect": "#B42318",
}

_CSS = """
<style>
  .block-container { padding-top: 2.2rem; max-width: 1280px; }
  h1, h2, h3 { letter-spacing: -0.01em; }
  .page-sub { color: var(--text-color); opacity: .68; margin: -.4rem 0 1.2rem; }
  .badge {
    display: inline-block; padding: 1px 9px; border-radius: 999px;
    font-size: .78rem; font-weight: 600; color: #fff; vertical-align: middle;
  }
  .note { font-size: .85rem; opacity: .75; }
  div[data-testid="stMetricValue"] { font-size: 1.55rem; }
</style>
"""


def inject_css() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def page_header(title: str, subtitle: str) -> None:
    st.title(title)
    st.markdown(f'<div class="page-sub">{subtitle}</div>', unsafe_allow_html=True)


def badge(status: str) -> str:
    """HTML badge for a result/availability status (use with unsafe_allow_html)."""
    color = STATUS_COLORS.get(status, "#6B7280")
    label = STATUS_LABELS.get(status, status.title())
    return f'<span class="badge" style="background:{color}">{label}</span>'
