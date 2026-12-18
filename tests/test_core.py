import pytest

from core import registry
from core.array_generator import COURSE_TESTS, generate_array, parse_custom_array
from core.benchmark import (
    FAILED, INCORRECT, OK, SKIPPED, UNAVAILABLE, run_algorithm, run_benchmark, run_suite,
)
from core.registry import AlgorithmSpec


def make(key, fn, metric="comparisons", supports_negative=True, bounds=None, module="tests.reference_algos"):
    return AlgorithmSpec(
        key=key, name=key, module=module, function=fn, owner="test", best="", average="", worst="",
        space="", metric_name=metric, metric_definition="", formula="", color="#000000",
        supports_negative=supports_negative, bounds=bounds,
    )


# ---------------------------------------------------------------- generator
def test_seed_reproducible_and_kinds_share_values():
    a = generate_array("random", 100, 0, 50, seed=7)
    assert a == generate_array("random", 100, 0, 50, seed=7)
    assert generate_array("sorted", 100, 0, 50, seed=7) == sorted(a)
    assert generate_array("reversed", 100, 0, 50, seed=7) == sorted(a, reverse=True)


def test_generator_validation():
    with pytest.raises(ValueError):
        generate_array("random", 10, 5, 1)
    with pytest.raises(ValueError):
        generate_array("custom", 10, 0, 1)


def test_parse_custom():
    assert parse_custom_array("3, 1;2\n-4  5") == [3, 1, 2, -4, 5]
    assert parse_custom_array("   ") == []
    with pytest.raises(ValueError):
        parse_custom_array("1, x, 3")


# ---------------------------------------------------------------- registry
def test_shipped_placeholders_are_unavailable_not_failed():
    for spec in registry.all_specs():
        res = registry.resolve(spec)
        assert res.state == "unavailable", spec.key
        r = run_algorithm(spec, [3, 1, 2], "random")
        assert r.status == UNAVAILABLE and r.count is None and r.time_s is None


def test_missing_module_is_unavailable():
    assert registry.resolve(make("x", "f", module="algorithms.nope")).state == "unavailable"


# ---------------------------------------------------------------- benchmark
@pytest.mark.parametrize("data", [[], [1], [2, 2, 2], [5, 3, 8, 1, 9, 2, 5], generate_array("random", 300, -50, 50, 1)])
@pytest.mark.parametrize("fn", ["ref_insertion", "ref_merge"])
def test_good_algorithms_verify(fn, data):
    original = list(data)
    r = run_algorithm(make("a", fn), original, "random")
    assert r.status == OK, r.message
    assert r.sorted_ok and r.permutation_ok and r.input_unmodified
    assert original == data
    assert r.time_s >= 0 and r.metric_name == "comparisons"


def test_extra_metadata_and_operations_metric():
    r = run_algorithm(make("c", "ref_counting", metric="operations"), [3, 1, 2], "random")
    assert r.status == OK and r.metric_name == "operations" and r.extras == {"passes": 2}


def test_documented_bounds_for_both_comparison_sorts():
    for n in (0, 1, 2, 7, 10, 100):
        for kind in ("random", "sorted", "reversed"):
            data = generate_array(kind, n, 0, 1000, seed=3)
            for fn, bounds in (("ref_insertion", registry.insertion_bounds), ("ref_merge", registry.merge_bounds)):
                r = run_algorithm(make("a", fn, bounds=bounds), data, kind)
                assert r.in_documented_range is True, (fn, kind, n, r.count, bounds(n))


def test_insertion_extremes_match_formula():
    n = 100
    best = run_algorithm(make("a", "ref_insertion"), generate_array("sorted", n, 0, 10**6, 1), "sorted")
    worst = run_algorithm(make("a", "ref_insertion"), list(range(n, 0, -1)), "reversed")
    assert best.count == n - 1 and worst.count == n * (n - 1) // 2


@pytest.mark.parametrize(
    "fn,status",
    [
        ("bad_unsorted", INCORRECT), ("bad_mutates", INCORRECT), ("bad_drops_items", INCORRECT),
        ("bad_crash", FAILED), ("bad_contract", FAILED), ("bad_stats", FAILED), ("not_yet", UNAVAILABLE),
    ],
)
def test_bad_algorithms_are_classified(fn, status):
    r = run_algorithm(make("b", fn), [4, 2, 9, 1], "random")
    assert r.status == status


def test_mutation_detected_even_if_output_sorted():
    r = run_algorithm(make("m", "bad_mutates"), [3, 2, 1], "reversed")
    assert r.input_unmodified is False and r.sorted_ok is True


def test_negative_values_skipped_when_unsupported():
    spec = make("c", "ref_counting", metric="operations", supports_negative=False)
    assert run_algorithm(spec, [3, -1, 2], "custom").status == SKIPPED
    assert run_algorithm(spec, [3, 1, 2], "custom").status == OK


def test_timing_excludes_setup():
    # A function that does nothing must report far less time than sorting 1000 reversed items.
    data = generate_array("reversed", 1000, 0, 10**6, 1)
    slow = run_algorithm(make("i", "ref_insertion"), data, "reversed")
    fast = run_algorithm(make("m", "ref_merge"), data, "reversed")
    assert slow.time_s > 0 and fast.time_s > 0


def test_same_input_for_all_and_independent_copies():
    original = generate_array("random", 50, 0, 100, 5)
    snapshot = list(original)
    specs = [make("i", "ref_insertion"), make("m", "ref_merge"), make("c", "ref_counting", metric="operations")]
    results = run_benchmark(original, specs, "random", repeats=3)
    assert all(r.status == OK for r in results)
    assert original == snapshot


def test_suite_runs_only_available_and_is_fair(monkeypatch):
    registry.register(make("t_ins", "ref_insertion"))
    registry.register(make("t_mrg", "ref_merge"))
    try:
        res = run_suite(registry.all_specs(), [10, 100], ["random", "sorted", "reversed"], 0, 500, seed=9)
    finally:
        registry.unregister("t_ins"); registry.unregister("t_mrg")
    assert len(res) == 2 * 3 * 2  # placeholders are not executed
    assert all(r.status == OK for r in res)


# ------------------------------------------------------- PDF-driven additions
def test_distinct_sorted_and_reversed_are_1_to_n():
    assert generate_array("sorted", 10, 0, 5, 1, distinct=True) == list(range(1, 11))
    assert generate_array("reversed", 10, 0, 5, 1, distinct=True) == list(range(10, 0, -1))
    # random is unaffected by distinct
    assert generate_array("random", 50, 0, 9, 3, distinct=True) == generate_array("random", 50, 0, 9, 3)


def test_insertion_counts_match_formula_exactly_with_distinct_inputs():
    for n in (10, 100, 1000):
        s = run_algorithm(make("i", "ref_insertion"), generate_array("sorted", n, 0, 1, 1, True), "sorted")
        r = run_algorithm(make("i", "ref_insertion"), generate_array("reversed", n, 0, 1, 1, True), "reversed")
        assert s.count == n - 1 and r.count == n * (n - 1) // 2


def test_course_test_inputs():
    assert COURSE_TESTS["Insertion / Merge · n=10 random [38, 27, 43, 3, 9, 82, 10, 15, 64, 51]"][1] == [
        38, 27, 43, 3, 9, 82, 10, 15, 64, 51]
    assert COURSE_TESTS["Counting · k=4 · A = [4, 1, 3, 4, 0, 2, 1, 4]"][1] == [4, 1, 3, 4, 0, 2, 1, 4]
    for kind, values in COURSE_TESTS.values():
        assert kind in ("sorted", "reversed", "random") and values


def test_trace_is_returned_and_kept_out_of_extras():
    r = run_algorithm(make("c", "ref_counting", metric="operations"), [4, 1, 3, 4, 0, 2, 1, 4], "random")
    assert r.status == OK and len(r.trace) == 2 and "trace" not in r.extras and r.extras == {"passes": 2}


def test_trace_validation_and_truncation():
    assert run_algorithm(make("t", "bad_trace"), [2, 1], "random").status == FAILED
    r = run_algorithm(make("t", "huge_trace"), [2, 1], "random")
    assert r.status == OK and len(r.trace) == 1000 and r.trace_truncated


def test_suite_drops_traces_and_uses_distinct():
    registry.register(make("t_ins", "ref_insertion"))
    registry.register(make("t_mrg", "ref_merge"))
    try:
        res = run_suite([registry.get_spec("t_ins"), registry.get_spec("t_mrg")], [10], ["sorted", "reversed"], 0, 5, 1)
    finally:
        registry.unregister("t_ins"); registry.unregister("t_mrg")
    assert all(not r.trace for r in res)
    ins = {r.input_kind: r.count for r in res if r.key == "t_ins"}
    assert ins == {"sorted": 9, "reversed": 45}


def test_quick_sort_registered_radix_removed():
    keys = [s.key for s in registry.all_specs()]
    assert keys == ["insertion", "merge", "quick", "counting"]
    assert registry.get_spec("quick").metric_name == "comparisons"
    assert registry.get_spec("quick").supports_negative is True


def test_theory_table():
    from components.results_table import theory_dataframe
    spec = make("a", "ref_insertion", bounds=registry.insertion_bounds)
    registry.register(spec)
    try:
        rs = [run_algorithm(spec, list(range(1, 11)), "sorted"), run_algorithm(spec, list(range(10, 0, -1)), "reversed")]
        df = theory_dataframe(rs)
    finally:
        registry.unregister("a")
    assert list(df["Check"]) == ["within", "within"]
    assert list(df["Counted"]) == [9, 45] and df["Expected (formula)"].iloc[0] == "9 … 45"
