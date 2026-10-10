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
        # 1. The table: every zone starts at infinity, start at 0
        distance = {}
        previous = {}
        for name in self.zones:
            distance[name] = float("inf")
            previous[name] = None
        distance[self.start.name] = 0
        visited = set()
        queue = [(0, self.start.name)]

        while queue:
            _, current = heapq.heappop(queue)
            if current == self.end.name:
                return self.rebuild_path(previous)
            visited.add(current)
            for neighbor, connection in self.zones[current].links:
                if neighbor.name in visited or neighbor.zone_type == "blocked":
                    continue
                new_distance = distance[current] + self.move_cost(neighbor)
                if new_distance < distance[neighbor.name]:
                    distance[neighbor.name] = new_distance
                    previous[neighbor.name] = current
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
