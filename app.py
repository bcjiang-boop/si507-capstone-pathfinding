"""Streamlit interface: explore routes, planners and Jev on real game maps.

Run with:  streamlit run app.py
"""
import glob
import os

import pandas as pd
import streamlit as st

from pathing.danger import DangerMap, place_enemies
from pathing.experiment import pick_pairs, run_experiment
from pathing.grid import GridMap
from pathing.jev import GENERATORS, Jev
from pathing.pqueue import HeapQueue, SortedListQueue
from pathing.render import draw_map
from pathing.search import astar, bfs, dijkstra

MAP_DIR = os.path.join(os.path.dirname(__file__), "data", "map")
BIG_MAP_CELLS = 200_000
BLUE, ORANGE, GREEN, RED = (40, 90, 200), (230, 140, 30), (30, 160, 80), (210, 30, 60)

st.set_page_config(page_title="Risk-aware pathfinding", layout="wide")


@st.cache_data
def load_grid(path):
    return GridMap.from_file(path)


def map_choices():
    paths = sorted(glob.glob(os.path.join(MAP_DIR, "*.map")))
    sized = []
    for p in paths:
        g = load_grid(p)
        sized.append((os.path.basename(p), p, g.width * g.height))
    return sized


st.title("Risk-aware pathfinding on game maps")
st.caption("Dragon Age: Origins maps from the Moving AI Lab benchmarks. "
           "Enemies are simulated.")

choices = map_choices()
if not choices:
    st.error("No .map files found in data/map. See README.md for how to "
             "get the data.")
    st.stop()

order = st.sidebar.radio("Sort maps by", ["name", "size"], horizontal=True)
choices.sort(key=(lambda c: c[2]) if order == "size" else (lambda c: c[0]))
label = st.sidebar.selectbox(
    "Map", [f"{n}  ({cells:,} cells)" for n, _, cells in choices])
name, path, cells = choices[[f"{n}  ({c:,} cells)" for n, _, c in choices]
                            .index(label)]
grid = load_grid(path)
if cells > BIG_MAP_CELLS:
    st.sidebar.warning("Large map: searches and the experiment may be slow.")

tab_map, tab_plan, tab_jev = st.tabs(
    ["1. Map overview", "2. Compare planners", "3. Jev and danger"])

# --- 1. overview -----------------------------------------------------------
with tab_map:
    c1, c2, c3 = st.columns(3)
    c1.metric("Width x height", f"{grid.width} x {grid.height}")
    c2.metric("Cells", f"{cells:,}")
    c3.metric("Passable", f"{grid.passable_count():,} "
              f"({grid.passable_count() / cells:.0%})")
    st.image(draw_map(grid), caption=f"{name}: dark = wall, light = floor")

# --- 2. planners -----------------------------------------------------------
with tab_plan:
    st.write("BFS finds the fewest moves; Dijkstra and A* find the lowest "
             "movement cost (diagonal moves cost 1.414). Coordinates are "
             "(x = column, y = row), starting at 0.")
    keys = [f"{k}_{name}" for k in ("sx", "sy", "gx", "gy")]
    if keys[0] not in st.session_state:
        first = pick_pairs(grid, 1, seed=1, min_distance=10)
        (a0, a1), (b0, b1) = first[0] if first else ((0, 0), (0, 0))
        st.session_state.update(zip(keys, (a0, a1, b0, b1)))
    if st.button("Pick a random reachable pair"):
        seed = st.session_state.get("seed_counter", 1) + 1
        st.session_state["seed_counter"] = seed
        picked = pick_pairs(grid, 1, seed=seed, min_distance=10)
        if picked:
            (a0, a1), (b0, b1) = picked[0]
            st.session_state.update(zip(keys, (a0, a1, b0, b1)))
    c = st.columns(5)
    sx = c[0].number_input("start x", 0, grid.width - 1, key=keys[0])
    sy = c[1].number_input("start y", 0, grid.height - 1, key=keys[1])
    gx = c[2].number_input("goal x", 0, grid.width - 1, key=keys[2])
    gy = c[3].number_input("goal y", 0, grid.height - 1, key=keys[3])
    queue_name = c[4].selectbox("Priority queue", ["heap", "sorted list"])
    queue = HeapQueue if queue_name == "heap" else SortedListQueue
    start, goal = (int(sx), int(sy)), (int(gx), int(gy))
    try:
        results = [("BFS (fewest moves)", bfs(grid, start, goal), ORANGE),
                   ("Dijkstra (lowest cost)",
                    dijkstra(grid, start, goal, queue), BLUE),
                   ("A* (lowest cost)", astar(grid, start, goal, queue),
                    GREEN)]
    except ValueError as err:
        st.warning(f"{err}. Pick passable cells.")
    else:
        rows = []
        for label_, r, _ in results:
            rows.append({
                "planner": label_,
                "moves": len(r.path) - 1 if r.path else None,
                "cost": round(r.cost, 3) if r.path else None,
                "cells expanded": r.expanded})
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        if results[1][1].path is None:
            st.info("No route exists between these cells.")
        st.image(draw_map(grid, routes=[(r.path, col) for _, r, col in
                                        results], endpoints=(start, goal)),
                 caption="Orange: BFS, blue: Dijkstra, green: A* (A* drawn "
                         "last, so it covers the others where they overlap). "
                         "Green dot: start, blue dot: goal.")

# --- 3. Jev ----------------------------------------------------------------
with tab_jev:
    st.write("Planners propose routes; Jev picks the one with the lowest "
             "`cost + risk weight x exposure`. Which planner offers the "
             "routes changes how dangerous Jev's choice is.")
    p = st.columns(6)
    count = p[0].number_input("Enemies", 1, 2000,
                              max(3, grid.passable_count() // 200))
    layout = p[1].selectbox("Layout", ["clustered", "uniform"])
    radius = p[2].slider("Danger radius", 2.0, 15.0, 5.0)
    weight = p[3].slider("Risk weight", 0.0, 10.0, 2.0)
    npairs = p[4].number_input("Start/goal pairs", 1, 50, 10)
    seed = p[5].number_input("Seed", 0, 9999, 1)

    enemies = place_enemies(grid, int(count), layout, int(seed))
    danger = DangerMap(enemies, radius)

    if st.button("Run experiment"):
        with st.spinner("Running..."):
            st.session_state["jev_rows"] = run_experiment(
                grid, danger, weight, int(npairs), int(seed))
            st.session_state["jev_key"] = (name, count, layout, radius,
                                           weight, npairs, seed)
    if st.session_state.get("jev_key") == (name, count, layout, radius,
                                           weight, npairs, seed):
        rows = st.session_state["jev_rows"]
        table = pd.DataFrame([{
            "generator": r.name, "routes offered": round(r.mean_options, 1),
            "mean cost": round(r.mean_cost, 1),
            "mean exposure": round(r.mean_exposure, 2),
            "exposure vs shortest": round(r.vs_shortest_exposure, 3),
            "cost vs shortest": round(r.vs_shortest_cost, 3)} for r in rows])
        st.dataframe(table, hide_index=True)
        st.bar_chart(table.set_index("generator")["exposure vs shortest"])
        st.caption("Below 1.0 means Jev met less danger than by taking the "
                   "lowest-cost route. Averages over "
                   f"{rows[0].trials} start/goal pairs.")
    else:
        st.info("Set the parameters, then press Run experiment.")

    st.subheader("Look at one trip")
    pairs = pick_pairs(grid, int(npairs), int(seed),
                       max(10, min(grid.width, grid.height) // 3))
    if not pairs:
        st.info("No usable start/goal pairs on this map.")
    else:
        i = st.number_input("Trip number", 1, len(pairs), 1) - 1
        gen_name = st.selectbox("Candidate generator",
                                list(GENERATORS), index=len(GENERATORS) - 1)
        a, b = pairs[i]
        jev = Jev(danger, weight)
        choice = jev.choose(GENERATORS[gen_name](grid, a, b))
        shortest = dijkstra(grid, a, b)
        st.write(
            f"Shortest route: cost {shortest.cost:.1f}, exposure "
            f"{danger.exposure(shortest.path):.2f}. Jev's choice from "
            f"{len(choice.options)} route(s): cost "
            f"{choice.result.cost:.1f}, exposure "
            f"{danger.exposure(choice.result.path):.2f}.")
        st.image(draw_map(grid, danger, routes=[(shortest.path, BLUE),
                                                (choice.result.path, RED)],
                          endpoints=(a, b)),
                 caption="Red shading: danger; dark red dots: enemies; "
                         "blue: shortest route; red: Jev's choice (drawn "
                         "on top where they overlap).")
