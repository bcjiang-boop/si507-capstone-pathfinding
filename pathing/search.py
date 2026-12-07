"""Shortest-path search on a GridMap.

Two planners share one result type:

* ``bfs`` finds a path with the fewest moves, treating every move (straight
  or diagonal) as cost 1.
* ``dijkstra`` finds a path with the lowest total movement cost, where a
  straight move costs 1 and a diagonal move costs sqrt(2).

They can return different paths: the fewest-move path is not always the
cheapest one.
"""

import heapq
import math
from collections import deque
from dataclasses import dataclass
from itertools import count


@dataclass
class SearchResult:
    """The outcome of one search.

    Invariants:
      * If ``path`` is None, no route exists and ``cost`` is ``math.inf``.
      * Otherwise ``path`` starts at the start cell, ends at the goal cell,
        and every consecutive pair is a legal single move on the grid.
      * ``cost`` is the total movement cost of ``path`` (1 per straight
        move, sqrt(2) per diagonal move), for every planner.
      * ``expanded`` is the number of cells taken off the frontier and
        processed, a machine-independent measure of work.
    """

    path: list
    cost: float
    expanded: int


def path_cost(path):
    """Return the movement cost of a path given as a list of (x, y) cells."""
    total = 0.0
    for (x1, y1), (x2, y2) in zip(path, path[1:]):
        total += math.sqrt(2) if (x1 != x2 and y1 != y2) else 1.0
    return total


def _check_endpoints(grid, start, goal):
    for name, (x, y) in (("start", start), ("goal", goal)):
        if not grid.is_passable(x, y):
            raise ValueError(f"{name} {(x, y)} is blocked or out of bounds")


def _build_path(came_from, goal):
    path = [goal]
    while came_from[path[-1]] is not None:
        path.append(came_from[path[-1]])
    path.reverse()
    return path


def bfs(grid, start, goal):
    """Return a SearchResult for a path with the fewest moves.

    Every move counts as 1, so on maps with diagonal moves this path is not
    guaranteed to have the lowest movement cost (use ``dijkstra`` for that).
    Time O(V + E), where V is the passable cells and E the legal moves.
    """
    _check_endpoints(grid, start, goal)
    came_from = {start: None}
    queue = deque([start])
    expanded = 0
    while queue:
        cell = queue.popleft()
        expanded += 1
        if cell == goal:
            path = _build_path(came_from, goal)
            return SearchResult(path, path_cost(path), expanded)
        for nxt, _ in grid.neighbors(*cell):
            if nxt not in came_from:
                came_from[nxt] = cell
                queue.append(nxt)
    return SearchResult(None, math.inf, expanded)


def dijkstra(grid, start, goal):
    """Return a SearchResult for a path with the lowest movement cost.

    Uses a binary heap with lazy deletion: a cell may be pushed more than
    once, and stale entries are skipped when popped. Time O((V + E) log V).
    """
    _check_endpoints(grid, start, goal)
    best = {start: 0.0}
    came_from = {start: None}
    tie = count()  # breaks cost ties without comparing cells
    heap = [(0.0, next(tie), start)]
    done = set()
    expanded = 0
    while heap:
        cost, _, cell = heapq.heappop(heap)
        if cell in done:
            continue
        done.add(cell)
        expanded += 1
        if cell == goal:
            return SearchResult(_build_path(came_from, goal), cost, expanded)
        for nxt, step in grid.neighbors(*cell):
            new_cost = cost + step
            if new_cost < best.get(nxt, math.inf):
                best[nxt] = new_cost
                came_from[nxt] = cell
                heapq.heappush(heap, (new_cost, next(tie), nxt))
    return SearchResult(None, math.inf, expanded)
