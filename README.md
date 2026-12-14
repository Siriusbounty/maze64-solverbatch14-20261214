# 64-Maze Blitz — Fastest Python Solver

Entry for [64-Maze Blitz: Fastest Python Solver Wins](https://make.fun/c/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
on make.fun.

Reads the single `/input/<id>.in` file (`T` mazes, each `R C` followed by
`R` rows over `.`/`#`/`S`/`E`) and writes `/output/<id>.out` with one line
per maze: the minimum number of 4-directional steps from `S` to `E`, or
`-1` when `E` is unreachable.

## Design

A hybrid of two BFS engines, chosen per maze while the search runs:

1. **Bit-parallel BFS (default).** The whole maze is one big integer, one
   bit per cell, in a padded grid with stride `C + 2` — a wall column on
   each side and a wall row at the top and bottom, so left/right shifts
   can never wrap into the neighbouring row. One BFS level is a few
   C-implemented big-int shifts/ORs/ANDs that expand the entire frontier
   at once:

   ```python
   frontier = ((frontier << 1) | (frontier >> 1)
               | (frontier << stride) | (frontier >> stride)) & unvisited
   unvisited ^= frontier
   ```

   `unvisited` (free cells not yet reached) is maintained directly, so no
   separate visited mask is needed. This is extremely fast whenever the
   frontier is wide: open grids and typical random-wall mazes finish in
   roughly `R + C` big-int steps.

2. **Cell BFS fallback.** Bit-parallel cost grows with
   *distance × grid width*, so a long snake corridor (frontier of one
   cell, distance in the thousands) is its worst case. At distance 64,
   `R + C`, and `2(R + C)` the frontier width is checked with
   `int.bit_count()`; a narrow frontier (≤ 8 cells) — or reaching the
   hard limit of `4(R + C)` levels — switches to a plain queue BFS over a
   padded `bytearray`, whose cost is proportional to cells visited. The
   switch restarts the search, but the wasted bit-parallel levels are
   bounded (at most 64 levels for corridor-style mazes) and small.

Bidirectional search was measured and rejected: in bit-parallel form the
number of level expansions equals the distance either way, so meeting in
the middle saves nothing while adding per-level bookkeeping. The hybrid
switch above is what bounds the corridor worst case.

Parsing is bytes-based throughout: `bytes.split()` tokenises the input,
and each row becomes mask bits via `bytes.translate()` + `int(..., 2)`,
both C-speed, instead of a per-cell Python loop. The goal test is skipped
until the Manhattan lower bound is reached. Only the standard library is
used (`os`); Python 3.10+ is assumed for `int.bit_count()`, with a
`bin(x).count("1")` fallback for older interpreters.

## Correctness

Verified against an independent coordinate-based `collections.deque` BFS
reference on 828 cases, all matching:

- the sample from the statement (`8`, `-1`);
- edge cases: `S`/`E` adjacent, in corners and on edges, enclosed or
  unreachable `E`, 1×120 and 120×1 corridors;
- snake, open-grid, and comb mazes at 8 sizes up to 120×120 (including
  reversed `S`/`E`);
- 720 random mazes (2×2 to 120×120, wall density 0–60%);
- perfect mazes (recursive-backtracker) at 119×119;
- end-to-end file test: `/input/<id>.in` → `/output/<id>.out`.

## Benchmarks

Whole-file solve time (`solve_bytes`, best of 10 runs, Python 3.12,
shared-CPU sandbox, so treat these as indicative). Every scenario is at
the 250,000-cell test cap; the time cap is 0.75 s per test.

| Scenario (cells)              | Time    |
|-------------------------------|---------|
| 17 × open 120×120 (244,800)   | ~15 ms  |
| 17 × random 30% walls 120×120 | ~7 ms   |
| 17 × snake corridor 120×120   | ~69 ms  |
| 17 × comb 120×120             | ~73 ms  |
| 64 × open 62×62 (246,016)     | ~11 ms  |
| 64 × random 30% walls 62×62   | ~7 ms   |
| 64 × snake corridor 62×62     | ~67 ms  |
| 64 × random 20×20             | ~2 ms   |

Worst case measured is ~73 ms for a full 250k-cell test — about 10× under
the 0.75 s cap — and typical wide-frontier mazes run in ~10 ms.

## Run

```sh
python3 main.py   # reads /input/*.in, writes /output/*.out
```

`INPUT_DIR`/`OUTPUT_DIR` environment variables override the directories
for local testing.

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Siriusbounty/maze64-solverbatch14-20261214/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Siriusbounty/maze64-solverbatch14-20261214/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
