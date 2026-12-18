"""Merge Sort: top-down, stable (left item wins ties).

Contract:
    Returns ``(sorted_copy, stats)`` without modifying the input list.
    ``stats`` contains:
      - ``"metric_name"``: ``"comparisons"``
      - ``"count"``: number of element-to-element comparisons made while
        merging (one per test while both halves still have items; appending
        the remainder of an exhausted half is not counted). This matches the
        bounds in ``core/registry.py`` (``merge_bounds``): best
        ``T(n) = T(floor(n/2)) + T(ceil(n/2)) + floor(n/2)``, worst
        ``T(n) = T(floor(n/2)) + T(ceil(n/2)) + n - 1``, with ``T(1) = 0``.
      - ``"trace"``: for inputs of length <= 20, one line per merge showing
        the left part, right part, and result; empty for larger inputs.
"""

from __future__ import annotations


def merge_sort(array: list[int]) -> tuple[list[int], dict]:
    """Return a stably sorted copy of ``array`` using Merge Sort."""
    comparisons = 0
    trace: list[str] = []
    trace_enabled = len(array) <= 20

    def sort(a: list[int]) -> list[int]:
        nonlocal comparisons
        if len(a) <= 1:
            return a.copy()
        mid = len(a) // 2
        left, right = sort(a[:mid]), sort(a[mid:])

        out: list[int] = []
        i = j = 0
        while i < len(left) and j < len(right):
            comparisons += 1
            if left[i] <= right[j]:
                out.append(left[i])
                i += 1
            else:
                out.append(right[j])
                j += 1
        out += left[i:] + right[j:]

        if trace_enabled:
            trace.append(f"merge {left} + {right} -> {out}")
        return out

    sorted_array = sort(array.copy())
    stats = {
        "metric_name": "comparisons",
        "count": comparisons,
        "trace": trace,
    }
    return sorted_array, stats
