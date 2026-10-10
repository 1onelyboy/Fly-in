import heapq


class Pathfinder():
    def __init__(self, parser):
        self.zones = parser.zones
        self.start = parser.start
        self.end = parser.end

    def move_cost(self, zone):
        if zone.zone_type == "restricted":
            return 2
        return 1

    def shortest_path(self):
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
        path = []
        name = self.end.name
        while name is not None:
            path.append(self.zones[name])
            name = previous[name]
        path.reverse()
        return path
