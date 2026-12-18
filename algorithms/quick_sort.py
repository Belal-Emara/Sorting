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

    def sort(low, high):
        if low < high:
            p = partition(low, high)
            sort(low, p - 1)
            sort(p + 1, high)

    sort(0, len(arr) - 1)
    return arr, {"metric_name": "comparisons", "count": comparisons, "trace": trace}
