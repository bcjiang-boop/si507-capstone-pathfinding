"""Compare the heap and sorted-list priority queues on real maps.

Usage: python3 scripts/benchmark.py data/map [--pairs 5] [--seed 1]

For each map, picks reproducible random pairs of reachable cells, runs
Dijkstra and A* with each queue, and prints the mean time per search and
the mean number of cells expanded, grouped by map size (cells).
"""
import argparse
import glob
import os
import random
import sys
import time
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pathing.grid import GridMap  # noqa: E402
from pathing.pqueue import HeapQueue, SortedListQueue  # noqa: E402
from pathing.search import astar, dijkstra  # noqa: E402


def passable_cells(grid):
    return [(x, y) for y in range(grid.height) for x in range(grid.width)
            if grid.is_passable(x, y)]


def timed(fn, *args, **kwargs):
    t0 = time.perf_counter()
    result = fn(*args, **kwargs)
    return time.perf_counter() - t0, result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--pairs", type=int, default=5)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    # rows[(planner, queue)][size] -> list of (seconds, expanded)
    rows = defaultdict(lambda: defaultdict(list))
    planners = [("dijkstra", dijkstra), ("astar", astar)]
    queues = [("heap", HeapQueue), ("sorted-list", SortedListQueue)]

    for path in sorted(glob.glob(os.path.join(args.folder, "*.map"))):
        grid = GridMap.from_file(path)
        cells = passable_cells(grid)
        if len(cells) < 2:
            continue
        size = grid.width * grid.height
        for _ in range(args.pairs):
            a, b = rng.sample(cells, 2)
            costs = []
            for pname, fn in planners:
                for qname, Q in queues:
                    secs, r = timed(fn, grid, a, b, queue_class=Q)
                    rows[(pname, qname)][size].append((secs, r.expanded))
                    costs.append(round(r.cost, 6))
            assert len(set(costs)) == 1, f"planners disagree on {path} {a}->{b}"

    sizes = sorted({s for per in rows.values() for s in per})
    print(f"{'cells':>8} | " + " | ".join(
        f"{p}/{q} ms (expanded)".rjust(30) for p, _ in planners
        for q, _ in queues))
    for size in sizes:
        cols = []
        for p, _ in planners:
            for q, _ in queues:
                vals = rows[(p, q)][size]
                ms = 1000 * sum(v[0] for v in vals) / len(vals)
                ex = sum(v[1] for v in vals) / len(vals)
                cols.append(f"{ms:9.2f} ({ex:9.0f})".rjust(30))
        print(f"{size:>8} | " + " | ".join(cols))


if __name__ == "__main__":
    main()
