import math

import pytest

from pathing.danger import DangerMap, place_enemies
from pathing.grid import GridMap

OPEN = GridMap(["." * 30] * 30)


def test_danger_is_one_at_enemy_and_falls_off_linearly():
    dm = DangerMap([(10, 10)], radius=4)
    assert dm.danger((10, 10)) == 1.0
    assert dm.danger((12, 10)) == pytest.approx(0.5)
    assert dm.danger((14, 10)) == 0.0          # exactly at radius: no danger
    assert dm.danger((20, 20)) == 0.0


def test_danger_is_additive():
    a = DangerMap([(5, 5)], radius=4)
    b = DangerMap([(7, 5)], radius=4)
    both = DangerMap([(5, 5), (7, 5)], radius=4)
    for cell in [(5, 5), (6, 5), (7, 5), (6, 6), (9, 5)]:
        assert both.danger(cell) == pytest.approx(
            a.danger(cell) + b.danger(cell))


def test_exposure_excludes_start_and_sums_danger():
    dm = DangerMap([(5, 0)], radius=2)
    path = [(4, 0), (5, 0), (6, 0)]      # start sits at danger 0.5
    assert dm.exposure(path) == pytest.approx(1.0 + 0.5)
    assert dm.peak(path) == 1.0
    assert dm.exposure([(5, 0)]) == 0.0   # a path of just the start


def test_radius_must_be_positive():
    with pytest.raises(ValueError):
        DangerMap([(0, 0)], radius=0)


@pytest.mark.parametrize("layout", ["uniform", "clustered"])
def test_enemies_are_reproducible_distinct_and_on_passable_cells(layout):
    g = GridMap(["..@." * 10] * 20)
    a = place_enemies(g, 25, layout, seed=4)
    assert a == place_enemies(g, 25, layout, seed=4)
    assert a != place_enemies(g, 25, layout, seed=5)
    assert len(a) == len(set(a)) == 25
    assert all(g.is_passable(x, y) for x, y in a)


@pytest.mark.parametrize("layout", ["uniform", "clustered"])
def test_enemy_count_capped_by_passable_cells(layout):
    g = GridMap(["..", ".@"])
    assert len(place_enemies(g, 50, layout, seed=1)) == 3


def test_clustered_enemies_are_closer_together_than_uniform():
    def mean_nearest(enemies):
        total = 0.0
        for e in enemies:
            total += min(math.dist(e, o) for o in enemies if o != e)
        return total / len(enemies)
    u = place_enemies(OPEN, 40, "uniform", seed=2)
    c = place_enemies(OPEN, 40, "clustered", seed=2, spread=2.0)
    assert mean_nearest(c) < mean_nearest(u)


def test_unknown_layout_rejected():
    with pytest.raises(ValueError):
        place_enemies(OPEN, 3, "scattered")
