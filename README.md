*This project has been created as part of the 42 curriculum by trohain.*

# Fly-in

Route a fleet of drones through a network of connected zones in as few
turns as possible.

## Description

**Goal.** Fly-in reads a map file that describes a network of zones and
connections, then moves a given number of drones from the start zone to
the end zone. Every drone must arrive, the rules of the map must never be
broken, and the simulation must finish in the smallest possible number of
turns.

**Overview.** The program does five things, one module each:

1. **Parse** the map file and check every line (`src/parser.py`).
2. **Find** the cheapest path for one drone with Dijkstra's algorithm
   (`src/pathfinder.py`).
3. **Plan** all drones together, so that no capacity is ever exceeded
   (`src/planner.py`).
4. **Simulate** the plan and print one line per turn (`src/simulation.py`).
5. **Show** the result in an animated window (`src/visualizer.py`).

**The rules of the simulation**

- All drones start in the start zone. The simulation ends when every drone
  is in the end zone.
- Each turn, a drone can move to a connected zone, or stay where it is.
  All moves of a turn happen at the same time.
- A zone can hold `max_drones` drones at the same time (default 1). The
  start zone and the end zone can hold every drone.
- A connection can be used by `max_link_capacity` drones in the same turn
  (default 1), in both directions together.
- Zone types change the cost of entering a zone:

  | Type | Effect |
  |---|---|
  | `normal` | Entering it takes 1 turn. |
  | `restricted` | Entering it takes 2 turns. The drone spends the first turn on the connection, then arrives. |
  | `priority` | Entering it takes 1 turn, and paths that use it are preferred when turns are equal. |
  | `blocked` | Drones can never enter it. |

- A connection used to enter a restricted zone is free again as soon as
  the drone arrives, so another drone may start crossing it that same
  turn.

## Instructions

### Requirements

- Python 3.10 or later (developed and tested with Python 3.13)
- [uv](https://docs.astral.sh/uv/) to manage the environment
- A screen, for the graphical window (pygame)

### Installation

```bash
make install        # runs "uv sync": creates .venv and installs the dependencies
                    # of pyproject.toml (pygame, flake8, mypy)
```

### Execution

```bash
uv run python main.py <map_file>
```

or, with the Makefile:

```bash
make run                                  # runs the default map (maps/medium/03_priority_puzzle.txt)
make run MAP=maps/medium/03_priority_puzzle.txt
```

The moves are printed in the terminal, then the window opens and replays
them. Close the window (or press `Q`) to quit.

### Makefile targets

| Target | What it does |
|---|---|
| `make install` | Install the dependencies with `uv sync`. |
| `make run MAP=<file>` | Run the program on a map. |
| `make debug MAP=<file>` | Run the program under `pdb`, Python's debugger. |
| `make lint` | Run `flake8` and `mypy` with the flags required by the subject. |
| `make clean` | Remove `__pycache__`, `.mypy_cache` and `.pytest_cache`. |

### Map file format

```text
# The first line must give the number of drones
nb_drones: 5

# Exactly one start zone and one end zone
start_hub: start 0 0 [color=green]
hub: corridor 1 0 [zone=priority max_drones=2]
hub: gate 2 0 [zone=restricted color=red]
end_hub: goal 3 0 [color=yellow]

connection: start-corridor
connection: corridor-gate [max_link_capacity=2]
connection: gate-goal
```

- `hub: <name> <x> <y> [metadata]` (also `start_hub` and `end_hub`).
  Names cannot contain spaces or dashes. Coordinates are integers.
- Zone metadata: `zone=normal|blocked|restricted|priority`, `color=<name>`
  and `max_drones=<positive integer>`.
- `connection: <zone1>-<zone2> [max_link_capacity=<positive integer>]`.
  Both zones must be defined above the connection, and a connection can
  only be defined once.
- Empty lines and lines that start with `#` are ignored. A comment must be
  on its own line, not after a value.

Every mistake in a map is reported with its line number and the cause, and
the program stops without a traceback:

```text
$ uv run python main.py my_map.txt
Error on line 4: unknown zone 'nowhere'
```

(here, line 4 of `my_map.txt` is a connection to a zone that was never
defined).

A map where the end zone cannot be reached is also reported clearly:

```text
Error: no path from 'start' to 'goal'
```

### Window controls

| Key | Action |
|---|---|
| `Space` | Play or pause (restarts when the animation has ended) |
| `Left` / `Right` | Go back or forward one turn |
| `Up` / `Down` | Faster or slower (0.5, 1, 2, 4 or 8 turns per second) |
| `R` | Restart from turn 0 |
| `Q` or `Esc` | Quit |

The window can be resized with the mouse.

## Example

Input, `maps/easy/01_linear_path.txt` (2 drones, 3 zones in a line):

```text
nb_drones: 2

start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-waypoint1
connection: waypoint1-waypoint2
connection: waypoint2-goal
```

Output (one line per turn, 4 turns in total):

```text
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```

A second example with a restricted zone, `maps/medium/03_priority_puzzle.txt`
(5 drones). `slow_path1` is restricted, `fast_junction` and `fast_path` are
priority zones:

```text
D1-fast_junction D3-start-slow_path1
D1-fast_path D2-fast_junction D3-slow_path1 D5-start-slow_path1
D1-merge_point D2-fast_path D3-slow_path2 D4-fast_junction D5-slow_path1
D1-goal D2-merge_point D3-merge_point D4-fast_path D5-slow_path2
D2-goal D3-goal D4-merge_point D5-merge_point
D4-goal D5-goal
```

How to read it:

- `D1-fast_junction` means drone 1 moved into the zone `fast_junction`.
- `D3-start-slow_path1` means drone 3 is on the connection `start-slow_path1`
  (it is flying towards a restricted zone). It arrives in `slow_path1` on
  the next turn (`D3-slow_path1`).
- Drones that do not move in a turn are not written. The simulation takes
  6 turns, which is the optimum for this map.

Results on the provided maps:

| Map | Drones | Turns |
|---|---|---|
| easy/01_linear_path | 2 | 4 |
| easy/02_simple_fork | 4 | 4 |
| easy/03_basic_capacity | 4 | 4 |
| medium/01_dead_end_trap | 5 | 8 |
| medium/02_circular_loop | 6 | 10 |
| medium/03_priority_puzzle | 5 | 6 |
| hard/01_maze_nightmare | 8 | 13 |
| hard/02_capacity_hell | 12 | 16 |
| hard/03_ultimate_challenge | 15 | 26 |
| challenger/01_the_impossible_dream | 25 | 43 |

## Algorithm choices and implementation strategy

The problem is split into two parts: finding good roads in the graph, and
sharing those roads between drones without ever exceeding a capacity.

### 1. Parsing (`src/parser.py`)

`MapParser` reads the file line by line. Each line is cut at the first `:`
into a key and a value, and the `[...]` block of the value is cut off and
read as `key=value` items. The parser builds `Zone` and `Connection`
objects; a connection adds itself to the `links` list of both zones, so
the graph is an adjacency list that the other modules can use directly.

Every rule of the subject is checked and gives an error with the line
number (`ParseError`): `nb_drones` first and only once, unknown keys,
duplicate zone names, names with a dash, wrong coordinates, unknown zone
types, unknown or repeated metadata, a missing `]`, connections to unknown
zones, to the same zone twice or to itself, non-positive capacities, and a
missing start or end zone.

### 2. Shortest path for one drone (`src/pathfinder.py`)

`Pathfinder` uses **Dijkstra's algorithm** with a binary heap (`heapq`).
Dijkstra is the right tool because the cost of a move is not always 1:
entering a restricted zone costs 2 turns. A plain breadth-first search
would count every move as 1 and choose the wrong path.

- The cost of a move is the number of turns needed to enter the next zone
  (`get_move_turns`): 1 for a normal or priority zone, 2 for a restricted
  zone. Blocked zones are never entered.
- **Priority zones.** The subject says that priority zones should be
  preferred. Dijkstra uses a second function, `get_move_cost`, that
  returns the number of turns minus `0.001` for a priority zone. When two
  paths take the same number of turns, the one with more priority zones is
  slightly cheaper, so it wins. The bonus is so small that it can never
  make a longer path look shorter (it would take 1000 priority zones to
  save one turn). The planner never uses this bonus: it only uses
  `get_move_turns`, because waiting times must be whole numbers of turns.
- `Pathfinder.closed` is a set of zone names (or connection names) to
  skip. The planner uses it to ask for detours.
- If the end zone cannot be reached, `shortest_path()` returns `None`, and
  `main.py` prints an error instead of crashing.

### 3. Planning all drones (`src/planner.py`)

One shortest path is not enough: if every drone follows it, they wait for
each other in the zones with a small capacity. The planner gives different
drones different roads, and makes them wait at the start when needed.

**Roads.** `find_roads()` computes the shortest path, then closes each
middle zone of that path one at a time and runs Dijkstra again. Every
different path found this way is kept as a detour. The roads are computed
once, and reused by every drone.

**Booking tables.** The planner keeps two dictionaries, keyed by
`(name, turn)`: how many drones are in each zone at each turn, and how
many drones use each connection at each turn. A drone is never moved
unless the tables show room for it, so every capacity rule holds by
construction. This is a *reservation table*, a classic idea in
multi-agent path planning (see the resources).

**One drone at a time.** `plan_all_drones()` plans drone 1, books its
places, then plans drone 2, and so on. For one drone, `plan_drone()`
tries arrival turns in increasing order, starting from the arrival turn of
the previous drone (a drone never arrives before the drone planned just
before it, which keeps the search short). For each arrival turn it tries every road: the drone waits
`arrival turn - turns of the road` turns in the start zone and then follows
the road. The first road whose whole timeline fits in the tables is chosen
and booked. If none fits, the arrival turn goes up by one.

**Rules respected by the tables**

- All moves of a turn are simultaneous: a zone is counted by the drones
  *in* it at the end of a turn, so a place freed by a drone in a turn can
  be used by another drone in the same turn.
- The start and end zones are unlimited.
- A drone going to a restricted zone books the connection for the one turn
  it spends on it, and the zone for the turn it arrives. The connection is
  then free for another drone on that same arrival turn.
- Waiting drones stay in the start zone, so waiting costs no capacity
  anywhere else.

**Honest limits.** This is a greedy strategy: drones are planned in
order, and detours are limited to paths that avoid one zone of the
shortest path. It does not prove that the result is optimal on any
possible map. It is however exact on all the provided maps, including 43
turns on the challenger map.

### 4. Simulation (`src/simulation.py`)

The plan gives each `Drone` a list `position_at_turn`: the zone (or the
connection, while flying to a restricted zone) it occupies at turn 0, 1,
2, and so on. `Simulation` reads these lists:

- `get_last_turn()` is the turn when the last drone arrives.
- `get_moves_at_turn(turn)` returns `D<ID>-<zone or connection>` for every
  drone whose position changed since the turn before.
- `run()` prints one line per turn.

Because the printed output and the animation are both made from the same
`position_at_turn` lists, what you see in the window is exactly what is
written in the terminal.

### 5. Performance

Planning the largest provided map takes a few milliseconds. The roads are
computed only once, and booking a timeline is proportional to its length.
A test with 500 drones on the challenger map took about a fifth of a
second. Memory use is small: the booking tables only contain the places
that drones really use.

## Visual representation

`src/visualizer.py` opens a pygame window after the terminal output and
replays the simulation turn by turn.

**What is drawn**

- **Zones** are circles at their map coordinates, in the color given by the
  map (`rainbow` is a purple, unknown colors are gray). The start and end
  zones are bigger, with a white outline.
- **Zone types** are visible at a glance: a green ring for priority, a
  dashed orange outline for restricted, a red cross for blocked.
- **Connections** are lines. A connection that can carry several drones is
  drawn thicker and labeled `x2`, `x3`...
- **Zone load.** Under each zone, `current/max` shows how many drones are
  in it, so bottlenecks are easy to see.
- **Drones** are small quadcopters, each with its own color and number.
  They slide smoothly from one place to the next. A drone flying to a
  restricted zone stops on the middle of the connection for one turn.
- **Start and end zones.** Drones waiting at the start or already arrived
  are drawn as small dots packed inside the circle, so you can see how
  many are left.
- **Top bar.** The current turn, the number of waiting and delivered
  drones, the speed, and the moves of the turn, written exactly as in the
  terminal.
- **Legend and controls** at the bottom explain the zone shapes and show
  the keys.

**How it helps**

- The animation makes a plan understandable: you can see where drones
  wait, which road each one takes, and where a capacity creates a queue.
- Pausing and stepping one turn at a time (`Space`, `Left`, `Right`) is
  useful to debug a map and to compare the moves line in the top bar with
  the picture.
- Changing the speed makes long maps (43 turns) quick to review and short
  ones easy to follow.
- Every frame is drawn at twice the size and shrunk to the window, which
  gives smooth lines and readable text, and the window can be resized
  without breaking the layout.

## Project structure

```text
.
├── main.py              # entry point: parse, plan, print, show
├── Makefile
├── pyproject.toml
├── maps/                # provided maps (easy, medium, hard, challenger)
└── src/
    ├── parser.py        # MapParser, Zone, Connection, ParseError
    ├── pathfinder.py    # Pathfinder (Dijkstra)
    ├── planner.py       # Planner (booking tables, roads)
    ├── simulation.py    # Drone, Simulation (turns and output)
    └── visualizer.py    # Visualizer (pygame window)
```

The code is object oriented, fully typed, follows flake8, and passes mypy
with the flags `--warn-return-any --warn-unused-ignores
--ignore-missing-imports --disallow-untyped-defs --check-untyped-defs`
(`make lint`). Docstrings follow PEP 257.

## Resources

**Algorithms and path planning**

- E. W. Dijkstra, [*A note on two problems in connexion with graphs*](https://doi.org/10.1007/BF01386390),
  Numerische Mathematik, 1959.
- [Dijkstra's algorithm](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
  (Wikipedia).
- [Multi-agent pathfinding](https://en.wikipedia.org/wiki/Multi-agent_pathfinding)
  (Wikipedia).

**Python**

- [`heapq`, heap queue algorithm](https://docs.python.org/3/library/heapq.html)
- [`typing`, support for type hints](https://docs.python.org/3/library/typing.html)
  [PEP 257, docstrings](https://peps.python.org/pep-0257/),
  [PEP 484, type hints](https://peps.python.org/pep-0484/)
- [mypy documentation](https://mypy.readthedocs.io/),
  [flake8 documentation](https://flake8.pycqa.org/)
- [uv documentation](https://docs.astral.sh/uv/)

**Graphics**

- [pygame documentation](https://www.pygame.org/docs/)

### How AI was used

An AI assistant was used as a tutor and as a review
tool. It was used for:

- **Understanding the problem and the algorithms.** Explanations of
  Dijkstra's algorithm with the "table method" (on paper first, then in
  code), and discussions of how to share roads between drones.
- **Design and code review.** Reviewing my parser, pathfinder, planner and
  simulation. finding bugs (for example the priority cost and the booking
  of restricted connections) checking my results on every map.
- **Type hints, docstrings.** written and improved with the help of the assistant.
- **Visualization.** The pygame window (drawing, animation, controls,
  smooth rendering) was written with the assistant, based on a reference
  design, and adjusted to this project.