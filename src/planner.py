"""Plan every drone: wait at the start, then follow one of the roads."""

from src.parser import Connection, Zone
from src.pathfinder import Pathfinder
from src.simulation import Drone


class Planner():
    """Plan the drones one by one with a booking table.

    Each drone waits some turns at the start, then follows one road.
    The booking table counts how many drones are in each zone and on
    each connection at each turn, so a new drone only takes free places.
    """

    def __init__(self, parser):
        """Start with an empty booking table.

        Args:
            parser: A MapParser after read_map().
        """
        self.parser = parser
        self.start = parser.start
        self.end = parser.end
        self.pathfinder = Pathfinder(parser)
        self.drones_in_zone = {}
        self.drones_on_connection = {}
        self.roads = []

    # 1. The booking table

    def zone_has_room(self, zone, turn):
        """Return True if the zone still has a free place at this turn."""
        if zone is self.start or zone is self.end:
            return True
        booked = self.drones_in_zone.get((zone.name, turn), 0)
        return booked < zone.max_drones

    def connection_has_room(self, connection, turn):
        """Return True if the connection can take one more drone."""
        booked = self.drones_on_connection.get((connection.name, turn), 0)
        return booked < connection.max_link_capacity

    def add_booking(self, table, name, turn):
        """Add one drone to a booking table at this turn."""
        key = (name, turn)
        table[key] = table.get(key, 0) + 1

    # 2. The roads

    def find_roads(self):
        """Find the shortest road, plus detours that avoid one of its zones.

        Returns:
            The list of roads (each road is a list of zones).
        """
        shortest_road = self.pathfinder.shortest_path()
        roads = [shortest_road]
        for zone in shortest_road[1:-1]:
            self.pathfinder.closed = {zone.name}
            detour = self.pathfinder.shortest_path()
            if detour is not None and detour not in roads:
                roads.append(detour)
        self.pathfinder.closed = set()
        return roads

    def get_road_turns(self, road):
        """Return how many turns one drone needs to go along the road."""
        total_turns = 0
        for zone in road[1:]:
            total_turns += self.pathfinder.get_move_turns(zone)
        return total_turns

    # 3. Check a drone's timeline and book it

    def get_places_used(self, timeline):
        """List the zones and connections a timeline uses, turn by turn.

        Args:
            timeline: A drone's position_at_turn list.

        Returns:
            Two lists: (zone, turn) pairs and (connection, turn) pairs.
        """
        zones_used = []
        connections_used = []
        for turn in range(1, len(timeline)):
            place = timeline[turn]
            previous_place = timeline[turn - 1]
            if isinstance(place, Connection):
                # Flying to a restricted zone: the drone is on the
                # connection this turn. Next turn it arrives in the zone,
                # so the connection is free again for another drone.
                connections_used.append((place, turn))
                continue
            zones_used.append((place, turn))
            if place is not previous_place and isinstance(previous_place,
                                                          Zone):
                connection = previous_place.get_connection_to(place)
                connections_used.append((connection, turn))
        return zones_used, connections_used

    def fits(self, timeline):
        """Return True if every place the timeline uses is still free."""
        zones_used, connections_used = self.get_places_used(timeline)
        for zone, turn in zones_used:
            if not self.zone_has_room(zone, turn):
                return False
        for connection, turn in connections_used:
            if not self.connection_has_room(connection, turn):
                return False
        return True

    def book(self, timeline):
        """Write every place the timeline uses into the booking table."""
        zones_used, connections_used = self.get_places_used(timeline)
        for zone, turn in zones_used:
            self.add_booking(self.drones_in_zone, zone.name, turn)
        for connection, turn in connections_used:
            self.add_booking(self.drones_on_connection, connection.name,
                             turn)

    # 4. Plan the drones

    def plan_drone(self, drone_id, earliest_arrival):
        """Find the earliest arrival that fits in the booking table.

        Tries arrival turns one by one. For each road, the drone waits
        (arrival - road turns) turns at the start, then folljows the road.

        Args:
            drone_id: The drone's number.
            earliest_arrival: The first arrival turn to try.

        Returns:
            The planned Drone.
        """
        arrival = earliest_arrival
        while True:
            for road in self.roads:
                wait_turns = arrival - self.get_road_turns(road)
                if wait_turns < 0:
                    continue
                drone = Drone(drone_id, self.start)
                drone.follow_path(road, wait_turns)
                if self.fits(drone.position_at_turn):
                    return drone
            arrival += 1

    def plan_all_drones(self):
        """Plan every drone, one after another.

        Returns:
            The list of drones, each with its position_at_turn filled.
        """
        self.roads = self.find_roads()
        drones = []
        earliest_arrival = 0
        for drone_id in range(1, self.parser.nb_drones + 1):
            drone = self.plan_drone(drone_id, earliest_arrival)
            self.book(drone.position_at_turn)
            drones.append(drone)
            earliest_arrival = len(drone.position_at_turn) - 1
        return drones
