"""Sorting algorithm implementations.

Every algorithm lives in its own module and follows the common interface:

    def my_sort(array):
        arr = array.copy()          # never modify the caller's list
        ...
        stats = {"metric_name": "comparisons", "count": comparisons}
        return arr, stats

Comparison sorts report ``"comparisons"``; others report ``"operations"``.
Extra keys (e.g. ``"passes": 3``) are allowed and shown in the GUI.

Optional step printout (the course asks for these in the defence):
    stats["trace"] = ["line 1", "line 2", ...]     # shown in the "Steps" panel
Only record a trace for small inputs, e.g. ``if len(arr) <= 20:``; traces are
cut off at 1000 lines.

Modules here must NOT import Streamlit.
"""
