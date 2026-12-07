"""Shortest-path search on a GridMap.

Three planners share one result type:

* ``bfs`` finds a path with the fewest moves, treating every move (straight
  or diagonal) as cost 1.
* ``dijkstra`` finds a path with the lowest total movement cost, where a
  straight move costs 1 and a diagonal move costs sqrt(2).

* ``astar`` is Dijkstra guided by an octile-distance estimate of the cost
  still to go; with weight 1 it returns a lowest-cost path while usually
  expanding fewer cells.

``dijkstra`` and ``astar`` take the priority queue class as an argument so
the heap can be compared against the sorted-list alternative.

BFS and Dijkstra can return different paths: the fewest-move path is not always the
cheapest one.
"""

import math
from collections import deque
from dataclasses import dataclass

from pathing.pqueue import HeapQueue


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


def octile_distance(a, b):
    """Return the exact movement cost between a and b on an empty grid.

    This never overestimates the true cost on a real map (obstacles can only
    make a route longer), and it is consistent, so A* with this estimate
    returns a lowest-cost path.
    """
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    return (math.sqrt(2) - 1.0) * min(dx, dy) + max(dx, dy)


def _best_first(grid, start, goal, queue_class, heuristic, weight):
    _check_endpoints(grid, start, goal)
    best = {start: 0.0}
    came_from = {start: None}
    queue = queue_class()
    queue.push(weight * heuristic(start, goal), start)
    done = set()
    expanded = 0
    while len(queue):
        _, cell = queue.pop()
        if cell in done:
            continue  # stale entry left by a later, cheaper push
        done.add(cell)
        expanded += 1
        if cell == goal:
            return SearchResult(_build_path(came_from, goal), best[cell],
                                expanded)
        for nxt, step in grid.neighbors(*cell):
            new_cost = best[cell] + step
            if new_cost < best.get(nxt, math.inf):
                best[nxt] = new_cost
                came_from[nxt] = cell
                queue.push(new_cost + weight * heuristic(nxt, goal), nxt)
    return SearchResult(None, math.inf, expanded)


def dijkstra(grid, start, goal, queue_class=HeapQueue):
    """Return a SearchResult for a path with the lowest movement cost.

    With ``HeapQueue`` (default) a cell may be pushed more than once and
    stale entries are skipped when popped: time O((V + E) log V). With
    ``SortedListQueue`` every push/pop is O(n), so the worst case is
    O(V * E)-like growth; results are identical.
    """
    return _best_first(grid, start, goal, queue_class, lambda a, b: 0.0, 0.0)


def astar(grid, start, goal, queue_class=HeapQueue, weight=1.0):
    """Return a SearchResult using A* with the octile-distance estimate.

    ``weight`` scales the estimate. weight == 1 gives a lowest-cost path.
    weight > 1 searches faster but only guarantees a cost of at most
    ``weight`` times the lowest cost.
    """
    if weight < 1.0:
        raise ValueError("weight must be at least 1")
    return _best_first(grid, start, goal, queue_class, octile_distance, weight)
