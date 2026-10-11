import sys

from src.parser import MapParser, ParseError
from src.pathfinder import Pathfinder
from src.simulation import Drone, Simulation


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

    departure_gap = 1
    for zone in path:
        if zone.zone_type == "restricted":
            departure_gap = 2
    drones = []
    for drone_id in range(1, parser.nb_drones + 1):
        drone = Drone(drone_id, parser.start)
        drone.follow_path(path, (drone_id - 1) * departure_gap)
        drones.append(drone)

    for drone in drones:
        print(drone.drone_id, [place.name for place in drone.position_at_turn])
    Simulation(drones).run()


if __name__ == "__main__":
    main()
