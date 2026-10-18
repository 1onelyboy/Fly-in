*This project has been created as part of the 42 curriculum by <trohain>.*

# Fly-in

## Description

**Fly-in** is a drone-routing and traffic-planning project.

The goal of the program is to move a given number of drones from a **start hub** to an **end hub** through a network of connected zones while respecting the constraints of the map.

These constraints can include:

- the maximum number of drones allowed inside a zone;
- the maximum number of drones that can use a connection at the same time;
- blocked zones that cannot be crossed;
- restricted zones that require additional travel time;
- priority zones that are preferred when two routes have approximately the same travel cost.

The program reads a map from a text file, validates it, searches for possible routes, plans the movement of every drone, prints the resulting simulation turn by turn, and finally displays the simulation using an interactive **Pygame** visualization.

The project is divided into five main stages:

1. **Parsing** — read and validate the map.
2. **Pathfinding** — find efficient routes between the start and end hubs.
3. **Planning** — assign routes and departure times to the drones while respecting capacities.
4. **Simulation** — generate and print each drone movement turn by turn.
5. **Visualization** — replay the simulation graphically.

---

## Map Format

A map describes the number of drones, the available zones, and the connections between them.

Example:

```text
nb_drones: 2

start_hub: start 0 0
hub: middle 1 0 [max_drones=1]
end_hub: end 2 0

connection: start-middle
connection: middle-end
```

### Number of drones

```text
nb_drones: 10
```

The number of drones must be a positive integer and must be defined before the map elements.

### Zones

A normal zone can be declared with:

```text
hub: A 2 3
```

The three required values are:

```text
<name> <x> <y>
```

The coordinates are also used by the graphical visualizer to position the zone.

Optional metadata can be added inside brackets:

```text
hub: A 2 3 [zone=restricted color=orange max_drones=2]
```

Supported zone types are:

- `normal`
- `blocked`
- `restricted`
- `priority`

A regular hub has a default capacity of one drone unless `max_drones` is specified.

The start and end hubs can contain all drones.

### Connections

Connections are bidirectional:

```text
connection: A-B
```

A connection can also define its capacity:

```text
connection: A-B [max_link_capacity=3]
```

By default, a connection can be used by one drone at a time.

---

## Algorithm and Implementation Strategy

### 1. Parsing

The parser reads the input file line by line.

Empty lines and lines beginning with `#` are ignored.

Each useful line is divided into a key and a value:

```text
key: value
```

The parser recognizes:

```text
nb_drones
start_hub
end_hub
hub
connection
```

During parsing, the program verifies the validity of the map.

Examples of detected errors include:

- missing number of drones;
- duplicated `nb_drones`;
- missing start or end hub;
- duplicated zone names;
- unknown zone types;
- malformed metadata;
- invalid coordinates;
- unknown zones in a connection;
- duplicated connections;
- connections from a zone to itself;
- non-positive capacities.

Zones and connections are then stored as objects.

Each `Zone` keeps a list of its neighboring zones and their corresponding `Connection`, effectively representing the map as a graph.

---

### 2. Pathfinding with Dijkstra's Algorithm

The map is treated as a **weighted graph**:

- zones are graph vertices;
- connections are graph edges.

The program uses **Dijkstra's algorithm** to find a low-cost route from the start hub to the end hub.

A priority queue implemented with Python's `heapq` module is used to always process the currently cheapest zone first.

The movement cost depends on the type of the destination zone:

| Zone type | Pathfinding cost | Real movement time |
|---|---:|---:|
| Normal | `1` | 1 turn |
| Restricted | `2` | 2 turns |
| Priority | `0.999` | 1 turn |
| Blocked | Not allowed | Not allowed |

A priority zone receives a very small `0.001` bonus.

This allows a route containing a priority zone to be preferred when routes otherwise have the same number of turns without changing the real simulation time of the drone.

Blocked zones are completely ignored during pathfinding.

The algorithm keeps:

- the current best distance to every zone;
- the previous zone used to reach it;
- a priority queue of zones still to process.

Once the end hub is reached, the final path is reconstructed by following the recorded previous zones backwards from the end to the start.

---

### 3. Finding Alternative Roads

Using only one shortest path can create congestion when many drones share the same zones and connections.

For this reason, the planner searches for additional roads.

It first computes the normal shortest path.

Then, for every intermediate zone of that path, the zone is temporarily closed and Dijkstra's algorithm is executed again.

For example, if the shortest road is:

```text
start -> A -> B -> end
```

the planner searches again while blocking `A`, and then again while blocking `B`.

If a different valid path is found, it is added to the list of available roads.

This creates a small collection of possible routes that can later be used to avoid congestion.

---

### 4. Drone Scheduling

Drones are planned one at a time.

For each drone, the planner tries to find the earliest arrival time that satisfies all map capacities.

For every candidate road:

1. Calculate how many turns the road needs.
2. Calculate how long the drone would need to wait at the start.
3. Create the complete timeline of the drone.
4. Check every zone used by the drone.
5. Check every connection used by the drone.
6. Accept the timeline if every capacity constraint is respected.

If no road fits at the current arrival turn, the planner tries the next turn.

Once a valid timeline is found, all of its zone and connection usages are **booked**.

The following drones must respect these existing bookings.

Two booking tables are maintained:

```text
(zone, turn) -> number of drones
(connection, turn) -> number of drones
```

This makes it possible to verify whether another drone can occupy the same resource during a given turn.

The strategy is therefore a **greedy sequential scheduling approach**: each drone receives the earliest valid timeline found using the currently available roads and existing reservations.

---

### 5. Restricted Zones

Entering a restricted zone takes two turns instead of one.

Internally, this is represented by putting the drone on the connection for one turn before it reaches the restricted zone.

For a movement such as:

```text
A -> restricted_B
```

the timeline effectively becomes:

```text
Turn N      : A
Turn N + 1  : A-B connection
Turn N + 2  : restricted_B
```

This representation allows both connection capacity and the additional movement time to be handled naturally by the planner.

---

### 6. Simulation

Each drone stores its location for every turn in a timeline.

For example:

```text
[start, start, A, B, end]
```

means that the drone:

```text
Turn 0: starts at start
Turn 1: waits at start
Turn 2: moves to A
Turn 3: moves to B
Turn 4: reaches end
```

The simulation determines the arrival turn of the last drone and processes every turn until all drones have arrived.

Only drones whose positions changed during the current turn are printed.

The output format is:

```text
D<drone_id>-<destination>
```

For example:

```text
D1-A D2-B
```

means that during that turn:

- Drone 1 moved to `A`;
- Drone 2 moved to `B`.

---

## Visual Representation

After the text simulation is produced, Fly-in opens an interactive visualization implemented with **Pygame**.

The visualizer uses the coordinates provided in the map file to reproduce the graph on screen and animate each drone between zones.

### Zone representation

Different visual styles make the map constraints immediately recognizable.

- **Priority zones** have a green outline.
- **Restricted zones** have an orange dashed outline.
- **Blocked zones** display a red cross.
- Start and end hubs are displayed more prominently.
- Zone occupancy is displayed as:

```text
current_drones / maximum_drones
```

For example:

```text
2/3
```

means that two drones currently occupy a zone whose capacity is three.

### Connection representation

Connections are drawn between their two zones.

Connections with higher capacity are drawn with thicker lines.

When a connection has a capacity greater than one, its capacity is also displayed:

```text
x3
```

### Drone representation

Each drone receives its own color.

The visualizer smoothly interpolates its position between two zones instead of instantly jumping from one point to another.

When several drones occupy the same place, they are slightly spread around the center so that they remain visible.

Drones waiting in the start hub or already delivered to the end hub are packed more tightly.

### Simulation information

The top of the window displays information such as:

```text
Turn 4/12
Waiting 3
Delivered 7/10
```

It also shows:

- the current simulation speed;
- whether the simulation is playing or paused;
- the movements produced during the current turn.

This graphical representation makes it much easier to understand:

- how drones travel through the graph;
- where congestion occurs;
- which alternative roads are being used;
- how zone capacities affect scheduling;
- how restricted zones delay movement;
- when drones wait before leaving the start hub.

---

## Visualizer Controls

| Key | Action |
|---|---|
| `Space` | Play / pause |
| `Right Arrow` | Move one turn forward |
| `Left Arrow` | Move one turn backward |
| `Up Arrow` | Increase simulation speed |
| `Down Arrow` | Decrease simulation speed |
| `R` | Restart from turn 0 |
| `Q` | Quit |
| `Escape` | Quit |

Available playback speeds are:

```text
0.5x
1x
2x
4x
8x
```

The visualization window is also resizable.

---

## Instructions

### Requirements

The project requires:

- Python 3
- Pygame

The project can be executed using `uv`.

### Running with uv

From the root of the repository:

```bash
uv run python main.py <map_file>
```

Example:

```bash
uv run python main.py maps/example.txt
```

The program will:

1. parse and validate the selected map;
2. search for a route between the start and end hubs;
3. plan all drones;
4. print their movements in the terminal;
5. open the graphical simulation.

If no map file is provided, the program displays:

```text
Usage: uv run python main.py <map_file>
```

### Running without uv

Pygame can also be installed manually:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pygame
```

Then run:

```bash
python3 main.py <map_file>
```

---

## Usage Example

Consider the following map:

```text
nb_drones: 2

start_hub: start 0 0
hub: middle 1 0 [max_drones=1]
end_hub: end 2 0

connection: start-middle
connection: middle-end
```

There are two drones and only one route:

```text
start -> middle -> end
```

The `middle` zone has a maximum capacity of one drone.

The first drone can leave immediately:

```text
Turn 0: start
Turn 1: middle
Turn 2: end
```

The second drone cannot enter `middle` on turn 1 because Drone 1 already occupies it.

It therefore waits one turn:

```text
Turn 0: start
Turn 1: start
Turn 2: middle
Turn 3: end
```

The expected textual output is:

```text
D1-middle
D1-end D2-middle
D2-end
```

The graphical visualizer then displays the same sequence as an animation.

---

## Project Structure

```text
Fly-in/
│
├── main.py
├── README.md
│
├── maps/
│   └── ...
│
└── src/
    ├── parser.py
    ├── pathfinder.py
    ├── planner.py
    ├── simulation.py
    └── visualizer.py
```

### `parser.py`

Contains the map representation and input validation:

- `Zone`
- `Connection`
- `MapParser`
- `ParseError`

### `pathfinder.py`

Contains the Dijkstra-based route search.

### `planner.py`

Finds alternative roads and creates valid drone schedules while respecting zone and connection capacities.

### `simulation.py`

Stores drone timelines and produces the turn-by-turn textual output.

### `visualizer.py`

Contains the Pygame graphical representation and animation.

### `main.py`

Connects all components together:

```text
Map file
   |
   v
Parser
   |
   v
Pathfinder
   |
   v
Planner
   |
   v
Simulation
   |
   +------> Terminal output
   |
   v
Visualizer
```

---

## Technical Choices

### Graph Representation

An adjacency-list-style representation is used.

Each zone directly stores its neighboring zones and the connections leading to them.

This makes traversal during Dijkstra's algorithm straightforward and avoids scanning every connection whenever a zone is processed.

### Priority Queue

Python's `heapq` module is used as the priority queue for Dijkstra's algorithm.

It allows the next lowest-cost zone to be retrieved efficiently.

### Separate Pathfinding and Scheduling

Pathfinding and drone scheduling are intentionally separated.

The pathfinder answers:

> Which roads can reach the destination efficiently?

The planner answers:

> When can each drone use those roads without breaking capacity constraints?

This separation keeps the responsibilities of the program easier to understand and maintain.

### Time-Based Reservations

Capacity constraints are represented using `(resource, turn)` pairs.

Instead of simulating every previously planned drone again whenever a new drone is created, the planner can directly query how many drones have already reserved a zone or connection at a particular turn.

### Greedy Planning

The planner schedules one drone after another.

After a drone obtains a valid timeline, its resources are reserved before the next drone is processed.

This approach is simple to reason about and naturally prevents already planned drones from being affected by later decisions.

---

## Resources

### Documentation and References

The following resources are useful for understanding the concepts used by this project:

- Python documentation — `heapq`  
  https://docs.python.org/3/library/heapq.html

- Python documentation — Data Structures  
  https://docs.python.org/3/tutorial/datastructures.html

- Pygame documentation  
  https://www.pygame.org/docs/

- Dijkstra's shortest path algorithm  
  https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm

- Graph data structures  
  https://en.wikipedia.org/wiki/Graph_(abstract_data_type)

- Priority queues  
  https://en.wikipedia.org/wiki/Priority_queue

These resources were useful for understanding graph traversal, shortest-path algorithms, priority queues, simulation logic, and graphical rendering.

### AI Usage

AI tools were used as a learning and development aid during the project.

They were used for tasks such as:

- clarifying the project requirements;
- explaining parsing concepts and input validation;
- explaining Dijkstra's algorithm and the pathfinding flow;
- discussing the connection between pathfinding, planning, and simulation;
- helping reason about drone timelines and capacity constraints;
- troubleshooting Python errors during development;
- reviewing and explaining parts of the implementation;
- discussing the Pygame visualization and user interaction;
- improving comments and documentation;
- assisting with the preparation of this README.

AI was used as a support tool for understanding, debugging, and documentation rather than as a replacement for understanding the implementation. The final project behavior, integration, testing, and implementation decisions remain the responsibility of the project authors.

---

## Summary

Fly-in combines several programming concepts into a single project:

- file parsing;
- input validation;
- object-oriented programming;
- graphs;
- Dijkstra's shortest-path algorithm;
- priority queues;
- resource-capacity management;
- greedy scheduling;
- discrete turn-based simulation;
- graphical visualization with Pygame.

The result is a program capable of turning a textual drone network into a scheduled, turn-by-turn movement plan and presenting that plan both in the terminal and through an interactive graphical simulation.