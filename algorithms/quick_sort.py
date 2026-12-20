def quick_sort(array):
    arr = array.copy()
    comparisons = 0
    trace = []

    def partition(low, high):
        nonlocal comparisons
        pivot = arr[low]
        i = low
        for j in range(low + 1, high + 1):
            comparisons += 1
            if arr[j] <= pivot:
                i += 1
                arr[i], arr[j] = arr[j], arr[i]
        arr[low], arr[i] = arr[i], arr[low]
        if len(arr) <= 20:
            trace.append(f"pivot={pivot} -> {arr}")
        return i

    if len(arr) > 1:
        stack = [(0, len(arr) - 1)]
        while stack:
            low, high = stack.pop()
            p = partition(low, high)
            if p + 1 < high:
                stack.append((p + 1, high))
            if low < p - 1:
                stack.append((low, p - 1))

    return arr, {"metric_name": "comparisons", "count": comparisons, "trace": trace}
