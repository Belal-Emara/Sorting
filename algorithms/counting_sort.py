"""Stable Counting Sort for non-negative integers.

Contract:
    Returns ``(sorted_copy, stats)`` without modifying the input list.
    ``stats`` contains:
      - ``"metric_name"``: ``"operations"``
      - ``"count"``: total loop iterations across the 3 core passes:
        counting frequencies (n) + prefix sums (k - 1) + stable placement (n) = 2n + k - 1
        (0 for an empty input), where ``k = max(array) + 1``.
      - ``"trace"``: list of 3 strings showing the count array ``c``,
        running sum ``s``, and sorted output ``B``.
"""

from __future__ import annotations


def counting_sort(array: list[int]) -> tuple[list[int], dict]:
    """Return a stably sorted copy of ``array`` using Counting Sort.

    Supports non-negative integers only (0..max). Raises ``ValueError`` if any
    element is negative, or ``TypeError`` if any element is not an integer.
    """
    if not array:
        return [], {
            "metric_name": "operations",
            "count": 0,
            "trace": ["c = []", "s = []", "B = []"],
        }

    for value in array:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"Counting Sort requires integers, got {type(value).__name__}.")
        if value < 0:
            raise ValueError(f"Counting Sort only supports non-negative integers, got {value}.")

    max_val = max(array)
    k = max_val + 1
    operations = 0

    counts = [0] * k
    for value in array:
        counts[value] += 1
        operations += 1

    running_sum = counts.copy()
    for i in range(1, k):
        running_sum[i] += running_sum[i - 1]
        operations += 1

    running_sum_snapshot = running_sum.copy()

    output = [0] * len(array)
    reversed_array = reversed(array)
    for value in reversed_array:
        running_sum[value] -= 1
        output[running_sum[value]] = value
        operations += 1

    stats = {
        "metric_name": "operations",
        "count": operations,
        "trace": [
            f"c = {counts}",
            f"s = {running_sum_snapshot}",
            f"B = {output}",
        ],
    }
    return output, stats
