"""Draw a map, its danger and routes as an RGB image (a numpy array).

Kept free of any web framework so it can be tested on its own.
"""

import numpy as np

FLOOR = np.array([236, 236, 232], dtype=float)
WALL = np.array([38, 40, 48], dtype=float)
DANGER = np.array([214, 64, 52], dtype=float)
START = (30, 150, 70)
GOAL = (40, 90, 200)
ENEMY = (120, 0, 0)


def pick_scale(grid, target=720):
    """Return the whole-number pixel size of one cell so the map is about
    ``target`` pixels on its longer side (at least 1)."""
    return max(1, target // max(grid.width, grid.height))


def draw_map(grid, danger_map=None, routes=(), endpoints=None, scale=None):
    """Return an (H*scale, W*scale, 3) uint8 image.

    Walls are dark, floor is light. If ``danger_map`` is given, danger is
    shaded red (stronger danger, deeper red) and enemy cells are dark red.
    ``routes`` is a sequence of (path, (r, g, b)); later routes are drawn on
    top of earlier ones. ``endpoints`` is an optional (start, goal) pair.
    """
    scale = scale or pick_scale(grid)
    img = np.empty((grid.height, grid.width, 3), dtype=float)
    for y, row in enumerate(grid.rows):
        for x, ch in enumerate(row):
            img[y, x] = FLOOR if grid.is_passable(x, y) else WALL
    if danger_map is not None:
        for (x, y), d in danger_map._danger.items():
            if grid.in_bounds(x, y) and grid.is_passable(x, y):
                a = min(1.0, d) * 0.85
                img[y, x] = img[y, x] * (1 - a) + DANGER * a
        for x, y in danger_map.enemies:
            if grid.in_bounds(x, y):
                img[y, x] = ENEMY
    for path, color in routes:
        for x, y in path or []:
            img[y, x] = color
    if endpoints:
        for (x, y), color in zip(endpoints, (START, GOAL)):
            img[y, x] = color
    img = img.astype(np.uint8)
    return np.kron(img, np.ones((scale, scale, 1), dtype=np.uint8))
