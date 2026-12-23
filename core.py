"""Shared game state."""
import itertools
import math
import random
from collections.abc import Callable
from dataclasses import dataclass

_ids = itertools.count(1)


@dataclass(frozen=True)
class Part:
    """An extra regular polygon of a creature, placed relative to its body.

    x is towards where the body faces. `move`, if given, is called with the
    creature's age in seconds and returns the current (x, y, angle).
    """

    sides: int
    radius: float
    x: float = 0.0
    y: float = 0.0
    angle: float = 0.0
    move: Callable[[float], tuple[float, float, float]] | None = None


@dataclass(frozen=True)
class Shape:
    """Where a part is in the world right now."""

    x: float
    y: float
    sides: int
    radius: float
    angle: float

    @property
    def first_corner(self):
        """Direction of the first corner."""
        return self.angle


class Entity:
    """A regular polygon, the body, and optional parts that move along with it.

    Corners sit at `radius`, the first one towards `first_corner`. The player
    faces `angle` with a flat side, everyone else with a corner.
    """

    def __init__(self, kind, x, y, sides, radius, angle=0.0, hp=10, parts=()):
        self.id = next(_ids)
        self.kind = kind
        self.x = x
        self.y = y
        self.sides = sides
        self.radius = radius
        self.angle = angle
        self.hp = self.max_hp = hp
        self.spin = 0.0  # radians left of a spin attack, 0 when not spinning
        self.parts = tuple(parts)
        self.age = 0.0   # seconds; drives the parts, never slowed down
        self._placed = self._placed_at = None

    @property
    def first_corner(self):
        """Direction of the first corner."""
        return self.angle + math.pi / self.sides if self.kind == "player" else self.angle

    def shapes(self):
        """Every polygon of this entity in the world, the body first."""
        if not self.parts:
            return (self,)
        now = (self.x, self.y, self.angle, self.age, self.sides, self.radius)
        if now != self._placed_at:
            self._placed_at = now
            self._placed = (self, *map(self._place, self.parts))
        return self._placed

    def _place(self, part):
        x, y, angle = part.move(self.age) if part.move else (part.x, part.y, part.angle)
        cos, sin = math.cos(self.angle), math.sin(self.angle)
        return Shape(self.x + cos * x - sin * y, self.y + sin * x + cos * y,
                     part.sides, part.radius, self.angle + angle)

    @property
    def reach(self):
        """Distance from the centre that holds every shape right now."""
        if not self.parts:
            return self.radius
        return max(math.hypot(s.x - self.x, s.y - self.y) + s.radius for s in self.shapes())


class Game:
    def __init__(self, seed=None, baby_mode=False, extreme_mode=False, blind_mode=False):
        self.seed = random.randrange(10**9) if seed is None else seed
        self.baby_mode = baby_mode  # only decides whether there is a minimap
        self.extreme_mode = extreme_mode  # only decides whether bounced rays are drawn
        self.blind_mode = blind_mode  # the view is played as sound instead of drawn
        self.sight = []  # what the 1D view hits this frame, set by view.draw
        self.noises = []  # (name, x, y) of sounds to play, see sounds.py
        self.extras = []  # optional surprises that are on, see extras.py
        self.world = None
        self.inventory = None
        self.npcs = None
        self.combat = None
        self.player = Entity("player", 0.5, 0.5, sides=3, radius=0.3)
        self.entities = [self.player]
        self.tutorial = None  # set by tutorial.start
        self.paused = False
        self.pace = 1.0  # speed of all creatures, lower while right click is held
        self.running = True
        self.back_to_menu = False  # when it stops, show the menu instead of quitting
