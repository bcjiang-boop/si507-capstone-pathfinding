"""Grid maps in the Moving AI Lab .map format.

A .map file starts with the lines ``type octile``, ``height H``, ``width W``
and ``map``, followed by H lines of W characters each.
"""

import math

PASSABLE = frozenset(".GS")  # '.' and 'G' ground, 'S' swamp
# Everything else ('@', 'O', 'T', 'W') is treated as blocked. Water ('W') is
# technically traversable in the format but not from ordinary terrain; this
# project treats it as blocked for simplicity.


_STRAIGHT = ((0, -1), (1, 0), (0, 1), (-1, 0))
_DIAGONAL = ((1, -1), (1, 1), (-1, 1), (-1, -1))


class GridMap:
    """A rectangular grid of cells, each passable or blocked.

    Invariants:
      * ``height`` and ``width`` are positive integers.
      * ``rows`` holds exactly ``height`` strings of length ``width``.
      * A cell (x, y) is inside the map iff 0 <= x < width and 0 <= y < height.
      * Coordinates are (x, y) with x the column and y the row, origin top-left.
    """

    def __init__(self, rows):
        if not rows or not rows[0]:
            raise ValueError("map must have at least one row and one column")
        width = len(rows[0])
        if any(len(r) != width for r in rows):
            raise ValueError("all rows must have the same length")
        self.rows = list(rows)
        self.height = len(rows)
        self.width = width

    @classmethod
    def from_file(cls, path):
        """Parse a Moving AI .map file and return a GridMap."""
        with open(path, encoding="ascii", errors="replace") as f:
            lines = [ln.rstrip("\r\n") for ln in f]
        if len(lines) < 4 or not lines[0].startswith("type"):
            raise ValueError(f"{path}: missing 'type' header line")
        try:
            height = int(lines[1].split()[1])
            width = int(lines[2].split()[1])
        except (IndexError, ValueError):
            raise ValueError(f"{path}: bad height/width header") from None
        if lines[3].strip() != "map":
            raise ValueError(f"{path}: missing 'map' line")
        rows = lines[4:4 + height]
        if len(rows) != height or any(len(r) != width for r in rows):
            raise ValueError(f"{path}: grid does not match header size")
        return cls(rows)

    def in_bounds(self, x, y):
        """Return True if (x, y) lies inside the map."""
        return 0 <= x < self.width and 0 <= y < self.height

    def is_passable(self, x, y):
        """Return True if (x, y) is inside the map and not blocked."""
        return self.in_bounds(x, y) and self.rows[y][x] in PASSABLE

    def passable_count(self):
        """Return the number of passable cells."""
        return sum(ch in PASSABLE for row in self.rows for ch in row)

    def neighbors(self, x, y):
        """Return the cells reachable in one move from (x, y).

        Moves are 8-connected (octile). Each result is ``((nx, ny), cost)``
        where cost is 1 for a straight move and sqrt(2) for a diagonal move.
        A diagonal move is allowed only if both straight cells it passes
        between are also passable (no cutting corners), as in the Moving AI
        benchmark rules. Results are in a fixed order, so searches are
        deterministic.
        """
        out = []
        for dx, dy in _STRAIGHT:
            if self.is_passable(x + dx, y + dy):
                out.append(((x + dx, y + dy), 1.0))
        for dx, dy in _DIAGONAL:
            if (self.is_passable(x + dx, y + dy)
                    and self.is_passable(x + dx, y)
                    and self.is_passable(x, y + dy)):
                out.append(((x + dx, y + dy), math.sqrt(2)))
        return out

    def with_blocked(self, cells):
        """Return a new GridMap with the given (x, y) cells turned into walls.

        The original map is not changed. Cells outside the map are ignored.
        Any move legal on the new map is also legal on the original, so a
        path found on the new map is a valid path on the old one.
        """
        by_row = {}
        for x, y in cells:
            if self.in_bounds(x, y):
                by_row.setdefault(y, set()).add(x)
        rows = list(self.rows)
        for y, xs in by_row.items():
            rows[y] = "".join("@" if x in xs else ch
                              for x, ch in enumerate(rows[y]))
        return GridMap(rows)
