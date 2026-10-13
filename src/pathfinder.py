# start --2--> slow_path1 --1--> slow_path2 --1--\
#                                                 > merge_point --1--> goal
# start --1--> fast_junction --1--> fast_path --1/
"""Find the shortest path for one drone with Dijkstra's algorithm."""

import heapq


class Pathfinder():
    """Find the cheapest path from the start zone to the end zone.

    The cost of a move is the number of turns needed to enter the next
    zone: 1 for normal and priority zones, 2 for restricted zones.
    Blocked zones are never entered.
    """

    def __init__(self, parser):
        """Take the map from a parser that already read the file.

        Args:
            parser: A MapParser after read_map(). Its zones, start zone
                and end zone are used.
        """
        self.zones = parser.zones
        self.start = parser.start
        self.end = parser.end
        self.closed = set()

    def get_move_turns(self, zone):
        """Return how many turns it takes to enter a zone.

        Args:
            zone: The zone the drone moves into.

        Returns:
            2 for a restricted zone, 1 for any other zone.
        """
        if zone.zone_type == "restricted":
            return 2
        return 1

    def shortest_path(self):
        """Find the cheapest path with Dijkstra's algorithm.

        Every zone starts at an infinite distance, except the start
        zone (0). Each round takes the closest zone from the queue,
        marks it as processed and updates the distance of its neighbors.

        Returns:
            The list of zones from start to end, or None if the end
            zone cannot be reached.
        """
        distance = {}
        came_from = {}
        for name in self.zones:
            distance[name] = float("inf")
            came_from[name] = None
        distance[self.start.name] = 0
        processed = set()
        queue = [(0, self.start.name)]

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
                move_turns = self.get_move_turns(neighbor)
                new_total_turns = distance[current_zone] + move_turns
                if new_total_turns < distance[neighbor.name]:
                    distance[neighbor.name] = new_total_turns
                    came_from[neighbor.name] = current_zone
                    heapq.heappush(queue, (new_total_turns, neighbor.name))
        return None

    def rebuild_path(self, came_from):
        """Build the path by following "came_from" back from the end zone.

        Args:
            came_from: For each zone name, the name of the zone it was
                reached from (None for the start zone).

        Returns:
            The list of zones from start to end.
        """
        path = []
        name = self.end.name
        while name is not None:
            path.append(self.zones[name])
            name = came_from[name]
        path.reverse()
        return path
