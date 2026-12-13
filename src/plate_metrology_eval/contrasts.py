"""Paired method comparisons on a shared attempt ledger."""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import product
from math import fsum

import numpy as np

from .metrics import Mean, cluster_mean, finite, holm, identifier


@dataclass(frozen=True)
class Contrast:
    difference: Mean
    p_value: float
    p_holm: float


def _sign_test(deltas: list[float], groups: list[str], draws: int, seed: int) -> float:
    """Two-sided randomization test with one sign per independent unit."""
    blocks: dict[str, list[float]] = defaultdict(list)
    for key, value in zip(groups, deltas, strict=True):
        blocks[key].append(value)
    sums = [fsum(blocks[key]) for key in sorted(blocks)]
    observed = abs(fsum(sums))
    n = len(sums)

    def extreme(signs: tuple[int, ...]) -> bool:
        return abs(fsum(x * s for x, s in zip(sums, signs, strict=True))) >= observed

    if n <= 14:
        return sum(extreme(s) for s in product((-1, 1), repeat=n)) / (1 << n)
    rng = np.random.default_rng(seed)
    count = 0
    for _ in range(draws):
        count += extreme(tuple(rng.choice([-1, 1], n).tolist()))
    return (count + 1) / (draws + 1)


def paired_contrasts(
    baseline: Mapping[str, float],
    methods: Mapping[str, Mapping[str, float]],
    clusters: Mapping[str, str],
    *,
    draws: int = 4000,
    seed: int = 0,
    level: float = 0.95,
) -> dict[str, Contrast]:
    """Compare each named method's per-attempt loss against the same baseline.

    Keys must align exactly. A negative difference favors the candidate.
    Sign flipping assumes exchangeable method labels within independent clusters
    under the null. Intervals are marginal, p-values are family adjusted.
    """
    if not methods or not baseline or baseline.keys() != clusters.keys():
        raise ValueError("supply methods and a common ledger")
    keys = sorted(identifier(k) for k in baseline)
    groups = [identifier(clusters[k]) for k in keys]
    if len(set(groups)) < 2:
        raise ValueError("need at least two clusters")
    means = {}
    raw = {}
    for name, loss in methods.items():
        identifier(name)
        if loss.keys() != baseline.keys():
            raise ValueError("method and reference attempts differ")
        differences = [finite(loss[k]) - finite(baseline[k]) for k in keys]
        means[name] = cluster_mean(differences, groups, draws=draws, seed=seed, level=level)
        raw[name] = _sign_test(differences, groups, draws, seed)
    adjusted = holm(raw)
    return {name: Contrast(means[name], raw[name], adjusted[name]) for name in methods}
