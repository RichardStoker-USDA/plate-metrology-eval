"""Score the attempt as recorded, including the cost of abstaining."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from statistics import fmean

import numpy as np


def finite(x: float) -> float:
    if isinstance(x, bool) or not isinstance(x, (float, int)) or not isfinite(x):
        raise ValueError("expected a finite number")
    return x


def nonnegative(x: float) -> float:
    if finite(x) < 0:
        raise ValueError("expected a nonnegative value")
    return x


def identifier(key: str) -> str:
    if not isinstance(key, str) or not key.strip():
        raise ValueError("empty identifier")
    return key


def probability(p: float) -> float:
    if not 0 < finite(p) < 1:
        raise ValueError("probability must be strictly between zero and one")
    return p


@dataclass(frozen=True)
class Portion:
    grams: float
    kcal: float

    def __post_init__(self) -> None:
        nonnegative(self.grams)
        nonnegative(self.kcal)


@dataclass(frozen=True)
class Attempt:
    key: str
    cluster: str
    truth: Portion
    estimate: Portion | None
    fallback: Portion | None = None

    def __post_init__(self) -> None:
        identifier(self.key)
        identifier(self.cluster)
        if not isinstance(self.truth, Portion) or not isinstance(
            self.estimate or self.fallback, Portion
        ):
            raise ValueError("supply truth and either an estimate or a fallback")
        if self.estimate is not None and self.fallback is not None:
            raise ValueError("only rejected attempts use fallback")


@dataclass(frozen=True)
class Mean:
    value: float
    lower: float | None
    upper: float | None
    clusters: int
    attempts: int


def cluster_mean(
    values: Sequence[float],
    clusters: Sequence[str],
    *,
    level: float = 0.95,
    draws: int = 4000,
    seed: int = 0,
) -> Mean:
    """Attempt-weighted mean and cluster-resampled percentile interval.

    Pass paired differences to estimate a contrast. Draw whole clusters with
    replacement and recompute the denominator, including repeated clusters.
    """
    probability(level)
    if not values or len(values) != len(clusters) or type(draws) is not int or draws < 2:
        raise ValueError("need aligned, nonempty samples and at least two draws")
    groups: dict[str, list[float]] = {}
    for x, key in zip(values, clusters, strict=True):
        groups.setdefault(identifier(key), []).append(finite(x))
    n = len(groups)
    if n == 1:
        return Mean(fmean(values), None, None, n, len(values))
    sums = np.array([sum(groups[k]) for k in sorted(groups)], dtype=float)
    counts = np.array([len(groups[k]) for k in sorted(groups)])
    rng = np.random.default_rng(seed)
    means = np.empty(draws)
    batch = max(1, min(512, 1_000_000 // n))
    for i in range(0, draws, batch):
        pick = rng.integers(n, size=(min(batch, draws - i), n))
        means[i : i + batch] = sums[pick].sum(axis=1) / counts[pick].sum(axis=1)
    tail = (1 - level) / 2
    lo, hi = np.quantile(means, [tail, 1 - tail])
    return Mean(fmean(values), float(lo), float(hi), n, len(values))


@dataclass(frozen=True)
class Errors:
    bias_g: Mean
    mae_g: Mean
    bias_kcal: Mean
    mae_kcal: Mean


@dataclass(frozen=True)
class Score:
    attempts: int
    accepted: int
    all_attempts: Errors
    accepted_only: Errors | None


def score(
    attempts: Iterable[Attempt], *, level: float = 0.95, draws: int = 4000, seed: int = 0
) -> Score:
    """Signed error is estimate minus reference. Each attempt ID occurs once."""
    rows = list(attempts)
    if not rows or len({r.key for r in rows}) != len(rows):
        raise ValueError("provide a nonempty set of unique attempts")

    def summarize(part: list[Attempt]) -> Errors:
        grams = []
        kcal = []
        for row in part:
            x = row.estimate if row.estimate is not None else row.fallback
            if x is None:
                raise ValueError("missing fallback")
            grams.append(x.grams - row.truth.grams)
            kcal.append(x.kcal - row.truth.kcal)

        def mean(values: list[float]) -> Mean:
            return cluster_mean(
                values, [r.cluster for r in part], level=level, draws=draws, seed=seed
            )

        return Errors(
            mean(grams), mean(list(map(abs, grams))), mean(kcal), mean(list(map(abs, kcal)))
        )

    accepted = [r for r in rows if r.estimate is not None]
    return Score(
        len(rows), len(accepted), summarize(rows), summarize(accepted) if accepted else None
    )


def holm(p_values: Mapping[str, float]) -> dict[str, float]:
    """Family-wise Holm adjusted p-values keyed by the planned contrasts."""
    for label, p in p_values.items():
        identifier(label)
        if not 0 <= finite(p) <= 1:
            raise ValueError("invalid p-value")
    result = {}
    largest = 0.0
    for i, (name, p) in enumerate(sorted(p_values.items(), key=lambda pair: pair[1])):
        largest = max(largest, (len(p_values) - i) * p)
        result[name] = min(largest, 1.0)
    return result


def set_f1(
    reference: Iterable[str],
    prediction: Iterable[str],
    *,
    constituents: Mapping[str, Iterable[str]] | None = None,
) -> float:
    """Exact set F1, optionally after expanding both sides to terminal labels."""

    def labels(items: Iterable[str]) -> set[str]:
        if isinstance(items, str):
            raise ValueError("expected a collection of labels")
        return {identifier(x) for x in items}

    table = {identifier(k): labels(v) for k, v in (constituents or {}).items()}

    def leaves(k: str, stack: frozenset[str]) -> set[str]:
        if k not in table:
            return {k}
        if k in stack or not table[k]:
            raise ValueError("cyclic or empty composite")
        return set().union(*(leaves(v, stack | {k}) for v in table[k]))

    def expand(items: Iterable[str]) -> set[str]:
        return set().union(*(leaves(x, frozenset()) for x in labels(items)))

    a, b = expand(reference), expand(prediction)
    return 2 * len(a & b) / (len(a) + len(b)) if a or b else 1.0
