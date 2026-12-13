"""Simple reference calculations in centimetres, grams and kilocalories."""

from collections.abc import Sequence
from math import cos, fsum, radians

from .metrics import finite, nonnegative


def vertical_height(ray_cm: float, tilt_deg: float) -> float:
    """Project a ray segment between horizontal planes onto the vertical."""
    if not 0 <= finite(tilt_deg) < 90:
        raise ValueError("tilt must be in [0, 90) degrees from vertical")
    return nonnegative(ray_cm) * cos(radians(tilt_deg))


def grid_volume(heights_cm: Sequence[float], pitch_cm: float) -> float:
    """Integrate a level square grid of vertical column heights in mL."""
    if not heights_cm or finite(pitch_cm) <= 0:
        raise ValueError("need cells and positive grid pitch")
    return fsum(nonnegative(h) for h in heights_cm) * pitch_cm**2


def check_panel(
    *,
    serving_g: float,
    protein_g: float,
    carbohydrate_g: float,
    fat_g: float,
    kcal: float,
    tolerance_kcal: float = 0,
    tolerance_g: float = 0,
) -> tuple[str, ...]:
    """Flag inconsistencies under the simplified 4/4/9 model of a nutrition panel."""
    for x in (serving_g, protein_g, carbohydrate_g, fat_g, kcal, tolerance_kcal, tolerance_g):
        nonnegative(x)
    if not serving_g:
        raise ValueError("need positive serving mass")
    issues = []
    if fsum((protein_g, carbohydrate_g, fat_g)) > serving_g + tolerance_g:
        issues.append("mass")
    if abs(4 * (protein_g + carbohydrate_g) + 9 * fat_g - kcal) > tolerance_kcal:
        issues.append("energy")
    return tuple(issues)
