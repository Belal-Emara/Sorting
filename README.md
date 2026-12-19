# Sorting Algorithms Visualizer & Benchmark Dashboard

A Streamlit dashboard for comparing sorting algorithms (Insertion, Merge, Quick, Counting) on identical inputs. Algorithms plug in through one small interface, so teammates can add their code without touching the GUI.

**Status of the algorithms:** All four sorting algorithms (`insertion_sort`, `merge_sort`, `quick_sort`, `counting_sort`) are implemented in `algorithms/*.py` and available in the GUI. Any new placeholder marked with `IMPLEMENTED = False` is shown as "Unavailable", and no benchmark numbers are ever shown unless a real algorithm produced them.

## Install and run

```bash
pip install -r requirements.txt
streamlit run main.py
```

Python 3.10+ is recommended.

## Using the app

| Page | What it does |
|---|---|
| **Dashboard** | Choose the input (random / sorted / reversed / custom / **course test input**), size (10, 100, 1000), min/max values, optional seed. Pick one, several or all available algorithms, press **Run benchmark**, and read the **Steps** printouts under the table. |
| **Benchmark Results** | Results table, a **counted-vs-Θ table** (counted steps next to the documented best/average/worst and recurrence), operation-count and time bar charts, plus a **comparison suite** that runs sizes × input kinds and charts scaling and input-order effects. |
| **Algorithm Details** | Owner, best/average/worst time, space, operation-count definition, formula/recurrence, and the latest measured count and time. |

Inputs matching the project sheet:

* **Sorted / reversed** default to the distinct values `1 … n` and `n … 1` (untick the box to sort a random draw instead). Insertion sort then gives exactly `n − 1` and `n(n − 1)/2` comparisons. The comparison suite uses the same option.
* **Course test input** loads the fixed arrays from the sheet in one click: `1…10`, `10…1`, `[38, 27, 43, 3, 9, 82, 10, 15, 64, 51]` and the counting-sort array `[4, 1, 3, 4, 0, 2, 1, 4]`.

How a run works, for every selected algorithm:

1. It receives its own copy of the same original array.
2. Only the algorithm call is timed with `time.perf_counter()` (copying, generation, validation and rendering are outside the timer). With *Repeats* > 1 the median time is reported.
3. The result is checked: sorted ascending, an exact permutation of the input, and the input was not modified.
4. The outcome is stored with one of these statuses:

| Status | Meaning |
|---|---|
| OK | Ran and passed every check |
| Unavailable | Not implemented / not registered yet (not an error) |
| Skipped | Input breaks a documented restriction (e.g. negatives for Counting Sort) |
| Failed | Crashed or broke the interface contract |
| Incorrect | Ran, but output failed verification |

Counts from different metrics (e.g. `comparisons` vs `operations`) are **not directly equivalent**; charts and warnings say so. Compare execution time across algorithms, and counts only within one metric.

## Integrating an algorithm

1. Put your code in `algorithms/<name>.py` (replace the placeholder file, or paste your file over it). Keep the function name registered in `core/registry.py` (`insertion_sort`, `merge_sort`, `quick_sort`, `counting_sort`).
2. Make it follow the common interface and **remove the `IMPLEMENTED = False` line**:

   ```python
   def merge_sort(array):
       arr = array.copy()          # never modify the caller's list

       # ... your implementation ...

       stats = {
           "metric_name": "comparisons",   # "operations" for non-comparison sorts
           "count": comparisons,           # non-negative int
           # optional extras are allowed and displayed, e.g. "passes": 3
           # optional step printout (shown in the "Steps" panel):
           "trace": ["pivot=5 -> [3, 1, 2, 5, 9]"],
       }
       return arr, stats
   ```

   The course asks for printed steps in the defence: merge sort each merge (n = 8), quick sort the array after every partition (pivot = first element), counting sort the arrays `c`, `s` and `B`. Build them as a list of strings in `stats["trace"]`, and only for small inputs (e.g. `if len(arr) <= 20:`). Traces are cut off at 1000 lines and are not stored for the comparison suite.
3. Edit that algorithm's entry in `core/registry.py`: set `owner`, and for Counting Sort fill in `metric_definition` and `formula` with your exact operation count. For Quick Sort, adjust the formula text if your partition counts comparisons differently. If your code handles negative numbers, set `supports_negative=True`.
4. Reload the app. It becomes selectable automatically. The counted-vs-Θ table and Algorithm Details page also check Insertion/Merge counts against the documented bounds.

To add a brand-new algorithm, add a module under `algorithms/` and one `AlgorithmSpec(...)` entry in `core/registry.py`. No GUI changes are needed.

Rules: algorithm modules must not import Streamlit, must return `(sorted_list, stats_dict)`, and must not mutate their input.

## Restrictions

* Inputs are integers. Custom arrays accept up to 10,000 values.
* Counting Sort is registered as **not supporting negative values** (typical for basic versions). Negative inputs are *skipped* for it with a clear message until the owner flips `supports_negative`.
* Empty arrays and duplicates are accepted; an algorithm that mishandles them is reported as Failed or Incorrect.
* There is no animated step-by-step visualization. Step *printouts* (text traces) are supported instead through `stats["trace"]`.

## Project layout

```
main.py                     entry point, sidebar navigation
algorithms/                 one module per algorithm: insertion, merge, quick, counting
core/registry.py            central metadata: owners, complexity, formulas, availability
core/benchmark.py           safe execution, timing, verification, comparison suite
core/array_generator.py     random / sorted / reversed / custom input, seeds
core/validation.py          sortedness, permutation and stats checks
components/                 charts, results table, shared styles and session state
pages/                      Dashboard, Benchmark Results, Algorithm Details
tests/                      automated tests (use test-only reference sorts)
```

## Tests

```bash
pip install pytest
python -m pytest -q tests
```

The tests use small reference sorts defined only inside `tests/` to prove the pipeline (timing, verification, status classification, UI flow) works. They are never registered in the real app.
