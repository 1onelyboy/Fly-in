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
            # 2. Take the smallest from the to-do list
            _, current = heapq.heappop(queue)
            if current in visited:
                continue
            # 3. We reached the goal: done
            if current == self.end.name:
                return self.rebuild_path(previous)
            # 4. Cross it out
            visited.add(current)
            # 5. Update its unvisited neighbors
            for neighbor, connection in self.zones[current].links:
                if neighbor.name in visited:
                    continue
                if neighbor.zone_type == "blocked":
                    continue
                new_distance = distance[current] + self.move_cost(neighbor)
                if new_distance < distance[neighbor.name]:
                    distance[neighbor.name] = new_distance
                    previous[neighbor.name] = current
                    heapq.heappush(queue, (new_distance, neighbor.name))
        # 6. The to-do list is empty: the goal can't be reached
        return None

    def rebuild_path(self, previous):
        # 7. Follow "previous" back from the goal, then reverse
        path = [self.end]
        while previous[path[-1].name] is not None:
            path.append(self.zones[previous[path[-1].name]])
        path.reverse()
        return path
