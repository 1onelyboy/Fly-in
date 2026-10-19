"""Plan every drone: wait at the start, then follow one of the roads."""

from src.parser import Connection, MapParser, Zone
from src.pathfinder import Pathfinder
from src.simulation import Drone


class Planner:
    def __init__(self, parser: MapParser) -> None:
        assert parser.start is not None
        assert parser.end is not None
        assert parser.nb_drones is not None

        self.parser: MapParser = parser
        self.start: Zone = parser.start
        self.end: Zone = parser.end
        self.nb_drones: int = parser.nb_drones
        self.pathfinder: Pathfinder = Pathfinder(parser)

        self.drones_in_zone: dict[tuple[str, int], int] = {}
        self.drones_on_connection: dict[tuple[str, int], int] = {}
        self.roads: list[list[Zone]] = []

    def zone_has_room(self, zone: Zone, turn: int) -> bool:
        """Check if one more drone can be in this zone at this turn."""
        if zone is self.start or zone is self.end:
            return True

        key = (zone.name, turn)
        booked = self.drones_in_zone.get(key, 0)
        return booked < zone.max_drones

    def connection_has_room(
        self,
        connection: Connection,
        turn: int,
    ) -> bool:
        """Check if one more drone can use this connection at this turn."""
        key = (connection.name, turn)
        booked = self.drones_on_connection.get(key, 0)
        return booked < connection.max_link_capacity

    def add_booking(
        self,
        table: dict[tuple[str, int], int],
        name: str,
        turn: int,
    ) -> None:
        """Add one drone to a booking table."""
        key = (name, turn)
        table[key] = table.get(key, 0) + 1

    def find_roads(self) -> list[list[Zone]]:
        """Find the shortest road and some detours."""
        shortest = self.pathfinder.shortest_path()

        if shortest is None:
            return []

        roads: list[list[Zone]] = [shortest]

        for zone in shortest[1:-1]:
            self.pathfinder.closed = {zone.name}
            another_path = self.pathfinder.shortest_path()

            if another_path is not None and another_path not in roads:
                roads.append(another_path)

        self.pathfinder.closed = set()
        return roads

    def get_road_turns(self, road: list[Zone]) -> int:
        """Return how many real turns this road needs."""
        total = 0

        for zone in road[1:]:
            total += self.pathfinder.get_move_turns(zone)

        return total

    def get_places_used(
        self,
        timeline: list[Zone | Connection],
    ) -> tuple[
        list[tuple[Zone, int]],
        list[tuple[Connection, int]],
    ]:
        """Return all zones and connections used by one drone."""
        zones_used: list[tuple[Zone, int]] = []
        connections_used: list[tuple[Connection, int]] = []

        for turn in range(1, len(timeline)):
            current_place = timeline[turn]
            previous_place = timeline[turn - 1]

            if isinstance(current_place, Connection):
                connections_used.append((current_place, turn))
                continue

            zones_used.append((current_place, turn))

            if (
                current_place is not previous_place
                and isinstance(previous_place, Zone)
            ):
                connection = previous_place.get_connection_to(current_place)

                if connection is not None:
                    connections_used.append((connection, turn))

        return zones_used, connections_used

    def fits(self, timeline: list[Zone | Connection]) -> bool:
        """Check if a drone timeline respects all capacities."""
        zones_used, connections_used = self.get_places_used(timeline)

        for zone, turn in zones_used:
            if not self.zone_has_room(zone, turn):
                return False

        for connection, turn in connections_used:
            if not self.connection_has_room(connection, turn):
                return False

        return True

    def book(self, timeline: list[Zone | Connection]) -> None:
        """Save a valid timeline in the booking tables."""
        zones_used, connections_used = self.get_places_used(timeline)

        for zone, turn in zones_used:
            self.add_booking(self.drones_in_zone, zone.name, turn)

        for connection, turn in connections_used:
            self.add_booking(
                self.drones_on_connection,
                connection.name,
                turn,
            )

    def plan_drone(
        self,
        drone_id: int,
        first_possible_finish_turn: int,
    ) -> Drone:
        """Find the first valid timeline for one drone."""
        arrival_turn = first_possible_finish_turn

        while True:
            for road in self.roads:
                road_turns = self.get_road_turns(road)
                wait_turns = arrival_turn - road_turns

                if wait_turns < 0:
                    continue

                drone = Drone(drone_id, self.start)
                drone.follow_path(road, wait_turns)

                if self.fits(drone.position_at_turn):
                    return drone

            arrival_turn += 1

    def plan_all_drones(self) -> list[Drone]:
        """Plan all drones one by one."""
        self.roads = self.find_roads()

        planned_drones: list[Drone] = []
        first_possible_finish_turn = 0

        for drone_id in range(1, self.nb_drones + 1):
            drone = self.plan_drone(
                drone_id,
                first_possible_finish_turn,
            )
            self.book(drone.position_at_turn)
            planned_drones.append(drone)
            first_possible_finish_turn = len(drone.position_at_turn) - 1

        return planned_drones
