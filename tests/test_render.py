import numpy as np

from pathing.danger import DangerMap
from pathing.grid import GridMap
from pathing.render import FLOOR, WALL, draw_map, pick_scale


def test_shape_and_scale():
    g = GridMap(["..@", "..."])
    img = draw_map(g, scale=4)
    assert img.shape == (2 * 4, 3 * 4, 3) and img.dtype == np.uint8


def test_walls_and_floor_colours():
    g = GridMap([".@"])
    img = draw_map(g, scale=1)
    assert tuple(img[0, 0]) == tuple(FLOOR.astype(np.uint8))
    assert tuple(img[0, 1]) == tuple(WALL.astype(np.uint8))


def test_route_drawn_on_top_and_later_route_wins():
    g = GridMap(["..."])
    img = draw_map(g, routes=[([(1, 0)], (255, 0, 0)), ([(1, 0)], (0, 0, 255))],
                   scale=1)
    assert tuple(img[0, 1]) == (0, 0, 255)


def test_danger_shades_floor_and_marks_enemy():
    g = GridMap(["....."])
    img = draw_map(g, DangerMap([(2, 0)], radius=3), scale=1)
    assert img[0, 2, 0] < 150 or tuple(img[0, 2]) == (120, 0, 0)
    assert tuple(img[0, 2]) == (120, 0, 0)          # the enemy cell
    assert img[0, 1, 1] < FLOOR[1]                  # shaded near the enemy


def test_pick_scale_bounds():
    assert pick_scale(GridMap(["." * 10] * 10), target=100) == 10
    assert pick_scale(GridMap(["." * 2000]), target=100) == 1
