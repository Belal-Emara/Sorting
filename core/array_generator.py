"""Input array generation and parsing. No Streamlit imports."""

from __future__ import annotations

import random
import re
from dataclasses import dataclass

INPUT_KINDS = ("random", "sorted", "reversed", "custom")
GENERATED_KINDS = ("random", "sorted", "reversed")
ALLOWED_SIZES = (10, 100, 1000)
MAX_CUSTOM_LENGTH = 10_000


@dataclass(frozen=True)
class InputSpec:
    """Everything needed to describe (and reproduce) one input array."""

    kind: str
    array: tuple[int, ...]
    seed: int | None = None
    min_value: int | None = None
    max_value: int | None = None
    distinct: bool = False  # sorted/reversed built as 1…n / n…1
    label: str = ""  # e.g. the course preset this array came from

    @property
    def n(self) -> int:
        return len(self.array)

    def as_list(self) -> list[int]:
        return list(self.array)


def generate_array(
    kind: str,
    n: int,
    min_value: int,
    max_value: int,
    seed: int | None = None,
    distinct: bool = False,
) -> list[int]:
    """Generate a random / sorted / reversed integer array.

    distinct=False: "sorted" and "reversed" are built from the same random draw as
    "random" for the same seed, so the three kinds contain the same multiset of
    values (duplicates are possible).

    distinct=True: "sorted" is exactly 1 … n and "reversed" exactly n … 1, the
    course test input. Insertion sort then gives exactly n − 1 and n(n − 1)/2
    comparisons. "random" is unaffected and still uses min/max/seed.
    """
    if kind not in GENERATED_KINDS:
        raise ValueError(f"Unknown generated kind {kind!r}; expected one of {GENERATED_KINDS}")
    if n < 0:
        raise ValueError("Array size must be non-negative")
    if distinct and kind == "sorted":
        return list(range(1, n + 1))
    if distinct and kind == "reversed":
        return list(range(n, 0, -1))
    if min_value > max_value:
        raise ValueError("Minimum value must not exceed maximum value")
    rng = random.Random(seed)
    values = [rng.randint(min_value, max_value) for _ in range(n)]
    if kind == "sorted":
        values.sort()
    elif kind == "reversed":
        values.sort(reverse=True)
    return values


# Fixed inputs from the course "Sorting Lab" test-input sheet.
# label -> (input kind shown in results, values)
COURSE_TESTS: dict[str, tuple[str, list[int]]] = {
    "Insertion / Merge · n=10 sorted (1 … 10)": ("sorted", list(range(1, 11))),
    "Insertion / Merge · n=10 reversed (10 … 1)": ("reversed", list(range(10, 0, -1))),
    "Insertion / Merge · n=10 random [38, 27, 43, 3, 9, 82, 10, 15, 64, 51]": (
        "random",
        [38, 27, 43, 3, 9, 82, 10, 15, 64, 51],
    ),
    "Merge · n=8 · print each merge [38, 27, 43, 3, 9, 82, 10, 15]": (
        "random",
        [38, 27, 43, 3, 9, 82, 10, 15],
    ),
    "Counting · k=4 · A = [4, 1, 3, 4, 0, 2, 1, 4]": ("random", [4, 1, 3, 4, 0, 2, 1, 4]),
}


def parse_custom_array(text: str) -> list[int]:
    """Parse integers separated by commas, spaces, semicolons or newlines.

    Raises ValueError with a readable message on bad tokens or oversized input.
    """
    tokens = [t for t in re.split(r"[,\s;]+", text.strip()) if t]
    values: list[int] = []
    for token in tokens:
        try:
            values.append(int(token))
        except ValueError:
            raise ValueError(f"'{token}' is not an integer") from None
    if len(values) > MAX_CUSTOM_LENGTH:
        raise ValueError(f"Custom arrays are limited to {MAX_CUSTOM_LENGTH:,} values")
    return values


def new_seed() -> int:
    """A fresh seed, so an 'unseeded' run can still be recorded and repeated."""
    return random.SystemRandom().randint(0, 2**31 - 1)


def summarize(values: list[int]) -> dict[str, object]:
    """Compact statistics for displaying large arrays."""
    if not values:
        return {"n": 0}
    n = len(values)
    return {
        "n": n,
        "min": min(values),
        "max": max(values),
        "mean": sum(values) / n,
        "distinct": len(set(values)),
        "has_negative": any(v < 0 for v in values),
    }
