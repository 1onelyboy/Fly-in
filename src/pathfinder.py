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

    def move_cost(self, zone):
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
        marks it as visited and updates the distance of its neighbors.

        Returns:
            The list of zones from start to end, or None if the end
            zone cannot be reached.
        """
        distance = {}
        previous = {}
        for name in self.zones:
            distance[name] = float("inf")
            previous[name] = None
        distance[self.start.name] = 0
        visited = set()
        queue = [(0, self.start.name)]

        while queue:
            _, current_zone = heapq.heappop(queue)
            if current_zone == self.end.name:
                return self.rebuild_path(previous)
            visited.add(current_zone)
            for neighbor, connection in self.zones[current_zone].links:
                if neighbor.zone_type == "blocked":
                    continue
                if neighbor.name in visited:
                    continue
                cost = self.move_cost(neighbor)
                new_distance = distance[current_zone] + cost
                if new_distance < distance[neighbor.name]:
                    distance[neighbor.name] = new_distance
                    previous[neighbor.name] = current_zone
                    heapq.heappush(queue, (new_distance, neighbor.name))
        return None

    def rebuild_path(self, previous):
        """Build the path by following "previous" back from the end zone.

        Args:
            previous: For each zone name, the name of the zone it was
                reached from (None for the start zone).

        Returns:
            The list of zones from start to end.
        """
        path = []
        name = self.end.name
        while name is not None:
            path.append(self.zones[name])
            name = previous[name]
        path.reverse()
        return path