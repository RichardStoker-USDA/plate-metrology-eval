import json
import subprocess
import sys

import pytest
from scipy.stats import binomtest

from plate_metrology_eval import (
    Attempt,
    Observation,
    Portion,
    cluster_mean,
    holm,
    mondrian,
    opaque_upper,
    score,
    set_f1,
)


def test_fallback_changes_the_denominator():
    rows = [
        Attempt("1", "A", Portion(100, 200), Portion(110, 180)),
        Attempt("2", "B", Portion(200, 250), None, Portion(160, 300)),
    ]
    result = score(rows)
    assert (result.attempts, result.accepted) == (2, 1)
    assert result.accepted_only.mae_g.value == 10
    assert result.accepted_only.bias_kcal.value == -20
    assert result.all_attempts.mae_g.value == 25
    assert result.all_attempts.bias_g.value == -15
    assert result.all_attempts.mae_kcal.value == 35
    assert result.all_attempts.bias_kcal.value == 15
    assert score(rows[1:]).accepted_only is None
    assert score(rows[:1]).all_attempts == score(rows[:1]).accepted_only
    with pytest.raises(ValueError):
        score(rows + rows)
    with pytest.raises(ValueError):
        score([])


@pytest.mark.parametrize("x", [True, -0.1, float("nan"), float("inf"), "100"])
def test_invalid_portion(x):
    with pytest.raises(ValueError):
        Portion(1, x)


def test_no_silent_dropping_or_double_counting():
    x = Portion(0, 0)
    with pytest.raises(ValueError):
        Attempt("1", "a", x, None)
    with pytest.raises(ValueError):
        Attempt("1", "a", x, x, x)
    with pytest.raises(ValueError):
        Attempt("1", "", x, x)


def test_cluster_resample_preserves_units_and_multiplicity():
    # The two-cluster bootstrap has support {0, 3, 12}. Resampling
    # rows independently or averaging cluster means gives different limits.
    x = cluster_mean([0, 0, 0, 12], ["a", "a", "a", "b"], level=0.8)
    assert (x.value, x.lower, x.upper, x.clusters, x.attempts) == (3, 0, 12, 2, 4)
    assert cluster_mean([12, 0, 0, 0], ["b", "a", "a", "a"], level=0.8) == x
    assert cluster_mean([1, 3], ["a", "a"]).lower is None
    with pytest.raises(ValueError):
        cluster_mean([1], [])
    with pytest.raises(ValueError):
        cluster_mean([1], ["a"], draws=1)


def test_holm_sorted_family_keeps_names_and_step_down_maximum():
    assert holm({"C": 0.021, "B": 0.020, "A": 0.001, "D": 0.8}) == pytest.approx(
        {"A": 0.004, "B": 0.060, "C": 0.060, "D": 0.8}
    )
    assert holm({"a": 0.8, "b": 0.8}) == {"a": 1, "b": 1}
    with pytest.raises(ValueError):
        holm({"a": 1.01})


def test_composite_and_terminal_scores():
    truth = ["lunch"]
    pred = ["rice", "rice", "beans"]
    assert set_f1(truth, pred) == 0
    assert set_f1(truth, pred, constituents={"lunch": ["bowl", "lime"], "bowl": pred}) == 0.8
    assert set_f1([], []) == 1
    assert set_f1(["rice"], []) == 0
    with pytest.raises(ValueError):
        set_f1(["a"], [], constituents={"a": ["b"], "b": ["a"]})


@pytest.mark.parametrize(
    ("k", "n"), [(0, 1), (0, 59), (4, 100), (99, 100), (100, 100), (23, 10000)]
)
def test_one_sided_exact_interval(k, n):
    limit = binomtest(k, n, alternative="less").proportion_ci(0.95, method="exact").high
    assert opaque_upper(k, n) == pytest.approx(limit, abs=1e-11)


@pytest.mark.parametrize(("k", "n"), [(0, 0), (-1, 3), (2, 1), (1.5, 10), (False, 2)])
def test_bad_counts(k, n):
    with pytest.raises(ValueError):
        opaque_upper(k, n)


def test_mondrian_ranks_are_group_local_inclusive_and_finite_sample():
    cal = [Observation(f"a{i}", "a", 0, i) for i in range(1, 10)]
    cal += [Observation(f"b{i}", "b", 0, 3 * i) for i in range(1, 10)]
    held = [
        Observation("X", "a", 9, 0),
        Observation("Y", "a", 0, 10),
        Observation("Z", "b", 0, 10),
        Observation("W", "c", 1, 1),
    ]
    result = mondrian(cal, held)
    assert result["a"].rank == 9
    assert result["a"].coverage == 0.5
    assert result["b"].coverage == 1
    assert result["b"].mean_width == 54
    assert result["c"].radius is None and result["c"].coverage == 1
    assert mondrian(cal[:8], held)["a"].mean_width is None
    with pytest.raises(ValueError):
        mondrian(cal, cal)
    with pytest.raises(ValueError):
        mondrian([], held)


def test_cli_synthetic_ledger():
    p = subprocess.run(
        [sys.executable, "-m", "plate_metrology_eval", "examples/attempts.json"],
        check=True,
        capture_output=True,
        text=True,
    )
    output = json.loads(p.stdout)
    assert output["accepted"] == 3
    assert output["all_attempts"]["mae_g"]["value"] == 18.5
    assert "A1" not in p.stdout


def test_cli_rejects_duplicates_without_repeating_input(tmp_path):
    ledger = tmp_path / "ledger.json"
    ledger.write_text('[{"key":"discarded","key":"second"}]')
    p = subprocess.run(
        [sys.executable, "-m", "plate_metrology_eval", str(ledger)], capture_output=True, text=True
    )
    assert p.returncode == 2 and "discarded" not in p.stderr and not p.stdout


def test_paired_sign_flips_and_family_correction():
    from plate_metrology_eval import paired_contrasts

    ref = dict.fromkeys("abcdef", 10)
    clusters = dict(zip(ref, "aabbcc", strict=True))
    methods = {"same": ref, "better": dict.fromkeys(ref, 6)}
    out = paired_contrasts(ref, methods, clusters)
    assert out["better"].difference.value == -4
    assert out["better"].p_value == 2 / 8
    assert out["better"].p_holm == 0.5
    assert out["same"].p_holm == 1
    with pytest.raises(ValueError):
        paired_contrasts(ref, {"incomplete": {"a": 2}}, clusters)


def test_monte_carlo_correction_and_reproducibility():
    from plate_metrology_eval import paired_contrasts

    ref = {str(i): i for i in range(16)}
    groups = {k: k for k in ref}
    methods = {"test": dict.fromkeys(ref, 0)}
    out = paired_contrasts(ref, methods, groups, draws=100)
    assert out == paired_contrasts(ref, methods, groups, draws=100)
    assert out["test"].p_value >= 1 / 101
