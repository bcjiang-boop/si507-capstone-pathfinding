"""Command-line entry point: ``python -m pathing stats <file.map> ...``."""
import argparse
import sys

from pathing.grid import GridMap


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pathing")
    sub = parser.add_subparsers(dest="cmd", required=True)
    stats = sub.add_parser("stats", help="print size and passable cells of maps")
    stats.add_argument("maps", nargs="+", help="Moving AI .map files")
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
