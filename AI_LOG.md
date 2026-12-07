# AI log

I used Claude (Anthropic) throughout this project. Each entry records the date,
what I asked it to do, and what I kept or changed and why. Lines starting with
"My edits:" are for what I changed by hand.

## 2026-10-24: choosing a topic
- **Asked:** for up to three capstone ideas for the pre-proposal ideas document
  (no games-team or email-platform content), each with a domain, a DS&A
  decision and data sources.
- **Kept:** the pathfinding-on-game-maps idea, which I picked as my project.
  The other two ideas (recipe dependency graph, inbox organizer) were not used.
- **Changed:** the instructor's feedback pointed me to this idea and suggested
  making it less simple, so I later added the Jev agent (see 2026-12-07).
- My edits: I chose the pathfinding-on-game-maps idea from the options,
  kept it within the course constraints, and used the instructor's feedback
  to add the risk-aware Jev agent so the project would involve more than a
  basic shortest-path implementation.

## 2026-12-07: proposal and starter repository
- **Asked:** to turn the idea plus the instructor's suggestion (an agent, Jev,
  that picks among routes by enemy density) into a revised idea; then to write
  the one-page proposal/check-in PDF; then to create a first runnable piece:
  a loader for Moving AI `.map` files with a command that prints the map size
  and passable cells, plus tests.
- **Kept:** the revised idea text and the proposal structure; the `GridMap`
  class, `stats` command and its 5 tests. I ran them on a real Dragon Age map
  (`lak102d.map`: 38x30, 519 passable cells) and they passed.
- **Changed:** I set up the data folder as `data/map/` instead of the
  `data/dao/` the code first assumed, and the README was updated to match. I
  chose which maps to upload (a subset, because GitHub's web upload limits a
  batch to under 100 files). I filled in my own repository link and target
  grade (A-) in the proposal.
- My edits: I created `data/map/` and placed the selected Dragon Age maps
  there, rather than using the initial `data/dao/` path. I also chose a
  smaller uploadable subset of the map collection, updated the README to
  match the folder name, and filled in my repository link and A- target in
  the proposal.

## 2026-12-07: BFS and Dijkstra
- **Asked:** to implement BFS and Dijkstra on the grid, with a command to
  compare them.
- **Kept:** 8-connected moves with diagonal cost sqrt(2) and no corner
  cutting; BFS for fewest moves and Dijkstra with a binary heap for lowest
  cost; the `path` command; and the tests, which compare against an independent
  Bellman-Ford oracle on random grids and include a test that rejects BFS
  posing as Dijkstra. I ran `pytest` locally: 24 passed.
- **Why:** BFS counts a diagonal move the same as a straight one, so on this map
  type it can return a legal route that is not the cheapest. That difference
  is the reason to have both.
- My edits: I ran the pathfinding tests locally, checked the difference
  between fewest moves and lowest movement cost on the provided case, and
  kept the no-corner-cutting rule because it makes diagonal routes match the
  stated map rules.

## 2026-12-07: A*, two priority queues, benchmark
- **Asked:** to add A* and a sorted-list priority queue to compare against the
  binary heap, and a benchmark script to run on my real maps.
- **Kept:** A* with the octile-distance estimate (plus a weight option), both
  queue classes, the benchmark script, and tests (estimate never
  overestimates, both queues give identical results, A* cost equals the
  oracle).
- **Changed because of the results:** I ran the benchmark on my maps. A*
  expanded a median of 26% of Dijkstra's cells, but the heap was no faster
  than the sorted list. So I made A* versus Dijkstra and BFS the main DS&A
  decision in SPEC.md and wrote the heap versus sorted-list result as "no
  measured advantage at these sizes" instead of claiming the heap is faster.
- My edits: I ran the benchmark on the selected real maps and revised the
  write-up after seeing that the binary heap was not faster at these frontier
  sizes. I kept A* as the primary comparison because its reduction in
  expanded cells was clear, but described the heap result as no measured
  advantage rather than a performance claim.

## 2026-12-07: enemies, danger map, Jev
- **Asked:** to build simulated enemies, a danger map, Jev (picks the route
  with the lowest cost plus risk weight times exposure), several candidate
  generators, and an experiment comparing them.
- **Kept:** the seeded enemy placement (uniform and clustered), the linear
  danger model, Jev, the five generators (`bfs`, `dijkstra`, `astar`,
  `weighted-astar`, `detours`), the experiment and the `jev` command, with
  tests. Deliberately breaking Jev's scoring, the exposure sum and the
  detour generator each made tests fail.
- **Changed because of the results:** on one real map the differences among
  BFS, Dijkstra and A* were only about 3%, smaller than an earlier claim from
  Claude based on synthetic maps. I asked for a sweep over all maps and seeds
  (`scripts/jev_sweep.py`) and used its numbers (230 runs) in SPEC.md instead.
- My edits: I compared the early synthetic-map conclusion with a real-map
  run, noticed the improvement was much smaller, and requested the broader
  seed-and-map sweep. I used the 230-run sweep results in the specification
  instead of the earlier single-map result.

## 2026-12-07: SPEC.md
- **Asked:** to draft SPEC.md from the code and my measured results.
- **Kept:** the four required sections, the falsification line, and a
  limitations section. Every number in it comes from my own runs of
  `scripts/benchmark.py` and `scripts/jev_sweep.py`.
- **Changed:** I added `tests/test_real_maps.py` so the falsification line is
  checked on real maps, and ran it (78 tests passed).
- My edits: I read the specification alongside the implementation, added
  `tests/test_real_maps.py` to check the stated routing contract on the
  committed maps, and verified the final test run. I also made sure the
  claims distinguish lowest-cost routing from Jev's limited choice among
  supplied candidates.

## 2026-12-07: Streamlit interface
- **Asked:** for a Streamlit app with three ways to explore the data.
- **Kept:** the three tabs (map overview, compare planners, Jev and danger),
  the image renderer, and a smoke test that starts the app.
- My edits: I tried the interface with the included maps and kept the map
  overview, planner comparison, and Jev views as separate tabs. I retained
  the warning for large maps and the explicit Run experiment button so an
  expensive experiment is not launched accidentally while changing inputs.
