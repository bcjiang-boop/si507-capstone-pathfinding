import pytest

from pathing.danger import DangerMap
from pathing.experiment import pick_pairs, run_experiment
from pathing.grid import GridMap
from pathing.jev import (GENERATORS, Jev, gen_bfs, gen_detours,
                         gen_dijkstra)
from pathing.search import SearchResult, dijkstra, path_cost

# A wide corridor with an enemy in the middle. The straight route walks
# through the enemy; a route along the top edge avoids it for a little extra.
WIDE = GridMap(["." * 21] * 9)
START, GOAL = (0, 4), (20, 4)
ENEMY = DangerMap([(10, 4)], radius=3)


def result_for(path):
    return SearchResult(path, path_cost(path), 0)


STRAIGHT = result_for([(x, 4) for x in range(21)])
AROUND = result_for([(0, 4), (1, 3), (2, 2), (3, 1)]
                    + [(x, 1) for x in range(4, 17)]
                    + [(17, 1), (18, 2), (19, 3), (20, 4)])


# --- Jev -----------------------------------------------------------------

def test_fixture_routes_differ_as_intended():
    assert STRAIGHT.cost < AROUND.cost
    assert ENEMY.exposure(STRAIGHT.path) > 0
    assert ENEMY.exposure(AROUND.path) == 0


def test_risk_weight_zero_picks_cheapest_route():
    jev = Jev(ENEMY, risk_weight=0)
    assert jev.choose([AROUND, STRAIGHT]).result is STRAIGHT


def test_high_risk_weight_picks_safer_longer_route():
    jev = Jev(ENEMY, risk_weight=5)
    assert jev.choose([STRAIGHT, AROUND]).result is AROUND


def test_jev_cannot_avoid_danger_if_only_the_straight_route_is_offered():
    jev = Jev(ENEMY, risk_weight=5)
    assert jev.choose([STRAIGHT]).result is STRAIGHT


def test_tie_goes_to_lower_cost_then_first_offered():
    jev = Jev(DangerMap([], radius=1), risk_weight=1)
    twin = SearchResult(list(STRAIGHT.path), STRAIGHT.cost, 0)
    assert jev.choose([twin, STRAIGHT]).result is twin


def test_choice_score_is_the_minimum_and_adding_options_never_hurts():
    jev = Jev(ENEMY, risk_weight=2)
    small = jev.choose([STRAIGHT])
    big = jev.choose([STRAIGHT, AROUND])
    assert big.score <= small.score
    assert big.score == min(jev.score(c) for c in big.options)


def test_no_usable_candidate_raises():
    with pytest.raises(ValueError):
        Jev(ENEMY).choose([SearchResult(None, float("inf"), 0)])


def test_negative_risk_weight_rejected():
    with pytest.raises(ValueError):
        Jev(ENEMY, risk_weight=-1)


# --- generators ----------------------------------------------------------

def test_detours_first_route_is_lowest_cost_and_all_are_legal():
    routes = gen_detours(WIDE, START, GOAL)
    best = dijkstra(WIDE, START, GOAL)
    assert routes[0].cost == pytest.approx(best.cost)
    assert len({tuple(r.path) for r in routes}) == len(routes)
    for r in routes:
        assert r.path[0] == START and r.path[-1] == GOAL
        for a, b in zip(r.path, r.path[1:]):
            assert b in [n for n, _ in WIDE.neighbors(*a)]
        assert r.cost == pytest.approx(path_cost(r.path))
        assert r.cost >= best.cost - 1e-9


def test_detours_give_jev_a_safer_choice_than_dijkstra_alone():
    jev = Jev(ENEMY, risk_weight=2)
    alone = jev.choose(gen_dijkstra(WIDE, START, GOAL))
    with_detours = jev.choose(gen_detours(WIDE, START, GOAL))
    assert ENEMY.exposure(with_detours.result.path) < ENEMY.exposure(
        alone.result.path)


def test_single_planner_generators_offer_exactly_one_route():
    assert len(gen_bfs(WIDE, START, GOAL)) == 1
    assert len(gen_dijkstra(WIDE, START, GOAL)) == 1


def test_detours_on_a_corridor_has_nothing_to_detour_around():
    corridor = GridMap(["....."])
    assert len(gen_detours(corridor, (0, 0), (4, 0))) == 1


def test_with_blocked_leaves_original_unchanged():
    blocked = WIDE.with_blocked([(5, 4), (99, 99)])
    assert not blocked.is_passable(5, 4)
    assert WIDE.is_passable(5, 4)


# --- experiment ----------------------------------------------------------

def test_experiment_is_reproducible_and_baseline_matches_dijkstra():
    a = run_experiment(WIDE, ENEMY, risk_weight=3, pairs=5, seed=2,
                       min_distance=10)
    b = run_experiment(WIDE, ENEMY, risk_weight=3, pairs=5, seed=2,
                       min_distance=10)
    assert a == b
    by_name = {r.name: r for r in a}
    assert by_name["shortest"].vs_shortest_exposure == 1.0
    assert by_name["dijkstra"].mean_exposure == pytest.approx(
        by_name["shortest"].mean_exposure)


def test_experiment_detours_do_not_increase_exposure_when_risk_matters():
    rows = {r.name: r for r in run_experiment(
        WIDE, ENEMY, risk_weight=5, pairs=8, seed=3, min_distance=10)}
    assert rows["detours"].mean_exposure <= rows["dijkstra"].mean_exposure
    assert rows["detours"].mean_options > 1


def test_pick_pairs_respects_distance_and_reachability():
    wall = GridMap(["..@..", "..@..", "..@.."])
    for a, b in pick_pairs(wall, 10, seed=1, min_distance=1):
        assert (a[0] < 2) == (b[0] < 2)   # never across the wall
    assert pick_pairs(GridMap(["."]), 3, seed=1, min_distance=1) == []


def test_every_registered_generator_returns_routes():
    for name, gen in GENERATORS.items():
        routes = gen(WIDE, START, GOAL)
        assert routes and all(r.path for r in routes), name
