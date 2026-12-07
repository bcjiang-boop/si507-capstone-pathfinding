"""Run the Jev experiment over many maps and seeds and summarise it.

Usage: python3 scripts/jev_sweep.py data/map [--seeds 3] [--pairs 10]
           [--layout clustered] [--risk-weight 2] [--max-cells 200000]

For every (map, seed) it runs the experiment once, then reports, per
candidate generator, the median and mean of "exposure vs shortest" and
"cost vs shortest" across all runs, and in how many runs the generator
lowered exposure.
"""
import argparse
import glob
import os
import statistics as st
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pathing.danger import DangerMap, place_enemies  # noqa: E402
from pathing.experiment import run_experiment  # noqa: E402
from pathing.grid import GridMap  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--pairs", type=int, default=10)
    ap.add_argument("--layout", choices=["uniform", "clustered"],
                    default="clustered")
    ap.add_argument("--risk-weight", type=float, default=2.0)
    ap.add_argument("--radius", type=float, default=5.0)
    ap.add_argument("--max-cells", type=int, default=200000,
                    help="skip maps larger than this many cells")
    args = ap.parse_args()

    exp_ratios, cost_ratios = {}, {}
    runs = skipped = 0
    for path in sorted(glob.glob(os.path.join(args.folder, "*.map"))):
        grid = GridMap.from_file(path)
        if grid.width * grid.height > args.max_cells:
            skipped += 1
            continue
        count = max(3, grid.passable_count() // 200)
        for seed in range(1, args.seeds + 1):
            danger = DangerMap(
                place_enemies(grid, count, args.layout, seed), args.radius)
            rows = run_experiment(grid, danger, args.risk_weight,
                                  args.pairs, seed)
            if rows[0].trials == 0 or rows[0].mean_exposure == 0:
                continue  # no pairs, or no danger on any shortest route
            runs += 1
            for r in rows[1:]:
                exp_ratios.setdefault(r.name, []).append(
                    r.vs_shortest_exposure)
                cost_ratios.setdefault(r.name, []).append(
                    r.vs_shortest_cost)

    print(f"{runs} runs (maps x seeds) with danger on the shortest routes; "
          f"{skipped} maps skipped as too large")
    print(f"{'generator':<16}{'median exposure':>16}{'mean exposure':>15}"
          f"{'median cost':>13}{'runs lowering exposure':>25}")
    for name, vals in exp_ratios.items():
        lower = sum(v < 0.995 for v in vals)
        print(f"{name:<16}{st.median(vals):>15.0%} {st.mean(vals):>14.0%} "
              f"{st.median(cost_ratios[name]):>12.0%} "
              f"{lower:>12}/{len(vals)}")


if __name__ == "__main__":
    main()
