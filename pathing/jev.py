"""Jev: an agent that chooses among candidate routes by cost and danger.

Planners (BFS, Dijkstra, A*) propose routes; they know nothing about enemies.
Jev looks at each proposed route and picks the one with the best trade-off
between how far it is and how dangerous it is. So the quality of Jev's
choice depends on which routes the planners offered.
"""

import math
from dataclasses import dataclass

from pathing.search import SearchResult, astar, bfs, dijkstra


@dataclass
class Choice:
    """Jev's decision: the chosen route, its score, and the options seen.

    Invariants: ``result`` is one of ``options``; ``score`` is the lowest
    score among them.
    """

    result: SearchResult
    score: float
    options: list


class Jev:
    """Picks the route with the lowest ``cost + risk_weight * exposure``.

    Invariants:
      * ``risk_weight`` >= 0. At 0 Jev ignores danger and picks the cheapest
        route; larger values make Jev accept longer routes to avoid enemies.
      * ``choose`` is deterministic: equal scores are broken by lower
        movement cost, then by the order the candidates were given.
      * Adding candidates can never make Jev's best score worse.
    """

    def __init__(self, danger_map, risk_weight=1.0):
        if risk_weight < 0:
            raise ValueError("risk_weight must be >= 0")
        self.danger_map = danger_map
        self.risk_weight = risk_weight

    def score(self, result):
        """Return the score of one route (lower is better)."""
        if result.path is None:
            return math.inf
        return result.cost + self.risk_weight * self.danger_map.exposure(
            result.path)

    def choose(self, candidates):
        """Return a Choice for the best of ``candidates`` (routes that exist).

        Raises ValueError if no candidate has a path.
        """
        options = [c for c in candidates if c.path is not None]
        if not options:
            raise ValueError("no candidate route to choose from")
        best = min(range(len(options)),
                   key=lambda i: (self.score(options[i]), options[i].cost, i))
        return Choice(options[best], self.score(options[best]), options)


# --- candidate generators ----------------------------------------------------
# Each takes (grid, start, goal) and returns a list of SearchResult.

def gen_bfs(grid, start, goal):
    """One route: the fewest-move path."""
    return [bfs(grid, start, goal)]


def gen_dijkstra(grid, start, goal):
    """One route: a lowest-cost path."""
    return [dijkstra(grid, start, goal)]


def gen_astar(grid, start, goal):
    """One route: a lowest-cost path found with A*."""
    return [astar(grid, start, goal)]


def gen_weighted_astar(grid, start, goal, weights=(1.5, 3.0)):
    """Routes from A* with an inflated estimate: faster, possibly longer."""
    return [astar(grid, start, goal, weight=w) for w in weights]


def gen_detours(grid, start, goal, k=4, radius=2):
    """The lowest-cost route plus up to ``k`` detours around it.

    Each detour blocks a disc of ``radius`` cells around a point spaced along
    the lowest-cost route (never the start or goal) and plans again with
    Dijkstra. Every route returned is legal on the original map, and the
    first one is the lowest-cost route.
    """
    base = dijkstra(grid, start, goal)
    if base.path is None:
        return [base]
    out, seen = [base], {tuple(base.path)}
    interior = base.path[1:-1]
    if not interior:
        return out
    picks = sorted({interior[(i + 1) * len(interior) // (k + 1)]
                    for i in range(k)} if len(interior) > k else set(interior))
    for cx, cy in picks:
        wall = [(x, y)
                for y in range(cy - radius, cy + radius + 1)
                for x in range(cx - radius, cx + radius + 1)
                if (x, y) not in (start, goal)
                and (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2]
        alt = dijkstra(grid.with_blocked(wall), start, goal)
        if alt.path is not None and tuple(alt.path) not in seen:
            seen.add(tuple(alt.path))
            out.append(alt)
    return out


GENERATORS = {
    "bfs": gen_bfs,
    "dijkstra": gen_dijkstra,
    "astar": gen_astar,
    "weighted-astar": gen_weighted_astar,
    "detours": gen_detours,
}
