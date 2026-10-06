import sys

from src.parser import MapParser, ParseError, Zone, Connection
from pathlib import Path


parser = MapParser(sys.argv[1])

try:
    parser.read_map()
except ParseError as error:
    print(f"Error: {error}")
    sys.exit(1)
except OSError as error:
    print(f"Error: cannot open the map file: {error}")
    sys.exit(1)