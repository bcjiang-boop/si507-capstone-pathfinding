"""Checks on the real Moving AI maps in data/map (skipped if absent)."""
import glob
import os

import pytest

from pathing.experiment import pick_pairs
from pathing.grid import GridMap
from pathing.search import astar, bfs, dijkstra, path_cost

MAP_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "map")
SMALL_MAPS = []
for _p in sorted(glob.glob(os.path.join(MAP_DIR, "*.map"))):
    _g = GridMap.from_file(_p)
    if _g.width * _g.height <= 8000:
        SMALL_MAPS.append(_p)
SMALL_MAPS = SMALL_MAPS[:8]

pytestmark = pytest.mark.skipif(
    not SMALL_MAPS, reason="no small maps found in data/map")


@pytest.mark.parametrize("path", SMALL_MAPS, ids=os.path.basename)
def test_astar_matches_dijkstra_and_paths_are_legal(path):
    grid = GridMap.from_file(path)
    for a, b in pick_pairs(grid, 6, seed=1, min_distance=5):
        d, s = dijkstra(grid, a, b), astar(grid, a, b)
        assert s.cost == pytest.approx(d.cost, abs=1e-9)
        for r in (d, s, bfs(grid, a, b)):
            assert r.path[0] == a and r.path[-1] == b
            assert r.cost == pytest.approx(path_cost(r.path))
            for p, q in zip(r.path, r.path[1:]):
                assert q in [n for n, _ in grid.neighbors(*p)]
        assert len(bfs(grid, a, b).path) <= len(d.path)
