import sys

from src.parser import MapParser, ParseError
from src.pathfinder import Pathfinder
from src.planner import Planner
from src.simulation import Simulation
from src.visualizer import Visualizer


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: uv run python main.py <map_file>")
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

    pathfinder = Pathfinder(parser)
    if pathfinder.shortest_path() is None:
        print(f"Error: no path from '{pathfinder.start.name}' "
              f"to '{pathfinder.end.name}'")
        sys.exit(1)

    drones = Planner(parser).plan_all_drones()

    simulation = Simulation(drones)
    simulation.run()

    Visualizer(parser, simulation).run()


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
