"""TEST-ONLY sorting functions used to exercise the benchmark pipeline.

They are NOT part of the application and are never registered by default.
"""


def ref_insertion(array):
    arr = array.copy()
    comparisons = 0
    for i in range(1, len(arr)):
        key, j = arr[i], i - 1
        while j >= 0:
            comparisons += 1
            if arr[j] > key:
                arr[j + 1] = arr[j]
                j -= 1
            else:
                break
        arr[j + 1] = key
    return arr, {"metric_name": "comparisons", "count": comparisons}


def ref_merge(array):
    comparisons = 0

    def sort(a):
        nonlocal comparisons
        if len(a) <= 1:
            return a
        mid = len(a) // 2
        left, right = sort(a[:mid]), sort(a[mid:])
        out, i, j = [], 0, 0
        while i < len(left) and j < len(right):
            comparisons += 1
            if left[i] <= right[j]:
                out.append(left[i]); i += 1
            else:
                out.append(right[j]); j += 1
        return out + left[i:] + right[j:]

    arr = array.copy()
    out = sort(arr)
    return out, {"metric_name": "comparisons", "count": comparisons, "trace": [f"merge -> {out}"]}


def ref_counting(array):
    arr = array.copy()
    if not arr:
        return arr, {"metric_name": "operations", "count": 0, "passes": 0}
    lo, hi = min(arr), max(arr)
    counts = [0] * (hi - lo + 1)
    ops = 0
    for v in arr:
        counts[v - lo] += 1; ops += 1
    out = []
    for i, c in enumerate(counts):
        out.extend([i + lo] * c); ops += 1 + c
    return out, {"metric_name": "operations", "count": ops, "passes": 2, "trace": [f"c = {counts}", f"B = {out}"]}


# --- deliberately broken ones, to prove the checks catch them ---------------
def bad_unsorted(array):
    return array.copy(), {"metric_name": "comparisons", "count": 0}


def bad_mutates(array):
    array.sort()
    return array, {"metric_name": "comparisons", "count": 0}


def bad_drops_items(array):
    return sorted(array)[:-1] if array else [], {"metric_name": "comparisons", "count": 0}


def bad_crash(array):
    raise ValueError("boom")


def bad_contract(array):
    return sorted(array)


def bad_stats(array):
    return sorted(array), {"metric_name": "comparisons", "count": "many"}


def not_yet(array):
    raise NotImplementedError("still being written")


def bad_trace(array):
    return sorted(array), {"metric_name": "comparisons", "count": 0, "trace": "not a list"}


def huge_trace(array):
    return sorted(array), {"metric_name": "comparisons", "count": 0, "trace": [f"line {i}" for i in range(5000)]}
