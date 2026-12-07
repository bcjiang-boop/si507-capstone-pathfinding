"""Experiment: how does the source of candidate routes change Jev's choices?

For the same map, enemies and start/goal pairs, each candidate generator
offers Jev a set of routes. Jev picks one; the chosen route is then scored on
the true danger map. Results are compared with simply taking the lowest-cost
route (which ignores enemies).
"""

import random
from dataclasses import dataclass

from pathing.jev import GENERATORS, Jev
from pathing.search import dijkstra, octile_distance


@dataclass
class Row:
    """Averages over all trials for one generator.

    Invariants: ``trials`` is the same for every row of one experiment;
    ``vs_shortest_exposure`` and ``vs_shortest_cost`` are ratios to the
    lowest-cost route (1.0 means the same as the shortest route).
    """

    name: str
    trials: int
    mean_options: float
    mean_cost: float
    mean_exposure: float
    vs_shortest_exposure: float
    vs_shortest_cost: float


def pick_pairs(grid, pairs, seed, min_distance):
    """Return up to ``pairs`` reproducible (start, goal) pairs that are
    reachable and at least ``min_distance`` apart (octile distance)."""
    rng = random.Random(seed)
    cells = [(x, y) for y in range(grid.height) for x in range(grid.width)
             if grid.is_passable(x, y)]
    out, attempts = [], 0
    while len(out) < pairs and attempts < 50 * pairs and len(cells) > 1:
        attempts += 1
        a, b = rng.sample(cells, 2)
        if octile_distance(a, b) < min_distance:
            continue
        if dijkstra(grid, a, b).path is not None:
            out.append((a, b))
    return out


def run_experiment(grid, danger_map, risk_weight=1.0, pairs=20, seed=1,
                   min_distance=None, generators=None):
    """Return a list of Row, the first being the lowest-cost-route baseline.

    The baseline row ("shortest") has Jev take the lowest-cost route without
    looking at danger. Every other row lets Jev choose among the routes its
    generator offers. Pairs and enemies are identical across rows.
    """
    generators = generators or GENERATORS
    if min_distance is None:
        min_distance = max(10, min(grid.width, grid.height) // 3)
    trial_pairs = pick_pairs(grid, pairs, seed, min_distance)
    jev = Jev(danger_map, risk_weight)

    base_cost = base_exp = 0.0
    for a, b in trial_pairs:
        r = dijkstra(grid, a, b)
        base_cost += r.cost
        base_exp += danger_map.exposure(r.path)
    n = len(trial_pairs)
    rows = [Row("shortest", n, 1.0, base_cost / max(n, 1),
                base_exp / max(n, 1), 1.0, 1.0)]

    for name, gen in generators.items():
        cost = exposure = options = 0.0
        for a, b in trial_pairs:
            choice = jev.choose(gen(grid, a, b))
            cost += choice.result.cost
            exposure += danger_map.exposure(choice.result.path)
            options += len(choice.options)
        rows.append(Row(
            name, n, options / max(n, 1), cost / max(n, 1),
            exposure / max(n, 1),
            exposure / base_exp if base_exp else 1.0,
            cost / base_cost if base_cost else 1.0))
    return rows


def format_rows(rows):
    """Return the rows as an aligned text table."""
    head = (f"{'generator':<16}{'options':>8}{'cost':>9}{'exposure':>10}"
            f"{'exposure vs shortest':>22}{'cost vs shortest':>18}")
    lines = [head]
    for r in rows:
        lines.append(
            f"{r.name:<16}{r.mean_options:>8.1f}{r.mean_cost:>9.1f}"
            f"{r.mean_exposure:>10.2f}{r.vs_shortest_exposure:>21.0%} "
            f"{r.vs_shortest_cost:>17.0%}")
    return "\n".join(lines)
