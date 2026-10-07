import sys

from src.parser import MapParser, ParseError, Zone, Connection
from pathlib import Path

if len(sys.argv) != 2:
    print("Usage: python3 main.py <map_file>")
    sys.exit(1)
parser = MapParser(sys.argv[1])

try:
    parser.read_map()
except ParseError as error:
    print(f"Error: {error}")
    sys.exit(1)
except OSError as error:
    print(f"Error: cannot open the map file: {error}")
    sys.exit(1)