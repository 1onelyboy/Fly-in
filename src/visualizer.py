"""Animated pygame view of the simulation.

The window draws the zones at their map coordinates and animates every
drone flying from zone to zone, turn after turn. Drones that wait in the
start zone or have arrived in the end zone are drawn there too, small.

To get smooth lines and sharp text, every frame is drawn SCALE times
bigger on a hidden canvas, then shrunk to the window size (pygame's own
drawing has no anti-aliasing for shapes).

Controls:
    Space        play / pause
    Right, Left  one turn forward / backward
    Up, Down     faster / slower
    R            restart from turn 0
    Q, Escape    quit
The window can be resized with the mouse.
"""

import colorsys
import math
import random
from typing import Union

import pygame

from src.parser import Connection, MapParser, Zone
from src.simulation import Drone, Simulation

import os
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

START_WIDTH = 1200
START_HEIGHT = 720
MIN_WIDTH = 700
MIN_HEIGHT = 450
SCALE = 2
TOP_BAR = 80
BOTTOM_BAR = 50
MARGIN = 60
GRID_STEP = 48
FPS = 30
SPEEDS = [0.5, 1.0, 2.0, 4.0, 8.0]
ZONE_RADIUS = 22
DRONE_SIZE = 7
HUB_DRONE_SIZE = 3.5
DOT_SIZE = 5.5
SPREAD = 14
DASHES = 18

BACKGROUND = (16, 19, 26)
GRID = (22, 27, 38)
STAR = (58, 70, 100)
PANEL = (27, 32, 48)
LINK = (58, 66, 88)
TEXT = (216, 220, 230)
MUTED = (128, 137, 160)
DARK = (11, 13, 18)
WHITE = (255, 255, 255)
UNKNOWN_COLOR = (90, 99, 120)
RAINBOW_COLOR = (176, 112, 255)
BLOCKED_FILL = (42, 46, 56)
BLOCKED_RED = (224, 72, 72)
RESTRICTED_ORANGE = (255, 154, 46)
PRIORITY_GREEN = (106, 240, 122)
KEY_FILL = (42, 49, 70)
KEY_EDGE = (70, 80, 112)
KEY_SHADOW = (11, 13, 18)

FONT_NAMES = "helveticaneue,arial,segoeui,dejavusans,freesansbold"
BIG_TEXT = 22
TEXT_SIZE = 14
SMALL_TEXT = 11
KEY_TEXT = 12

CONTROLS = (
    (("Space",), "play/pause"),
    (("left", "right"), "step"),
    (("up", "down"), "speed"),
    (("R",), "restart"),
    (("Q",), "quit"),
)
ARROWS = ("left", "right", "up", "down")

Point = tuple[float, float]
Box = tuple[float, float, float, float]
Rgb = tuple[int, int, int]
Paint = Union[Rgb, pygame.Color]


def ease(progress: float) -> float:
    """Make a move start slowly and end slowly (0 -> 0, 1 -> 1)."""
    return progress * progress * (3 - 2 * progress)


def make_font(size: int, bold: bool = False) -> pygame.font.Font:
    """Load the first font found in FONT_NAMES, SCALE times bigger."""
    return pygame.font.SysFont(FONT_NAMES, size * SCALE, bold)


def get_drone_color(drone_id: int) -> Rgb:
    """Return a bright color, different for each drone."""
    hue = (drone_id * 0.618) % 1.0
    red, green, blue = colorsys.hsv_to_rgb(hue, 0.55, 1.0)
    return int(red * 255), int(green * 255), int(blue * 255)


def circle_offsets(count: int, radius: float) -> list[Point]:
    """Spread drones evenly on a circle (a single drone stays centered)."""
    if count == 1:
        return [(0.0, 0.0)]
    offsets: list[Point] = []
    for index in range(count):
        angle = 2 * math.pi * index / count
        offsets.append((math.cos(angle) * radius,
                        math.sin(angle) * radius))
    return offsets


def hub_offsets(count: int, unit: float) -> list[Point]:
    """Pack count small drones inside a start or end zone.

    Up to 6 drones sit on a small circle. More drones take the center,
    then a ring of 6, then a ring of 12, and so on.
    """
    if count <= 6:
        return circle_offsets(count, unit * 1.3)
    offsets: list[Point] = [(0.0, 0.0)]
    ring = 1
    while len(offsets) < count:
        slots = min(6 * ring, count - len(offsets))
        for index in range(slots):
            angle = 2 * math.pi * index / slots
            offsets.append((math.cos(angle) * unit * ring,
                            math.sin(angle) * unit * ring))
        ring += 1
    return offsets


class Visualizer():
    """A pygame window that replays the drones' moves on the map."""

    def __init__(self, parser: MapParser, simulation: Simulation) -> None:
        """Open the window and prepare every drone position."""
        self.parser = parser
        self.simulation = simulation
        self.last_turn = simulation.get_last_turn()
        self.progress = 0.0
        self.playing = True
        self.speed_index = 1

        zones = list(parser.zones.values())
        self.min_x = min(zone.x for zone in zones)
        self.max_y = max(zone.y for zone in zones)
        self.span_x = max(zone.x for zone in zones) - self.min_x
        self.span_y = self.max_y - min(zone.y for zone in zones)

        pygame.init()
        self.screen = pygame.display.set_mode(
            (START_WIDTH, START_HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption(f"Fly-in - {parser.file_path}")
        self.big_font = make_font(BIG_TEXT, bold=True)
        self.font = make_font(TEXT_SIZE)
        self.small_font = make_font(SMALL_TEXT)
        self.key_font = make_font(KEY_TEXT, bold=True)
        self.label_font = make_font(KEY_TEXT)
        self.layout(START_WIDTH, START_HEIGHT)

    def layout(self, width: int, height: int) -> None:
        """Fit the map in a window of this size (also when it is resized)."""
        self.width = max(width, MIN_WIDTH)
        self.height = max(height, MIN_HEIGHT)

        map_width = self.width - 2 * MARGIN
        map_height = self.height - TOP_BAR - BOTTOM_BAR - 2 * MARGIN
        self.scale_x = min(map_width / max(self.span_x, 1), 160)
        self.scale_y = min(map_height / max(self.span_y, 1), 160)
        self.left = (self.width - self.span_x * self.scale_x) / 2
        self.top = (TOP_BAR + MARGIN
                    + (map_height - self.span_y * self.scale_y) / 2)
        self.zone_radius = min(ZONE_RADIUS, self.scale_x * 0.35,
                               self.scale_y * 0.35)

        self.name_font = self.font if self.scale_x >= 80 else self.small_font

        self.canvas = pygame.Surface((self.width * SCALE,
                                      self.height * SCALE))
        self.spots = self.compute_spots()
        self.background = self.make_background()

    def get_center(self, place: Union[Zone, Connection]) -> Point:
        """Return the pixel position of a zone, or of a connection middle."""
        if isinstance(place, Connection):
            x1, y1 = self.get_center(place.zone1)
            x2, y2 = self.get_center(place.zone2)
            return (x1 + x2) / 2, (y1 + y2) / 2
        x = self.left + (place.x - self.min_x) * self.scale_x
        y = self.top + (self.max_y - place.y) * self.scale_y
        return x, y

    def get_place(self, drone: Drone, turn: int) -> Union[Zone, Connection]:
        """Return where a drone is at a turn. After arriving, it stays."""
        timeline = drone.position_at_turn
        place: Union[Zone, Connection] = timeline[min(turn,
                                                      len(timeline) - 1)]
        return place

    def is_hub(self, place: Union[Zone, Connection]) -> bool:
        """Tell if a place is the start zone or the end zone."""
        return place is self.parser.start or place is self.parser.end

    def compute_spots(self) -> list[dict[int, Point]]:
        """Compute the position of every drone at every turn.

        Drones in the same place are spread around its center, so they
        don't hide each other. In the start and end zones they are packed
        closer, because there can be many of them.
        """
        hub_unit = self.zone_radius * 1.35 * 0.3
        all_spots: list[dict[int, Point]] = []
        for turn in range(self.last_turn + 1):
            groups: dict[str, list[Drone]] = {}
            for drone in self.simulation.drones:
                place = self.get_place(drone, turn)
                groups.setdefault(place.name, []).append(drone)
            spots: dict[int, Point] = {}
            for drones_here in groups.values():
                place = self.get_place(drones_here[0], turn)
                center_x, center_y = self.get_center(place)
                if self.is_hub(place):
                    offsets = hub_offsets(len(drones_here), hub_unit)
                else:
                    offsets = circle_offsets(len(drones_here), SPREAD)
                for drone, (dx, dy) in zip(drones_here, offsets):
                    spots[drone.drone_id] = (center_x + dx, center_y + dy)
            all_spots.append(spots)
        return all_spots

    def count_drones(self, turn: int) -> dict[str, int]:
        """Return how many drones are in each place at a turn."""
        counts: dict[str, int] = {}
        for drone in self.simulation.drones:
            place = self.get_place(drone, turn)
            counts[place.name] = counts.get(place.name, 0) + 1
        return counts

    def get_zone_color(self, zone: Zone) -> pygame.Color:
        """Return the zone color from the map, or gray if unknown."""
        if zone.color is None:
            return pygame.Color(UNKNOWN_COLOR)
        if zone.color.lower() == "rainbow":
            return pygame.Color(RAINBOW_COLOR)
        try:
            return pygame.Color(zone.color)
        except ValueError:
            return pygame.Color(UNKNOWN_COLOR)

    def draw_line(self, color: Paint, start: Point, end: Point,
                  width: float = 1) -> None:
        """Draw a line on the big canvas (all numbers are in window pixels)."""
        pygame.draw.line(self.canvas, color,
                         (start[0] * SCALE, start[1] * SCALE),
                         (end[0] * SCALE, end[1] * SCALE),
                         max(1, round(width * SCALE)))

    def draw_circle(self, color: Paint, center: Point, radius: float,
                    width: float = 0) -> None:
        """Draw a circle, or only its outline when width is more than 0."""
        line_width = max(1, round(width * SCALE)) if width else 0
        pygame.draw.circle(self.canvas, color,
                           (center[0] * SCALE, center[1] * SCALE),
                           radius * SCALE, line_width)

    def draw_dashed_circle(self, color: Paint, center: Point, radius: float,
                           width: float) -> None:
        """Draw the outline of a circle as a ring of short dashes."""
        step = 2 * math.pi / DASHES
        for index in range(DASHES):
            angle = index * step
            start = (center[0] + math.cos(angle) * radius,
                     center[1] + math.sin(angle) * radius)
            end = (center[0] + math.cos(angle + step * 0.6) * radius,
                   center[1] + math.sin(angle + step * 0.6) * radius)
            self.draw_line(color, start, end, width)

    def draw_box(self, color: Paint, box: Box, width: float = 0,
                 radius: float = 0) -> None:
        """Draw a rectangle (x, y, width, height) with round corners."""
        x, y, box_width, box_height = box
        pixels = pygame.Rect(round(x * SCALE), round(y * SCALE),
                             round(box_width * SCALE),
                             round(box_height * SCALE))
        line_width = max(1, round(width * SCALE)) if width else 0
        pygame.draw.rect(self.canvas, color, pixels, line_width,
                         border_radius=round(radius * SCALE))

    def draw_triangle(self, color: Paint, points: list[Point]) -> None:
        """Draw a filled triangle (used for the arrow keys)."""
        pygame.draw.polygon(self.canvas, color,
                            [(x * SCALE, y * SCALE) for x, y in points])

    def write(self, text: str, font: pygame.font.Font, color: Paint,
              x: float, y: float, anchor: str = "left") -> float:
        """Write a text around the point (x, y) and return its width.

        anchor says which side of the text sits on x: "left", "right"
        or "center". y is always the middle of the text.
        """
        image = font.render(text, True, color)
        text_width: float = image.get_width() / SCALE
        left = x
        if anchor == "right":
            left = x - text_width
        elif anchor == "center":
            left = x - text_width / 2
        self.canvas.blit(image, (round(left * SCALE),
                                 round(y * SCALE - image.get_height() / 2)))
        return text_width

    def make_background(self) -> pygame.Surface:
        """Draw the background, its faint grid and its stars once."""
        background = pygame.Surface((self.width * SCALE,
                                     self.height * SCALE))
        background.fill(BACKGROUND)
        for x in range(0, self.width, GRID_STEP):
            pygame.draw.line(background, GRID, (x * SCALE, 0),
                             (x * SCALE, self.height * SCALE), SCALE)
        for y in range(0, self.height, GRID_STEP):
            pygame.draw.line(background, GRID, (0, y * SCALE),
                             (self.width * SCALE, y * SCALE), SCALE)
        stars = random.Random(42)
        for _ in range(90):
            star_x = stars.random() * self.width
            star_y = stars.random() * self.height
            star_size = stars.uniform(0.6, 1.6)
            pygame.draw.circle(background, STAR,
                               (star_x * SCALE, star_y * SCALE),
                               star_size * SCALE)
        return background

    def draw_zone(self, zone: Zone, drones_here: int) -> None:
        """Draw one zone: its type, its name and its load (2/3)."""
        x, y = self.get_center(zone)
        is_hub = self.is_hub(zone)
        radius = self.zone_radius * 1.35 if is_hub else self.zone_radius
        fill = self.get_zone_color(zone)
        outline: Paint = WHITE if is_hub else DARK
        if zone.zone_type == "blocked":
            fill = pygame.Color(BLOCKED_FILL)
            outline = BLOCKED_RED
        elif zone.zone_type == "priority":
            self.draw_circle(PRIORITY_GREEN, (x, y), radius + 5, 2)
        self.draw_circle(fill, (x, y), radius)
        self.draw_circle(outline, (x, y), radius, 3)
        if zone.zone_type == "restricted":
            self.draw_dashed_circle(RESTRICTED_ORANGE, (x, y), radius, 3)
        elif zone.zone_type == "blocked":
            side = radius * 0.6
            self.draw_line(BLOCKED_RED, (x - side, y - side),
                           (x + side, y + side), 3)
            self.draw_line(BLOCKED_RED, (x - side, y + side),
                           (x + side, y - side), 3)

        side_sign = 1 if zone.x % 2 == 0 else -1
        self.write(zone.name, self.name_font, TEXT, x,
                   y + side_sign * (radius + 11), "center")
        if not is_hub and zone.zone_type != "blocked":
            load_color = TEXT if drones_here > 0 else MUTED
            self.write(f"{drones_here}/{zone.max_drones}", self.small_font,
                       load_color, x, y + side_sign * (radius + 24),
                       "center")

    def draw_map(self, turn: int) -> None:
        """Draw the connections, then the zones on top of them."""
        for connection in self.parser.connections:
            start = self.get_center(connection.zone1)
            end = self.get_center(connection.zone2)
            width = min(2 + 2 * (connection.max_link_capacity - 1), 10)
            self.draw_line(LINK, start, end, width)
            if connection.max_link_capacity > 1:
                self.write(f"x{connection.max_link_capacity}",
                           self.small_font, MUTED,
                           (start[0] + end[0]) / 2,
                           (start[1] + end[1]) / 2 - 10, "center")
        counts = self.count_drones(turn)
        for zone in self.parser.zones.values():
            self.draw_zone(zone, counts.get(zone.name, 0))

    def draw_drone(self, x: float, y: float, drone_id: int,
                   size: float) -> None:
        """Draw a small quadcopter: 4 rotors, 4 arms and a body.

        Very small drones are drawn as a simple dot. The drone number is
        written on the body only when it is big enough to read.
        """
        color = get_drone_color(drone_id)
        if size < DOT_SIZE:
            self.draw_circle(color, (x, y), size * 0.9)
            self.draw_circle(DARK, (x, y), size * 0.9, 1)
            return
        arm = size * 1.15
        rotor = size * 0.55
        corners = [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        for dx, dy in corners:
            self.draw_line(DARK, (x, y), (x + dx * arm, y + dy * arm),
                           2 if size >= 6 else 1)
        for dx, dy in corners:
            rotor_center = (x + dx * arm, y + dy * arm)
            self.draw_circle(color, rotor_center, rotor)
            self.draw_circle(DARK, rotor_center, rotor, 1)
        body = (x - size, y - size, size * 2, size * 2)
        self.draw_box(color, body, radius=min(3, size * 0.4))
        self.draw_box(DARK, body, width=1, radius=min(3, size * 0.4))
        if size >= 6:
            self.write(str(drone_id), self.small_font, DARK, x, y, "center")

    def get_drone_size(self, place: Union[Zone, Connection]) -> float:
        """Return how big a drone is drawn in a place."""
        return HUB_DRONE_SIZE if self.is_hub(place) else DRONE_SIZE

    def draw_drones(self) -> None:
        """Draw each drone between its place at this turn and the next.

        Drones in the start and end zones are drawn small. A drone
        grows while it leaves a hub, and shrinks while it arrives.
        """
        turn = min(int(self.progress), self.last_turn)
        next_turn = min(turn + 1, self.last_turn)
        step = ease(self.progress - turn)
        for drone in self.simulation.drones:
            old_place = self.get_place(drone, turn)
            new_place = self.get_place(drone, next_turn)
            old_x, old_y = self.spots[turn][drone.drone_id]
            new_x, new_y = self.spots[next_turn][drone.drone_id]
            old_size = self.get_drone_size(old_place)
            new_size = self.get_drone_size(new_place)
            self.draw_drone(old_x + (new_x - old_x) * step,
                            old_y + (new_y - old_y) * step, drone.drone_id,
                            old_size + (new_size - old_size) * step)

    def draw_top_bar(self, turn: int) -> None:
        """Write the turn, the waiting and delivered drones, and the moves."""
        waiting = 0
        delivered = 0
        for drone in self.simulation.drones:
            place = self.get_place(drone, turn)
            if place is self.parser.start:
                waiting += 1
            elif place is self.parser.end:
                delivered += 1
        self.draw_box(PANEL, (0, 0, self.width, 44))
        title = (f"Turn {turn}/{self.last_turn}     Waiting {waiting}     "
                 f"Delivered {delivered}/{len(self.simulation.drones)}")
        self.write(title, self.big_font, TEXT, 16, 22)
        state = "playing" if self.playing else "paused"
        self.write(f"{SPEEDS[self.speed_index]:g} turn/s - {state}",
                   self.font, MUTED, self.width - 16, 22, "right")
        if turn > 0:
            moves = " ".join(self.simulation.get_moves_at_turn(turn))
            max_letters = int((self.width - 32) / 7.5)
            if len(moves) > max_letters:
                moves = moves[:max_letters - 3] + "..."
            self.write(moves, self.font, MUTED, 16, 62)

    def draw_label(self, text: str, x: float, y: float) -> float:
        """Write a legend label and return where the next item starts."""
        return x + self.write(text, self.font, MUTED, x, y) + 24

    def draw_legend(self, y: float) -> None:
        """Explain the zone shapes with a small icon for each."""
        self.draw_circle(PRIORITY_GREEN, (26, y), 7, 2)
        x = self.draw_label("priority", 40, y)
        self.draw_dashed_circle(RESTRICTED_ORANGE, (x + 7, y), 7, 2)
        x = self.draw_label("restricted (2 turns)", x + 21, y)
        self.draw_line(BLOCKED_RED, (x, y - 6), (x + 12, y + 6), 3)
        self.draw_line(BLOCKED_RED, (x, y + 6), (x + 12, y - 6), 3)
        self.draw_label("blocked", x + 20, y)

    def get_key_width(self, key: str) -> float:
        """Return the width of a keycap: arrows are small squares."""
        if key in ARROWS:
            return 22.0
        text_width: float = self.key_font.size(key)[0] / SCALE
        return max(22.0, text_width + 14)

    def draw_key(self, key: str, x: float, top: float) -> float:
        """Draw one keycap at (x, top) and return its width."""
        width = self.get_key_width(key)
        height = 22
        self.draw_box(KEY_SHADOW, (x, top + 2, width, height), radius=5)
        self.draw_box(KEY_FILL, (x, top, width, height), radius=5)
        self.draw_box(KEY_EDGE, (x, top, width, height), width=1, radius=5)
        middle_x, middle_y = x + width / 2, top + height / 2
        if key == "left":
            points = [(middle_x + 3, middle_y - 4), (middle_x - 4, middle_y),
                      (middle_x + 3, middle_y + 4)]
        elif key == "right":
            points = [(middle_x - 3, middle_y - 4), (middle_x + 4, middle_y),
                      (middle_x - 3, middle_y + 4)]
        elif key == "up":
            points = [(middle_x - 4, middle_y + 3), (middle_x, middle_y - 4),
                      (middle_x + 4, middle_y + 3)]
        elif key == "down":
            points = [(middle_x - 4, middle_y - 3), (middle_x, middle_y + 4),
                      (middle_x + 4, middle_y - 3)]
        else:
            self.write(key, self.key_font, TEXT, middle_x, middle_y,
                       "center")
            return width
        self.draw_triangle(TEXT, points)
        return width

    def draw_controls(self, right: float, bottom: float) -> None:
        """Draw the keyboard shortcuts as keycaps in a bottom-right panel."""
        pad_x, pad_y, key_height = 12.0, 8.0, 22.0
        key_gap, label_gap, group_gap = 4.0, 6.0, 16.0
        total = 2 * pad_x - group_gap
        for keys, label in CONTROLS:
            total += sum(self.get_key_width(key) for key in keys)
            total += key_gap * (len(keys) - 1)
            total += label_gap + self.label_font.size(label)[0] / SCALE
            total += group_gap
        top = bottom - key_height - 2 * pad_y
        left = right - total
        panel = (left, top, total, key_height + 2 * pad_y)
        self.draw_box(PANEL, panel, radius=10)
        self.draw_box(KEY_EDGE, panel, width=1, radius=10)
        x = left + pad_x
        for keys, label in CONTROLS:
            for index, key in enumerate(keys):
                x += self.draw_key(key, x, top + pad_y)
                if index < len(keys) - 1:
                    x += key_gap
            x += label_gap
            x += self.write(label, self.label_font, MUTED, x,
                            top + pad_y + key_height / 2) + group_gap

    def draw(self) -> None:
        """Draw one full frame on the big canvas, then shrink it."""
        shown_turn = round(self.progress)
        self.canvas.blit(self.background, (0, 0))
        self.draw_map(shown_turn)
        self.draw_drones()
        self.draw_top_bar(shown_turn)
        self.draw_legend(self.height - 31)
        self.draw_controls(self.width - 12, self.height - 12)
        self.screen.blit(pygame.transform.smoothscale(
            self.canvas, (self.width, self.height)), (0, 0))
        pygame.display.flip()

    def handle_key(self, key: int) -> bool:
        """React to a key press."""
        if key in (pygame.K_q, pygame.K_ESCAPE):
            return False
        if key == pygame.K_SPACE:
            if self.progress >= self.last_turn:
                self.progress = 0.0
            self.playing = not self.playing
        elif key == pygame.K_RIGHT:
            self.playing = False
            self.progress = min(math.floor(self.progress) + 1, self.last_turn)
        elif key == pygame.K_LEFT:
            self.playing = False
            self.progress = max(math.ceil(self.progress) - 1, 0)
        elif key == pygame.K_UP:
            self.speed_index = min(self.speed_index + 1, len(SPEEDS) - 1)
        elif key == pygame.K_DOWN:
            self.speed_index = max(self.speed_index - 1, 0)
        elif key == pygame.K_r:
            self.progress = 0.0
            self.playing = True
        return True

    def handle_resize(self, width: int, height: int) -> None:
        """Rebuild the layout after the window changed size."""
        surface = pygame.display.get_surface()
        if surface is not None:
            self.screen = surface
        self.layout(width, height)

    def run(self) -> None:
        """Play the animation until the window is closed.

        Each frame: read the keys, move the animation forward, draw
        everything, then wait to keep FPS frames per second.
        """
        clock = pygame.time.Clock()
        running = True
        try:
            while running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.VIDEORESIZE:
                        self.handle_resize(event.w, event.h)
                    elif event.type == pygame.KEYDOWN:
                        if not self.handle_key(event.key):
                            running = False
                seconds = clock.tick(FPS) / 1000
                if self.playing:
                    self.progress += seconds * SPEEDS[self.speed_index]
                    if self.progress >= self.last_turn:
                        self.progress = self.last_turn
                        self.playing = False
                self.draw()
        except KeyboardInterrupt:
            pass
        pygame.quit()
