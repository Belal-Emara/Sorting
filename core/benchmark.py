"""Benchmark runner. No Streamlit imports.

Timing covers ONLY the algorithm call: array generation, copying, validation
and any GUI rendering all happen outside the timed region.
"""

from __future__ import annotations

import statistics
import time
import traceback
from dataclasses import dataclass, field
from typing import Callable, Iterable, Sequence

from core import registry
from core.array_generator import GENERATED_KINDS, generate_array
from core.registry import AlgorithmSpec
from core.validation import has_negative, is_permutation, is_sorted_ascending, validate_stats

# Result statuses (kept distinct on purpose)
OK = "ok"  # ran and passed every check
UNAVAILABLE = "unavailable"  # not implemented / not registered yet (not an error)
SKIPPED = "skipped"  # implemented, but input violates a documented restriction
FAILED = "failed"  # raised an exception or broke the interface contract
INCORRECT = "incorrect"  # ran, but output failed a correctness check

STATUS_LABELS = {
    OK: "OK",
    UNAVAILABLE: "Unavailable",
    SKIPPED: "Skipped",
    FAILED: "Failed",
    INCORRECT: "Incorrect",
}


MAX_TRACE_LINES = 1000  # keep the GUI responsive if an algorithm traces a big input


@dataclass
class RunResult:
    key: str
    algorithm: str
    input_kind: str
    n: int
    status: str
    message: str = ""
    metric_name: str | None = None
    count: int | None = None
    time_s: float | None = None
    extras: dict = field(default_factory=dict)
    sorted_ok: bool | None = None
    permutation_ok: bool | None = None
    input_unmodified: bool | None = None
    in_documented_range: bool | None = None
    repeats: int = 1
    trace: list[str] = field(default_factory=list)  # optional step printout
    trace_truncated: bool = False
    output: list[int] | None = None  # sorted array returned by the algorithm

    @property
    def time_ms(self) -> float | None:
        return None if self.time_s is None else self.time_s * 1000.0


def run_algorithm(
    spec: AlgorithmSpec,
    original: Sequence[int],
    input_kind: str,
    repeats: int = 1,
) -> RunResult:
    """Run one algorithm on an independent copy of ``original`` and verify it."""
    n = len(original)
    base = RunResult(spec.key, spec.name, input_kind, n, UNAVAILABLE, repeats=repeats)

    resolution = registry.resolve(spec)
    if resolution.state == "unavailable":
        base.message = resolution.reason
        return base
    if resolution.state == "failed":
        base.status, base.message = FAILED, resolution.reason
        return base

    if not spec.supports_negative and has_negative(original):
        base.status = SKIPPED
        base.message = "Input contains negative values; this algorithm does not support them."
        return base

    snapshot = tuple(original)
    fn = resolution.function
    times: list[float] = []
    result: tuple | None = None
    passed: list[int] = []

    try:
        for _ in range(max(1, repeats)):
            passed = list(snapshot)  # independent copy, created OUTSIDE the timer
            start = time.perf_counter()
            result = fn(passed)
            elapsed = time.perf_counter() - start
            times.append(elapsed)
            if passed != list(snapshot):
                break  # input was mutated; no point repeating
    except NotImplementedError as exc:
        base.message = str(exc) or "Algorithm raised NotImplementedError."
        return base
    except Exception as exc:
        base.status = FAILED
        base.message = f"{type(exc).__name__}: {exc}"
        base.extras = {"traceback": traceback.format_exc(limit=3)}
        return base

    # --- interface contract -------------------------------------------------
    if not (isinstance(result, tuple) and len(result) == 2):
        base.status = FAILED
        base.message = "Algorithm must return a tuple (sorted_array, stats)."
        return base
    output, stats = result
    problem = validate_stats(stats)
    if problem or not isinstance(output, list):
        base.status = FAILED
        base.message = problem or f"Sorted array must be a list, got {type(output).__name__}."
        return base

    # --- correctness --------------------------------------------------------
    sorted_ok = is_sorted_ascending(output)
    permutation_ok = is_permutation(output, snapshot)
    input_unmodified = passed == list(snapshot) and tuple(original) == snapshot

    problems = []
    if not sorted_ok:
        problems.append("output is not sorted ascending")
    if not permutation_ok:
        problems.append("output is not a permutation of the input")
    if not input_unmodified:
        problems.append("the input array was modified (algorithm must copy it)")

    in_range = None
    if spec.bounds is not None and stats["metric_name"] == spec.metric_name:
        low, high = spec.bounds(n)
        in_range = low <= stats["count"] <= high

    base.metric_name = stats["metric_name"]
    base.count = stats["count"]
    base.time_s = statistics.median(times)
    base.extras = {k: v for k, v in stats.items() if k not in ("metric_name", "count", "trace")}
    raw_trace = [str(line) for line in (stats.get("trace") or [])]
    base.trace = raw_trace[:MAX_TRACE_LINES]
    base.trace_truncated = len(raw_trace) > MAX_TRACE_LINES
    base.output = list(output)
    base.sorted_ok = sorted_ok
    base.permutation_ok = permutation_ok
    base.input_unmodified = input_unmodified
    base.in_documented_range = in_range
    base.status = INCORRECT if problems else OK
    base.message = "; ".join(problems)
    return base


def run_benchmark(
    original: Sequence[int],
    specs: Iterable[AlgorithmSpec],
    input_kind: str,
    repeats: int = 1,
) -> list[RunResult]:
    """Run every spec on the SAME input; each gets its own copy."""
    return [run_algorithm(s, original, input_kind, repeats) for s in specs]


def run_suite(
    specs: Iterable[AlgorithmSpec],
    sizes: Iterable[int],
    kinds: Iterable[str],
    min_value: int,
    max_value: int,
    seed: int,
    repeats: int = 1,
    progress: Callable[[float, str], None] | None = None,
    distinct: bool = True,
) -> list[RunResult]:
    """Run each *available* algorithm across sizes x input kinds.

    For a given size every algorithm and every kind is built from the same seed,
    so the comparison is fair. Unavailable algorithms are not executed here.

    distinct=True makes "sorted" = 1…n and "reversed" = n…1 (the course test input).
    Step traces are dropped for suite runs to keep memory small.
    """
    runnable = [s for s in specs if registry.resolve(s).available]
    sizes, kinds = list(sizes), list(kinds)
    total = max(1, len(sizes) * len(kinds) * len(runnable))
    done = 0
    results: list[RunResult] = []
    for n in sizes:
        for kind in kinds:
            if kind not in GENERATED_KINDS:
                raise ValueError(f"Suite kind must be one of {GENERATED_KINDS}")
            data = generate_array(kind, n, min_value, max_value, seed, distinct)
            for spec in runnable:
                result = run_algorithm(spec, data, kind, repeats)
                result.trace, result.trace_truncated = [], False
                result.output = None
                results.append(result)
                done += 1
                if progress:
                    progress(done / total, f"{spec.name} · {kind} · n={n}")
    return results
