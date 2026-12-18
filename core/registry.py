"""Central algorithm registry.

This is the ONE place that describes the algorithms: who owns them, their
complexity, how their operation count is defined, and where the code lives.
The GUI only reads from here, so integrating or editing an algorithm never
requires touching GUI code.

Availability rules (see ``resolve``):
  * module cannot be found                    -> unavailable
  * module sets ``IMPLEMENTED = False``       -> unavailable (placeholder file)
  * function missing from the module          -> unavailable
  * module raises an error while importing    -> failed (a real bug)
"""

from __future__ import annotations

import importlib
import traceback
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Callable

AlgorithmFn = Callable[[list], "tuple[list, dict]"]


# ---------------------------------------------------------------------------
# Theoretical operation-count bounds (used only for the "documented range" check)
# ---------------------------------------------------------------------------
def insertion_bounds(n: int) -> tuple[int, int]:
    """(best, worst) element comparisons for insertion sort."""
    if n <= 1:
        return 0, 0
    return n - 1, n * (n - 1) // 2


@lru_cache(maxsize=None)
def _merge_best(n: int) -> int:
    if n <= 1:
        return 0
    return _merge_best(n // 2) + _merge_best(n - n // 2) + n // 2


@lru_cache(maxsize=None)
def _merge_worst(n: int) -> int:
    if n <= 1:
        return 0
    return _merge_worst(n // 2) + _merge_worst(n - n // 2) + n - 1


def merge_bounds(n: int) -> tuple[int, int]:
    """(best, worst) element comparisons for top-down merge sort."""
    return _merge_best(n), _merge_worst(n)


# ---------------------------------------------------------------------------
# Algorithm description
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class AlgorithmSpec:
    key: str
    name: str
    module: str  # dotted import path, e.g. "algorithms.insertion_sort"
    function: str  # callable inside the module
    owner: str  # edit here to assign / change the owner
    best: str
    average: str
    worst: str
    space: str
    metric_name: str  # what the operation count means ("comparisons", "operations", ...)
    metric_definition: str
    formula: str
    color: str  # chart color, fixed per algorithm so charts stay consistent
    supports_negative: bool = True
    restrictions: str = ""
    # (n) -> (lowest, highest) expected count; None when no closed form is documented
    bounds: Callable[[int], tuple[int, int]] | None = field(default=None, compare=False)


@dataclass(frozen=True)
class Resolution:
    """Result of trying to load an algorithm."""

    state: str  # "available" | "unavailable" | "failed"
    function: AlgorithmFn | None = None
    reason: str = ""

    @property
    def available(self) -> bool:
        return self.state == "available"


def resolve(spec: AlgorithmSpec, reload: bool = False) -> Resolution:
    """Import the spec's module and find its function, without raising."""
    try:
        module = importlib.import_module(spec.module)
        if reload:
            module = importlib.reload(module)
    except ModuleNotFoundError as exc:
        if exc.name and (spec.module == exc.name or spec.module.startswith(exc.name + ".")):
            return Resolution("unavailable", reason=f"Module '{spec.module}' does not exist yet.")
        return Resolution("failed", reason=f"Import error in '{spec.module}': {exc}")
    except Exception as exc:  # a teammate's file with a syntax/runtime error
        tail = traceback.format_exc(limit=1).strip().splitlines()[-1]
        return Resolution("failed", reason=f"Could not import '{spec.module}': {exc!r} ({tail})")

    if getattr(module, "IMPLEMENTED", True) is False:
        return Resolution("unavailable", reason="Placeholder file: not implemented yet.")
    fn = getattr(module, spec.function, None)
    if not callable(fn):
        return Resolution("unavailable", reason=f"'{spec.module}.{spec.function}' was not found.")
    return Resolution("available", function=fn)


# ---------------------------------------------------------------------------
# The registry itself. EDIT OWNERS / METADATA HERE.
# ---------------------------------------------------------------------------
_OWNER_TBD = "TBD (assign in core/registry.py)"
_PENDING = "Pending: the owner documents the exact count in their module and here."

_SPECS: list[AlgorithmSpec] = [
    AlgorithmSpec(
        key="insertion",
        name="Insertion Sort",
        module="algorithms.insertion_sort",
        function="insertion_sort",
        owner=_OWNER_TBD,
        best="O(n)",
        average="O(n²)",
        worst="O(n²)",
        space="O(1) auxiliary",
        metric_name="comparisons",
        metric_definition="Number of element-to-element comparisons (key vs. a[j]).",
        formula="Best (sorted): n − 1.   Worst (reversed): n(n − 1) / 2.",
        color="#0072B2",
        bounds=insertion_bounds,
    ),
    AlgorithmSpec(
        key="merge",
        name="Merge Sort",
        module="algorithms.merge_sort",
        function="merge_sort",
        owner="Philopater wael",
        best="O(n log n)",
        average="O(n log n)",
        worst="O(n log n)",
        space="O(n) auxiliary",
        metric_name="comparisons",
        metric_definition="Number of element-to-element comparisons made while merging.",
        formula=(
            "Worst: T(n) = T(⌊n/2⌋) + T(⌈n/2⌉) + n − 1, T(1) = 0.   "
            "Best: T(n) = T(⌊n/2⌋) + T(⌈n/2⌉) + ⌊n/2⌋."
        ),
        color="#E69F00",
        bounds=merge_bounds,
    ),
    AlgorithmSpec(
        key="quick",
        name="Quick Sort",
        module="algorithms.quick_sort",
        function="quick_sort",
        owner="Kareem Said",
        best="O(n log n)",
        average="O(n log n)",
        worst="O(n²)",
        space="O(log n) average (recursion stack, in-place)",
        metric_name="comparisons",
        metric_definition=(
            "Number of element-to-element comparisons made while partitioning "
            "(pivot = first element)."
        ),
        formula=(
            "T(n) = T(k) + T(n − k − 1) + (n − 1), where k is the size of the left part. "
            "Slow case: already sorted OR reversed input (pivot = first element) leaves one part "
            "empty every time, so T(n) = T(n − 1) + (n − 1) = n(n − 1) / 2."
        ),
        color="#CC79A7",
        # No bounds on purpose: the best-case count depends on the partition scheme's exact counting.
    ),
    AlgorithmSpec(
        key="counting",
        name="Counting Sort",
        module="algorithms.counting_sort",
        function="counting_sort",
        owner=_OWNER_TBD,
        best="O(n + k)",
        average="O(n + k)",
        worst="O(n + k)",
        space="O(n + k)",
        metric_name="operations",
        metric_definition=(
            "Loop iterations across the 3 core passes: counting frequencies (n), "
            "computing prefix sums (k - 1), and stable right-to-left placement (n)."
        ),
        formula="T(n, k) = 2n + k - 1 (for n >= 1, where k = max(A) + 1); 0 for n = 0.",
        color="#009E73",
        supports_negative=False,
        restrictions=(
            "Non-negative integers only (0..max); k = max(A) + 1. "
            "Raises ValueError if negative values are provided."
        ),
    ),
]

_REGISTRY: dict[str, AlgorithmSpec] = {s.key: s for s in _SPECS}


def register(spec: AlgorithmSpec) -> None:
    """Add or replace an algorithm (used for new algorithms and by tests)."""
    _REGISTRY[spec.key] = spec


def unregister(key: str) -> None:
    _REGISTRY.pop(key, None)


def get_spec(key: str) -> AlgorithmSpec:
    return _REGISTRY[key]


def all_specs() -> list[AlgorithmSpec]:
    return list(_REGISTRY.values())


def available_specs() -> list[AlgorithmSpec]:
    return [s for s in _REGISTRY.values() if resolve(s).available]
