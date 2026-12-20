"""Insertion Sort: in-place on a copy of the input list.

Contract:
    Returns ``(sorted_copy, stats)`` without modifying the input list.
    ``stats`` contains:
      - ``"metric_name"``: ``"comparisons"``
      - ``"count"``: number of element-to-element comparisons (``key`` vs. ``array[j]``).
      - ``"trace"``: for inputs of length <= 20, one line per outer-loop pass
        showing the inserted key and array state; empty for larger inputs.
"""


def insertion_sort(array):
    array = array.copy()
    comparisons = 0
    trace = []
    trace_enabled = len(array) <= 20

    for i in range(1, len(array)):
        key = array[i]
        j = i - 1  # for moving backward

        while j >= 0:
            comparisons += 1
            if key > array[j]:
                break
            array[j + 1] = array[j]
            j -= 1

        array[j + 1] = key
        if trace_enabled:
            trace.append(f"pass {i} (key={key}) -> {array}")

    stats = {
        "metric_name": "comparisons",
        "count": comparisons,
        "trace": trace,
    }
    return array, stats
