"""Read a Fly-in map file and turn it into zones and connections."""


class ParseError(Exception):
    """Error in the map file. The message gives the line and the cause."""


class Zone():
    """A zone of the map, where drones can stop."""

    def __init__(self, name, x, y, zone_type="normal",
                 color=None, max_drones=1):
        """Create a zone with no links yet.

        Args:
            name: The zone name (no dash and no space).
            x: The x coordinate.
            y: The y coordinate.
            zone_type: "normal", "blocked", "restricted" or "priority".
            color: The color name from the map file, or None.
            max_drones: How many drones the zone can hold at the same time.
        """
        self.name = name
        self.x = x
        self.y = y
        self.zone_type = zone_type
        self.color = color
        self.max_drones = max_drones
        self.links = []

    def get_connection_to(self, other_zone):
        """Return the connection between this zone and other_zone.

        Args:
            other_zone: A neighbor of this zone.

        Returns:
            The Connection that links the two zones, or None.
        """
        for neighbor, connection in self.links:
            if neighbor is other_zone:
                return connection
        return None


class Connection():
    """A two-way link between two zones."""

    def __init__(self, zone1, zone2, max_link_capacity=1):
        """Create a connection and add it to the links of both zones.

        Args:
            zone1: The first zone, as written in the map file.
            zone2: The second zone.
            max_link_capacity: How many drones can use the connection
                in the same turn.
        """
        self.zone1 = zone1
        self.zone2 = zone2
        self.max_link_capacity = max_link_capacity
        self.name = f"{zone1.name}-{zone2.name}"
        zone1.links.append((zone2, self))
        zone2.links.append((zone1, self))


class MapParser():
    """Read a map file and keep its drones, zones and connections."""

    def __init__(self, file_path):
        """Prepare an empty parser for one map file.

        Args:
            file_path: The path of the map file.
        """
        self.file_path = file_path
        self.line_number = 0
        self.nb_drones = None
        self.zones = {}
        self.start = None
        self.end = None
        self.connections = []

    def error(self, message):
        """Stop the parsing with a message that shows the current line.

        Args:
            message: What is wrong with the line.

        Raises:
            ParseError: Always.
        """
        raise ParseError(f"Error on line {self.line_number}: {message}")

    def read_map(self):
        """Read the map file line by line and fill the parser.

        Each line is cut at the first ':' into a key and a value. The key
        says what the line is: nb_drones, a zone or a connection. Empty
        lines and comments (#) are skipped.

        Raises:
            ParseError: If a line is wrong, or if nb_drones, the start
                zone or the end zone is missing.
            OSError: If the file cannot be opened.
        """
        with open(self.file_path) as f:
            for nb, line in enumerate(f, start=1):
                self.line_number = nb
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                key, _, value = line.partition(":")
                key = key.strip()
                value = value.strip()
                if key != "nb_drones" and self.nb_drones is None:
                    self.error("the first line must be 'nb_drones: <number>'")
                if key == "nb_drones":
                    if self.nb_drones is not None:
                        self.error("nb_drones is defined twice")
                    self.nb_drones = self.to_positive_int(value, "nb_drones")
                elif key in ["hub", "start_hub", "end_hub"]:
                    zone = self.parse_zone(value, key)
                    self.zones[zone.name] = zone
                    if key == "start_hub":
                        if self.start is not None:
                            self.error("only one start_hub is allowed")
                        self.start = zone
                    elif key == "end_hub":
                        if self.end is not None:
                            self.error("only one end_hub is allowed")
                        self.end = zone
                elif key == "connection":
                    connection = self.parse_connection(value)
                    self.connections.append(connection)
                else:
                    self.error(f"unknown key '{key}' (use nb_drones, hub, "
                               "start_hub, end_hub or connection)")

        if self.nb_drones is None:
            raise ParseError("Error: the map file is empty")
        if self.start is None:
            raise ParseError("Error: the map has no start_hub")
        if self.end is None:
            raise ParseError("Error: the map has no end_hub")

    def cut_metadata(self, value):
        """Split a value into its main part and its [...] block.

        Args:
            value: The text after the key, like "roof1 3 4 [color=red]".

        Returns:
            A tuple (main, settings), like ("roof1 3 4 ", "color=red").
            settings is "" when there is no [...] block.
        """
        main, bracket, settings = value.partition("[")
        if "]" in main:
            self.error("found ']' without '['")
        if bracket:
            if not settings.endswith("]"):
                self.error("the line must end with ']'")
            settings = settings[:-1]
            if "[" in settings or "]" in settings:
                self.error("only one [...] block is allowed")
        return main, settings

    def parse_settings(self, settings, allowed):
        """Read the key=value items of a [...] block.

        Args:
            settings: The text inside the brackets, like
                "zone=priority color=blue".
            allowed: The keys that are allowed on this kind of line.

        Returns:
            A dict like {"zone": "priority", "color": "blue"}.
            The values are strings.
        """
        options = {}
        for item in settings.split():
            key, sign, value = item.partition("=")
            if not key or not sign or not value:
                self.error(f"metadata must be 'key=value', got '{item}'")
            if key not in allowed:
                self.error(f"unknown metadata '{key}' "
                           f"(use {', '.join(allowed)})")
            if key in options:
                self.error(f"metadata '{key}' is given twice")
            options[key] = value
        return options

    def parse_zone(self, value, key):
        """Create a Zone from a zone line.

        Args:
            value: The text after the key, like
                "roof1 3 4 [zone=restricted color=red]".
            key: "hub", "start_hub" or "end_hub".

        Returns:
            The new Zone. The start and end zones can hold all drones.
        """
        main, settings = self.cut_metadata(value)
        parts = main.split()
        if len(parts) != 3:
            self.error(f"a zone line needs '<name> <x> <y>', got '{value}'")
        name, x, y = parts
        if "-" in name:
            self.error(f"zone name '{name}' must not contain '-'")
        if name in self.zones:
            self.error(f"zone name '{name}' is defined twice")
        options = self.parse_settings(
            settings, ["zone", "color", "max_drones"])
        zone_type = options.get("zone", "normal")
        if zone_type not in ["normal", "blocked", "restricted", "priority"]:
            self.error(f"unknown zone type '{zone_type}' "
                       "(use normal, blocked, restricted or priority)")

        if key == "hub":
            max_drones = self.to_positive_int(
                options.get("max_drones", 1), "max_drones")
        else:
            max_drones = self.nb_drones
        return Zone(name,
                    self.to_int(x, "x"),
                    self.to_int(y, "y"),
                    zone_type,
                    options.get("color", None),
                    max_drones)

    def parse_connection(self, value):
        """Create a Connection from a connection line.

        Args:
            value: The text after the key, like
                "corridorA-tunnelB [max_link_capacity=2]".

        Returns:
            The new Connection between the two zones.
        """
        main, settings = self.cut_metadata(value)
        parts = main.split()
        link = main.strip()
        name1, _, name2 = link.partition("-")
        if len(parts) != 1 or not name1 or not name2 or "-" in name2:
            self.error("invalid connection, expected "
                       f"'<zone1>-<zone2> [metadata]', got '{link}'")
        options = self.parse_settings(settings, ["max_link_capacity"])
        if name1 not in self.zones:
            self.error(f"unknown zone '{name1}'")
        if name2 not in self.zones:
            self.error(f"unknown zone '{name2}'")
        if name1 == name2:
            self.error(f"zone '{name1}' cannot connect to itself")
        for connection in self.connections:
            names = {connection.zone1.name, connection.zone2.name}
            if names == {name1, name2}:
                self.error(f"connection '{link}' already exists")
        zone1 = self.zones[name1]
        zone2 = self.zones[name2]
        capacity = self.to_positive_int(
            options.get("max_link_capacity", 1), "max_link_capacity")
        return Connection(zone1, zone2, capacity)

    def to_int(self, value, name):
        """Turn a text into an integer.

        Args:
            value: The text to convert, like "3".
            name: What the value is (like "x"), for the error message.

        Returns:
            The integer.
        """
        try:
            return int(value)
        except ValueError:
            self.error(f"{name} must be an integer, got '{value}'")

    def to_positive_int(self, value, name):
        """Turn a text into an integer bigger than 0.

        Args:
            value: The text to convert, like "2".
            name: What the value is (like "max_drones"), for the error
                message.

        Returns:
            The integer.
        """
        number = self.to_int(value, name)
        if number <= 0:
            self.error(f"{name} must be positive, got '{value}'")
        return number
