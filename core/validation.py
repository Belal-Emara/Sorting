"""Correctness checks used by the benchmark. No Streamlit imports."""

from __future__ import annotations

from collections import Counter
from typing import Any, Sequence


def is_sorted_ascending(values: Sequence[Any]) -> bool:
    """True if values are in non-decreasing order (empty / 1 element are sorted)."""
    return all(values[i] <= values[i + 1] for i in range(len(values) - 1))


def is_permutation(result: Sequence[Any], original: Sequence[Any]) -> bool:
    """True if result holds exactly the same elements (with multiplicity) as original."""
    return len(result) == len(original) and Counter(result) == Counter(original)


def validate_stats(stats: Any) -> str | None:
    """Check the statistics dictionary against the common interface.

    Returns an error message, or None if the dictionary is valid.
    """
    if not isinstance(stats, dict):
        return f"stats must be a dict, got {type(stats).__name__}"
    name = stats.get("metric_name")
    if not isinstance(name, str) or not name.strip():
        return "stats['metric_name'] must be a non-empty string"
    count = stats.get("count")
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        return "stats['count'] must be a non-negative integer"
    trace = stats.get("trace")
    if trace is not None and not isinstance(trace, (list, tuple)):
        return "stats['trace'] must be a list of lines (strings)"
    return None


def has_negative(values: Sequence[Any]) -> bool:
    return any(v < 0 for v in values)
