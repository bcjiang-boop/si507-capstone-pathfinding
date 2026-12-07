# si507-capstone-pathfinding

Risk-aware pathfinding on Moving AI grid maps: BFS, Dijkstra and A* propose
routes and an agent (Jev) picks among them using a danger map of simulated
enemies. Work in progress; see SPEC.md once added.

## Install
    python3 -m venv .venv && source .venv/bin/activate
    pip install pytest

## Get the data
Download the Dragon Age: Origins "Map files" zip from the Moving AI Lab
collection at https://digitalcommons.du.edu/gridmaps2D/1 and unzip it so the
`.map` files are in `data/map/`.

## Run the tests
    pytest

## Run the interface
    python3 -m pathing stats data/map/lak102d.map
    python3 -m pathing path data/map/lak102d.map X1 Y1 X2 Y2   # two passable cells

## Benchmark the priority queues
    python3 scripts/benchmark.py data/map

## Jev experiment
    python3 -m pathing jev data/map/lak102d.map --layout clustered --pairs 20

## Jev experiment over all maps
    python3 scripts/jev_sweep.py data/map --seeds 3 --pairs 10
