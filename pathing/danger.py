"""Simulated enemies and the danger map built from them.

Enemies are placed on passable cells by a seeded random generator, so every
experiment can be repeated exactly. Each enemy threatens the cells around it;
``DangerMap`` adds those threats up.
"""

import math
import random


def place_enemies(grid, count, layout="uniform", seed=0, clusters=3,
                  spread=6.0):
    """Return a list of ``count`` distinct enemy cells on passable cells.

    layout "uniform": enemies are spread randomly over the map.
    layout "clustered": enemies gather around ``clusters`` random centers,
    at a distance from their center that is roughly normal with standard
    deviation ``spread`` cells.

    The same arguments always give the same list. If the map has fewer
    passable cells than ``count``, every passable cell is used.
    """
    if layout not in ("uniform", "clustered"):
        raise ValueError(f"unknown layout {layout!r}")
    rng = random.Random(seed)
    cells = [(x, y) for y in range(grid.height) for x in range(grid.width)
             if grid.is_passable(x, y)]
    count = min(count, len(cells))
    if layout == "uniform":
        return rng.sample(cells, count)
    centers = rng.sample(cells, min(clusters, len(cells)))
    chosen, seen = [], set()
    attempts = 0
    while len(chosen) < count and attempts < 200 * max(count, 1):
        attempts += 1
        cx, cy = rng.choice(centers)
        x = round(rng.gauss(cx, spread))
        y = round(rng.gauss(cy, spread))
        if grid.is_passable(x, y) and (x, y) not in seen:
            seen.add((x, y))
            chosen.append((x, y))
    if len(chosen) < count:  # clusters too cramped: top up uniformly
        rest = [c for c in cells if c not in seen]
        chosen += rng.sample(rest, count - len(chosen))
    return chosen


class DangerMap:
    """How threatening each cell is, given a set of enemy positions.

    An enemy at distance d (straight-line, walls ignored) from a cell adds
    ``max(0, 1 - d / radius)`` to that cell's danger: 1 at the enemy's own
    cell, falling linearly to 0 at ``radius``.

    Invariants:
      * ``radius`` is positive.
      * danger(cell) >= 0 for every cell and is 0 for cells at distance
        >= radius from every enemy.
      * danger is additive: two enemies threaten a cell by the sum of what
        each would alone.
      * ``exposure(path)`` is the sum of danger over the path's cells,
        excluding the first cell (the start is already occupied).
    """

    def __init__(self, enemies, radius=5.0):
        if radius <= 0:
            raise ValueError("radius must be positive")
        self.enemies = list(enemies)
        self.radius = radius
        self._danger = {}
        reach = int(math.ceil(radius))
        for ex, ey in self.enemies:
            for y in range(ey - reach, ey + reach + 1):
                for x in range(ex - reach, ex + reach + 1):
                    d = math.hypot(x - ex, y - ey)
                    if d < radius:
                        self._danger[(x, y)] = (
                            self._danger.get((x, y), 0.0) + 1.0 - d / radius)

    def danger(self, cell):
        """Return the danger at (x, y); 0.0 if no enemy threatens it."""
        return self._danger.get(cell, 0.0)

    def exposure(self, path):
        """Return the total danger along ``path``, not counting its start."""
        return sum(self._danger.get(c, 0.0) for c in path[1:])

    def peak(self, path):
        """Return the highest single-cell danger along ``path``."""
        return max((self._danger.get(c, 0.0) for c in path[1:]), default=0.0)
