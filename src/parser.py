
class MapParser():
    def __init__(self, file_path):
        self.file_path = file_path
    
    def read_map(self):
        try:
            with open(self.file_path) as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    key, _, value = line.partition(":")
                    key = key.strip()
                    value = value.strip()
                    print(f"key --> {key} | value --> {value}")
                
        except Exception as e:
            print(f"Error: {e}")

class Zone():
    def __init__ (self,name, x, y, zone_type="normal", color=None, max_drones=1):
        self.name = name
        self.x = x
        self.y = y
        self.zone_type = zone_type
        self.color = color
        self.max_drones = max_drones


class Connection():
    def __init__(self, zone1, zone2, max_link_capacity=1):
        self.zone1 = zone1
        self.zone2 = zone2
        self.max_link_capacity = max_link_capacity
