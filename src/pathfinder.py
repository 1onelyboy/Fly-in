# start --2--> slow_path1 --1--> slow_path2 --1--\
#                                                 > merge_point --1--> goal
# start --1--> fast_junction --1--> fast_path --1/
"""Find the shortest path for one drone with Dijkstra's algorithm."""

import heapq
from typing import Optional

from src.parser import MapParser, Zone


class Pathfinder():
    """Find the cheapest path from the start zone to the end zone.

    The cost of a move is the number of turns needed to enter the next
    zone: 1 for a normal zone, 2 for a restricted zone, and 0.999 for a
    priority zone (1 turn minus a tiny bonus, so priority zones win when
    two paths take the same number of turns). Blocked zones are never
    entered.
    """

    def __init__(self, parser: MapParser) -> None:
        """Take the map from a parser that already read the file.

        Args:
            parser: A MapParser after read_map(). Its zones, start zone
                and end zone are used.

        Raises:
            ValueError: If the map has not been read yet.
        """
        if parser.start is None or parser.end is None:
            raise ValueError("read the map before creating a Pathfinder")
        self.zones = parser.zones
        self.start: Zone = parser.start
        self.end: Zone = parser.end
        self.closed: set[str] = set()

    def get_move_turns(self, zone: Zone) -> int:
        """Return how many turns it takes to enter a zone.

        Args:
            zone: The zone the drone moves into.

        Returns:
            2 for a restricted zone, 1 for any other zone.
        """
        if zone.zone_type == "restricted":
            return 2
        return 1

    def get_move_cost(self, zone: Zone) -> float:
        """Return the cost Dijkstra uses to enter a zone.

        It is the number of turns, with a tiny bonus for priority zones:
        when two paths take the same number of turns, the path with more
        priority zones costs less, so Dijkstra chooses it.

        Args:
            zone: The zone the drone moves into.

        Returns:
            The turns to enter the zone, minus 0.001 for a
            priority zone.
        """
        if zone.zone_type == "priority":
            return self.get_move_turns(zone) - 0.001
        return self.get_move_turns(zone)

    def shortest_path(self) -> Optional[list[Zone]]:
        """Find the cheapest path with Dijkstra's algorithm.

        Every zone starts at an infinite distance, except the start
        zone (0). Each round takes the closest zone from the queue,
        marks it as processed and updates the distance of its neighbors.

        Returns:
            The list of zones from start to end, or None if the end
            zone cannot be reached.
        """
        distance: dict[str, float] = {}
        came_from: dict[str, Optional[str]] = {}
        for name in self.zones:
            distance[name] = float("inf")
            came_from[name] = None
        distance[self.start.name] = 0
        processed: set[str] = set()
        queue: list[tuple[float, str]] = [(0, self.start.name)]

        while queue:
            _, current_zone = heapq.heappop(queue)
            if current_zone == self.end.name:
                return self.rebuild_path(came_from)
            processed.add(current_zone)
            for neighbor, connection in self.zones[current_zone].links:
                if neighbor.zone_type == "blocked":
                    continue
                if neighbor.name in processed:
                    continue
                if neighbor.name in self.closed:
                    continue
                if connection.name in self.closed:
                    continue
                move_cost = self.get_move_cost(neighbor)
                new_total_cost = distance[current_zone] + move_cost
                if new_total_cost < distance[neighbor.name]:
                    distance[neighbor.name] = new_total_cost
                    came_from[neighbor.name] = current_zone
                    heapq.heappush(queue, (new_total_cost, neighbor.name))
        return None

    def rebuild_path(self, came_from: dict[str, Optional[str]]) -> list[Zone]:
        """Build the path by following "came_from" back from the end zone.

        Args:
            came_from: For each zone name, the name of the zone it was
                reached from (None for the start zone).

        Returns:
            The list of zones from start to end.
        """
        path: list[Zone] = []
        name: Optional[str] = self.end.name
        while name is not None:
            path.append(self.zones[name])
            name = came_from[name]
        path.reverse()
        return path
