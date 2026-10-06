class ParseError(Exception):
    pass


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
        self.line_number = 0
        self.nb_drones = None
        self.zones = {}
        self.start = None
        self.end = None
        self.connections = []
    
    def read_map(self):

        with open(self.file_path) as f:
            for nb ,line in enumerate(f, start=1):
                self.line_number = nb
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                key, _, value = line.partition(":")
                key = key.strip()
                value = value.strip()
                if key == "nb_drones":
                    self.nb_drones = self.to_positive_int(value, "nb_drones")
                elif key in ["hub", "start_hub", "end_hub"]:
                    zone = self.parse_zone(value)
                    self.zones[zone.name] = zone
                    if key == "start_hub":
                        if self.start is not None:
                            raise ParseError(f"only one start_hub is allowed")
                        self.start = zone
                    elif key == "end_hub":
                        if self.end is not None:
                            raise ParseError(f"only one end_hub is allowed")
                        self.end = zone
                elif key == "connection":
                    connection = self.parse_connection(value)
                    self.connections.append(connection)
                else:
                    raise ParseError(f"Line {nb}: unknown key: {key}")

    

    def parse_settings(self, settings):
        options = {}
        settings = settings.rstrip("]")
        for p in settings.split():
            k, _, v = p.partition("=")
            options[k] = v
        return options

    def parse_zone(self, value):
        main, _, settings = value.partition("[")
        parts = main.split()
        if len(parts) != 3:
            raise ParseError(f"Line {self.line_number}: a zone line needs '<name> <x> <y>'"
                            f", got {main.split()}")
        name, x, y = parts
        if "-" in name:
            raise ParseError (f"zone name '{name}' must not contain '-'")
        if name in self.zones:
            raise ParseError(f"zone name '{name}' is defined twice")
        options = self.parse_settings(settings)
        zone_type = options.get("zone", "normal")
        if zone_type not in ["normal", "blocked", "restricted", "priority"]:
            raise ParseError(f"unknown zone type '{zone_type}' "
                            "(use normal, blocked, restricted or priority)")

        return Zone(name,
                    self.to_int(x, "x"),
                    self.to_int(y, "y"),
                    zone_type,
                    options.get("color", None),
                    self.to_positive_int(options.get("max_drones", 1),
                                         "max_drones"))

    def parse_connection(self, value):
        main, _, settings = value.partition("[")
        link = main.strip()
        print(link)
        name1, _, name2 = link.partition("-")
        if not name1 or not name2 or "-" in name2:
            raise ParseError(f"Line {self.line_number}: invalid connection," 
                             f" expected '<zone1>-<zone2> [metadata]', got '{link}'")
        options = self.parse_settings(settings)
        if name1 not in self.zones:
            raise ParseError(f"Line {self.line_number}: unknown zone: {name1}")
        if name2 not in self.zones:
            raise ParseError(f"Line {self.line_number}: unknown zone: {name2}")
        if name1 == name2:
            self.error(f"zone '{name1}' cannot connect to itself")
        
        zone1 = self.zones[name1]
        zone2 = self.zones[name2]
        capacity = self.to_positive_int(
            options.get("max_link_capacity", 1), "max_link_capacity")
        return Connection(zone1, zone2, capacity)

    def to_int(self, value, name):
        try:
            return int(value)
        except ValueError:
            message = f"{name} must be an integer, got '{value}'"
            raise ParseError(f"Line {self.line_number}: {message}")
        
    def to_positive_int(self, value, name):
        number = self.to_int(value, name)
        if number <= 0:
            message = f"{name} must be positive, got '{value}'"
            raise ParseError(f"Line {self.line_number}: {message}")
        return number
    