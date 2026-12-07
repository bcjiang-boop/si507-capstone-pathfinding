"""Command-line entry point: ``python -m pathing stats <file.map> ...``."""
import argparse
import sys

from pathing.grid import GridMap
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
