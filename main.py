import sys

from src.parser import MapParser, ParseError
from src.pathfinder import Pathfinder
from pathlib import Path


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

    print([zone.name for zone in path])


if __name__ == "__main__":
    main()