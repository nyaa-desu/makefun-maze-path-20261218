# Fastest Python 3.13 Maze Shortest-Path Solver

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/nyaa-desu/makefun-maze-path-20261218/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/nyaa-desu/makefun-maze-path-20261218/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Reads the single maze file in `/input`, writes shortest-path lengths
(one per maze, `-1` when unreachable) to `/output`. Pure stdlib,
deterministic, writes only its own output file.

## Approach: pick the search per maze

No single BFS wins everywhere, so each maze is routed by size and wall
density (both counted at C speed), with two adaptive probes:

- **Open / low-wall large mazes** (≥4000 cells, <31% walls: open grids,
  random walls, pillar lattices) — **bitset level BFS**. The grid becomes
  one Python `int` (via `bytes.translate` + `int(bits, 2)`), padded with a
  wall border so shifts by 1 and by the row width can never wrap. Each
  BFS level is a handful of C-speed big-int ops. A short probe from `E`
  first catches an enclosed target, which a single-direction search would
  otherwise discover only after flooding the whole `S` component.
- **Dense mazes** (perfect/looped mazes, serpentine corridors, small
  mazes) — **alternating bidirectional level BFS** on a padded byte grid:
  `bytes.translate` maps open/wall/`S`/`E` to 0/1/2/3, claimed cells are
  marked in place, neighbours are unrolled, and the wall padding removes
  all bounds checks. After 100 rounds, if the visited balls are still
  tiny (<1200 cells) the maze is corridor/tree-like and bidirectional
  overhead buys nothing, so it restarts as a plain single-direction BFS;
  branching mazes keep the bidirectional search (and either end being
  enclosed is detected as soon as that frontier dies).

Variants measured and rejected: plain deque BFS, queue-index frontiers
(slower except pure serpentine), smaller-frontier bidirectional,
A* (heap overhead), and bitset BFS on dense mazes (diameter is huge, so
per-level big-int cost dominates — it timed out on serpentine shapes).

## Local benchmarks (Python 3.12, median of 3)

Generated mazes mimicking the hidden mix (~300k cells unless noted):

| case | this entry | deque BFS | single BFS | bidir BFS |
|---|---|---|---|---|
| perfect 549×549 | 25 ms | 31 ms | 24 ms | 34 ms |
| looped 549×549 | 43 ms | 80 ms | 46 ms | 39 ms |
| serpentine 401×401 | 35 ms | 34 ms | 36 ms | 38 ms |
| random 12% walls 550×550 | 51 ms | 124 ms | 71 ms | 77 ms |
| random 25% walls 550×550 | 53 ms | 109 ms | 62 ms | 63 ms |
| random 37% walls 550×550 | 43 ms | 83 ms | 50 ms | 42 ms |
| open 550×550 | 50 ms | 132 ms | 77 ms | 84 ms |
| pillar 550×550 | 50 ms | 98 ms | 60 ms | 66 ms |
| no-path split 550×550 | 34 ms | 65 ms | 39 ms | 86 ms |
| practice example (all 6 mazes) | 29 ms | 75 ms | — | — |

Over a 20-case suite (perfect/looped/serpentine/random 12–37%/open/
pillar/no-path): **592 ms** total vs 1445 ms deque BFS, 853 ms
single-direction, 766 ms bidirectional-only.

## Correctness

- All 3 public examples reproduced byte-exactly.
- 5,000 random small mazes (incl. 1×N, N×1, no border, `S` adjacent to
  `E`, enclosed `E`) plus structured medium mazes checked against a
  brute-force BFS — all match.
