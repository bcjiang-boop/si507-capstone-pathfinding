"""Command-line entry point: ``python -m pathing stats <file.map> ...``."""
import argparse
import sys

from pathing.grid import GridMap
from pathing.danger import DangerMap, place_enemies
from pathing.experiment import format_rows, run_experiment
from pathing.search import astar, bfs, dijkstra


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pathing")
    sub = parser.add_subparsers(dest="cmd", required=True)
    stats = sub.add_parser("stats", help="print size and passable cells of maps")
    stats.add_argument("maps", nargs="+", help="Moving AI .map files")
    path = sub.add_parser("path", help="compare BFS, Dijkstra and A* between two cells")
    path.add_argument("map", help="Moving AI .map file")
    path.add_argument("x1", type=int)
    path.add_argument("y1", type=int)
    path.add_argument("x2", type=int)
    path.add_argument("y2", type=int)
    jev = sub.add_parser("jev", help="how candidate routes change Jev's choices")
    jev.add_argument("map", help="Moving AI .map file")
    jev.add_argument("--enemies", type=int, default=None,
                     help="enemy count (default: 1 per 200 passable cells)")
    jev.add_argument("--layout", choices=["uniform", "clustered"],
                     default="clustered")
    jev.add_argument("--radius", type=float, default=5.0)
    jev.add_argument("--risk-weight", type=float, default=2.0)
    jev.add_argument("--pairs", type=int, default=20)
    jev.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)

    if args.cmd == "stats":
        total_cells = total_passable = 0
        for path in args.maps:
            grid = GridMap.from_file(path)
            passable = grid.passable_count()
            total_cells += grid.width * grid.height
            total_passable += passable
            print(f"{path}: {grid.width}x{grid.height}, {passable} passable cells")
        print(f"Read {len(args.maps)} map(s): {total_passable} passable of "
              f"{total_cells} cells")
    if args.cmd == "path":
        grid = GridMap.from_file(args.map)
        start, goal = (args.x1, args.y1), (args.x2, args.y2)
        try:
            results = [("BFS (fewest moves)", bfs(grid, start, goal)),
                       ("Dijkstra (lowest cost)", dijkstra(grid, start, goal)),
                       ("A* (lowest cost)", astar(grid, start, goal))]
        except ValueError as err:
            print(f"error: {err}")
            return 1
        for name, r in results:
            if r.path is None:
                print(f"{name}: no path ({r.expanded} cells expanded)")
            else:
                print(f"{name}: {len(r.path) - 1} moves, cost {r.cost:.3f}, "
                      f"{r.expanded} cells expanded")
    if args.cmd == "jev":
        grid = GridMap.from_file(args.map)
        count = args.enemies or max(3, grid.passable_count() // 200)
        enemies = place_enemies(grid, count, args.layout, args.seed)
        danger = DangerMap(enemies, args.radius)
        rows = run_experiment(grid, danger, args.risk_weight, args.pairs,
                              args.seed)
        print(f"{args.map}: {len(enemies)} {args.layout} enemies, radius "
              f"{args.radius}, risk weight {args.risk_weight}, "
              f"{rows[0].trials} start/goal pairs")
        print(format_rows(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
