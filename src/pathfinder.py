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
        best = {self.start.name: (0, 0)}
        came_from = {}
        done = set()
        queue = [((0, 0), self.start.name)]
        while queue:
            cost, name = heapq.heappop(queue)
            if name in done:
                continue
            done.add(name)
            if name == self.end.name:
                return self.rebuild_path(came_from)
            turns, not_priority = cost
            for neighbor, connection in self.zones[name].links:
                if neighbor.zone_type == "blocked":
                    continue
                penalty = 0 if neighbor.zone_type == "priority" else 1
                new_cost = (turns + self.move_cost(neighbor),
                            not_priority + penalty)
                if neighbor.name in best and best[neighbor.name] <= new_cost:
                    continue
                best[neighbor.name] = new_cost
                came_from[neighbor.name] = name
                heapq.heappush(queue, (new_cost, neighbor.name))
        return None

    def rebuild_path(self, came_from):
        path = [self.end]
        while path[-1].name != self.start.name:
            path.append(self.zones[came_from[path[-1].name]])
        path.reverse()
        return path