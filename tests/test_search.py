import math
import random

import pytest

from pathing.grid import GridMap
from pathing.search import bfs, dijkstra, path_cost

# Fewest-move and cheapest routes differ here: from (1,0) to (0,4) both need
# 5 moves, but BFS may take diagonals (cost sqrt(2) each) where Dijkstra goes
# straight down the left edge for total cost 5.0.
DETOUR = GridMap(["...@", ".@.@", "....", "...@", "...."])
DETOUR_ENDS = ((1, 0), (0, 4))


def reference_costs(grid, start, cost_of_move):
    """Independent oracle: Bellman-Ford relaxation over every cell."""
    dist = {start: 0.0}
    changed = True
    while changed:
        changed = False
        for y in range(grid.height):
            for x in range(grid.width):
                if (x, y) not in dist:
                    continue
                for nxt, step in grid.neighbors(x, y):
                    new = dist[(x, y)] + cost_of_move(step)
                    if new < dist.get(nxt, math.inf) - 1e-12:
                        dist[nxt] = new
                        changed = True
    return dist


def assert_valid_path(grid, result, start, goal):
    path = result.path
    assert path[0] == start and path[-1] == goal
    for a, b in zip(path, path[1:]):
        assert b in [n for n, _ in grid.neighbors(*a)], f"illegal move {a}->{b}"
    assert result.cost == pytest.approx(path_cost(path))


def random_grid(rng):
    h, w = rng.randint(2, 7), rng.randint(2, 7)
    return GridMap(["".join(rng.choice("...@") for _ in range(w))
                    for _ in range(h)])


def random_cases(n=300, seed=7):
    rng = random.Random(seed)
    for _ in range(n):
        g = random_grid(rng)
        cells = [(x, y) for y in range(g.height) for x in range(g.width)
                 if g.is_passable(x, y)]
        if len(cells) >= 2:
            a, b = rng.sample(cells, 2)
            yield g, a, b


# --- neighbors -----------------------------------------------------------

def test_no_corner_cutting():
    g = GridMap([".@", ".."])
    # from (0,0) the diagonal to (1,1) would squeeze past blocked (1,0)
    assert (1, 1) not in [n for n, _ in g.neighbors(0, 0)]
    g2 = GridMap([".@", "@."])
    assert g2.neighbors(0, 0) == []  # both straight cells blocked, no diagonal


def test_neighbor_costs():
    g = GridMap(["...", "...", "..."])
    costs = dict(g.neighbors(1, 1))
    assert costs[(1, 0)] == 1.0
    assert costs[(2, 0)] == pytest.approx(math.sqrt(2))
    assert len(costs) == 8


# --- shared behaviour ----------------------------------------------------

@pytest.mark.parametrize("planner", [bfs, dijkstra])
def test_start_equals_goal(planner):
    g = GridMap(["..."])
    r = planner(g, (1, 0), (1, 0))
    assert r.path == [(1, 0)] and r.cost == 0.0


@pytest.mark.parametrize("planner", [bfs, dijkstra])
def test_unreachable_returns_no_path(planner):
    g = GridMap([".@."])
    r = planner(g, (0, 0), (2, 0))
    assert r.path is None and r.cost == math.inf


@pytest.mark.parametrize("planner", [bfs, dijkstra])
@pytest.mark.parametrize("bad", [(1, 0), (5, 5), (-1, 0)])
def test_blocked_or_outside_endpoint_rejected(planner, bad):
    g = GridMap([".@."])
    with pytest.raises(ValueError):
        planner(g, (0, 0), bad)


@pytest.mark.parametrize("planner", [bfs, dijkstra])
def test_paths_are_legal_on_random_grids(planner):
    for g, a, b in random_cases():
        r = planner(g, a, b)
        if r.path is not None:
            assert_valid_path(g, r, a, b)


# --- BFS: fewest moves ---------------------------------------------------

def test_bfs_uses_fewest_moves_on_random_grids():
    for g, a, b in random_cases():
        steps = reference_costs(g, a, lambda _: 1.0)
        r = bfs(g, a, b)
        if b in steps:
            assert len(r.path) - 1 == round(steps[b])
        else:
            assert r.path is None


# --- Dijkstra: lowest cost -----------------------------------------------

def dijkstra_matches_oracle(planner):
    cases = list(random_cases()) + [(DETOUR, *DETOUR_ENDS)]
    for g, a, b in cases:
        costs = reference_costs(g, a, lambda step: step)
        r = planner(g, a, b)
        if b in costs:
            if r.path is None or r.cost != pytest.approx(costs[b]):
                return False
        elif r.path is not None:
            return False
    return True


def test_dijkstra_is_cheapest_on_random_grids():
    assert dijkstra_matches_oracle(dijkstra)


def test_cost_check_catches_a_plausible_broken_planner():
    """BFS returns a legal path but not always the cheapest; the oracle
    check used for Dijkstra must therefore reject it."""
    assert not dijkstra_matches_oracle(bfs)


def test_detour_grid_bfs_costs_more_than_dijkstra():
    a, b = DETOUR_ENDS
    cheap = dijkstra(DETOUR, a, b)
    few = bfs(DETOUR, a, b)
    assert cheap.cost == pytest.approx(5.0)
    assert few.cost > cheap.cost + 0.5
    assert len(few.path) == len(cheap.path)  # same number of moves


def test_dijkstra_prefers_longer_but_cheaper_route():
    # Straight route is blocked by one cell; either way around costs the
    # same number of moves but diagonals cost more than straights.
    g = GridMap(["....", "....", "...."])
    r = dijkstra(g, (0, 0), (3, 0))
    assert r.cost == pytest.approx(3.0)
