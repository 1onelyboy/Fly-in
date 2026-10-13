import sys

from src.parser import MapParser, ParseError
from src.pathfinder import Pathfinder
from src.planner import Planner
from src.simulation import Simulation


def main():
    if len(sys.argv) != 2:
        print("Usage: python3 main.py <map_file>")
        sys.exit(1)

    parser = MapParser(sys.argv[1])
    try:
        parser.read_map()
    except ParseError as error:
        print(error)
        sys.exit(1)
    except OSError as error:
        print(f"Error: cannot open the map file: {error}")
        sys.exit(1)

    path = Pathfinder(parser).shortest_path()
    if path is None:
        print(f"Error: no path from '{parser.start.name}' "
              f"to '{parser.end.name}'")
        sys.exit(1)

    # 3. Plan: each drone waits, then follows the best free road
    drones = Planner(parser).plan_all_drones()

    # 4. Simulation: print the moves, one line per turn
    Simulation(drones).run()


if __name__ == "__main__":
    try:
        main()
        sys.exit(0)
    except KeyboardInterrupt:
        print(" interrupted by user", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"unexpected error: {e}", file=sys.stderr)
        sys.exit(1)
