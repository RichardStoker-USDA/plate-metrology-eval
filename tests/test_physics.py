from math import cos, radians

import pytest

from plate_metrology_eval import Attempt, Portion, score
from plate_metrology_eval.physics import check_panel, grid_volume, vertical_height


@pytest.mark.parametrize("factor", [0.1, 2, 10])
def test_metric_scale_equivariance(factor):
    def scaled(k):
        return score(
            [
                Attempt(
                    str(i),
                    str(i // 2),
                    Portion(50 * k, 90 * k),
                    Portion((50 + e) * k, (90 - 2 * e) * k),
                )
                for i, e in enumerate([1, -3, 4, 10, -5, 20])
            ],
            draws=1000,
            seed=41,
        ).all_attempts

    original, changed = scaled(1), scaled(factor)
    for name in ("mae_g", "bias_g", "mae_kcal", "bias_kcal"):
        for bound in ("value", "lower", "upper"):
            assert getattr(getattr(changed, name), bound) == pytest.approx(
                factor * getattr(getattr(original, name), bound)
            )


@pytest.mark.parametrize("angle", [0, 15, 35, 60, 80])
def test_ray_distance_is_not_vertical_height(angle):
    # Intersections of a unit ray with parallel planes 3 cm apart.
    length = 3 / cos(radians(angle))
    projected = vertical_height(length, angle)
    assert grid_volume([projected] * 100, 0.5) == pytest.approx(75)
    if angle > 0:
        assert grid_volume([length] * 100, 0.5) > 75
    if angle == 60:
        assert grid_volume([length] * 100, 0.5) == pytest.approx(150)


def test_grid_refinement_and_cubic_scaling():
    assert grid_volume([1, 2, 3, 4], 2) == grid_volume([1, 2, 3, 4] * 4, 1) == 40
    assert grid_volume([2, 4, 6, 8], 4) == 8 * 40
    with pytest.raises(ValueError):
        vertical_height(1, 90)
    with pytest.raises(ValueError):
        grid_volume([-2], 1)


def test_atwater_and_mass_balance_are_independent():
    sample = dict(protein_g=6, carbohydrate_g=24, fat_g=4)
    assert check_panel(**sample, serving_g=50, kcal=156) == ()
    assert check_panel(**sample, serving_g=30, kcal=156) == ("mass",)
    assert check_panel(**sample, serving_g=50, kcal=160) == ("energy",)
    assert check_panel(**sample, serving_g=30, kcal=160) == ("mass", "energy")
    assert check_panel(**sample, serving_g=33, kcal=160, tolerance_g=1, tolerance_kcal=4) == ()
    with pytest.raises(ValueError):
        check_panel(**sample, serving_g=0, kcal=156)
