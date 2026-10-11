"""Play the drones' moves turn by turn and print the output lines."""


class Drone():
    """One drone, and where it is at each turn."""

    def __init__(self, drone_id, start_zone):
        """Create a drone that is in the start zone at turn 0.

        Args:
            drone_id: The drone's number (1, 2, 3...), printed as D1, D2...
            start_zone: The zone where every drone begins.
        """
        self.drone_id = drone_id
        self.position_at_turn = [start_zone]

    def follow_path(self, path, wait_turns):
        """Wait in the start zone, then move along the path.

        Args:
            path: The zones from start to end (from shortest_path()).
            wait_turns: How many turns to wait in the start zone first.
        """
        for _ in range(wait_turns):
            self.position_at_turn.append(path[0])
        for index in range(1, len(path)):
            previous_zone = path[index - 1]
            next_zone = path[index]
            if next_zone.zone_type == "restricted":
                connection = previous_zone.get_connection_to(next_zone)
                self.position_at_turn.append(connection)
            self.position_at_turn.append(next_zone)


class Simulation():
    """Print the moves of all drones, one line per turn."""

    def __init__(self, drones):
        """Keep the list of drones to play.

        Args:
            drones: The drones, each with its position_at_turn list.
        """
        self.drones = drones

    def get_last_turn(self):
        """Return the turn when the last drone arrives.

        Returns:
            The biggest arrival turn of all drones.
        """
        last_turn = 0
        for drone in self.drones:
            arrival_turn = len(drone.position_at_turn) - 1
            last_turn = max(last_turn, arrival_turn)
        return last_turn

    def get_moves_at_turn(self, turn):
        """Return the moves of one turn.

        Args:
            turn: The turn number (1 or more).

        Returns:
            A list like ["D1-junction", "D2-junction"]. Drones that
            wait or have already arrived are not in the list.
        """
        moves = []
        for drone in self.drones:
            if turn >= len(drone.position_at_turn):
                continue
            new_position = drone.position_at_turn[turn]
            old_position = drone.position_at_turn[turn - 1]
            if new_position == old_position:
                continue
            moves.append(f"D{drone.drone_id}-{new_position.name}")
        return moves

    def run(self):
        """Print one line per turn, from turn 1 to the last turn."""
        for turn in range(1, self.get_last_turn() + 1):
            print(" ".join(self.get_moves_at_turn(turn)))
