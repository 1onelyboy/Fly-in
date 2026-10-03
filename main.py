from src.parser import Zone, Connection

a = Zone("roof1", 3, 4)
b = Zone("roof2", 6, 2)
link = Connection(a, b)
print(link.max_link_capacity)
print(link.zone1.name)