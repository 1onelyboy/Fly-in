"""Play the drones' moves turn by turn and print the output lines."""

from src.parser import Connection, Zone


class Drone:
    """Store one drone and its position at each turn."""

    def __init__(self, drone_id: int, start_zone: Zone) -> None:
        """Create a drone at the start zone."""
        self.drone_id: int = drone_id
        self.position_at_turn: list[Zone | Connection] = [start_zone]

    def follow_path(self, path: list[Zone], wait_turns: int) -> None:
        """Wait at the start, then follow the given path."""
        for _ in range(wait_turns):
            self.position_at_turn.append(path[0])

        for index in range(1, len(path)):
            previous_zone = path[index - 1]
            next_zone = path[index]

            if next_zone.zone_type == "restricted":
                connection = previous_zone.get_connection_to(next_zone)

                if connection is not None:
                    self.position_at_turn.append(connection)

            self.position_at_turn.append(next_zone)


class Simulation:
    """Play and print all drone movements turn by turn."""

    def __init__(self, drones: list[Drone]) -> None:
        """Store the drones used in the simulation."""
        self.drones: list[Drone] = drones

    def get_last_turn(self) -> int:
        """Return the turn when the last drone arrives."""
        last_turn = 0

        for drone in self.drones:
            arrival_turn = len(drone.position_at_turn) - 1
            last_turn = max(last_turn, arrival_turn)

        return last_turn

    def get_moves_at_turn(self, turn: int) -> list[str]:
        """Return all drone moves for one turn."""
        moves: list[str] = []

        for drone in self.drones:
            if turn >= len(drone.position_at_turn):
                continue

            new_position = drone.position_at_turn[turn]
            old_position = drone.position_at_turn[turn - 1]

            if new_position == old_position:
                continue

            moves.append(f"D{drone.drone_id}-{new_position.name}")

        return moves

    def run(self) -> None:
        """Print the simulation one turn at a time."""
        for turn in range(1, self.get_last_turn() + 1):
            print(" ".join(self.get_moves_at_turn(turn)))
