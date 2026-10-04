from src.parser import MapParser, Zone, Connection
from pathlib import Path
import sys

a = Zone("roof1", 3, 4)
b = Zone("roof2", 6, 2)
link = Connection(a, b)
# print(link.max_link_capacity)
# print(link.zone1.name)



parser = MapParser(sys.argv[1])

parser.read_map()
print (parser.nb_drones)
print(parser.start.name)
print(parser.end.name)
print(parser.zones["end_hub"])