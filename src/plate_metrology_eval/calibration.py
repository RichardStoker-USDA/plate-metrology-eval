"""Group-specific split conformal diagnostics and exact binomial bounds."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction
from math import ceil

from scipy.special import betaincinv

from .metrics import identifier, nonnegative, probability


def opaque_upper(false_accepts: int, attempts: int, *, confidence: float = 0.95) -> float:
    """One-sided Clopper-Pearson upper limit for independent opaque trials."""
    probability(confidence)
    if (
        type(false_accepts) is not int
        or type(attempts) is not int
        or attempts <= 0
        or not 0 <= false_accepts <= attempts
    ):
        raise ValueError("need integer counts with 0 <= false accepts <= attempts and attempts > 0")
    if false_accepts == attempts:
        return 1.0
    return float(betaincinv(false_accepts + 1, attempts - false_accepts, confidence))


@dataclass(frozen=True)
class Observation:
    unit: str
    group: str
    truth: float
    estimate: float

    def __post_init__(self) -> None:
        identifier(self.unit)
        identifier(self.group)
        nonnegative(self.truth)
        nonnegative(self.estimate)


@dataclass(frozen=True)
class Coverage:
    calibration_n: int
    test_n: int
    rank: int
    radius: float | None
    coverage: float
    mean_width: float | None


def mondrian(
    calibration: Iterable[Observation], test: Iterable[Observation], *, target: float = 0.9
) -> dict[str, Coverage]:
    """Use absolute residuals per prespecified group, without clipping at zero.

    None for radius and width denotes an unbounded interval. Each independent unit
    contributes a single score. Repeated views must be aggregated upstream.
    """
    q = Fraction(str(probability(target)))
    residuals: dict[str, list[float]] = defaultdict(list)
    held: dict[str, list[float]] = defaultdict(list)
    seen = set()
    for rows, dest in ((calibration, residuals), (test, held)):
        for row in rows:
            if row.unit in seen:
                raise ValueError("repeated unit within or across splits")
            seen.add(row.unit)
            dest[row.group].append(abs(row.truth - row.estimate))
    if not held or not residuals:
        raise ValueError("both splits must be nonempty")
    results = {}
    for group, errors in held.items():
        scores = sorted(residuals[group])
        n = len(scores)
        k = ceil((n + 1) * q)
        r = scores[k - 1] if k <= n else None
        hits = sum(r is None or error <= r for error in errors)
        results[group] = Coverage(
            n, len(errors), k, r, hits / len(errors), 2 * r if r is not None else None
        )
    return results
