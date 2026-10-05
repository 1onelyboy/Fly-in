class Zone():
    def __init__ (self, name, x, y, zone_type="normal", color=None, max_drones=1):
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

class MapParser():
    def __init__(self, file_path):
        self.file_path = file_path
        self.nb_drones = None
        self.zones = {}
        self.start = None
        self.end = None
        self.connections = []
    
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
                    if key == "nb_drones":
                        self.nb_drones = int(value)
                    elif key in ["hub", "start_hub", "end_hub"]:
                        zone = self.parse_zone(value)
                        self.zones[zone.name] = zone
                        if key == "start_hub":
                            self.start = zone
                        elif key == "end_hub":
                            self.end = zone
                        elif key == "connection":
                            connection = self.parse_connection(value)
                            self.connections.append(connection)
        except Exception as e:
            print(f"Error: {e}")
    

    def parse_settings(self, settings):
        options = {}
        settings = settings.rstrip("]")
        for p in settings.split():
            k, _, v = p.partition("=")
            options[k] = v
        return options

    def parse_zone(self, value):
        main, _, settings = value.partition("[")
        name, x, y = main.split()
        options = self.parse_settings(settings)

        return Zone(name,
                    int(x),
                    int(y),
                    options.get("zone", "normal"),
                    options.get("color", None),
                    int(options.get("max_drones", 1)))

    def parse_connection(self, value):
        main, _, settings = value.partition("[")
        name1, _, name2 = main.strip().partition("-")
        options = self.parse_settings(settings)
        zone1 = self.zones[name1]
        zone2 = self.zones[name2]
        capacity = int(options.get("max_link_capacity", 1))
        return Connection(zone1, zone2, capacity)
