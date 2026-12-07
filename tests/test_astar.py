import math
import random

import pytest

from pathing.grid import GridMap
from pathing.pqueue import HeapQueue, SortedListQueue
from pathing.search import astar, dijkstra, octile_distance, path_cost
from tests.test_search import (assert_valid_path, random_cases,
                               reference_costs)

QUEUES = [HeapQueue, SortedListQueue]


@pytest.mark.parametrize("Q", QUEUES)
def test_astar_cost_matches_oracle_on_random_grids(Q):
    for g, a, b in random_cases():
        costs = reference_costs(g, a, lambda step: step)
        r = astar(g, a, b, queue_class=Q)
        if b in costs:
            assert r.path is not None
            assert r.cost == pytest.approx(costs[b])
            assert_valid_path(g, r, a, b)
        else:
            assert r.path is None


@pytest.mark.parametrize("Q", QUEUES)
def test_dijkstra_cost_same_with_either_queue(Q):
    for g, a, b in random_cases(n=150):
        assert dijkstra(g, a, b, queue_class=Q).cost == pytest.approx(
            dijkstra(g, a, b).cost)


def test_heuristic_never_overestimates():
    """Admissibility: the estimate is at most the true remaining cost."""
    for g, a, b in random_cases():
        true = reference_costs(g, a, lambda step: step)
        if b in true:
            assert octile_distance(a, b) <= true[b] + 1e-9


def test_octile_distance_values():
    assert octile_distance((0, 0), (3, 0)) == 3.0
    assert octile_distance((0, 0), (2, 2)) == pytest.approx(2 * math.sqrt(2))
    assert octile_distance((0, 0), (3, 1)) == pytest.approx(
        2 + math.sqrt(2))


def test_astar_expands_fewer_cells_on_open_grid():
    g = GridMap(["." * 30] * 30)
    a = astar(g, (0, 0), (29, 29))
    d = dijkstra(g, (0, 0), (29, 29))
    assert a.cost == pytest.approx(d.cost)
    assert a.expanded < d.expanded / 5


def test_weighted_astar_stays_within_bound_and_can_be_suboptimal():
    suboptimal = False
    for g, a, b in random_cases(n=400, seed=11):
        best = dijkstra(g, a, b)
        r = astar(g, a, b, weight=3.0)
        if best.path is None:
            assert r.path is None
            continue
        assert r.cost <= 3.0 * best.cost + 1e-9
        suboptimal |= r.cost > best.cost + 1e-9
    # Over-weighting the estimate must actually lose optimality somewhere;
    # otherwise the cost checks above could not tell a broken A* apart.
    assert suboptimal


def test_weight_below_one_rejected():
    with pytest.raises(ValueError):
        astar(GridMap(["..."]), (0, 0), (2, 0), weight=0.5)


def test_astar_unreachable_and_trivial():
    g = GridMap([".@."])
    assert astar(g, (0, 0), (2, 0)).path is None
    assert astar(g, (0, 0), (0, 0)).path == [(0, 0)]
